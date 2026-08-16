"""ANLS SIMULATION ENGINE — the three run paths, and which one the numbers come from.

  run_swarm_fast(config)   PRODUCTION. Every benchmark number in CLAUDE.md comes from here.
                           Vectorised swarm transport: continuity + occluded Hagen-Poiseuille flow,
                           a gradient-driven radial model (rf_eq = 0.55 + 0.40*gradient relaxed over
                           TAU_R), capillary entry by wall-proximity and geometry, and one
                           interstitial kill episode per capillary exit. It deliberately does NOT
                           resolve per-bot Newtonian forces; that abstraction is why it is fast.
  run_hero_trial(config)   ONE bot, FULL physics: every force in forces.py/bot.py, Womersley and
                           Dean flow, IFP, the immune module, K+ tracking. Used for visualisation
                           and for checking the abstraction, never for the headline numbers.
  run_swarm(config)        DEPRECATED, raises NotImplementedError. Broken kill model. Do not use.

TWO-ENGINE SPLIT: the rich physics lives in the hero path, the benchmarks come from the fast path.
Any claim about "the physics" must say which engine it refers to.

KNOWN LIVE DEFECT (2026-08-02): ~85% of interstitial visits find no tumour cells, so those kills
come from interstitial.py's hardcoded 72% fallback rather than the voxel tumour. Every run prints
this percentage as a loud warning. Kill COUNTS are a regression tripwire, not a therapeutic yield.
SELECTIVITY (~98.7%) is meaningful and is physics: cancer membranes are softer plus capillary
geometry. See vault 08-Codebase/CRITICAL-2026-07-26-kill-pipeline.md.
"""

import os
"""
ANLS Simulation Engine
========================
Main simulation loop that integrates all physics modules.

Architecture:
  sim_engine.py (this file) — orchestration
    ├── forces.py      — 23 force computations
    ├── constants.py   — all physical parameters
    ├── artery.py      — vessel geometry and wall clamping
    ├── bot.py         — bot state machine
    ├── blood.py       — flow field and viscosity
    ├── tumor.py       — tumor environment and cell populations
    ├── lysis.py       — kill detection and K+ tracking
    ├── immune.py      — immune cell interactions
    └── ai_models.py   — CNN/BC/PPO/UNet (optional)

Usage:
    from sim_engine import SimConfig, run_trial, run_swarm
    
    config = SimConfig(n_heroes=5, n_swarm=20000, seed=42)
    results = run_trial(config)
    print(results.summary())
"""
import math
import time
import random
import csv
import json
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import numpy as np

from constants import (
    DT, MAX_T_WALL, BOT_R, BOT_MASS, GAMMA_0,
    V_PROP_WALL_FULL, ARTERY_RADIUS, V_CENTER,
    EVIDENCE_THRESHOLD, K_PER_CELL, FREQ, B_FIELD,
    HEART_RATE_HZ, COMPLIANCE_AMP, UM, INTERSTITIAL_DWELL_TIME_S,
    HEMATOCRIT, ZWITTER_EVASION, F_GRAD_0, CELL_SPACING, ARTERY_LENGTH,
    T_BODY, ZWITTER_HALF_LIFE
)
from artery import (
    CenterlinePoint, load_centerline_from_csv,
    interpolate_centerline, to_3d, wall_distance,
    clamp_radial_position, azimuth_of,
)
from bot import (
    BotState, STATE_TRAVEL, STATE_TUMOR, STATE_CAP, STATE_DONE,
    STATE_NAMES, update_coating, check_immune_capture,
    compute_wall_forces, compute_axial_velocity, update_evidence,
    try_capillary_entry, step as bot_step,
)
from blood import (
    blood_velocity, local_viscosity, shear_rate_at_wall,
    pulsatile_radius, dean_secondary_velocity,
)
from tumor import (
    TumorConfig, tissue_stiffness, is_in_tumor, cell_at_position,
)
from lysis import (
    compute_contact_stress, check_lysis, capillary_squeeze_contact,
    contact_probability, LysisTracker, LysisEvent, KPotassiumTracker,
)
from ppo_integration import load_ppo, ppo_decide_entry, build_ppo_state
from immune import (
    ImmuneState, process_macrophage_interaction,
    tam_drag_multiplier, DAMPField, fibrin_drag_multiplier,
    coating_degradation, corona_drag_multiplier,
)


# ════════════════════════════════════════
# CONFIGURATION
# ════════════════════════════════════════

@dataclass
class SimConfig:
    """Simulation run configuration."""
    # Bot counts
    n_heroes: int = 1          # full-physics hero bots
    n_swarm: int = 20000       # vectorized swarm bots
    
    # Timing
    dt: float = DT             # timestep (s)
    max_time: float = MAX_T_WALL  # treatment duration (s)
    
    # Random seed
    seed: int = 42
    
    # Tumor placement (fraction along artery, 0-1)
    tumor_s_absolute: float = 0.050  # real cluster: branches 31+35+29 at Y=-62 to -55mm  # tumor center at s=185mm from mesh_caps.json (absolute, not fraction)
    
    # Data paths
    centerline_csv: str = 'centerline_blender_FULL.csv'
    project_dir: str = str(Path.home() / "Downloads" / "ANLS_Mechanical_Lysis")
    
    # Output control
    save_trajectory: bool = True
    trajectory_sample_rate: int = 12  # save every Nth step (12 = ~24MB for 20K bots)
    output_dir: Optional[str] = None
    tag: Optional[str] = None
    
    # Physics options
    use_ai: bool = False       # enable CNN/PPO navigation
    guidance: str = 'evidence'  # 'none' = Murray only, 'evidence' = wall sensing, 'ai' = CNN+PPO
    use_immune: bool = True    # enable immune interactions
    use_dean: bool = True      # enable Dean flow correction
    healthy_stiffness: float = 5000.0  # healthy ECM stiffness (Pa) — for sensitivity sweep
    interstitial_dwell_time: float = 25.0  # s perivascular dwell before IFP opposes penetration; IFP-sweep knob (default = locked 25s, byte-identical)
    # 'blind'    = the bot steers to the nearest cell of ANY type. This is what a real microbot
    #              could actually do: it can detect that a cell is there, it CANNOT read a
    #              cell-type label from a distance. DEFAULT since 2026-08-12.
    # 'evidence' = legacy ORACLE steering (nearest_cancer() filters on cell_type=='cancer').
    #              Kept only so the oracle's contribution stays measurable. Any number produced
    #              with it is an ORACLE number and must be labelled one.
    #
    # MEASURED cost of removing the oracle, 3 seeds, 1000 bots, 300s:
    #   evidence (oracle): 1337c/68h 95.16% | 1345c/54h 96.14% | 1291c/53h 96.06%
    #   blind    (honest):  449c/755h 37.29% |  490c/676h 42.02% |  492c/742h 39.87%
    # The local field the bot meets is 32.5% cancer / 44.6% healthy / 22.9% neoendo, so pure
    # abundance would give 32.5/(32.5+44.6) = 42.2%. Blind selectivity IS that number. The
    # mechanical softness contrast contributes essentially nothing at this dwell.
    interstitial_guidance: str = 'blind'
    # Membrane rupture thresholds (mN/m). The gap between them is the MECHANICAL
    # SELECTIVITY contrast — lowering sigma_rupture_healthy toward the cancer value
    # makes flooding kill healthy tissue, the regime where targeting should win.
    sigma_rupture_cancer: float = 1.5
    sigma_rupture_healthy: float = 3.83
    # Live 3D position stream (Blender demo). OPT-IN: when stream_port is None this
    # is entirely inert and run_swarm_fast is byte-identical to the locked benchmark.
    stream_port: Optional[int] = None   # e.g. 5556 -> ZeroMQ PUB on tcp://127.0.0.1:5556
    stream_every: int = 25              # publish one frame every N steps (25*2ms = 50ms sim-time ~20fps)


# ════════════════════════════════════════
# RESULTS
# ════════════════════════════════════════

@dataclass
class TrialResult:
    """Results from a single hero bot trial."""
    bot: BotState
    lysis: LysisTracker
    immune: ImmuneState
    trajectory: list
    duration: float  # wall-clock time (s)
    n_steps: int
    
    def summary(self) -> Dict:
        return {
            'cancer_kills': self.lysis.cancer_kills,
            'healthy_kills': self.lysis.healthy_kills,
            'selectivity_pct': self.lysis.selectivity(),
            'k_safe': self.lysis.k_tracker.is_safe(),
            'final_state': STATE_NAMES.get(self.bot.state, 'UNKNOWN'),
            'evidence': self.bot.evidence,
            'cap_entries': self.bot.cap_entries,
            'immune_encounters': self.immune.encounters,
            'immune_evasions': self.immune.evasions,
            'coating_integrity': self.bot.coating_integrity,
            'n_steps': self.n_steps,
            'wall_clock_s': self.duration,
        }


@dataclass 
class SwarmResult:
    """Results from a full swarm simulation."""
    hero_results: List[TrialResult]
    swarm_cancer_kills: int = 0
    swarm_healthy_kills: int = 0
    swarm_cap_entries: int = 0
    config: SimConfig = None
    duration: float = 0.0
    
    def summary(self) -> Dict:
        total_cancer = self.swarm_cancer_kills + sum(
            r.lysis.cancer_kills for r in self.hero_results)
        total_healthy = self.swarm_healthy_kills + sum(
            r.lysis.healthy_kills for r in self.hero_results)
        total = total_cancer + total_healthy
        return {
            'total_cancer_kills': total_cancer,
            'total_healthy_kills': total_healthy,
            'selectivity_pct': total_cancer / max(total, 1) * 100,
            'n_heroes': len(self.hero_results),
            'n_swarm': self.config.n_swarm if self.config else 0,
            'wall_clock_s': self.duration,
        }


# ════════════════════════════════════════
# CENTERLINE SETUP
# ════════════════════════════════════════

def build_centerline(config: SimConfig) -> List[CenterlinePoint]:
    """
    Load or generate the artery centerline.
    
    Tries to load from CSV first (real mesh data).
    Falls back to generating a simple straight centerline for testing.
    """
    if config.centerline_csv:
        # Primary path: load real Blender mesh centerline. Hard fail — no silent fallback.
        return load_centerline_from_csv(config.centerline_csv)

    # Try default location if no CSV specified
    default_csv = Path(config.project_dir) / "chrono_20k_v36" / "centerline.csv"
    if default_csv.exists():
        return load_centerline_from_csv(str(default_csv))

    # Only reach here in unit tests with no CSV. Warn loudly.
    print("⚠️  WARNING: Using synthetic straight centerline — results are NOT valid for research")
    cl = []
    n_points = 200
    length = ARTERY_LENGTH  # 242mm
    for i in range(n_points):
        s = i * length / (n_points - 1)
        cl.append(CenterlinePoint(
            s=s, x=0, y=0, z=s,
            r=ARTERY_RADIUS,
            T=np.array([0, 0, 1.0]),
            curvature=0.0,
        ))
    return cl


# ════════════════════════════════════════
# HERO BOT SIMULATION (full physics)
# ════════════════════════════════════════

def run_hero_trial(config: SimConfig, centerline: List[CenterlinePoint],
                   tumor: TumorConfig, seed: int, cap_positions: list = None, cap_radii: list = None, voxel_grid=None, dijkstra_3d=None, cap_branch_ids=None) -> TrialResult:
    """
    Run a single hero bot with full 23-force physics.
    
    This is the most detailed simulation mode.
    Every force is computed every timestep.
    Full trajectory is recorded.
    """
    if dijkstra_3d is None: dijkstra_3d = {}
    if cap_branch_ids is None: cap_branch_ids = []
    tumor_cap_positions = {0.04784, 0.05097, 0.05308, 0.05369, 0.06607, 0.06963, 0.07252, 0.07683}
    tumor_branch_ids = {'32', '31', '35', '17', '36'}
    rng = random.Random(seed)
    
    # Initialize bot at artery entrance
    s_start = centerline[0].s + 0.001  # 1mm from start
    # Bot starts pinned to wall (magnetic gradient pins it there)
    cp_start = interpolate_centerline(centerline, s_start)
    bot = BotState(s=s_start, r=cp_start.r - BOT_R - 0.1e-6, pinned=True)  # touching wall
    bot.visited_caps = set()
    bot.in_tissue = False
    immune = ImmuneState()
    lysis_tracker = LysisTracker()
    damp_field = DAMPField()
    trajectory = []
    
    n_steps = int(config.max_time / config.dt)
    t_start = time.time()
    
    for step_i in range(n_steps):
        if not bot.active:
            break
        
        t = step_i * config.dt
        bot.time = t
        
        # Get local properties
        cp = interpolate_centerline(centerline, bot.s)
        stiffness = tissue_stiffness(bot.s, tumor, r=bot.r, theta=bot.theta)
        R_pulse = pulsatile_radius(cp.r, t)
        gap = max(R_pulse - bot.r - BOT_R, 0)
        
        # Flow velocity at bot position
        rf = bot.r / R_pulse if R_pulse > 0 else 0
        v_flow = blood_velocity(bot.r, R_pulse, t)
        
        # Coating degradation
        bot.coating_integrity = coating_degradation(
            bot.coating_integrity, config.dt)
        immune.coating_integrity = bot.coating_integrity
        
        # Immune check
        if config.use_immune and bot.state != STATE_CAP:
            # DAMP field increases immune recruitment near kill sites
            damp_mult = damp_field.immune_recruitment_multiplier(bot.s) if hasattr(damp_field, "immune_recruitment_multiplier") else 1.0
            captured = process_macrophage_interaction(
                immune, abs(v_flow), cp.r, config.dt, rng,
                t_elapsed=t)
            if captured:
                bot.active = False
                bot.state = STATE_DONE
                bot.immune_captured = True
                break
        
        # State-dependent physics
        if bot.state in (STATE_TRAVEL, STATE_TUMOR):
            # Wall forces
            F_net, gamma_eff = compute_wall_forces(bot, gap, GAMMA_0)
            
            # TAM drag in tumor zone
            if config.use_immune and is_in_tumor(bot.s, tumor):
                dist_from_center = abs(bot.s - tumor.center_s)
                tam_mult = tam_drag_multiplier(
                    True, dist_from_center, tumor.radius)
                gamma_eff *= tam_mult
            
            # Fibrin drag
            gamma_eff *= fibrin_drag_multiplier(t, bot.coating_integrity)
            # Force #23: Protein corona drag (NOW HANDLED IN bot.py axial logic)
            # gamma_eff *= corona_drag_multiplier(t)  # REMOVED redundancy
            
            # Radial update
            dr = F_net / gamma_eff * config.dt
            bot.r += dr
            
            # Axial update — full force-based friction model
            rf_actual = bot.r / R_pulse if R_pulse > 0 else 0.999
            v_ax = compute_axial_velocity(
                bot, v_flow, r_frac=rf_actual, R_vessel=cp.r,
                gap=gap, t=t, cardiac_phase=0.0, mu_wall=0.30)
            
            # Dean flow correction (secondary tangential flow in curved sections)
            if config.use_dean and cp.curvature > 0:
                v_dean = dean_secondary_velocity(V_CENTER, cp.curvature, rf, cp.r)
                bot.theta += (v_dean / max(bot.r, 1e-9)) * config.dt
            
            # Brownian thermal noise on all 3 coordinates
            from forces import brownian_force_magnitude
            F_brown = brownian_force_magnitude(gamma_eff, temperature=T_BODY, dt=config.dt)
            # Axial Brownian displacement
            brown_ds = (F_brown * rng.gauss(0, 1)) / gamma_eff * config.dt
            # Force #16: Blood cell collision kicks (Leverett 1972)
            # Apply as stochastic radial drift using local effective drag
            from forces import blood_cell_collision_force
            v_rel_collision = abs(v_flow - v_ax)
            F_collision = blood_cell_collision_force(v_rel_collision, rbc_density=HEMATOCRIT)
            collision_dr = (F_collision * rng.gauss(0, 1)) * config.dt / gamma_eff
            
            # Radial Brownian displacement  
            brown_dr = (F_brown * rng.gauss(0, 1)) / gamma_eff * config.dt
            # Angular Brownian displacement
            brown_dtheta = (F_brown * rng.gauss(0, 1)) / (gamma_eff * max(bot.r, 1e-9)) * config.dt
            
            bot.s += v_ax * config.dt + brown_ds
            bot.r += brown_dr + collision_dr
            bot.theta += brown_dtheta
            bot.s = max(bot.s, centerline[0].s)
            
            # Clamp to boundaries — wall tracking (monolith line 2784-2788)
            cp_new = interpolate_centerline(centerline, bot.s)
            R_new = pulsatile_radius(cp_new.r, t)
            bot.r = min(bot.r, R_new - BOT_R)
            bot.r = max(bot.r, R_new - BOT_R - 5 * UM)
            bot.r = max(bot.r, 0)
            gap = max(R_new - bot.r - BOT_R, 0)
            bot.pinned = gap < 5.0 * UM  # pinned when within wall tracking zone            
            # State transitions
            # When pinned, actively track wall (gradient force holds bot there)
            if bot.pinned:
                bot.r = R_new - BOT_R - 0.1e-6  # touching wall, 0.1um gap
            if bot.state == STATE_TRAVEL and stiffness > 3000:
                bot.state = STATE_TUMOR
            
            if bot.state == STATE_TUMOR:
                update_evidence(bot, stiffness, config.dt, rng=rng)
                
                # Continuous coil control (2Hz) — PPO adjusts field at all times
                if config.use_ai and step_i % int(0.5 / config.dt) == 0:
                    from ppo_integration import ppo_continuous_control
                    _steer = ppo_continuous_control(bot, stiffness, t, config, 
                        [cp.s if hasattr(cp,'s') else cp for cp in cap_positions],
                        tumor, rng)
                    if config.guidance == 'ppo' and abs(_steer) > 0.01:
                        import constants as _c
                        steer_force = _steer * _c.F_GRAD_0
                        bot.r = float(np.clip(bot.r + steer_force * DT / GAMMA_0, 0.0, ARTERY_RADIUS - BOT_R))
                
            # Branch entry — checked for ALL states in 'none' mode
            # 'none': pure Murray's law at every branch (no guidance)
            # 'evidence': only when wall sensing exceeds threshold
            # 'ai': PPO decides
            if cap_positions:
                if config.guidance == 'none':
                    evidence_ok = True  # try every branch (no evidence gating)
                elif config.guidance == 'ai':
                    # PPO coil: evidence at branch proximity
                    bot.emf_signal = stiffness * 1e-9
                    bot.phase_lag = 7.4 if stiffness < 3000 else 30.0
                    _min_d = min((abs(bot.s - cp) for cp in cap_positions), default=999)
                    if _min_d < 0.002:
                        evidence_ok = bot.evidence >= EVIDENCE_THRESHOLD
                    else:
                        evidence_ok = False
                else:  # 'evidence' (default)
                    evidence_ok = bot.state == STATE_TUMOR and bot.evidence >= EVIDENCE_THRESHOLD
                if evidence_ok:
                    # Murray's law flow splitting (Murray 1926, Hemodynamics)
                    # At a bifurcation, flow divides proportional to d^3
                    # Bot follows its streamline — enters branch with probability
                    # P = Q_branch / Q_parent = (d_branch/d_parent)^3
                    # 
                    # Arteriole radii from mesh measurement (capillaries_real.csv)
                    # Parent artery: d=2.5mm, Branch arterioles: d=0.1-0.4mm
                    # Additional factor: magnetic gradient biases bot toward
                    # branches where evidence is high (active steering)
                    #
                    # Ref: Murray 1926 PNAS 12:207, Pries 2005 Am J Physiol
                    dists_to_caps = [abs(bot.s - cp) for cp in cap_positions]
                    nearest_cap = min(range(len(cap_positions)), key=lambda i: dists_to_caps[i])
                    if dists_to_caps[nearest_cap] > 0.002:
                        continue
                    # Capillary opening radius at the artery wall
                    # Arterioles taper from ~200um trunk to ~5um terminal cap
                    # At the artery junction, opening is ~50-100um (Pries 1995)
                    cap_opening_r = cap_radii[nearest_cap] if nearest_cap < len(cap_radii) else 75e-6  # REAL branch radius
                    parent_r = 1.25e-3    # artery radius
                    # Murray law: flow fraction = (d_branch/d_parent)^3
                    flow_frac = (cap_opening_r / parent_r) ** 3
                    # = (75/1250)^3 = 2.16e-4 = 0.022% of flow
                    # 
                    # Magnetic steering: gradient force deflects bot toward opening
                    # F_grad = 1.05e-10 N can laterally displace bot by ~2 radii
                    # (Nelson 2010, Int J Robot Res 29:1590)
                    # This enhances capture probability but cannot guarantee entry
                    # Enhancement: 1x (no evidence) to ~20x (strong evidence)
                    # PPO navigation decision
                    # Murray's law sets BASE flow probability
                    # PPO decides whether to STEER into this branch
                    from tumor import tissue_stiffness as ts_func
                    local_stiff = ts_func(bot.s, tumor)
                    cap_proximity = dists_to_caps[nearest_cap]
                    n_nearby = sum(1 for d in dists_to_caps if d < 0.01)
                    time_remaining = config.max_time - t
                    
                    # Skip capillaries already visited
                    if nearest_cap in bot.visited_caps:
                        continue
                    if config.use_ai:
                        # PPO makes the steering decision
                        enter = ppo_decide_entry(
                            bot, local_stiff, bot.v if hasattr(bot,'v') else V_PROP_WALL_FULL,
                            cap_proximity, n_nearby, time_remaining, rng)
                    else:
                        # Physics-only: Murray's law + evidence
                        steer_factor = 1.0 + min(bot.evidence / EVIDENCE_THRESHOLD, 3.0) * 6.0
                        brownian_var = 1.0 + rng.gauss(0, 0.3)
                        import math as _m
                        if config.guidance == 'none':
                            # Pure Murray's law — flow physics only, no steering
                            entry_prob = min(0.5, flow_frac * brownian_var)
                        else:
                            # Evidence-gated sigmoid
                            x = (bot.evidence - EVIDENCE_THRESHOLD) / 0.1
                            p_steer = 0.5 / (1.0 + _m.exp(-x)) if x > -10 else 0.0
                            entry_prob = min(0.85, flow_frac + p_steer * brownian_var)
                        enter = rng.random() < entry_prob
                    
                    if not enter:
                        bot.evidence *= 0.9
                        continue  # FIXED: was pass, fell through to try_capillary_entry regardless
                    cap_idx = try_capillary_entry(
                        bot, cap_positions, cap_radii, rng)
                    if cap_idx is not None:
                        # DEBUG: evidence at tumor branches
                        print(f"    → Entered capillary {cap_idx} at s={bot.s*1e3:.1f}mm (evidence={bot.evidence:.2f})")
                        # Assign real 3D Dijkstra path for this capillary
                        bot.state = STATE_CAP
                        bot.in_cap = True
                        bot.cap_dwell = 0.0
                        bot.cap_progress = 0.0
                        bot.n_contacts = 0
                        bot._interstitial_done = False
                        bot.cap_path_3d = None
                        bid = cap_branch_ids[cap_idx] if cap_idx < len(cap_branch_ids) else None
                        pos_is_tumor = round(cap_positions[cap_idx], 4) in tumor_cap_positions if cap_idx < len(cap_positions) else False
                        bid_is_tumor = str(bid) in tumor_branch_ids if bid is not None else False
                        bot.cap_is_tumor = bool(pos_is_tumor or bid_is_tumor)
                        # Try string AND int keys
                        if bid is not None:
                            bid_str = str(bid)
                            bid_int = int(bid) if str(bid).isdigit() else None
                            for k in [bid, bid_str, bid_int]:
                                if k in dijkstra_3d and dijkstra_3d[k]:
                                    import random as _rmod
                                    bot.cap_path_3d = _rmod.Random(cap_idx).choice(dijkstra_3d[k])
                                    print(f"        3D path: {len(bot.cap_path_3d)} pts for bid={k}")
                                    break
                        if bot.cap_path_3d is None:
                            print(f"        ⚠️ No 3D path for cap {cap_idx} bid={bid}")
            
            # Check if overshot artery
            if bot.s >= centerline[-1].s:
                bot.state = STATE_DONE
                bot.active = False
        
        elif bot.state == STATE_CAP:
            # Capillary physics with CUMULATIVE FATIGUE model
            bot.cap_dwell += config.dt
            
            if bot.cap_idx is not None:
                # Bot encounters a new cell every ~3um of travel (~CELL_SPACING)
                # At cap speed ~36um/s, that's one cell every ~0.08s
                # Speed depends on location:
                # In capillary tube: 36 um/s (blood flow)
                # After fenestration exit into tumor ECM: ~3 um/s (tissue resistance)
                # Bot is pushing through dense collagen matrix, not flowing in blood
                # Force #7: Fahraeus-Lindqvist viscosity correction in capillary
                # Pries 1992: apparent viscosity drops in vessels < 300μm
                from forces import fahraeus_lindqvist_ratio
                cap_r_local = cap_radii[bot.cap_idx] if bot.cap_idx is not None and bot.cap_idx < len(cap_radii) else 5e-6
                fl_ratio = fahraeus_lindqvist_ratio(cap_r_local * 2e6)  # diameter in μm
                # Force-balanced capillary speed (derived, not hardcoded)
                # v = F_prop/gamma_cap, modified by Fahraeus + IFP + RBC blocking
                # Tumor: 45.4μm/s, Healthy: 58.3μm/s (see constants.py derivation)
                cap_is_tumor = getattr(bot, 'cap_is_tumor', is_in_tumor(bot.s, tumor))
                base_cap_speed = 45.4e-6 if cap_is_tumor else 58.3e-6
                # Lower viscosity → faster flow → faster bot
                cap_speed = base_cap_speed / max(fl_ratio, 0.5)
                # Force #19: Interstitial fluid pressure opposes bot in tumor
                # Jain 2005: IFP elevated at tumor center, drives fluid outward
                # This OPPOSES bot entry and slows traversal
                from forces import interstitial_fluid_pressure
                if cap_is_tumor:
                    dist_from_center = abs(bot.s - tumor.center_s)
                    ifp = interstitial_fluid_pressure(dist_from_center, tumor.radius)
                    # IFP gradient force on bot: F_ifp = -∇P × V_bot
                    # Opposing velocity reduction: v_reduction = F_ifp × A_bot / (6πηr)
                    import math as _m3
                    A_bot = _m3.pi * 1.5e-6**2  # bot cross-section
                    ifp_grad = 2 * 2000 * dist_from_center / (tumor.radius**2)  # Pa/m
                    v_ifp = ifp_grad * A_bot / GAMMA_0  # opposing velocity
                    cap_speed = max(cap_speed * 0.1, cap_speed - v_ifp)  # floor at 10%
                # Force #15: RBC train blocking (Secomb 1987)
                from forces import rbc_train_blocking
                cap_r_blocking = cap_radii[bot.cap_idx] if bot.cap_idx is not None and bot.cap_idx < len(cap_radii) else 5e-6
                rbc_mult = rbc_train_blocking(cap_r_blocking, bot.cap_progress, cap_speed, config.dt, rng)
                cap_speed_effective = cap_speed * rbc_mult
                bot.cap_progress += cap_speed_effective * config.dt
                cell_spacing = 3e-6  # 3um between cells (monolith line 281)
                
                # INTERSTITIAL NAVIGATION MODEL
                # Bot traverses arteriole (cap_progress tracks distance)
                # When it reaches terminal end (~0.5mm), exits into interstitial space
                # and navigates among cells in 3D (replaces linear cell-by-cell pass)
                INTERSTITIAL_ENTRY_TIME = 5.0  # seconds of vascular traversal before interstitial exit
                if bot.cap_dwell >= INTERSTITIAL_ENTRY_TIME and not getattr(bot, '_interstitial_done', False):
                    bot._interstitial_done = True
                    from interstitial import InterstitialSpace, simulate_interstitial
                    _is_tumor_zone = getattr(bot, 'cap_is_tumor', is_in_tumor(bot.s, tumor))
                    # Use VoxelTumorGrid if available
                    if voxel_grid is not None and _is_tumor_zone:
                        # Look up actual 3D position from centerline at bot.s
                        _cl_dists = [abs(pt.s - bot.s) for pt in centerline]
                        _cl_idx = _cl_dists.index(min(_cl_dists))
                        # Offset from artery toward tumor center (bot traveled down capillary)
                        _artery_pos = np.array([centerline[_cl_idx].x, centerline[_cl_idx].y, centerline[_cl_idx].z])
                        _tumor_c = np.array([0.007982, -0.059003, 0.009018])
                        _dir = _tumor_c - _artery_pos
                        _dist = np.linalg.norm(_dir)
                        if _dist > 1e-6:
                            _dir = _dir / _dist
                        # FIXED: target viable zone (dist_norm 0.4-0.5 from tumor center)
                        # Viable zone: 70% cancer density (highest kill zone)
                        # _dist * 0.9 → was placing bot at tumor MARGIN (5% cancer)
                        # 3.0mm toward tumor = viable zone for 6mm radius tumor
                        _cap_depth = min(3.0e-3, _dist * 0.5)  # 3mm or 50% of way to center
                        _bot_3d = (_artery_pos + _dir * _cap_depth).tolist()
                        from interstitial import InterstitialSpace, simulate_interstitial
                        _space = InterstitialSpace.from_voxel_grid(
                            voxel_grid, _bot_3d, stiffness, rng, max_time=20.0)
                        _nc = sum(1 for c in _space.cells if c.cell_type == 'cancer')
                        print(f'      VoxelGrid→Interstitial: {len(_space.cells)} cells ({_nc} cancer) at pos {[round(x,4) for x in _bot_3d]}')
                    else:
                        _space = InterstitialSpace(is_tumor=_is_tumor_zone)
                        _space.populate(rng, n_cells=40)
                        if _is_tumor_zone:
                            _nc = sum(1 for c in _space.cells if c.cell_type=='cancer')
                            print(f'      RandomCells: {len(_space.cells)} cells ({_nc} cancer) [fallback]')
                    _interstitial_rng = random.Random(seed * 10000 + bot.cap_entries * 100)
                    _ir = simulate_interstitial(
                        _space, _interstitial_rng,
                        dwell_time=INTERSTITIAL_DWELL_TIME_S,
                        # WAS config.guidance -- which is the HERO'S STEERING mode ('none' /
                        # 'evidence' / 'ai' / 'ppo', see lines ~400-475), a completely different
                        # concern from which CELL the bot targets in the interstitium. Conflating
                        # them meant the 2026-08-12 de-oracling missed this path entirely: the
                        # swarm engine ran 'blind' while the hero engine still called
                        # nearest_cancer() and read ground-truth cell_type. Two oracle-capable
                        # fields sat 18 lines apart in the same dataclass.
                        guidance=config.interstitial_guidance
                    )
                    if voxel_grid is not None and hasattr(bot, "pos_3d"):
                        # FIXED: record actual kills (was hardcoded 1, ignored 12-23 real kills)
                        voxel_grid.record_lysis(bot.pos_3d, "cancer", _ir['cancer_kills'])
                        if _ir['healthy_kills'] > 0:
                            voxel_grid.record_lysis(bot.pos_3d, "healthy", _ir['healthy_kills'])
                    bot.cancer_kills += _ir['cancer_kills']
                    bot.healthy_kills += _ir['healthy_kills']
                    # Record in lysis_tracker so r.lysis.cancer_kills is correct
                    # NOTE: there used to be a `from lysis import LysisEvent` INSIDE the loop below.
                    # LysisEvent is already imported at module scope (sim_engine.py:87), but a
                    # function-local import makes the name LOCAL for the WHOLE function, shadowing
                    # the global. So when cancer_kills == 0 the import never ran, and the healthy
                    # loop below raised UnboundLocalError.
                    # This never surfaced because the hero path ran the cell-type ORACLE, which
                    # guaranteed cancer kills on every visit. Switching it to honest 'blind'
                    # steering made cancer_kills == 0 reachable and the latent bug fired
                    # immediately. The oracle was hiding a crash.
                    for _k in range(_ir['cancer_kills']):
                        lysis_tracker.record_kill(LysisEvent(
                            time=t, position_s=bot.s, cell_type='cancer',
                            stress_pa=10397, cumulative_fatigue=4725))
                    for _k in range(_ir['healthy_kills']):
                        lysis_tracker.record_kill(LysisEvent(
                            time=t, position_s=bot.s, cell_type='healthy',
                            stress_pa=1250, cumulative_fatigue=27500))
                    bot.n_contacts += _ir['total_contacts']
                    # Log
                    if _ir['cancer_kills'] > 0 or _ir['healthy_kills'] > 0:
                        print(f'      Interstitial: {_ir["cancer_kills"]}c/{_ir["healthy_kills"]}h '
                              f'({_ir["total_contacts"]} contacts in {_ir["cells_cancer"]} cancer cells)')
                    # After interstitial, trigger cap exit
                    bot.cap_dwell = 999  # forces exit on next iteration

                # Legacy path: if interstitial already done, skip cell contacts
                if getattr(bot, '_interstitial_done', False):
                    pass
                elif bot.cap_dwell < INTERSTITIAL_ENTRY_TIME if 'INTERSTITIAL_ENTRY_TIME' in dir() else True:
                    cell_spacing = 3e-6
                    cells_passed = int(bot.cap_progress / cell_spacing)
                    # Vascular traversal phase — no cell contacts yet
                    bot.n_contacts = cells_passed
                    

                # Decay fatigue on all tracked cells
                lysis_tracker.fatigue_field.decay_all()
            
            # Exit capillary after dwell time (fenestration exit into tissue)
            if bot.cap_dwell > 30.0:  # max 30s in capillary
                bot.state = STATE_TUMOR
                # Mark cap as visited — physically cannot re-enter same fenestration
                if bot.cap_idx is not None:
                    bot.visited_caps.add(bot.cap_idx)
                bot.in_cap = False
                bot.in_tissue = True  # now in interstitial space
                bot.cap_idx = None
                bot.cap_progress = 0
                bot.cap_dwell = 0
                bot.n_contacts = 0
                bot._interstitial_done = False
                bot.evidence = 0.0  # reset evidence
                # Bot continues along artery arc-length for position tracking
                # but physically it has exited through fenestration
                # It can enter OTHER capillaries but not ones already visited
        
        # Record trajectory
        if config.save_trajectory and step_i % config.trajectory_sample_rate == 0:
            if bot.in_cap and hasattr(bot, 'cap_path_3d') and bot.cap_path_3d is not None:
                # Follow real 3D Dijkstra path in capillary
                import numpy as _np
                path = bot.cap_path_3d
                path_len = sum(np.linalg.norm(np.array(path[i+1])-np.array(path[i])) for i in range(len(path)-1))
                frac = min(bot.cap_progress / max(path_len, 1e-12), 1.0)
                idx = min(int(frac * (len(path)-1)), len(path)-2)
                local_frac = frac * (len(path)-1) - idx
                p0 = np.array(path[idx]); p1 = np.array(path[min(idx+1, len(path)-1)])
                bot.pos_3d = p0 + local_frac * (p1 - p0)
            else:
                # FIXED: Use r=0, theta=0 for artery to strip helical rotation from trajectory
                bot.pos_3d = to_3d(bot.s, 0.0, 0.0, centerline, in_cap=bot.in_cap)
            trajectory.append((t, bot.pos_3d[0], bot.pos_3d[1], bot.pos_3d[2], bot.state))
        
        # Update DAMP field
        damp_field.update(t)
        
        # K+ clearance
        lysis_tracker.k_tracker.clear(config.dt)
    
    duration = time.time() - t_start
    return TrialResult(
        bot=bot,
        lysis=lysis_tracker,
        immune=immune,
        trajectory=trajectory,
        duration=duration,
        n_steps=step_i + 1,
    )


# ════════════════════════════════════════
# MULTI-SEED TRIAL RUNNER
# ════════════════════════════════════════

def run_trial(config: SimConfig) -> List[TrialResult]:
    """
    Run multiple hero bot trials with different seeds.
    
    Returns: list of TrialResult, one per hero bot
    """
    centerline = build_centerline(config)

    # Setup tumor — derive arc-length from 3D center (same method as run_swarm_fast)
    artery_length = centerline[-1].s
    _cl_3d = np.array([[p.x, p.y, p.z] for p in centerline])
    _cl_s  = np.array([p.s for p in centerline])
    _tc    = np.array([0.007982, -0.059003, 0.009018])  # Blender mesh TumorCell_0000
    _tumor_s_3d = float(_cl_s[np.argmin(np.linalg.norm(_cl_3d - _tc, axis=1))])
    tumor = TumorConfig(center_s=_tumor_s_3d)  # 53.7mm, NOT config.tumor_s_absolute=50mm
    
    # Real arteriole mouth positions from mesh extraction
    # Branches 31, 35, 29 at tumor cluster (Y=-62 to -55mm)
    # Load 3D Dijkstra paths for each branch
    import csv as csv_mod
    dijkstra_3d = {}
    for fname in sorted(os.listdir(os.path.dirname(config.centerline_csv) or '.')):
        if not fname.startswith('dijkstra_'): continue
        bid = fname.split('_')[1]
        pts = []
        with open(fname) as df:
            for row in csv_mod.DictReader(df):
                pts.append([float(row['x']),float(row['y']),float(row['z'])])
        if len(pts) < 2: continue
        if bid not in dijkstra_3d: dijkstra_3d[bid] = []
        dijkstra_3d[bid].append(pts)
    
    # Map cap index to branch ID for path lookup
    cap_branch_ids = ['32','31','35','17','36','27','29','30','9','28','37','41','20','21','42','43','11','44','12','47','18','19','50','51','6','53','5','52','26','57','16','56','14','15','58','59','22','60','23','61','3','65','2','64']
    
    # Load real 3D Dijkstra paths for capillary navigation
    import csv as _csv_mod
    dijkstra_3d = {}
    _sim_dir = os.path.dirname(os.path.abspath(config.centerline_csv)) if config.centerline_csv else '.'
    for _fname in sorted(os.listdir(_sim_dir)):
        if not _fname.startswith('dijkstra_'): continue
        _bid = _fname.split('_')[1]
        _pts = []
        with open(os.path.join(_sim_dir, _fname)) as _df:
            for _row in _csv_mod.DictReader(_df):
                _pts.append([float(_row['x']),float(_row['y']),float(_row['z'])])
        if len(_pts) < 2: continue
        if _bid not in dijkstra_3d: dijkstra_3d[_bid] = []
        dijkstra_3d[_bid].append(_pts)
    cap_branch_ids = ['32','31','35','17','36','27','29','30','9','28','37','41','20','21','42','43','11','44','12','47','18','19','50','51','6','53','5','52','26','57','16','56','14','15','58','59','22','60','23','61','3','65','2','64']
    print(f"  Dijkstra paths: {sum(len(v) for v in dijkstra_3d.values())} loaded for {len(dijkstra_3d)} branches")
    
    # 33 ARTERIOLES ONLY (trunk r>1mm filtered out)
    # Confirmed tumor-feeding mouths are identified from the vessel tree, not the
    # 1D is_in_tumor(s) shortcut: 47.0, 51.7, 55.7, 66.1, 79.7 mm.
    PARENT_R = 1.25e-3
    cap_positions = [0.04784, 0.05097, 0.05308, 0.05369, 0.06607, 0.06963, 0.07252, 0.07683, 0.0968, 0.0968, 0.0968, 0.1158, 0.1158, 0.1158, 0.1158, 0.1258, 0.1258, 0.1258, 0.149, 0.149, 0.1496, 0.1646, 0.1646, 0.1646, 0.1793, 0.1793, 0.1793, 0.192, 0.192, 0.192]
    cap_radii = [0.39e-3, 0.44e-3, 0.49e-3, 0.49e-3, 0.58e-3, 0.58e-3, 0.58e-3, 0.26e-3, 0.28e-3, 0.43e-3, 0.43e-3, 0.22e-3, 0.35e-3, 0.22e-3, 0.35e-3, 0.83e-3, 0.83e-3, 0.43e-3, 0.61e-3, 0.61e-3, 0.31e-3, 0.29e-3, 0.47e-3, 0.47e-3, 0.30e-3, 0.34e-3, 0.34e-3, 0.87e-3, 0.87e-3, 0.48e-3]
    print(f"  Branches: {len(cap_positions)} arterioles, 5 tumor-feeding")
    tumor_cap_positions = {0.04784, 0.05097, 0.05308, 0.05369, 0.06607, 0.06963, 0.07252, 0.07683}
    tumor_branch_ids = {'32', '31', '35', '17', '36'}
    cap_is_tumor = [round(cp, 4) in tumor_cap_positions for cp in cap_positions]
    print(f"  Capillaries: {len(cap_positions)} real arteriole mouths at tumor cluster")
    
    print(f"╔══════════════════════════════════════╗")
    print(f"║  ANLS Simulation Engine              ║")
    print(f"╠══════════════════════════════════════╣")
    print(f"║  Heroes: {config.n_heroes:<5}  dt: {config.dt*1e3:.1f}ms        ║")
    print(f"║  Time: {config.max_time/60:.0f} min   Seed: {config.seed:<8}  ║")
    print(f"║  Artery: {artery_length*1e3:.1f}mm  ({len(centerline)} pts)   ║")
    print(f"║  Tumor at: s={tumor.center_s*1e3:.1f}mm            ║")
    print(f"╚══════════════════════════════════════╝")
    
    results = []
    for i in range(config.n_heroes):
        hero_seed = config.seed + i
        print(f"\n  Hero {i+1}/{config.n_heroes} (seed={hero_seed})...", end=" ", flush=True)
        # VoxelTumorGrid cache
        tumor_3d_center = [0.007982, -0.059003, 0.009018]
        if not hasattr(run_trial, "_voxel_grid"):
            from tumor import VoxelTumorGrid
            run_trial._voxel_grid = VoxelTumorGrid(center_3d=tumor_3d_center, radius=0.006, seed=0)
        voxel_grid = run_trial._voxel_grid
        voxel_grid = run_trial._voxel_grid
        result = run_hero_trial(config, centerline, tumor, hero_seed, cap_positions, cap_radii, voxel_grid=voxel_grid, dijkstra_3d=dijkstra_3d, cap_branch_ids=cap_branch_ids)
        s = result.summary()
        print(f"kills={s['cancer_kills']}c/{s['healthy_kills']}h, "
              f"state={s['final_state']}, "
              f"{s['wall_clock_s']:.1f}s")
        results.append(result)
        
        if config.save_trajectory:
            import csv
            from bot import STATE_NAMES
            fname = f'hero_trajectory_seed{hero_seed}.csv'
            with open(fname, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['t_s', 'x_m', 'y_m', 'z_m', 'state'])
                for row in result.trajectory:
                    writer.writerow([row[0], row[1], row[2], row[3], STATE_NAMES.get(row[4], 'UNKNOWN')])
    
    # Summary
    total_c = sum(r.lysis.cancer_kills for r in results)
    total_h = sum(r.lysis.healthy_kills for r in results)
    print(f"\n  ═══ TOTAL: {total_c} cancer, {total_h} healthy "
          f"({total_c/(total_c+total_h)*100:.2f}% selectivity) ═══"
          if (total_c + total_h) > 0 else "\n  ═══ No kills ═══")
    
    return results


# ════════════════════════════════════════
# ENTRY POINT
# ════════════════════════════════════════


def run_swarm(config: SimConfig):
    """DEPRECATED — broken kill model (fatigue 184 Pa·s never reaches 4725 Pa·s threshold).
    Use run_swarm_fast() for all simulation work.
    """
    raise NotImplementedError(
        "run_swarm() is deprecated and has a broken kill model. "
        "Use run_swarm_fast() instead."
    )
    import numpy as np
    import random
    import math
    from artery import load_centerline_from_csv
    from tumor import TumorConfig, tissue_stiffness, is_in_tumor, cell_at_position, VoxelTumorGrid
    from constants import EVIDENCE_THRESHOLD, BOT_R, E_DLC, F_GRAD_0
    from forces import hertzian_contact_stress, dlc_amplified_stress
    from traffic import SwarmTrafficManager
    
    centerline = load_centerline_from_csv(config.centerline_csv)
    tumor = TumorConfig(center_s=config.tumor_s_absolute)
    # Create 3D VoxelTumorGrid (120³, ~2.2B cells, ~48MB)
    # Tumor center in 3D: offset from artery at tumor arc-length position
    tumor_3d_center = [0.007982, -0.059003, 0.009018]  # from Blender scene TumorCell_0000  # approximate from Blender coords
    voxel_grid = VoxelTumorGrid(center_3d=tumor_3d_center, radius=0.006, seed=config.seed)
    n = config.n_swarm
    
    # 44 branches from mesh, 3 are tumor
    # 33 arterioles only (trunk >1mm filtered)
    cap_positions = np.array([0.047, 0.0517, 0.0517, 0.0517, 0.0557, 0.0661, 0.0661, 0.0661, 0.0797, 0.0797, 0.0797, 0.0968, 0.0968, 0.0968, 0.1158, 0.1158, 0.1158, 0.1158, 0.1258, 0.1258, 0.1258, 0.149, 0.149, 0.1496, 0.1646, 0.1646, 0.1646, 0.1793, 0.1793, 0.1793, 0.192, 0.192, 0.192])
    tumor_cap_positions = {0.04784, 0.05097, 0.05308, 0.05369, 0.06607, 0.06963, 0.07252, 0.07683}
    tumor_branch_ids = {'32', '31', '35', '17', '36'}
    cap_is_tumor = np.array([round(float(cp), 4) in tumor_cap_positions for cp in cap_positions])
    
    # Traffic manager: per-vessel capacity derived from 10% area obstruction
    a_bot = np.pi * (1.5e-6)**2
    cap_radii_33 = np.array([0.39e-3, 0.29e-3, 0.44e-3, 0.44e-3, 0.49e-3, 0.58e-3, 0.87e-3, 0.87e-3, 0.26e-3, 0.20e-3, 0.26e-3, 0.28e-3, 0.43e-3, 0.43e-3, 0.22e-3, 0.35e-3, 0.22e-3, 0.35e-3, 0.83e-3, 0.83e-3, 0.43e-3, 0.61e-3, 0.61e-3, 0.31e-3, 0.29e-3, 0.47e-3, 0.47e-3, 0.30e-3, 0.34e-3, 0.34e-3, 0.87e-3, 0.87e-3, 0.48e-3])
    capacities = np.floor(0.10 * np.pi * cap_radii_33**2 / a_bot).astype(int)
    traffic = SwarmTrafficManager(n, len(cap_positions), cap_capacity=capacities)
    
    # Bot state arrays
    s = np.zeros(n)
    active = np.ones(n, dtype=bool)
    in_cap = np.zeros(n, dtype=bool)
    cap_progress = np.zeros(n)
    contacts_counted = np.zeros(n, dtype=int)
    cancer_kills = np.zeros(n, dtype=int)
    healthy_kills = np.zeros(n, dtype=int)
    cap_entries = np.zeros(n, dtype=int)
    cap_chain_size = np.ones(n, dtype=int)  # dipole chain size at entry (1=solo)
    immune_captured = np.zeros(n, dtype=bool)
    coating = np.ones(n)
    
    dt = config.dt
    artery_len = centerline[-1].s
    rng = np.random.default_rng(config.seed)
    speed_mult = 1.0 + rng.normal(0, 0.05, n)  # per-bot speed variation
    
    base_speed = V_PROP_WALL_FULL  # From RFT propulsion (was hardcoded 170e-6))
    # Force-balanced capillary speed (see constants.py for derivation)
    cap_speed_tumor = 45.4e-6   # F_prop/gamma - IFP - RBC blocking
    cap_speed_healthy = 58.3e-6 # F_prop/gamma - RBC blocking
    cell_spacing = 3e-6
    immune_onset = 300.0
    # TODO: Use real branch radii like hero loop (cap_radii[nearest])
    cap_opening = 75e-6  # PLACEHOLDER — hero uses real radii  # TODO: use actual branch radius from cap_radii (AUDIT)
    parent_r = 1.25e-3
    
    t = 0.0
    steps = int(config.max_time / dt)
    report_every = max(1, steps // 10)
    
    aggregate_evidence = 0.0  # Lock-in amplifier aggregate signal
    
    print(f"  Running {n} swarm bots with traffic manager...")
    
    for step in range(steps):
        t += dt
        
        if step % report_every == 0 and step > 0:
            stats = traffic.stats()
            ck = int(cancer_kills.sum())
            hk = int(healthy_kills.sum())
            ic = int(immune_captured.sum())
            print(f"    t={t:.0f}s: wall={stats['n_on_wall']} cap={stats['n_in_cap']} immune={ic} kills={ck}c/{hk}h jams={stats['total_jams']}")
        
        # === ARTERY BOTS ===
        artery_mask = active & ~in_cap & ~immune_captured
        if artery_mask.any():
            idxs = np.where(artery_mask)[0]
            # Vectorized movement with Brownian
            v = base_speed * speed_mult[idxs]
            brownian = rng.normal(0, 0.5e-6, len(idxs))
            s[idxs] += (v + brownian) * dt
            
            for i in idxs:
                stiff = tissue_stiffness(s[i], tumor)  # TODO: pass theta when swarm tracks it
                # Fallback per-bot evidence update removed; handled via aggregate below
            
            # Aggregate EMF Sensor Model
            # Simulates lock-in amplifier measuring entire swarm's phase lag
            # We average the stiffness (E_wall) over all active bots
            mean_stiff = sum(tissue_stiffness(s[i], tumor) for i in idxs) / len(idxs) if len(idxs) > 0 else 5000.0
            mean_e_wall = 2000.0 + 0.5 * max(0.0, mean_stiff - 5000.0)
            signal_clean = min(mean_e_wall / 12000.0, 1.0)
            noise = rng.normal(0, 0.05 / math.sqrt(len(idxs))) * signal_clean if len(idxs) > 0 else 0.0
            signal = max(0.0, signal_clean + noise)
            alpha = dt / 0.5  # tau_avg = 0.5s
            aggregate_evidence += alpha * (signal - aggregate_evidence)
            aggregate_evidence = max(0.0, aggregate_evidence)
            
            for i in idxs:
                # Cap entry with evidence gate + Murray's law + traffic manager
                if aggregate_evidence >= EVIDENCE_THRESHOLD:
                    dists = np.abs(s[i] - cap_positions)
                    nearest = np.argmin(dists)
                    if dists[nearest] < 0.002:
                        flow_frac = (cap_opening / parent_r) ** 3
                        steer = 1.0 + min(aggregate_evidence/EVIDENCE_THRESHOLD, 3.0) * 6.0
                        brown = 1.0 + rng.normal(0, 0.3)
                        # Evidence-gated sigmoid
                        import math as _m2
                        x2 = (aggregate_evidence - EVIDENCE_THRESHOLD) / 0.1
                        p_steer2 = 0.5 / (1.0 + _m2.exp(-x2)) if x2 > -10 else 0.0
                        p = min(0.85, flow_frac + p_steer2 * brown)
                        if rng.random() < p:
                            # Ask traffic manager
                            if traffic.request_entry(i, nearest):
                                in_cap[i] = True
                                cap_entries[i] += 1
                                # Note: we do NOT reset aggregate_evidence because it's a global measurement!
                            # else: queued automatically by traffic manager
                
                # Process queue — check if queued bot can now enter
                if traffic.bot_cap_id[i] < 0:
                    for ci in range(len(cap_positions)):
                        if i in traffic.cap_queue[ci]:
                            if traffic.cap_occupants[ci] < traffic.cap_capacity[ci]:
                                traffic.cap_queue[ci].remove(i)
                                if traffic.request_entry(i, ci):
                                    in_cap[i] = True
                                    cap_entries[i] += 1
                                break
                
                # Immune capture
                if t > immune_onset and not immune_captured[i]:
                    ramp = min(1.0, (t - immune_onset) / 600.0)
                    if rng.random() < 0.001 * ramp * (1 - coating[i] * 0.9) * dt:
                        immune_captured[i] = True
                        active[i] = False
                
                coating[i] *= math.exp(-dt / (ZWITTER_HALF_LIFE / math.log(2)))  # proper 96hr half-life
                
                if s[i] >= artery_len:
                    active[i] = False
        
        # === CAPILLARY BOTS ===
        cap_mask = active & in_cap
        if cap_mask.any():
            for i in np.where(cap_mask)[0]:
                is_tumor_zone = is_in_tumor(s[i], tumor)
                spd = cap_speed_tumor if is_tumor_zone else cap_speed_healthy  # force-balanced
                cap_progress[i] += spd * dt
                
                cells_passed = int(cap_progress[i] / cell_spacing)
                new_cells = cells_passed - contacts_counted[i]
                if new_cells > 0 and is_tumor_zone:
                    contacts_counted[i] = cells_passed
                    py_rng = random.Random(int(i * 1000 + step))
                    for _ in range(new_cells):
                        ct, cs, cr = cell_at_position(s[i], tumor, py_rng)
                        E_cell = cs  # FIXED Bug C: use cell modulus, not ECM stiffness
                        R_eff = (BOT_R * cr) / (BOT_R + cr)
                        if E_cell > 0 and R_eff > 0:
                            overlap = (3*F_GRAD_0/(4*E_cell*math.sqrt(R_eff)))**(2/3)
                            base = hertzian_contact_stress(E_DLC, E_cell, BOT_R, cr, overlap)
                            stress = dlc_amplified_stress(base)
                            contact_dt = cell_spacing / spd
                            fatigue = stress * contact_dt
                            thresh = FATIGUE_THRESH_CANCER if ct == "cancer" else FATIGUE_THRESH_HEALTHY
                            # Apply chain kill boost (chained bots cover wider area)
                        effective_thresh = thresh / max(1, cap_chain_size[i])
                        if fatigue > effective_thresh:
                                if ct == "cancer": cancer_kills[i] += 1
                                elif ct == "healthy": healthy_kills[i] += 1
                
                # Exit cap after 15mm travel
                if cap_progress[i] > 15e-3:
                    in_cap[i] = False
                    cap_progress[i] = 0
                    contacts_counted[i] = 0
                    traffic.exit_capillary(i)
    
    total_ck = int(cancer_kills.sum())
    total_hk = int(healthy_kills.sum())
    total_ce = int(cap_entries.sum())
    n_immune = int(immune_captured.sum())
    n_exited = int((~active & ~immune_captured).sum()) - n_immune
    stats = traffic.stats()
    
    print(f"  === SWARM RESULTS ===")
    print(f"  {total_ck} cancer kills, {total_hk} healthy kills")
    print(f"  {total_ce} cap entries, {stats['total_jams']} queue jams")
    print(f"  {n_immune} immune captured, {n_exited} exited artery")
    if total_ck + total_hk > 0:
        sel = total_ck / (total_ck + total_hk) * 100
        print(f"  Selectivity: {sel:.2f}%")
    print(f"  Avg kills/bot: {total_ck/n:.1f}")
    
    class _R:
        pass
    out = _R()
    out.swarm_cancer_kills = total_ck
    out.swarm_healthy_kills = total_hk
    out.swarm_cap_entries = total_ce
    out.immune_captured = n_immune
    out.exited = n_exited
    out.jams = stats['total_jams']
    return out



def run_swarm_fast(config):
    from tumor import VoxelTumorGrid, TumorConfig, tissue_stiffness, is_in_tumor
    from constants import CELL_SPACING, EVIDENCE_THRESHOLD, V_PROP_WALL_FULL
    """Vectorized 20K swarm — same physics, numpy speed."""
    import numpy as np
    import math, random
    from artery import load_centerline_from_csv
    from tumor import TumorConfig, is_in_tumor, cell_at_position
    from constants import EVIDENCE_THRESHOLD, BOT_R, E_DLC, F_GRAD_0, ZWITTER_EVASION
    from forces import hertzian_contact_stress, dlc_amplified_stress
    from traffic import SwarmTrafficManager

    centerline = load_centerline_from_csv(config.centerline_csv)
    # === 3D TUMOR GEOMETRY (replaces wrong 1D arc-length model) ===
    # Tumor center in world space from Blender mesh (TumorCell_0000 object)
    tumor_3d_center = [0.007982, -0.059003, 0.009018]
    _tc = np.array(tumor_3d_center)

    # Derive tumor arc-length by projecting 3D center onto centerline.
    # The artery centerline never enters the tumor (min distance ~10mm).
    # The closest centerline point gives the arc-length at which bots are
    # nearest to the tumor — used to centre the stiffness accumulation model.
    _cl_3d = np.array([[p.x, p.y, p.z] for p in centerline])
    _cl_s  = np.array([p.s for p in centerline])
    _tumor_s_3d = float(_cl_s[np.argmin(np.linalg.norm(_cl_3d - _tc, axis=1))])
    # _tumor_s_3d ≈ 53.7mm. config.tumor_s_absolute=50mm was the wrong value.
    tumor = TumorConfig(center_s=_tumor_s_3d,
                        stiffness_healthy=config.healthy_stiffness)

    # === REAL CAPILLARY GEOMETRY (2026-08-03) — replaces a hardcoded 44-entry stand-in ===
    #
    # WHAT THIS REPLACED AND WHY. cap_s used to be a hand-typed array of 44 arc-lengths holding only
    # 13 DISTINCT values, and every capillary's 3D position was taken as to_3d(cs, 1.5e-3, 0.0),
    # i.e. a point on the ARTERY WALL at theta=0. Three audited defects came out of that:
    #   1. 31 of the 44 entries were structurally unreachable (duplicate arc-lengths, argmin picked
    #      the first); the 3-seed benchmark only ever reached 5 of 44.
    #   2. The interstitial sample point was the artery wall, but a bot that has exited a capillary
    #      is ~2mm away in tissue. MEASURED: the wall sits 8.51-12.25mm from the tumour centre
    #      (median 10.40) against a 9mm activation shell, so tumor.activate_cells returned EMPTY on
    #      84.6% of visits and interstitial.py silently substituted a hardcoded 72% cancer field.
    #   3. "Tumour-feeding" was decided by arc-length proximity of the arteriole MOUTH, not by where
    #      the capillary actually ends.
    #
    # The real geometry was already in the repo, unused: vessel_endpoints_mapped_523.csv, produced by
    # scripts/map_endpoints.py from the 523 vessel curves in ANLS_no_trace.blend. It carries, per
    # vessel, the root (at the artery), the TIP (the terminus in tissue), and nearest_s on the
    # centerline. MEASURED against the same 9mm shell: real tips reach a median of 4.47-6.53mm from
    # the tumour centre at the four near gates, i.e. INSIDE it. 189 of 523 tips land inside.
    #
    # A capillary is now tumour-feeding iff its TIP is inside the activation shell. That is the
    # physically meaningful test: the bot lyses cells where the vessel ENDS, not where it begins.
    _vep = os.path.join(os.path.dirname(os.path.abspath(config.centerline_csv)) or ".",
                        "vessel_endpoints_mapped_523.csv")
    if not os.path.exists(_vep):
        _vep = "vessel_endpoints_mapped_523.csv"
    with open(_vep) as _f:
        _vrows = list(csv.DictReader(_f))
    if not _vrows:
        raise RuntimeError(f"{_vep} is empty — real capillary geometry is required, there is no "
                           f"fallback. Regenerate it with scripts/map_endpoints.py.")
    # WHAT THE 523 ROWS ACTUALLY ARE — measured, because the naming misleads. Each row is named
    # `dijkstra_skel<N>_<M>_tip<K>`: it is a PATH through a skeletonised vessel tree, not an
    # independent vessel off the artery. MEASURED: 523 rows resolve to only 28 DISTINCT ROOT points
    # but 521 DISTINCT TIPS, and rows sharing a root share it exactly (all 80 rows at s=47.84mm have
    # byte-identical roots and therefore an azimuthal spread of exactly zero).
    #
    # So the real topology is 28 arteriole mouths off the artery, each feeding a tree that ends in
    # many terminals. Treating each row as its own capillary was wrong twice: it gave one arteriole
    # 111 independent capacities, and — because arc-length and azimuth cannot separate rows that
    # share a root — selection fell through to CSV order, so every bot entering an arteriole came
    # out at the SAME single tip and lysed the same patch of tumour over and over.
    _row_s    = np.array([float(r["nearest_s"]) for r in _vrows])
    _row_tip  = np.array([[float(r["tip_x"]), float(r["tip_y"]), float(r["tip_z"])] for r in _vrows])
    _row_root = np.array([[float(r["root_x"]), float(r["root_y"]), float(r["root_z"])]
                          for r in _vrows])
    _row_rad  = np.array([float(r["radius"]) for r in _vrows])

    # Group rows into real arterioles by their shared root point.
    _uniq_roots, _row_group = np.unique(np.round(_row_root, 9), axis=0, return_inverse=True)
    _n_art = len(_uniq_roots)
    cap_root_3d = _uniq_roots
    cap_s       = np.array([_row_s[_row_group == g][0] for g in range(_n_art)])
    cap_radius  = np.array([_row_rad[_row_group == g][0] for g in range(_n_art)])
    # Every terminal each arteriole can deliver a bot to. This is where lysis actually happens.
    cap_tips    = [_row_tip[_row_group == g] for g in range(_n_art)]
    print(f"  capillary topology: {len(_vrows)} skeleton paths -> {_n_art} real arteriole mouths, "
          f"{sum(len(t) for t in cap_tips)} terminals")
    # Seed the voxel grid's angiotropism from the real TERMINI, not from artery-wall points. Tumour
    # vasculature is densest where vessels end, which is what the 4x boost is meant to represent.
    # Seed angiotropism from EVERY real terminal, not one point per arteriole: tumour vasculature is
    # densest where vessels end, and there are 521 terminals against 28 mouths.
    cap_positions_3d = [tuple(p) for p in _row_tip]

    # AZIMUTH of each arteriole mouth around the artery, from its real root.
    # Arc-length alone cannot separate mouths — MEASURED: the 28 mouths sit at only 22 distinct
    # arc-lengths, so some are exactly tied on s. A wall-pinned bot enters the fenestration it is
    # physically NEXT TO, and azimuth_of() is the exact angular inverse of to_3d (verified to
    # 2e-14 rad over 2000 random round-trips), so that is decidable from real geometry.
    cap_theta = np.array([azimuth_of(cap_root_3d[k], float(cap_s[k]), centerline)
                          for k in range(_n_art)])

    voxel_grid = VoxelTumorGrid(center_3d=tumor_3d_center, radius=0.006,
                               capillary_positions=cap_positions_3d, seed=config.seed)
    n = config.n_swarm
    dt = config.dt
    artery_len = centerline[-1].s

    # Stiffness lookup — arc-length sigmoid centred on 3D-projected tumor position.
    # Physical basis: the artery wall near tumor-feeding arterioles (47–56mm) is
    # stiffened by peri-tumoral ECM fibrosis (Paszek 2005). The centerline itself
    # is ~10mm from the tumor (too far for direct 3D contact), so the signal is
    # from perivascular ECM, not lumenal contact — arc-length is the right axis.
    s_table = np.linspace(0, artery_len, 10000)
    dists = np.abs(s_table - tumor.center_s)
    stiff_table = np.full(10000, tumor.stiffness_healthy)
    x = (dists - tumor.radius) / 0.001
    mask = dists <= tumor.radius * 1.5
    stiff_table[mask] = tumor.stiffness_healthy + (1.0 / (1.0 + np.exp(x[mask] * 5))) * (tumor.stiffness_core - tumor.stiffness_healthy)

    # Local artery radius r(s) from the real mesh centerline, plus the fixed
    # occluded volumetric flow Q. The artery is NOT a uniform tube: r varies
    # 1.5mm (tumor zone) to 0.37mm. By continuity Q is constant along the vessel,
    # so local mean velocity v(s) = Q/(pi r(s)^2) — the wide tumor zone flows slower.
    _cl_s = np.array([p.s for p in centerline])
    _cl_r = np.array([p.r for p in centerline])
    rad_table = np.interp(s_table, _cl_s, _cl_r)
    # Flow-effective radius: R_eff^4 = L / integral(ds / r^4) (resistance ~ 1/r^4).
    _ds = np.diff(_cl_s)
    _rmid = 0.5 * (_cl_r[1:] + _cl_r[:-1])
    _R_eff4 = float(np.sum(_ds) / np.sum(_ds / _rmid**4))   # m^4
    # Q = dP * pi * R_eff^4 / (8 eta L)  (Hagen-Poiseuille, dP=13.33 Pa occluded)
    Q_occ = 13.33 * math.pi * _R_eff4 / (8 * 0.0035 * artery_len)

    # === cap_tumor, from where each capillary actually ENDS ===
    #
    # SUPERSEDED 2026-08-03: this used to read arteriole_mouths_blender.csv, map each cap_s to the
    # nearest arteriole MOUTH by arc-length, and call it tumour-feeding if that mouth was within
    # _TUMOR_BUFFER = 12mm of the tumour centre (6mm radius + 6mm peri-tumoral zone, Jain 1994).
    # Two things were wrong with that. It tested the mouth, which is at the artery, when what
    # matters is the terminus in tissue. And the 12mm buffer did not agree with tumor.py, whose
    # activate_cells() returns EMPTY beyond 1.5 x radius = 9mm — so every capillary judged
    # tumour-feeding at 9-12mm was guaranteed to find no cells and silently fall back to
    # interstitial.py's hardcoded 72% cancer field. That accounted for 84.6% of visits.
    #
    # A capillary is tumour-feeding iff its real TIP lies inside the SAME shell activate_cells uses.
    # One threshold, one source of truth, no window where the two disagree.
    _ACTIVATION_SHELL = 1.5 * 0.006          # must equal tumor.py activate_cells: 1.5 * self.radius
    # Per TERMINAL, because that is where the bot ends up. An arteriole is tumour-feeding if any of
    # its terminals reaches the shell, but whether a GIVEN bot meets tumour depends on which
    # terminal it came out at, so the authoritative test is applied per exit, not per arteriole.
    _tip_is_tumor = [np.linalg.norm(t - _tc, axis=1) <= _ACTIVATION_SHELL for t in cap_tips]
    cap_tumor = np.array([bool(m.any()) for m in _tip_is_tumor])
    _n_tum_tips = int(sum(int(m.sum()) for m in _tip_is_tumor))
    print(f"  tumor-feeding (real terminals vs {_ACTIVATION_SHELL*1e3:.0f}mm activation shell): "
          f"{int(cap_tumor.sum())}/{_n_art} arterioles, {_n_tum_tips}/"
          f"{sum(len(t) for t in cap_tips)} terminals")
    # Round-robin cursor per arteriole. Successive bots down the same arteriole come out at
    # DIFFERENT terminals instead of all arriving at the same one. This is a modelling choice, not
    # a derived result: the real determinant is which branch a bot takes at each bifurcation, which
    # this engine does not resolve. Stated plainly so it is never quoted as physics. Deterministic,
    # so runs stay reproducible.
    cap_tip_cursor = np.zeros(_n_art, dtype=np.int64)
    
    # Occupancy capacity per capillary: at most 10% of the lumen cross-section may be bot.
    # Radius now comes from the real vessel geometry (the `radius` column of the mapped CSV, the
    # bevel_depth of each curve in ANLS_no_trace.blend) instead of a hand-typed 33-entry table that
    # had to be index-cycled onto the 44 stand-in entries.
    #
    # HONESTY NOTE on that radius: it is 60 um and IDENTICAL on all 523 rows, because it is one
    # authoring constant in the source .blend, not a per-vessel measurement. It is real geometry but
    # it carries no per-vessel variation, so capacity is uniform. That is acceptable here only
    # because capacity does not bind — see the jam count printed at the end of the run. If jams ever
    # become non-zero, this needs per-vessel radii, not a uniform bevel.
    a_bot = np.pi * (1.5e-6)**2
    cap_capacities = np.floor(0.10 * np.pi * cap_radius**2 / a_bot).astype(int)
    cap_capacities = np.maximum(cap_capacities, 1)
    traffic = SwarmTrafficManager(n, len(cap_s), cap_capacity=cap_capacities)
    
    # State arrays (ALL numpy)
    rng_init = np.random.default_rng(config.seed)
    # Bots injected at microcatheter tip (CATHETER_TIP_S=5mm from artery entrance).
    # Must travel ~42mm to reach tumor zone (47-56mm) — this is now properly simulated.
    # At occluded flow near wall, transit takes ~20-60s (well within 300s window).
    s = rng_init.uniform(0.003, 0.007, n)  # Catheter tip at s≈5mm
    active = np.ones(n, dtype=bool)
    in_cap = np.zeros(n, dtype=bool)
    cap_prog = np.zeros(n)
    cap_contacts = np.zeros(n, dtype=int)
    c_kills = np.zeros(n, dtype=int)
    h_kills = np.zeros(n, dtype=int)
    ot_harm = np.zeros(n)   # off-target harm: healthy-kill-equivalents of sub-lethal
                            # membrane stress delivered to healthy tissue (real toxicity)
    cap_entries = np.zeros(n, dtype=int)
    # ONE VISIT PER FENESTRATION — the rule run_hero_trial has always enforced (see :425
    # "physically cannot re-enter same fenestration") and that this engine never had.
    # n x 44 booleans: 44 MB even at n=1e6, which is affordable and is the honest way to track it.
    cap_visited = np.zeros((n, len(cap_s)), dtype=bool)
    # Which terminal of its current arteriole each bot is heading for; -1 = not assigned.
    _bot_tip_idx = np.full(n, -1, dtype=np.int64)
    # INVARIANTS. These exist so the numbers are CHECKABLE instead of trusted. They are reported at
    # the end of every run; silence is not evidence, the counters are.
    # Every key here MUST have a write site. `reentries` was initialised, printed and branched on
    # for weeks with no increment anywhere, so its zero was vacuous and was cited as evidence.
    # tools/verify_guards.py now asserts this statically.
    _inv = {"entries": 0, "caps_used": set(), "reentries": 0,
            "real_visits": 0, "synthetic_visits": 0, "grid_empty": 0,
            "real_c": 0, "real_h": 0, "syn_c": 0, "syn_h": 0}
    cap_chain_size = np.ones(n, dtype=int)
    immune_caught = np.zeros(n, dtype=bool)
    coating = np.ones(n)
    evidence = np.zeros(n)
    
    # Task 3: 3D Artery State (radial FRACTION rf in [0,1] of the LOCAL radius, and
    # theta). rf=1 is the wall. Bots are injected MID-STREAM (rf 0.40-0.70, off-wall):
    # the coil gradient must actively pull them to the wall (rf>0.9) to enter caps,
    # so control is physically required (no control -> no entry). Tracking a fraction
    # (not absolute metres) avoids spurious wall-pinning where the lumen narrows.
    R_ART = 1.25e-3
    r = rng_init.uniform(0.40, 0.70, n)   # radial fraction, mid-stream
    theta = rng_init.uniform(0.0, 2 * np.pi, n)
    
    # Task 4: Macrophage DAMP Chemotaxis state
    mac_s = rng_init.uniform(0, artery_len, 50)
    kill_s = []
    
    rng = np.random.default_rng(config.seed)
    speed_var = 1.0 + rng.normal(0, 0.05, n)
    
    base_speed = V_PROP_WALL_FULL  # RFT-derived
    # Immune onset at 300s (5 min — monolith line 196). For a max_time=300s benchmark,
    # immune NEVER activates (t > 300.0 is never true). This is intentional:
    # benchmark = best case. For max_time=1200s, immune fires from t=300s onward.
    immune_onset = 300.0
    cap_opening = 75e-6
    parent_r = 1.25e-3
    flow_frac_base = (cap_opening / parent_r) ** 3  # TODO: per-branch radii like hero
    
    t = 0.0
    steps = int(config.max_time / dt)
    report = max(1, steps // 20)
    
    _swarm_gradient = 0.5
    _swarm_frequency = 25.0
    _steer_bias = 0.0

    # ── Realistic global-coil control model (PPO v3-real). The coil senses only
    # AGGREGATE back-EMF phase and issues ONE gradient+frequency command for the
    # whole swarm; bots relax toward a gradient-set radial equilibrium. See
    # training/train_ppo_v3_real.py for the matching training environment.
    from emf_environment import EMFSensor as _EMFSensor
    _emf = _EMFSensor()
    _PHASE_MIN = _emf.phase_lag(2000 + 0.5 * max(5000 - 500, 0))    # healthy baseline
    _PHASE_MAX = _emf.phase_lag(2000 + 0.5 * max(12000 - 500, 0))   # tumor core
    TAU_R     = 2.0      # s, drag-limited radial migration (gradient sets r_eq)
    TAU_EV    = 3.08     # s, evidence leaky-integrator time constant (EMA 0.85 @ 0.5s)
    EMF_NOISE = 0.05     # rad, aggregate EMF phase measurement noise (~2.9°)
    _prev_phase_meas = _PHASE_MIN
    _ctrl_every = max(1, int(0.5 / dt))   # 2 Hz coil control (matches training DT_CTRL)

    # Live 3D position stream (opt-in). Inert unless config.stream_port is set, so
    # the locked benchmark stays byte-identical. See stream.py / stream_receiver.py.
    _streamer = None
    _stream_every = max(1, int(getattr(config, 'stream_every', 25)))
    if getattr(config, 'stream_port', None):
        from stream import BotStreamPublisher
        import time as _t
        _streamer = BotStreamPublisher(config.stream_port, centerline)
        _t.sleep(0.3)  # PUB/SUB slow-joiner: let subscribers finish connecting
        print(f"  streaming bot positions on tcp://127.0.0.1:{config.stream_port} every {_stream_every} steps")
    
    print(f"  Swarm: {n} bots, {steps} steps, {len(cap_s)} branches")
    
    # Task 9: Initialize trajectory file
    traj_f = None
    if config.save_trajectory:
        traj_f = open("swarm_trajectory_final.csv", "w", newline="")
        traj_writer = csv.writer(traj_f)
        traj_writer.writerow(["t_s", "bot_id", "s_m", "in_cap", "kills"])
    
    for step in range(steps):
        t += dt
        
        if step % report == 0 and step > 0:
            ck = int(c_kills.sum()); hk = int(h_kills.sum())
            ic = int(immune_caught.sum()); ac = int(active.sum())
            ce = int(cap_entries.sum())
            print(f"    t={t:.0f}s: active={ac} caps={ce} immune={ic} kills={ck}c/{hk}h")
        
        if step > 0 and step % int(30.0 / dt) == 0:
            max_ev = np.max(evidence)
            print(f"    DIAGNOSTIC (t={t:.0f}s): max_evidence={max_ev:.4f} vs threshold={EVIDENCE_THRESHOLD}")

        # Task 2: Diagnostic print at t=150s
        if abs(t - 150.0) < dt/2:
            print(f"    [COATING DIAGNOSTIC] t=150s: min={np.min(coating):.4f}, max={np.max(coating):.4f}, mean={np.mean(coating):.4f}")
        
        # Task 9: Save swarm state for Blender (every 100 steps)
        if traj_f and step % 100 == 0:
            for i in range(n):
                if active[i]:
                    traj_writer.writerow([
                        round(t, 2), i, round(s[i], 5), 
                        int(in_cap[i]), int(c_kills[i])
                    ])
        
        # === ARTERY: vectorized movement ===
        art = active & ~in_cap & ~immune_caught
        n_art = art.sum()
        if n_art > 0:
            # Local stiffness + radius, then REALISTIC back-EMF sensing (no ground-
            # truth gate). The bot infers tumor proximity ONLY from its back-EMF
            # phase lag = arcsin(E_wall*coupling/tau_mag), 15.9°->30° healthy->tumor.
            s_idx = np.clip((s[art] / artery_len * 9999).astype(int), 0, 9999)
            stiffs = stiff_table[s_idx]
            R_local = rad_table[s_idx]   # local artery radius per bot

            _Ew = 2000.0 + 0.5 * np.maximum(stiffs - 500.0, 0.0)
            _ratio = np.minimum(_Ew * _emf._torque_coupling / _emf.tau_magnetic, 0.99)
            phase_norm_bot = np.clip((np.arcsin(_ratio) - _PHASE_MIN)
                                     / max(_PHASE_MAX - _PHASE_MIN, 1e-9), 0.0, 1.0)
            # Evidence = per-bot denoised belief: leaky integrator of measured phase.
            evidence[art] = np.clip(evidence[art]
                                    + (phase_norm_bot - evidence[art]) * (dt / TAU_EV), 0.0, 1.0)

            # ── Global coil control at 2 Hz from AGGREGATE back-EMF (only signal) ──
            # One gradient+frequency command for the whole swarm, chosen by the
            # v3-real policy from the bolus-mean noisy EMF phase. The coil physically
            # cannot address bots individually — this is the real control limit.
            if config.use_ai and step % _ctrl_every == 0:
                from ppo_integration import v3real_action
                _Ewm = 2000.0 + 0.5 * max(float(np.mean(stiffs)) - 500.0, 0.0)
                _pm = math.asin(min(_Ewm * _emf._torque_coupling / _emf.tau_magnetic, 0.99)) \
                      + rng.normal(0.0, EMF_NOISE)
                _pn = float(np.clip((_pm - _PHASE_MIN) / max(_PHASE_MAX - _PHASE_MIN, 1e-9), 0, 1))
                _ed = float(np.clip((_pm - _prev_phase_meas) / 0.5 / 0.5, -1, 1))
                _prev_phase_meas = _pm
                _dcap = np.min(np.abs(s[art][:, None] - cap_s[None, :]), axis=1)
                _vmean = Q_occ / (np.pi * float(np.mean(R_local)) ** 2)
                _state9 = [
                    float(np.clip(np.mean(s[art]) / ARTERY_LENGTH, 0, 1)),       # 0 s_norm
                    _pn,                                                  # 1 emf_phase (noisy)
                    float(np.clip(_ed + 0.5, 0, 1)),                      # 2 emf_deriv
                    float(np.mean(evidence[art])),                        # 3 evidence (belief)
                    float(np.clip(np.mean(r[art]), 0, 1)),                # 4 wall_prox (rf)
                    float(np.clip(np.mean(_dcap) / 0.02, 0, 1)),          # 5 dist_to_cap
                    float(np.clip(2.0 * _vmean / 5e-3, 0, 1)),            # 6 v_norm
                    float(np.clip((config.max_time - t) / config.max_time, 0, 1)),  # 7 time_left
                    float(np.clip(np.mean(cap_entries[art]) / 10.0, 0, 1)),         # 8 entries
                ]
                _a = v3real_action(_state9)
                if _a == 0:   _swarm_gradient, _swarm_frequency = 0.5, 25.0   # MAINTAIN
                elif _a == 1: _swarm_gradient, _swarm_frequency = 1.0, 25.0   # PUSH_WALL
                else:         _swarm_gradient, _swarm_frequency = 0.2, 35.0   # SPEED_UP
                base_speed = V_PROP_WALL_FULL * (_swarm_frequency / 25.0)

            # 1. Surgical Occlusion Physics — local mean velocity by continuity.
            # Q is fixed along the vessel; v_avg_local = Q/(pi r(s)^2). The wide
            # tumor zone (r~1.5mm) flows ~30% slower than the 1.25mm-effective 3.07mm/s.
            v_avg = Q_occ / (np.pi * R_local**2)  # per-bot local mean velocity (m/s)

            # 2. Pulsatile Womersley/Casson Flow Profile (Force 8). r[art] is the
            # radial FRACTION (r/R), so the parabolic profile is 1 - rf^2 directly.
            pulsatility = 1.0 + 0.3 * math.cos(2 * math.pi * 1.2 * t)
            v_max = 2.0 * v_avg # Parabolic peak for low-alpha flow
            v_fluid = np.maximum(v_max * (1.0 - r[art]**2), 0.0) * pulsatility

            # 3. Dynamic Local Viscosity (CFL Effect + Casson)
            # eta is eta_plasma (1.2mPa.s) near wall, eta_blood (3.5mPa.s) in center
            dist_to_wall = (1.0 - r[art]) * R_local
            eta_local = np.where(dist_to_wall < 5e-6, 0.0012, 0.0035)

            # 5. Force-Balance Axial Movement
            # v_prop uses base_speed (V_PROP_WALL_FULL, RFT-derived 95.4um/s, Wolfram-verified)
            # scaled by PPO frequency adjustment and local viscosity ratio.
            # Wall plasma (1.2 mPa.s) gives faster propulsion than blood center (3.5 mPa.s).
            # V_PROP_WALL_FULL was derived at eta=3.5 mPa.s; scale to local viscosity.
            v_prop = base_speed * (0.0035 / eta_local)
            s[art] += (v_fluid + v_prop) * dt
            
            # 6. Radial dynamics — the coil gradient sets the equilibrium radial
            # FRACTION rf_eq = 0.55 + 0.40*gradient; bots relax toward it over TAU_R
            # (drag-limited migration: outward gradient force vs inward shear lift).
            # This is the coil's real lever — only high gradient (PUSH_WALL, rf_eq=0.95)
            # brings bots to rf>0.9 to enter caps. Matches train_ppo_v3_real.
            rf_eq = 0.55 + 0.40 * _swarm_gradient
            r[art] = np.clip(r[art] + (rf_eq - r[art]) * (dt / TAU_R), 0.0, 1.0)

            # Capillary entry: wall proximity (set by the coil gradient) AND geometry.
            # NO evidence gate — the policy decides entry by pushing bots to the wall
            # in the EMF-sensed tumor zone (matches train_ppo_v3_real). Whether a cap
            # is tumor-feeding is geometry; capacity limits how many bots enter.
            art_idx = np.where(art)[0]
            at_wall = r[art] > 0.90
            if at_wall.any():
                wall_bots = art_idx[at_wall]
                temp_occ = np.zeros(len(cap_s))
                for i in wall_bots:
                    dists = np.abs(s[i] - cap_s)
                    dmin = float(dists.min())
                    if dmin > 0.002:
                        continue
                    # NEAREST UNVISITED WITHIN THE ENTRY WINDOW.
                    #
                    # This used to be `dists <= dmin + 1e-9` — a tie window written when cap_s was
                    # the hardcoded 44-entry array with only 13 DISTINCT arc-lengths, where the job
                    # was to stop np.argmin from always picking the first of a stack of duplicates.
                    # On the real 523-vessel geometry the arc-lengths are essentially all distinct,
                    # so that window matches exactly ONE capillary and silently collapses back to
                    # argmin. A bot sitting next to a capillary it had already spent would give up
                    # rather than try the second-nearest, so only 11-13 of 523 capillaries were ever
                    # reached and seed variance was large (1736-4768 cancer kills).
                    #
                    # The window is already defined: `dmin > 0.002` above says a bot can enter any
                    # capillary whose mouth is within 2mm. So consider ALL of them, ordered by
                    # distance, and take the nearest that is unvisited and has room. Nothing about
                    # the physics changes — same 2mm reach, same one-visit-per-fenestration rule,
                    # same capacity limit — it just stops discarding the legal alternatives.
                    cand = np.where(dists <= 0.002)[0]
                    cand = cand[np.argsort(dists[cand], kind="stable")]
                    # ONE VISIT PER FENESTRATION. run_hero_trial has enforced this since the start
                    # (sim_engine.py:425 "physically cannot re-enter same fenestration"), but this
                    # engine never did. A capillary transit does not move the bot (s and r are only
                    # written for `art` bots), so on exit it sat at the same position and re-entered
                    # the SAME cap immediately, forever. That is the re-entry inflation.
                    # COUNT the blocked re-entries, do not merely prevent them.
                    #
                    # `reentries` used to be initialised, printed and branched on with NO WRITE SITE
                    # anywhere, so it reported 0 unconditionally and that 0 was cited as evidence in
                    # commit a57092a. A counter that cannot move is unfalsifiable.
                    # It now records how many times a bot's nearest legal candidate was REJECTED for
                    # having been visited already. That is a real, non-zero number, so the one-visit
                    # rule can be seen doing work instead of merely asserted.
                    _blocked = int(np.count_nonzero(cap_visited[i, cand]))
                    if _blocked:
                        _inv["reentries"] += _blocked
                    cand = cand[~cap_visited[i, cand]]
                    if cand.size == 0:
                        continue
                    free = cand[(traffic.cap_occupants[cand] + temp_occ[cand])
                                < traffic.cap_capacity[cand]]
                    if free.size == 0:
                        traffic.total_jams += 1
                        continue
                    # Choose by AZIMUTH, not by array order. `free` is still ordered by arc-length
                    # distance, but at a branch site 80-111 of these are exactly tied on s, so
                    # free[0] meant "lowest CSV row" — every bot piling into the same capillary.
                    # A wall-pinned bot enters the fenestration it is physically next to, so among
                    # the legal candidates take the one whose mouth is angularly closest.
                    _dth = np.abs(np.arctan2(np.sin(cap_theta[free] - theta[i]),
                                             np.cos(cap_theta[free] - theta[i])))
                    nearest = int(free[int(np.argmin(_dth))])
                    if traffic.request_entry(i, nearest):
                        in_cap[i] = True
                        cap_entries[i] += 1
                        temp_occ[nearest] += 1
                        cap_visited[i, nearest] = True          # spent: never again for this bot
                        _inv["entries"] += 1
                        _inv["caps_used"].add(nearest)
            
            # Coating decay (vectorized)
            coating[art] *= np.exp(-dt / (ZWITTER_HALF_LIFE / np.log(2)))  # 96hr half-life
            
            # Exit artery (distal flush)
            exited = s[art] >= artery_len
            if exited.any():
                active[art_idx[exited]] = False


            
            # Task 4: Macrophage DAMP Chemotaxis (Physical model)
            if t > immune_onset:
                # Initialize mac_busy_until if not exists (first time)
                if 'mac_busy_until' not in locals():
                    mac_busy_until = np.zeros(50)
                
                if len(kill_s) > 0:
                    kills_arr = np.array(kill_s)
                    diffs = kills_arr[None, :] - mac_s[:, None]
                    nearest_idx = np.argmin(np.abs(diffs), axis=1)
                    nearest_diffs = diffs[np.arange(50), nearest_idx]
                    mac_s += np.sign(nearest_diffs) * 0.083e-6 * dt
                
                # Check captures only for non-busy macrophages
                ready_macs = mac_busy_until < t
                if np.any(ready_macs) and np.any(active[art_idx]):
                    s_active = s[art_idx]
                    # Distance matrix between active bots and AVAILABLE macrophages
                    dist_to_mac = np.abs(s_active[:, None] - mac_s[ready_macs][None, :])
                    near_mac = np.any(dist_to_mac < 10e-6, axis=1)
                    
                    if np.any(near_mac):
                        caught_candidates = art_idx[near_mac]
                        evasion_prob = ZWITTER_EVASION * (coating[caught_candidates] ** 2)
                        caught = rng.random(len(caught_candidates)) > evasion_prob
                        
                        if np.any(caught):
                            actual_caught = caught_candidates[caught]
                            immune_caught[actual_caught] = True
                            active[actual_caught] = False
                            # Mark capturing macrophages as busy for 300s (Phagocytosis duration)
                            # (Approximate: assign 'busy' to the nearest ready mac for each caught bot)
                            for ac in actual_caught:
                                mac_idx = np.where(ready_macs)[0][np.argmin(np.abs(s[ac] - mac_s[ready_macs]))]
                                mac_busy_until[mac_idx] = t + 300.0
            
            # (Swarm vortex coupling removed: after the rotlet-torque correction it was
            # ~nm/s — physically negligible, <1um radial drift over 300s — and is now
            # subsumed by the gradient-driven radial model above.)

        # === CAPILLARY: per-bot (few bots, fast) ===
        cap_bots = np.where(active & in_cap)[0]
        for i in cap_bots:
            ci = traffic.bot_cap_id[i]
            # Which TERMINAL of this arteriole this bot is heading for. Assigned once on the first
            # step inside, then fixed for the transit, so the exit position and the tumour/healthy
            # classification agree with each other.
            if _bot_tip_idx[i] < 0:
                _tips = cap_tips[ci]
                _bot_tip_idx[i] = int(cap_tip_cursor[ci] % len(_tips))
                cap_tip_cursor[ci] += 1
            is_tumor_branch = bool(_tip_is_tumor[ci][_bot_tip_idx[i]])
            # Authoritative: decided by where THIS bot's capillary actually ends, not by a property
            # averaged over the whole arteriole. No redundant 1D arc-length re-check needed.
            in_tumor = is_tumor_branch
            spd = 45.4e-6 if in_tumor else 58.3e-6  # force-balanced
            cap_prog[i] += spd * dt
            
            if cap_prog[i] > 2e-3:
                # Task 1: Direct simulate_interstitial call at cap exit
                # Remove 1D approximation, use true 3D physics per bot
                in_cap[i] = False
                cap_prog[i] = 0
                cap_contacts[i] = 0
                traffic.exit_capillary(i)
                # Take the terminal this bot travelled to, then release the assignment so its next
                # capillary transit picks a fresh one. `ci` is still the arteriole it just left.
                _tip_i = int(_bot_tip_idx[i])
                _bot_tip_idx[i] = -1

                from interstitial import InterstitialSpace, simulate_interstitial
                import random
                py_rng = random.Random(int(i * 1000 + step))
                
                # Create true 3D space. TUMOR branches draw from the ONE SHARED VoxelTumorGrid and
                # DEPLETE it (record_lysis below) so bots can no longer re-kill the same cells
                # (fixes the double-kill: previously a fresh independent 120-cell tumor per visit,
                # which over-counts kills unboundedly at high swarm N). Non-tumor tissue uses a
                # fresh healthy field (effectively infinite -> no shared depletion needed).
                bot_pos_3d = None
                if is_tumor_branch:
                    # The bot is in the INTERSTITIUM, having exited the capillary at its terminus.
                    # So sample the tumour where that vessel actually ENDS.
                    #
                    # This line used to be to_3d(s[i], 1.5e-3, theta[i], centerline) — a point on the
                    # ARTERY WALL, which is where the capillary BEGINS. MEASURED consequence: the
                    # wall lies 8.51-12.25mm from the tumour centre (median 10.40mm) against a 9mm
                    # activation shell, so activate_cells returned EMPTY on 84.6% of visits and every
                    # one of those kills came from interstitial.py's hardcoded 72% cancer field
                    # rather than the real zoned tumour. Real tips sit at a median 4.47-6.53mm.
                    bot_pos_3d = tuple(cap_tips[ci][_tip_i])
                    # INVARIANT: how often does the shared tumor grid actually return cells? When it
                    # returns nothing, InterstitialSpace falls back to a HARDCODED 72% cancer field
                    # (interstitial.py:197-215) and the kill is NOT from the real tumor. Measured at
                    # 83.4% empty before this was instrumented. Counting it makes that impossible to
                    # hide again.
                    _inv["real_visits"] += 1
                    if not voxel_grid.activate_cells(bot_pos_3d, n_max=400):
                        _inv["grid_empty"] += 1
                    space = InterstitialSpace.from_voxel_grid(voxel_grid, bot_pos_3d, 12000.0, py_rng)
                    _space_is_real = True
                else:
                    # SYNTHETIC FIELD. This branch fabricates a 95%-healthy field from rng rolls:
                    # no voxel grid, never depleted by record_lysis, no tissue data behind it. It
                    # represents healthy tissue away from the tumour, for which this project HAS no
                    # data -- so it is a labelled modelling choice, not a measurement.
                    #
                    # It is counted separately (2026-08-16) because the previous counter sat inside
                    # the tumour branch above, which made verify_all's "real-tumour 0.0%" check
                    # TRUE and STRUCTURALLY BLIND at the same time: 0.0% was computed over a
                    # denominator that excluded this path entirely. MEASURED: 32 of 401 visits and
                    # 63 of 412 headline healthy kills came from here, unseen.
                    _inv["synthetic_visits"] += 1
                    space = InterstitialSpace(is_tumor=is_tumor_branch)
                    space.populate(py_rng, n_cells=120)
                    _space_is_real = False
                
                # Simulate 3D interstitial navigation (dwell = config knob, default locked 25s)
                ir = simulate_interstitial(
                    space, py_rng, dwell_time=config.interstitial_dwell_time,
                    guidance=config.interstitial_guidance,
                    bot_speed_um_s=0.2117,
                    sigma_rupture_cancer=config.sigma_rupture_cancer,
                    sigma_rupture_healthy=config.sigma_rupture_healthy
                )
                
                ck_this = ir.get("cancer_kills", 0)
                hk_this = ir.get("healthy_kills", 0)
                if bot_pos_3d is not None and (ck_this or hk_this):
                    voxel_grid.record_lysis(bot_pos_3d, 'cancer', ck_this)   # deplete the shared tumor
                    voxel_grid.record_lysis(bot_pos_3d, 'healthy', hk_this)
                # PROVENANCE: attribute every kill to the field it came from, so a synthetic
                # field can never contribute to the headline unnoticed again.
                if _space_is_real:
                    _inv["real_c"] += ck_this; _inv["real_h"] += hk_this
                else:
                    _inv["syn_c"] += ck_this; _inv["syn_h"] += hk_this
                c_kills[i] += ck_this
                h_kills[i] += hk_this
                ot_harm[i] += ir.get("offtarget_equiv", 0.0)   # sub-lethal healthy damage
                if ck_this > 0 or hk_this > 0:
                    for _ in range(ck_this + hk_this):
                        kill_s.append(s[i])

        # === LIVE STREAM: broadcast active-bot 3D world positions (opt-in) ===
        if _streamer is not None and step % _stream_every == 0:
            if active.any():
                _si = np.where(active)[0]
                _sidx = np.clip((s[_si] / artery_len * 9999).astype(int), 0, 9999)
                _streamer.publish(step, s[_si], r[_si] * rad_table[_sidx],
                                  theta[_si], c_kills[_si], in_cap[_si].astype(np.float32),
                                  bot_id=_si)   # _si = true backend bot indices -> 1:1 visual correspondence

    if _streamer is not None:
        _streamer.close()

    # ---- INVARIANT REPORT: the numbers must be checkable, not trusted ----
    _n_caps_used = len(_inv["caps_used"])
    # Denominator is now ALL interstitial visits, not just tumour-branch ones. Before 2026-08-16
    # this divided by the tumour-branch count only, so "0.0% synthetic" was true of a denominator
    # that excluded the other synthetic path entirely.
    _visits_all = _inv["real_visits"] + _inv["synthetic_visits"]
    _empty_pct = (100.0 * _inv["grid_empty"] / _visits_all if _visits_all else 0.0)
    print(f"  INVARIANTS: cap entries={_inv['entries']}  distinct caps used={_n_caps_used}/{len(cap_s)}"
          f"  re-entries into a spent fenestration={_inv['reentries']}")
    print(f"  INVARIANTS: interstitial visits={_visits_all} "
          f"(real grid {_inv['real_visits']}, synthetic field {_inv['synthetic_visits']}), "
          f"tumor grid returned EMPTY on {_inv['grid_empty']} = {_empty_pct:.1f}%")
    _sc, _sh = _inv["syn_c"], _inv["syn_h"]
    _rc, _rh = _inv["real_c"], _inv["real_h"]
    print(f"  INVARIANTS: kill source real={_rc}c/{_rh}h  synthetic={_sc}c/{_sh}h")
    if _sc or _sh:
        _tot_h = _rh + _sh
        print(f"  !! {_sc}c/{_sh}h of the headline came from a FABRICATED field "
              f"({100.0*_sh/max(_tot_h,1):.1f}% of healthy kills). That field has no tissue data "
              f"behind it and is never depleted. Report it separately; do not fold it into a "
              f"selectivity claim.")
    if _inv["reentries"]:
        print(f"  INVARIANT LIVE: {_inv['reentries']} re-entry attempts into an already-spent "
              f"fenestration were BLOCKED. One visit per fenestration is a physical rule "
              f"(run_hero_trial:425). A non-zero number here means the rule is doing work; a zero "
              f"would mean it is never tested.")
    if _empty_pct > 50.0:
        print(f"  !! WARNING: {_empty_pct:.1f}% of interstitial visits found NO tumor cells, so the "
              f"kill counts are dominated by a synthetic field. Root cause: _TUMOR_BUFFER=12mm vs "
              f"tumor.py activation shell 9mm, and the sample point is the ARTERY WALL not the "
              f"arteriole mouth. See vault 08-Codebase/CRITICAL-2026-07-26-kill-pipeline.md")
    ck = int(c_kills.sum()); hk = int(h_kills.sum())
    ce = int(cap_entries.sum()); ic = int(immune_caught.sum())
    ne = int((~active & ~immune_caught).sum()) - ic
    stats = traffic.stats()
    # Off-target harm = total healthy-kill-equivalents of sub-lethal membrane damage
    # delivered to healthy tissue. Total healthy harm folds in actual kills too.
    ot = float(ot_harm.sum())
    healthy_harm = hk + ot
    # Therapeutic index: tumor kill per unit healthy harm (the real figure of merit).
    ti = ck / max(healthy_harm, 1e-9)

    if traj_f:
        traj_f.close()

    print(f"  === SWARM RESULTS ===")
    print(f"  {ck} cancer, {hk} healthy kills")
    print(f"  {ce} cap entries, {stats['total_jams']} jams")
    print(f"  {ic} immune captured, {ne} exited")
    if ck + hk > 0: print(f"  Selectivity: {ck/(ck+hk)*100:.2f}%")
    print(f"  Off-target harm: {ot:.0f} eq | Therapeutic index: {ti:.1f}")
    print(f"  Avg kills/bot: {ck/n:.1f}")

    class _R: pass
    out = _R()
    out.swarm_cancer_kills = ck
    out.swarm_healthy_kills = hk
    out.swarm_offtarget_harm = ot
    out.swarm_therapeutic_index = ti
    out.swarm_cap_entries = ce
    out.immune_captured = ic
    out.exited = ne
    out.jams = stats['total_jams']
    return out


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="ANLS Microbot Simulation")
    parser.add_argument("--heroes", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--dt", type=float, default=DT)
    parser.add_argument("--time", type=float, default=MAX_T_WALL)
    parser.add_argument("--no-immune", action="store_true")
    parser.add_argument("--no-dean", action="store_true")
    args = parser.parse_args()
    
    config = SimConfig(
        n_heroes=args.heroes,
        seed=args.seed,
        dt=args.dt,
        max_time=args.time,
        use_immune=not args.no_immune,
        use_dean=not args.no_dean,
    )
    
    results = run_trial(config)
    
    for i, r in enumerate(results):
        print(f"\n  Hero {i+1}: {json.dumps(r.summary(), indent=2)}")
