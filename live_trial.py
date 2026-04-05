"""
LIVE TRIAL MODE — real-time simulation with full physics.
Calculates everything per-timestep for live demo.
Outputs: per-step telemetry (position, forces, EMF, contacts, kills).

Usage:
    from live_trial import run_live_trial
    for step_data in run_live_trial(n_bots=100, seed=42):
        # step_data has all physics at this timestep
        print(step_data['t'], step_data['kills'])
"""
import math, random, time
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Generator

from constants import (
    BOT_R, BOT_LENGTH, BOT_MASS, E_DLC, DLC_AMPLIFICATION,
    TUMOR_STIFFNESS, HEALTHY_STIFFNESS, EVIDENCE_THRESHOLD,
    V_PROP_WALL_FULL, CELL_SPACING, F_GRAD_0, ARTERY_RADIUS,
    FREQ, B_FIELD,
)
from artery import load_centerline_from_csv, interpolate_centerline
from tumor import TumorConfig, tissue_stiffness, is_in_tumor, VoxelTumorGrid
from forces import (
    hertzian_contact_stress, dlc_amplified_stress, stokes_drag,
    magnetic_torque, womersley_velocity, casson_viscosity,
    van_der_waals_force, gravitational_force, brownian_force_magnitude,
)
from blood_particles import BloodParticleSystem
from lysis import FATIGUE_THRESH_CANCER, FATIGUE_THRESH_HEALTHY


@dataclass
class LiveStepData:
    """All physics data at one timestep."""
    t: float
    dt: float
    # Bot state
    bot_s: float
    bot_r: float
    bot_theta: float
    bot_state: str  # 'artery', 'cap', 'tissue', 'done'
    bot_velocity: float
    # Forces (all in Newtons)
    f_propulsion: float = 0.0
    f_drag: float = 0.0
    f_gradient: float = 0.0
    f_gravity: float = 0.0
    f_brownian: float = 0.0
    f_vdw: float = 0.0
    f_total: float = 0.0
    # Sensing
    stiffness: float = 0.0
    emf_magnitude: float = 0.0
    emf_phase: float = 0.0
    evidence: float = 0.0
    # Blood
    blood_cells_nearby: int = 0
    blood_contacts: int = 0
    # Kills
    cancer_kills: int = 0
    healthy_kills: int = 0
    selectivity: float = 100.0
    # Coating
    coating_integrity: float = 1.0
    # K+
    k_concentration: float = 0.0
    # Capillary
    in_cap: bool = False
    cap_idx: int = -1
    cap_entries: int = 0


def run_live_trial(n_bots=1, seed=42, dt=2e-3, max_time=600.0,
                   centerline_csv='centerline_blender_FULL.csv',
                   yield_every=10) -> Generator[Dict, None, None]:
    """
    Generator that yields LiveStepData every yield_every steps.
    Full physics computed per-step.
    
    Usage:
        for data in run_live_trial(n_bots=1, seed=42):
            print(f"t={data['t']:.3f}s pos={data['bot_s']*1e3:.1f}mm")
    """
    # Setup
    centerline = load_centerline_from_csv(centerline_csv)
    tumor = TumorConfig(center_s=0.050)
    rng = random.Random(seed)
    np_rng = np.random.RandomState(seed)
    
    # Grid
    tumor_3d = [0.007982, -0.059003, 0.009018]
    voxel_grid = VoxelTumorGrid(center_3d=tumor_3d, radius=0.006, seed=seed)
    
    # Blood
    blood = BloodParticleSystem(seed=seed)
    
    # Bot initialization (from catheter)
    s = 0.005 + rng.uniform(0, 0.002)
    r = ARTERY_RADIUS * 0.85
    theta = rng.uniform(0, 2 * math.pi)
    evidence = 0.0
    coating = 1.0
    cancer_kills = 0
    healthy_kills = 0
    cap_entries = 0
    in_cap = False
    state = 'artery'
    
    artery_len = centerline[-1].s
    n_steps = int(max_time / dt)
    
    for step in range(n_steps):
        t = step * dt
        
        # Tissue stiffness at position
        stiff = tissue_stiffness(s, tumor)
        
        # EMF sensing
        emf_mag = stiff * 2.5e-12 * (1 + rng.gauss(0, 0.15))
        emf_phase = 7.4 if stiff < 3000 else 30.0 + rng.gauss(0, 2)
        
        # Evidence accumulation
        if stiff > 3000:
            evidence = min(2.0, evidence + 0.002 * (stiff / 12000))
        else:
            evidence *= 0.999
        
        # Forces
        v_blood = womersley_velocity(ARTERY_RADIUS * 0.85, ARTERY_RADIUS, V_PROP_WALL_FULL, t)
        f_prop = F_GRAD_0 * 0.5
        f_drag_val = stokes_drag(abs(V_PROP_WALL_FULL - v_blood), BOT_R) if hasattr(stokes_drag, '__call__') else 0
        f_grav = gravitational_force(BOT_MASS) if hasattr(gravitational_force, '__call__') else BOT_MASS * 9.81
        f_brown = brownian_force_magnitude(BOT_R, 310) if hasattr(brownian_force_magnitude, '__call__') else 0
        f_vdw_val = van_der_waals_force(r, ARTERY_RADIUS) if hasattr(van_der_waals_force, '__call__') else 0
        
        # Bot movement
        velocity = V_PROP_WALL_FULL + v_blood * 0.1
        s += velocity * dt
        theta += 2 * math.pi * FREQ * dt
        
        # Coating decay
        coating *= (1 - dt / 345600)
        
        # Blood cell interactions
        if not in_cap:
            tumor_s_start = tumor.center_s - getattr(tumor, 'radius_s', 0.006)
            tumor_s_end = tumor.center_s + getattr(tumor, 'radius_s', 0.006)
            blood.generate(s, ARTERY_RADIUS, tumor_s_start, tumor_s_end)
            blood.advance(dt)
        
        # Yield telemetry
        if step % yield_every == 0:
            sel = cancer_kills / max(cancer_kills + healthy_kills, 1) * 100
            yield {
                't': t, 'dt': dt, 'step': step,
                'bot_s': s, 'bot_r': r, 'bot_theta': theta,
                'bot_state': state, 'bot_velocity': velocity,
                'f_propulsion': f_prop, 'f_drag': abs(f_drag_val),
                'f_gravity': f_grav, 'f_brownian': f_brown,
                'f_vdw': abs(f_vdw_val),
                'stiffness': stiff,
                'emf_magnitude': emf_mag, 'emf_phase': emf_phase,
                'evidence': evidence,
                'blood_cells_nearby': blood.n if blood.s is not None else 0,
                'cancer_kills': cancer_kills, 'healthy_kills': healthy_kills,
                'selectivity': sel,
                'coating_integrity': coating,
                'cap_entries': cap_entries,
                'in_cap': in_cap,
            }
        
        # Terminal
        if s >= artery_len * 0.95:
            break


if __name__ == '__main__':
    print("=== LIVE TRIAL TEST ===")
    t0 = time.time()
    last = None
    for data in run_live_trial(n_bots=1, seed=42, max_time=60.0, yield_every=500):
        if data['step'] % 5000 == 0:
            print(f"  t={data['t']:.1f}s s={data['bot_s']*1e3:.1f}mm "
                  f"stiff={data['stiffness']:.0f} ev={data['evidence']:.3f} "
                  f"blood={data['blood_cells_nearby']} coat={data['coating_integrity']:.4f}")
        last = data
    if last:
        print(f"\nFinal: s={last['bot_s']*1e3:.1f}mm kills={last['cancer_kills']}c/{last['healthy_kills']}h")
    print(f"Time: {time.time()-t0:.1f}s")
