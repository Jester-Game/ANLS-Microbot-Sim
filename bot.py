"""
ANLS Bot Model
===============
Bot state machine, position tracking, and per-timestep update logic.

The bot has 5 states:
  TRAVEL  — moving along artery wall with blood flow
  TUMOR   — in tumor zone, accumulating evidence
  QUEUE   — waiting for capillary entry
  CAP     — inside a capillary, performing lysis
  DONE    — exited artery or treatment time expired

State transitions are explicit — no teleportation.
Position is clamped to physical boundaries every timestep.
"""
import math
import random
from dataclasses import dataclass, field
from typing import Optional, Tuple
import numpy as np

from constants import (
    BOT_R, BOT_MASS, V_PROP_WALL_FULL, OMEGA, MAG_MOM, B_FIELD, V_CENTER,
    ETA_INF, TAU_Y,
    DT, EVIDENCE_THRESHOLD, EVIDENCE_RATE_TUMOR, MAX_T_WALL,
    GAMMA_0, UM, G_AXIAL, ZWITTER_HALF_LIFE, ZWITTER_EVASION,
    MU_WALL, HAMAKER, DEBYE_LENGTH, ZETA_BOT, ZETA_WALL,
    GLYCOCALYX_THICKNESS, K_BOLTZMANN, T_BODY, HEMATOCRIT
)
from forces import (
    lubrication_drag_multiplier, glycocalyx_drag_multiplier,
    protein_corona_drag
)

# Bot states
STATE_TRAVEL = 0
STATE_TUMOR = 1
STATE_QUEUE = 2
STATE_CAP = 3
STATE_DONE = 4

STATE_NAMES = {
    STATE_TRAVEL: "TRAVEL",
    STATE_TUMOR: "TUMOR",
    STATE_QUEUE: "QUEUE",
    STATE_CAP: "CAP",
    STATE_DONE: "DONE",
}


@dataclass
class BotState:
    """Full state of a single hero bot."""
    # Position in artery coordinates
    s: float = 0.0           # arc-length along centerline (m)
    r: float = 0.0           # radial distance from centerline (m)
    theta: float = 0.0       # angular position (rad)
    
    # State machine
    state: int = STATE_TRAVEL
    time: float = 0.0        # simulation time (s)
    
    # Evidence accumulation (Bayesian tumor detection)
    evidence: float = 0.0
    
    # Capillary tracking
    in_cap: bool = False
    cap_idx: Optional[int] = None
    cap_progress: float = 0.0
    cap_dwell: float = 0.0
    cap_entries: int = 0
    
    # Lysis tracking
    cancer_kills: int = 0
    healthy_kills: int = 0
    total_k_released: float = 0.0  # mol K+ released
    
    # Surface state
    coating_integrity: float = 1.0  # zwitterionic coating (1=fresh, 0=gone)
    n_contacts: int = 0             # cumulative cell contacts
    visited_caps: object = None     # capillaries already visited (prevent re-entry)
    in_tissue: bool = False         # True after fenestration exit (cannot re-enter artery)
    
    # Flags
    pinned: bool = False     # True when magnetically pinned to wall
    immune_captured: bool = False
    active: bool = True
    
    # 3D position (computed from s, r, theta)
    pos_3d: np.ndarray = field(default_factory=lambda: np.zeros(3))
    
    # Trajectory recording
    trajectory: list = field(default_factory=list)


def update_coating(bot: BotState, dt: float) -> None:
    """
    Degrade zwitterionic coating over time.
    
    Exponential decay with half-life ~96 hours.
    At 20-min treatment: coating drops to ~99.97% (negligible).
    At 96 hours: coating at 50%.
    
    Ref: Cabanach et al. 2020, Adv Mater 32:2003013
    """
    tau = ZWITTER_HALF_LIFE / math.log(2)
    bot.coating_integrity *= math.exp(-dt / tau)


def check_immune_capture(bot: BotState, rng: random.Random) -> bool:
    """
    Stochastic immune capture check.
    
    Probability depends on coating integrity and time in blood.
    Fresh zwitterionic coating: ~90% evasion → 10% capture if encountered.
    Degraded coating: capture probability increases quadratically.
    
    Returns: True if bot was captured this timestep
    """
    if bot.immune_captured:
        return True
    
    # Encounter probability (macrophage patrol density × contact time)
    encounter_prob = 1e-5 * DT  # base encounter rate
    
    if rng.random() > encounter_prob:
        return False  # no encounter this step
    
    # If encountered, evasion depends on coating
    evasion = ZWITTER_EVASION * bot.coating_integrity
    if rng.random() < evasion:
        return False  # evaded
    
    # Captured
    bot.immune_captured = True
    bot.active = False
    bot.state = STATE_DONE
    return True


def compute_wall_forces(bot: BotState, gap: float, 
                        gamma_base: float) -> Tuple[float, float]:
    """
    Compute net radial force and effective drag when near wall.
    
    Returns: (F_radial_net, gamma_effective)
    
    Forces included:
      - Magnetic gradient (toward wall)
      - Van der Waals (toward wall)
      - DLVO electrostatic (away from wall)
      - Brownian (random)
      - Glycocalyx drag modification
      - Lubrication drag modification
    """
    from forces import (
        magnetic_gradient_force, van_der_waals_force,
        dlvo_electrostatic_force, brownian_force_magnitude,
        glycocalyx_drag_multiplier, lubrication_drag_multiplier,
    )
    
    # Magnetic gradient pins bot to wall
    F_grad = magnetic_gradient_force(MAG_MOM, 8.875)
    
    # Surface forces
    F_vdw = van_der_waals_force(max(gap, 1e-9), BOT_R, HAMAKER)
    F_edl = dlvo_electrostatic_force(max(gap, 1e-9), BOT_R,
                                      ZETA_BOT, ZETA_WALL, DEBYE_LENGTH)
    
    # Brownian noise applied separately in sim_engine (3-axis: s, r, θ)
    # Removed from here to avoid double-counting (AUDIT S20)
    F_brownian = 0.0
    
    # Net radial force (positive = toward wall)
    # vdW is attractive (toward wall, +), DLVO is repulsive (away, -)
    # vdW function returns negative → take abs for toward-wall
    # DLVO function returns positive via abs() → negate for repulsive
    F_net = F_grad + abs(F_vdw) - abs(F_edl)
    
    # Drag modifications
    gamma_eff = gamma_base
    gamma_eff *= glycocalyx_drag_multiplier(gap, GLYCOCALYX_THICKNESS)
    gamma_eff *= lubrication_drag_multiplier(gap, BOT_R)
    
    return F_net, gamma_eff


def faxen_wall_correction(v_flow: float, a_particle: float, 
                          gap: float) -> float:
    """
    Faxen correction for finite-size particle near wall.
    Reduces effective flow velocity felt by particle.
    Ref: Goldman, Cox & Brenner 1967, Chem Eng Sci 22(4):637-651
    """
    h = a_particle + max(gap, 0.1 * a_particle)
    ratio = a_particle / h
    if ratio > 0.95:
        ratio = 0.95
    corr = 1.0 - (9/16)*ratio + (1/8)*ratio**3 - (45/256)*ratio**4
    return v_flow * max(corr, 0.65)


def local_gamma(r_frac: float, R_vessel: float, pulse_f: float = 1.0) -> tuple:
    """
    Local Stokes drag coefficient using Casson viscosity at local shear rate.
    Returns: (gamma, mu_effective)
    """
    from forces import casson_viscosity
    shear_rate = (4.0 * V_CENTER * pulse_f / R_vessel) * r_frac
    mu_eff = casson_viscosity(max(shear_rate, 0.01), TAU_Y, ETA_INF)
    return 6 * math.pi * mu_eff * BOT_R, mu_eff


def compute_axial_velocity(bot: BotState, v_flow: float, 
                           r_frac: float = 0.99, R_vessel: float = 1.577e-3,
                           gap: float = 0.5e-6, t: float = 0.0,
                           cardiac_phase: float = 0.0,
                           mu_wall: float = 0.30) -> float:
    """
    Compute bot axial velocity using FORCE-BASED friction model.
    
    Matches monolith wall_velocity_full() (lines 637-655):
      1. Compute local flow velocity (Womersley pulsatile)
      2. Compute local drag coefficient (Casson viscosity)
      3. If pinned: friction FORCE = mu × F_GRAD_0
         - Apply Faxen correction to flow
         - Subtract friction force from drag force
      4. Add helical propulsion
      5. Add gravity assist
    
    This produces avg_v ≈ 167 um/s matching the verified 20K trial.
    """
    from constants import (F_GRAD_0, PULSE_AMP, WOMERSLEY_PHASE_COEFF,
                          V_PROP_WALL_FULL, TAU_Y, ETA_INF, V_CENTER,
                          HEART_RATE_HZ, PI)
    
    if bot.in_cap:
        return 0.0
    
    # Pulsatile flow velocity at bot position
    omega_t = 2 * math.pi * HEART_RATE_HZ * t + cardiac_phase
    phase_lag = -WOMERSLEY_PHASE_COEFF * (1.0 - r_frac**2)
    pulse = 1.0 + PULSE_AMP * math.sin(omega_t + phase_lag)
    v_local = V_CENTER * pulse * max(0.0, 1.0 - r_frac**2)
    
    # Local drag coefficient from Casson viscosity
    gamma_nominal, mu_eff = local_gamma(r_frac, R_vessel, pulse)
    
    # Force A: Lubrication Drag and Force B: Glycocalyx Drag multipliers
    K_lub = lubrication_drag_multiplier(gap, BOT_R)
    K_glyco = glycocalyx_drag_multiplier(gap, GLYCOCALYX_THICKNESS)
    
    # Total effective drag coefficient
    gamma_total = gamma_nominal * (K_lub * K_glyco)

    
    if bot.pinned:
        # Force-based friction: f_fric = mu × F_GRAD (normal force)
        _f_grad_effective = F_GRAD_0 * getattr(bot, 'gradient', 0.5) / 0.5
        f_fric = mu_wall * _f_grad_effective
        
        # Faxen correction — particle near wall feels reduced flow
        v_faxen = faxen_wall_correction(v_local, BOT_R, gap)
        
        # Drag force from Faxen-corrected flow (uses locally enhanced gamma)
        drag_f = gamma_total * v_faxen
        
        # Force C: Protein Corona Drag multiplier
        drag_f = protein_corona_drag(drag_f, t)
        
        # Friction opposes motion, capped at drag (can't push backward)
        fric_f = min(f_fric, drag_f)
        
        # Effective velocity from flow after friction
        v_eff = max(0.0, drag_f - fric_f) / gamma_total
        
        # Wall propulsion scaled by drag hindrance
        _v_prop_effective = (V_PROP_WALL_FULL / (K_lub * K_glyco)) * getattr(bot, 'frequency', 25.0) / 25.0
        v_prop = _v_prop_effective
    else:
        v_eff = v_local
        # Scaled propulsion even in free flow (but K_lub=1.0 there)
        _v_prop_effective = (V_PROP_WALL_FULL / (K_lub * K_glyco)) * getattr(bot, 'frequency', 25.0) / 25.0
        v_prop = _v_prop_effective * 0.3
    
    # Gravity assist scaled by local drag
    v_grav = (BOT_MASS * G_AXIAL) / gamma_total
    
    return v_eff + v_prop + v_grav


def update_evidence(bot: BotState, tissue_stiffness: float, dt: float,
                    rng=None) -> None:
    """
    Physics-based evidence from back-EMF phase lag measurement.
    
    NOTE: This is a simplified 1-channel model. The monolith used
    a 5-channel weighted evidence accumulator (stiffness, gradient,
    flow perturbation, vascular density, collision variance).
    The single-channel model is adequate because the 24x stiffness
    ratio produces an unambiguous signal. Multi-channel would add
    robustness at lower stiffness ratios.
    
    The helix rotates at ω in a B field. Tissue contact creates
    resistive torque τ_resist ∝ E_tissue × contact_area, which
    slows rotation and shifts the phase of the back-EMF signal.
    
    Phase lag: Δφ = τ_resist / (τ_magnetic) = E_tissue × A_contact / (m × B)
    
    The phase lag is proportional to tissue stiffness — tumor tissue
    (12 kPa) produces 24× larger phase lag than healthy (500 Pa).
    
    Noise sources:
    - Thermal fluctuations: kT/τ_magnetic ~ 4e-4 (negligible)
    - Flow perturbation: ~5% of signal (pulsatile blood flow)
    - RBC collision: random impulse, ~10% amplitude noise
    
    Evidence accumulates with exponential averaging (like a lock-in amplifier):
    evidence += (signal - evidence) × (dt / τ_avg)
    where τ_avg ~ 0.5s (number of rotation cycles for averaging)
    
    Ref: Phase-sensitive detection in magnetic actuation systems
    (Fischer & Ghosh 2011, Nano Letters 11:1529)
    
    Evidence threshold: 0.35
    """
    import math
    
    # Physical signal: phase lag from tissue resistance
    # Normalized: signal = E_tissue / E_tumor_max
    # At tumor (12kPa): signal_clean = 1.0
    # At healthy (500Pa): signal_clean = 0.042
    # Bot senses VESSEL WALL stiffness through rotation contact
    # NOT tumor tissue directly (bot is still inside artery)
    # Tumor neovasculature has stiffer endothelium:
    #   Normal endothelium: ~1-3 kPa (Sack 2013, Soft Matter)
    #   Tumor endothelium: ~5-15 kPa (Lampi 2017, Sci Signal)
    # The tissue_stiffness correlates with vessel wall changes
    # because tumor ECM remodeling affects the vasculature too
    # Signal = phase lag from wall contact = τ_resist / τ_magnetic
    # τ_resist = E_wall × A_contact × angular_displacement
    # τ_magnetic = m × B = MAG_MOM × B_FIELD
    #
    # Normalized so tumor endothelium → signal ~0.8-1.0
    # Healthy endothelium → signal ~0.05-0.15
    
    # Vessel wall stiffness model (what the bot actually contacts):
    # Normal endothelium: E_wall ~ 1-3 kPa (Sack 2013)
    # Tumor neovasculature endothelium: E_wall ~ 5-15 kPa (Lampi 2017)
    # The endothelium stiffens near tumor due to ECM remodeling,
    # angiogenic signaling, and basement membrane changes.
    # Wall stiffness = baseline + correlation × (tissue_stiff - healthy_baseline)
    E_wall_base = 2000.0  # 2 kPa normal endothelium
    E_healthy_base = 5000.0  # FIXED: was 500, must match HEALTHY_STIFFNESS in constants.py (Discher 2005)
    # Correlation: how much tissue stiffness affects wall stiffness
    # ~0.5 — partial transmission through basement membrane
    correlation = 0.5
    E_wall = E_wall_base + correlation * max(0, tissue_stiffness - E_healthy_base)
    # At tumor (12kPa): E_wall = 2000 + 0.5*(12000-500) = 7750 Pa → signal=0.65
    # At healthy (500Pa): E_wall = 2000 + 0 = 2000 Pa → signal=0.17
    # Threshold 0.35 → bot enters at tumor, misses healthy. Physics-based.
    signal_clean = min(E_wall / 12000.0, 1.0)
    
    # Add measurement noise (physics-based)
    noise = 0.0
    if rng is not None:
        # Flow perturbation noise: ±5% of signal, correlated with cardiac cycle
        flow_noise = rng.gauss(0, 0.05) * signal_clean
        # RBC collision noise: random impulse ~10% amplitude
        rbc_noise = rng.gauss(0, 0.03)
        # Thermal noise: negligible but included for completeness
        thermal_noise = rng.gauss(0, 0.001)
        noise = flow_noise + rbc_noise + thermal_noise
    
    signal = max(0, signal_clean + noise)
    
    # Exponential moving average (lock-in amplifier model)
    # τ_avg = 0.5s gives ~12 rotation cycles of averaging at 25Hz
    tau_avg = 0.5  # seconds
    alpha = dt / tau_avg  # smoothing factor
    
    # Evidence tracks the smoothed signal
    bot.evidence += alpha * (signal - bot.evidence)
    
    # Natural decay when signal drops (moving away from tumor)
    # Evidence can decrease — this is physical (signal drops, average follows)
    bot.evidence = max(0, bot.evidence)


def try_capillary_entry(bot: BotState, cap_positions: list,
                        cap_radii: list, rng: random.Random) -> Optional[int]:
    """
    Attempt to enter a capillary if evidence threshold is met.
    
    Returns: capillary index if entry successful, None otherwise
    """
    if bot.evidence < EVIDENCE_THRESHOLD:
        return None
    
    if not cap_positions:
        return None
    
    # Find nearest capillary
    distances = [abs(cs - bot.s) for cs in cap_positions]
    nearest_idx = int(np.argmin(distances))
    
    # Check if close enough to the branch mouth in arc-length.
    # Use the real arteriole mouth radius rather than a fixed 50μm gate.
    # The previous hardcoded 50μm window was rejecting PPO-approved entries even
    # when the bot was physically adjacent to the target branch opening.
    entry_window = cap_radii[nearest_idx] if cap_radii else 50e-6
    if distances[nearest_idx] > entry_window:
        return None
    
    # Check if bot fits (confinement ratio)
    if BOT_R > cap_radii[nearest_idx] * 0.95:
        return None  # bot too big for this capillary
    
    # Entry successful
    bot.state = STATE_CAP
    bot.in_cap = True
    bot.cap_idx = nearest_idx
    bot.cap_progress = 0.0
    bot.cap_dwell = 0.0
    bot.cap_entries += 1
    
    return nearest_idx


def step(bot: BotState, centerline, flow_velocity: float,
         tissue_stiffness: float, gap: float, dt: float = DT,
         rng: random.Random = None) -> None:
    """
    Single timestep update for a hero bot.
    
    This is the core simulation loop for one bot.
    Called every dt=2ms for 1200s (600,000 calls per trial).
    
    Order of operations:
      1. Check treatment time limit
      2. Check immune capture
      3. Update coating degradation
      4. Compute forces and velocity
      5. Update position
      6. Clamp to boundaries (ANTI-PHASING)
      7. Update state machine
      8. Record trajectory
    """
    if rng is None:
        rng = random.Random()
    
    if not bot.active:
        return
    
    bot.time += dt
    
    # 1. Treatment time limit
    if bot.time >= MAX_T_WALL:
        bot.state = STATE_DONE
        bot.active = False
        return
    
    # 2. Immune capture check
    if check_immune_capture(bot, rng):
        return
    
    # 3. Coating degradation
    update_coating(bot, dt)
    
    # 4-5. Physics depends on state
    if bot.state == STATE_TRAVEL or bot.state == STATE_TUMOR:
        # Compute wall forces
        F_net, gamma_eff = compute_wall_forces(bot, gap, GAMMA_0)
        
        # Radial update
        dr = F_net / gamma_eff * dt
        bot.r += dr
        
        # Axial update
        v_ax = compute_axial_velocity(bot, flow_velocity, gap=gap, t=bot.time)
        bot.s += v_ax * dt
        
        # 6. Clamp to boundaries
        from artery import clamp_radial_position
        bot.r = clamp_radial_position(bot.r, bot.s, centerline, bot.time)
        
        # Check pinning
        bot.pinned = gap < 0.5 * UM
        
        # 7. State transitions
        if bot.state == STATE_TRAVEL and tissue_stiffness > 3000:
            bot.state = STATE_TUMOR
        
        if bot.state == STATE_TUMOR:
            update_evidence(bot, tissue_stiffness, dt)
    
    elif bot.state == STATE_CAP:
        # Capillary physics handled separately
        bot.cap_dwell += dt
        # (capillary speed, lysis logic goes in lysis.py)
    
    # 8. Record position
    from artery import to_3d
    bot.pos_3d = to_3d(bot.s, bot.r, bot.theta, centerline)
