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
    HEART_RATE_HZ, COMPLIANCE_AMP, UM,
)
from artery import (
    CenterlinePoint, load_centerline_from_csv,
    interpolate_centerline, to_3d, wall_distance,
    clamp_radial_position,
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
    coating_degradation,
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
    centerline_csv: Optional[str] = None
    project_dir: str = str(Path.home() / "Downloads" / "ANLS_Mechanical_Lysis")
    
    # Output control
    save_trajectory: bool = True
    trajectory_sample_rate: int = 12  # save every Nth step (12 = ~24MB for 20K bots)
    output_dir: Optional[str] = None
    tag: Optional[str] = None
    
    # Physics options
    use_ai: bool = False       # enable CNN/PPO navigation
    use_immune: bool = True    # enable immune interactions
    use_dean: bool = True      # enable Dean flow correction


# ════════════════════════════════════════
# RESULTS
# ════════════════════════════════════════

@dataclass
class TrialResult:
    """Results from a single hero bot trial."""
    bot: BotState
    lysis: LysisTracker
    immune: ImmuneState
    trajectory: List[np.ndarray]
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
        try:
            return load_centerline_from_csv(config.centerline_csv)
        except Exception as e:
            print(f"⚠️  Failed to load centerline CSV: {e}")
    
    # Try default location
    default_csv = Path(config.project_dir) / "chrono_20k_v36" / "centerline.csv"
    if default_csv.exists():
        try:
            return load_centerline_from_csv(str(default_csv))
        except Exception as e:
            print(f"⚠️  Failed to load default centerline: {e}")
    
    # Fallback: generate synthetic straight centerline
    print("⚠️  Using synthetic straight centerline (no mesh data)")
    cl = []
    n_points = 200
    length = 0.242  # 242mm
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
                   tumor: TumorConfig, seed: int, cap_positions: list = None, cap_radii: list = None) -> TrialResult:
    """
    Run a single hero bot with full 23-force physics.
    
    This is the most detailed simulation mode.
    Every force is computed every timestep.
    Full trajectory is recorded.
    """
    rng = random.Random(seed)
    
    # Initialize bot at artery entrance
    s_start = centerline[0].s + 0.001  # 1mm from start
    # Bot starts pinned to wall (magnetic gradient pins it there)
    cp_start = interpolate_centerline(centerline, s_start)
    bot = BotState(s=s_start, r=cp_start.r - BOT_R - 0.1e-6, pinned=True)  # touching wall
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
        stiffness = tissue_stiffness(bot.s, tumor)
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
            
            # Radial update
            dr = F_net / gamma_eff * config.dt
            bot.r += dr
            
            # Axial update — full force-based friction model
            rf_actual = bot.r / R_pulse if R_pulse > 0 else 0.999
            v_ax = compute_axial_velocity(
                bot, v_flow, r_frac=rf_actual, R_vessel=cp.r,
                gap=gap, t=t, cardiac_phase=0.0, mu_wall=0.30)
            
            # Dean flow correction
            if config.use_dean and cp.curvature > 0:
                v_dean = dean_secondary_velocity(V_CENTER, cp.curvature, rf)
                bot.theta += (v_dean / max(bot.r, 1e-9)) * config.dt
            
            bot.s += v_ax * config.dt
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
                bot.r = R_new - BOT_R - 0.1e-6  # touching wall, 0.1um gap            if bot.state == STATE_TRAVEL and stiffness > 3000:
                bot.state = STATE_TUMOR
            
            if bot.state == STATE_TUMOR:
                update_evidence(bot, stiffness, config.dt)
                
                # Try capillary entry when evidence exceeds threshold
                if bot.evidence >= EVIDENCE_THRESHOLD and cap_positions:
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
                    cap_opening_r = 75e-6  # 75um opening radius at artery wall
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
                    
                    if config.use_ai:
                        # PPO makes the steering decision
                        enter = ppo_decide_entry(
                            bot, local_stiff, bot.v if hasattr(bot,'v') else 170e-6,
                            cap_proximity, n_nearby, time_remaining, rng)
                    else:
                        # Physics-only: Murray's law + evidence
                        steer_factor = 1.0 + min(bot.evidence / EVIDENCE_THRESHOLD, 3.0) * 6.0
                        brownian_var = 1.0 + rng.gauss(0, 0.3)
                        entry_prob = min(0.7, flow_frac * steer_factor * brownian_var * 1000)
                        enter = rng.random() < entry_prob
                    
                    if not enter:
                        bot.evidence *= 0.9
                        continue
                    cap_idx = try_capillary_entry(
                        bot, cap_positions, cap_radii, rng)
                    if cap_idx is not None:
                        print(f"    → Entered capillary {cap_idx} at s={bot.s*1e3:.1f}mm (evidence={bot.evidence:.2f})")
            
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
                cap_speed = 3e-6 if is_in_tumor(bot.s, tumor) else 36e-6
                bot.cap_progress += cap_speed * config.dt
                cell_spacing = 3e-6  # 3um between cells (monolith line 281)
                
                # Check if bot reached a new cell
                cells_passed = int(bot.cap_progress / cell_spacing)
                if cells_passed > bot.n_contacts:
                    # New cell contact — bot has exited through fenestration
                    # into tumor interstitial space. Contact is with cells
                    # embedded in ECM, not inside the capillary tube.
                    bot.n_contacts = cells_passed
                    cell_type, cell_stiff, cell_r = cell_at_position(
                        bot.s, tumor, rng)
                    
                    # Fenestration exit model:
                    # Bot squeezes through gaps in tumor capillary endothelium
                    # (100nm - 2um fenestrations from defective angiogenesis)
                    # Tapered CAD front enables passage through nm-scale gaps
                    # Once in interstitial space, bot contacts cells in stiff ECM
                    
                    # Contact stress from DLC surface against cell in ECM
                    # ECM stiffness determines compression: tumor=12kPa, healthy=500Pa
                    # Bot propulsion force presses DLC asperities into cell
                    from forces import hertzian_contact_stress, dlc_amplified_stress
                    from constants import F_GRAD_0, DLC_AMPLIFICATION
                    
                    # Hertz contact: F_grad presses bot against cell
                    # overlap from force balance: F = (4/3)*E*sqrt(R)*overlap^(3/2)
                    from constants import E_DLC
                    R_eff = (BOT_R * cell_r) / (BOT_R + cell_r)
                    import math
                    # Use TISSUE stiffness, not cell stiffness
                    # Cell is embedded in ECM — can't move away
                    # Tumor ECM (12kPa) → high stress → kills
                    # Healthy ECM (500Pa) → low stress → survives
                    E_combined = tissue_stiffness(bot.s, tumor)
                    if E_combined > 0 and R_eff > 0:
                        overlap = (3*F_GRAD_0 / (4*E_combined*math.sqrt(R_eff)))**(2/3)
                    else:
                        overlap = 0
                    
                    if overlap > 0:
                        # Base Hertz stress: E_bot=DLC, E_cell=tissue stiffness
                        base_stress = hertzian_contact_stress(E_DLC, E_combined, BOT_R, cell_r, overlap)
                        # DLC nano-asperity amplification (7.5x, bounded 5-10x)
                        stress = dlc_amplified_stress(base_stress)
                        
                        # Every cell in interstitial space gets contacted
                        # (no contact_probability — bot is actively propelling through tissue)
                        cell_id = lysis_tracker.fatigue_field.get_or_create(cell_type)
                        contact_dt = cell_spacing / cap_speed
                        killed = lysis_tracker.fatigue_field.accumulate(
                            cell_id, stress, contact_dt)
                        
                        if killed:
                            event = LysisEvent(
                                time=t, position_s=bot.s,
                                cell_type=cell_type, stress_pa=stress,
                                cumulative_fatigue=lysis_tracker.fatigue_field.cells[cell_id].cumulative)
                            lysis_tracker.record_kill(event)
                            if cell_type == 'cancer':
                                bot.cancer_kills += 1
                            else:
                                bot.healthy_kills += 1
                            damp_field.add_signal(t, bot.s)
                
                # Decay fatigue on all tracked cells
                lysis_tracker.fatigue_field.decay_all()
            
            # Exit capillary after dwell time
            if bot.cap_dwell > 30.0:  # max 30s in capillary
                bot.state = STATE_TUMOR
                bot.in_cap = False
                bot.cap_idx = None
                bot.cap_progress = 0
                bot.cap_dwell = 0
                bot.n_contacts = 0
                bot.evidence = 0.0  # reset evidence — must re-detect tumor
        
        # Record trajectory
        if config.save_trajectory and step_i % config.trajectory_sample_rate == 0:
            bot.pos_3d = to_3d(bot.s, bot.r, bot.theta, centerline, in_cap=bot.in_cap)
            trajectory.append(bot.pos_3d.copy())
        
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
    
    # Setup tumor
    artery_length = centerline[-1].s
    tumor = TumorConfig(
        center_s=config.tumor_s_absolute  # absolute arc-length position from mesh_caps.json
    )
    
    # Real arteriole mouth positions from mesh extraction
    # Branches 31, 35, 29 at tumor cluster (Y=-62 to -55mm)
    cap_positions = [0.047, 0.047, 0.0517, 0.0517, 0.0517, 0.0517, 0.0557, 0.0557, 0.0661, 0.0661, 0.0661, 0.0661, 0.0797, 0.0797, 0.0797, 0.0797, 0.0968, 0.0968, 0.0968, 0.0968, 0.1158, 0.1158, 0.1158, 0.1158, 0.1258, 0.1258, 0.1258, 0.1258, 0.149, 0.149, 0.1496, 0.1496, 0.1646, 0.1646, 0.1646, 0.1646, 0.1793, 0.1793, 0.1793, 0.1793, 0.192, 0.192, 0.192, 0.192]  # 44 arteriole mouths from mesh
    cap_radii = [0.00039, 0.00186, 0.00171, 0.00029, 0.00044, 0.00044, 0.00171, 0.00049, 0.00058, 0.00087, 0.00194, 0.00087, 0.00026, 0.0002, 0.00212, 0.00026, 0.00028, 0.00151, 0.00043, 0.00043, 0.00022, 0.00035, 0.00022, 0.00035, 0.00083, 0.00083, 0.00043, 0.00193, 0.00061, 0.00061, 0.00031, 0.00129, 0.00029, 0.00047, 0.00154, 0.00047, 0.0003, 0.0012, 0.00034, 0.00034, 0.00087, 0.00087, 0.00048, 0.00105]  # arteriole radii from mesh
    cap_is_tumor = [False, True, True, False, False, False, True, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False, False]  # True = tumor-feeding arteriole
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
        result = run_hero_trial(config, centerline, tumor, hero_seed, cap_positions, cap_radii)
        s = result.summary()
        print(f"kills={s['cancer_kills']}c/{s['healthy_kills']}h, "
              f"state={s['final_state']}, "
              f"{s['wall_clock_s']:.1f}s")
        results.append(result)
    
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
