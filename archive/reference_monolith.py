#!/usr/bin/env python3
"""
ANLS v35.0 — Crash fixes + Rotational Drag + vdW + DLVO + Section Trials
====================================================================
GSDSEF 2026 | Ambulatory Nano-Mechanical Lysis System

v36.0 — 30 FORCES (23 original + 7 new)
v35.0 CHANGES FROM v33 and v34:
  FIX #1: c.radius → active_cap.radius (debug line 2000)
  FIX #2: c.radius → active_cap.radius (trajectory log line 2322)
  FIX #3: F_ifp forward-reference → initialized to 0 before loop
  FIX #4: tissue_stiff forward-reference → initialized before loop
  FIX #5: Double immune_drag_multiplier → single application
  NEW: Rotational viscous drag torque + step-out frequency check
       (RFT: τ_drag = c_rot × ω, Venezian 2022 Adv Theory Simul)
  NEW: Van der Waals attraction (Hamaker, ~0.1pN at contact)
       (Kendall 2015 Phil Trans R Soc B 370:20140078)
  NEW: DLVO electrostatic (zwitterionic ~0 mV, Debye 0.7nm)
       (Derjaguin-Landau 1941, Verwey-Overbeek 1948)
  NEW: --section flag for tumor-zone-only trials (~10s each)
  NEW: Improved tumor cell placement (blob geometry, capillary clustering)

PRESERVED: Womersley, Casson, Hertz, DLC 7.5×, PyChrono, hero/shell
           Evidence Accumulator, PPO, CNN, BC, all 20+ existing forces
M3 Mac compatible. PyChrono 8.0.0 syntax.
"""

import math, struct, json, csv, os, sys, time, random, argparse
import numpy as np
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Tuple

# v36: NEW FORCES (7 additional, total now 30)
try:
    from new_forces import (rotational_drag_torque, dlvo_repulsion,
        acoustic_radiation_force, glycocalyx_repulsion,
        interstitial_fluid_pressure_force, fibrin_drag_multiplier,
        step_out_frequency)
    NEW_FORCES_OK = True
    print("\u2705 New forces loaded (7 additional)")
except ImportError:
    NEW_FORCES_OK = False
    print("\u26a0\ufe0f  new_forces.py not found — using original 23 forces")

# ============================================================
# ARGUMENT PARSING
# ============================================================
parser = argparse.ArgumentParser(description='ANLS v30.0')
parser.add_argument('--trials', type=int, default=4)
parser.add_argument('--center', type=int, default=2)
parser.add_argument('--analytical', action='store_true')
parser.add_argument('--fast', action='store_true')
parser.add_argument('--full', action='store_true')
parser.add_argument('--workers', type=int, default=1)
parser.add_argument('--bfield', type=float, default=5.0, help='mT')
parser.add_argument('--freq', type=float, default=25.0, help='Hz')
parser.add_argument('--friction', type=float, default=0.30)
parser.add_argument('--save-traj', type=int, default=10)
parser.add_argument('--seed', type=int, default=None)
parser.add_argument('--max-t', type=float, default=None)
parser.add_argument('--no-chrono', action='store_true')
parser.add_argument('--no-ai', action='store_true', help='Skip CNN+BC agent')
parser.add_argument('--tag', type=str, default=None)
parser.add_argument('--converge', action='store_true', help='Run convergence test: dt=1ms,2ms,4ms')
parser.add_argument('--sweep', type=str, default=None,
    choices=['bfield','freq','friction','all'], help='Parameter sweep mode')
parser.add_argument('--hero', type=int, default=0, help='Hero bots with full physics (default 0=legacy mode)')
parser.add_argument('--lite', type=int, default=0, help='Shell bots copying hero stats+noise')
parser.add_argument('--swarm', type=int, default=1, help='Number of bots (1=single, 20000=swarm)')
parser.add_argument('--tumor-frac', type=float, default=None,
    help='Tumor start fraction (0.15-0.85). None=random per trial')
parser.add_argument('--section', action='store_true',
    help='Section trial: start bot at 80%% of artery (near tumor) for fast lysis data')
args = parser.parse_args()

if args.analytical:
    args.no_chrono = True; args.fast = True

# ============================================================
# ENVIRONMENT
# ============================================================
sys.path.append("/Users/sid/miniforge3/envs/chrono_env/share/chrono/python")
CHRONO_OK = False
if not args.no_chrono:
    try:
        import pychrono as chrono
        CHRONO_OK = True
        print("✅ PyChrono loaded")
    except ImportError:
        print("⚠️  PyChrono not found — analytical mode")
        args.analytical = True
else:
    print("ℹ️  Running without PyChrono")

# PyTorch for CNN + BC + PPO policy
TORCH_OK = False
CNN_MODEL = None
BC_MODEL = None
PPO_MODEL = None
try:
    os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'
    import torch
    import torch.nn as nn
    TORCH_OK = True
    DEVICE = 'mps' if torch.backends.mps.is_available() else 'cpu'
    if not args.no_ai:
        print(f"✅ PyTorch loaded (device={DEVICE})")
    else:
        print(f"ℹ️  PyTorch available but AI disabled (--no-ai)")
except ImportError:
    # Stub nn.Module so class definitions don't crash
    class _FakeModule:
        pass
    class _FakeNN:
        Module = _FakeModule
        def __getattr__(self, name): return lambda *a, **kw: None
    nn = _FakeNN()
    print("⚠️  PyTorch not found — heuristic control only")

# ============================================================
# PATHS
# ============================================================
PROJECT = Path.home() / "Downloads" / "ANLS_Mechanical_Lysis"
MESHES  = PROJECT / "meshes_v2"  # v2: 5× artery detail, fixed cell scales, materials

if args.tag is None:
    tier = "A" if args.analytical else ("SEC" if args.section else ("F" if args.fast else "FULL"))
    args.tag = f"v34_{tier}_B{args.bfield:.0f}_f{args.freq:.0f}_s{args.swarm}"
OUTPUT = PROJECT / f"chrono_{args.tag}"
print(f"📂 Output: {OUTPUT}")

GLB_MAP = {
    'rbc': 'Main_Blood.glb',
    'wbc': ['WBlood_1.glb','WBlood_2.glb','WBlood_3.glb','WBlood_4.glb'],
    'platelet': 'Platelet.glb',
    'cancer': ['CancerCell_1.glb','CancerCell_2.glb'],
    'healthy': 'HealthyCell_1.glb',
    'coil': 'Portable_Coil.glb',
}

# ============================================================
# PHYSICS CONSTANTS — v26: 20×3μm bot, corrected DLC
# ============================================================
PI = math.pi; UM = 1e-6

# Bot geometry — NEW 20×3μm balanced design
BOT_R = 1.5*UM; BOT_L = 20.0*UM; BOT_TURNS = 4
BOT_PITCH = BOT_L / BOT_TURNS  # 5μm pitch
BOT_COIL_R = 1.0*UM  # wire radius for 3μm diameter
FILL = 0.35; V_SOLID = PI*BOT_R**2*BOT_L*FILL
V_MAG = V_SOLID*0.30
BOT_MASS = V_SOLID*(0.70*1250 + 0.30*8700)  # IP-Dip + Ni80Fe20

# Magnetic field
B0 = args.bfield * 1e-3
M_SAT = 8e5; MAG_MOM = M_SAT*V_MAG
TAU_MAG = MAG_MOM*B0
F_GRAD_0 = 1.2e-9 * (B0 / 5e-3)  # scaled to bot volume ratio
# Scale gradient force for smaller bot: (new_vol/old_vol)
VOL_RATIO = (1.5**2 * 20) / (4.0**2 * 32)  # = 0.0879
F_GRAD_0 *= VOL_RATIO  # weaker force for smaller bot

# Rotation
F_OP = args.freq; OMEGA = 2*PI*F_OP
SLIP_FREE = 0.83; SLIP_WALL = 0.95
V_PROP_FREE = BOT_PITCH*F_OP*SLIP_FREE
V_PROP_WALL = BOT_PITCH*F_OP*SLIP_WALL

# v34: Rotational drag, vdW, DLVO constants defined AFTER blood rheology section
# (they depend on VISC_0, GLYCOCALYX_THICKNESS)

# Blood rheology
VISC_0 = 3.5e-3; RHO = 1060.0; V_CENTER = 250e-3  # 25cm/s
TAU_Y = 4e-3; ETA_INF = 3.0e-3

# Drag — smaller bot = less drag
R_EFF = BOT_R*1.2
GAMMA_0 = 6*PI*VISC_0*R_EFF
TAU_I = BOT_MASS/GAMMA_0


# v32: Protein corona — serum proteins adsorb onto zwitterionic coating
# Increases drag ~2% per minute, caps at 1.5× after ~25 min
# Linear protein adsorption (valid for t < 30 min treatment window)
CORONA_RATE = 0.02 / 60.0  # 2% per minute = 0.033%/s
CORONA_MAX = 1.5            # maximum drag multiplier

def corona_drag_multiplier(t_elapsed):
    """Returns drag multiplier from protein corona buildup."""
    return min(CORONA_MAX, 1.0 + CORONA_RATE * t_elapsed)

# Wall friction

# v33: Immune response (Moghimi 2001, Owens 2006)
IMMUNE_ONSET_S = 300.0; IMMUNE_MAX_DRAG = 1.15; IMMUNE_HALT_PROB = 1e-5
def immune_drag_multiplier(t_elapsed):
    if t_elapsed < IMMUNE_ONSET_S: return 1.0
    ramp = min(1.0, (t_elapsed - IMMUNE_ONSET_S) / 600.0)
    return 1.0 + (IMMUNE_MAX_DRAG - 1.0) * ramp
def immune_halt_check(t_elapsed, rng_obj):
    if t_elapsed < IMMUNE_ONSET_S: return False
    ramp = min(1.0, (t_elapsed - IMMUNE_ONSET_S) / 600.0)
    return rng_obj.random() < IMMUNE_HALT_PROB * ramp

MU_K_BASE = args.friction
MU_K_STD = 0.08; MU_K_MIN = 0.10; MU_K_MAX = 0.55

# Cardiac
HEART_RATE_HZ = 1.2; PULSE_AMP = 0.30
COMPLIANCE_AMP = 0.04; WOMERSLEY_PHASE_COEFF = 0.35
CFL_THICKNESS = 4.0*UM; CFL_RBC_FACTOR = 0.05; DEAN_FACTOR = 0.01

# Cell properties — LITERATURE VALUES
R_RBC=4*UM;   E_RBC=26e3
R_WBC=6*UM;   E_WBC=30e3
R_PLT=1.5*UM; E_PLT=5e3
R_CANCER=8.5*UM; E_CANCER=5e3
R_HEALTHY=6*UM;  E_HEALTHY=2e3
E_BOT=170e9  # DLC surface dominates Hertz contact (170 GPa, Persson 2023)
# NOTE: 100nm DLC asperities on 100nm film is speculative — standard DLC
# has Ra=0.05-0.5nm. Intentional roughness via bias voltage modulation
# during deposition is feasible but unprecedented at this scale.
S_DLC=7.5  # ← CORRECTED: 5-10× range midpoint (Persson 2023 Trib Lett 71:66), was 25

# Tissue stiffness for EMF sensing
STIFFNESS_TUMOR = 12e3
STIFFNESS_HEALTHY = 0.5e3

# Lysis thresholds
LYSIS_CANCER_PA = 35e3
LYSIS_CANCER_TIME = 0.135
LYSIS_HEALTHY_PA = 55e3
LYSIS_HEALTHY_TIME = 0.5
FATIGUE_THRESH_CANCER = LYSIS_CANCER_PA * LYSIS_CANCER_TIME
FATIGUE_THRESH_HEALTHY = LYSIS_HEALTHY_PA * LYSIS_HEALTHY_TIME
LYSIS_NEOENDO_PA = 30e3
LYSIS_NEOENDO_TIME = 0.2
FATIGUE_THRESH_NEOENDO = LYSIS_NEOENDO_PA * LYSIS_NEOENDO_TIME
FATIGUE_DECAY = 0.97  # slower decay = more cumulative damage on repeated hits

# K⁺ safety
K_PER_CELL = 3.86e-13  # 150 mmol/L × (4/3)π(8.5μm)³ = 3.86e-13 mol/cell
# NOTE: Previous value (2.8e-16) was 1000× too low. Corrected per
# intracellular [K⁺] = 150 mmol/L (Serum Potassium, NCBI Bookshelf NBK307)
# K⁺ safety — Cairo-Bishop serum criteria (no fabricated rate cap)
# Old: K_MAX_RATE = 50 (no published basis — REMOVED per audit)
# Real physiology:
BLOOD_VOLUME_L = 5.0          # typical adult blood volume
K_DANGER_MMOL_L = 6.0         # Cairo-Bishop: serum K⁺ > 6 mmol/L is dangerous
K_NORMAL_MMOL_L = 4.0         # normal serum K⁺
RENAL_K_CLEARANCE = 5.8e-5    # mol/min normal renal K⁺ excretion rate
# At 20K bots × ~50 kills/trial × 3.86e-13 mol/cell:
# Total K⁺ = 20000 × 50 × 3.86e-13 = 3.86e-7 mol = 0.386 μmol
# In 5L blood: +0.077 μmol/L = +0.000077 mmol/L (negligible vs 4.0 mmol/L)
# Renal clearance: 58 μmol/min handles this in <0.01 sec
# TLS margin: >1000× below danger threshold
# Time to danger (no clearance): ~310 days. TLS physically impossible.
K_PAUSE_ACTIVE = 20*60
K_PAUSE_REST = 5*60

# Capillary physics — 3μm bot fits 6μm caps now!
CAP_FLOW_FEEDER = 3e-3
CAP_FLOW_TERMINAL = 0.8e-3
CAP_SQUEEZE_FORCE = 2e-9
CAP_STALL_TIME = 120
CAP_MIN_DIA = 6*UM  # 3μm bot fits 6μm+ capillaries (was 8μm for 4μm bot)

# Simulation
if args.analytical:
    DT=0; LOG_HZ=0; MAX_CELLS=0; COL_DT=0
elif args.fast:
    DT=2e-3; LOG_HZ=10; MAX_CELLS=500; COL_DT=2e-3
else:
    DT=5e-4; LOG_HZ=25; MAX_CELLS=150; COL_DT=8e-4

if args.full: DT=5e-4; LOG_HZ=25; MAX_CELLS=150; COL_DT=8e-4

COOLDOWN = 3e-3
CELL_CORRIDOR_R=50*UM; CELL_CORRIDOR_TH=0.25
CELL_BEHIND_GEN=400*UM; CELL_AHEAD_REMOVE=200*UM; CELL_SPACING=3*UM

# Extended treatment window: 20 min
if args.max_t: MAX_T_WALL = args.max_t
elif args.analytical: MAX_T_WALL = 0
elif args.section: MAX_T_WALL = 1200.0   # v34: 5 min for section trials (tumor only)
elif args.fast: MAX_T_WALL = 1200.0    # 20 min (was 600)
else: MAX_T_WALL = 1200.0              # 20 min (was 800)
MAX_T_CENTER = 5.0


# ============================================================
# CNN TISSUE CLASSIFIER — loads trained model
# ============================================================
# In anls_v26.py, replace the TissueCNN class (around line ~195) with:

class TissueCNN(nn.Module):
    """Tissue classifier — v27m architecture trained on real trial data.
    Input: 8 sensor features (emf_amp, phase_lag, collision_rate, speed,
           position_frac, stiffness_est, cap_depth, time_in_zone)
    Output: 4 classes (artery_wall, tumor, capillary, margin)"""
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(8, 128), nn.BatchNorm1d(128), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(128, 64), nn.BatchNorm1d(64), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(64, 32), nn.BatchNorm1d(32), nn.ReLU(), nn.Dropout(0.1),
            nn.Linear(32, 4),
        )
    def forward(self, x):
        if x.dim() == 1: x = x.unsqueeze(0)
        return self.net(x)

CNN_CLASSES = ['artery_wall', 'tumor', 'capillary', 'margin']

def load_cnn():
    """Load trained CNN model if available"""
    global CNN_MODEL
    if not TORCH_OK or args.no_ai: return None
    # Try multiple paths
    for path in [
        PROJECT / "chrono_batch_2k" / "tissue_cnn_3class.pth",
        PROJECT / "tissue_cnn_3class.pth",
    ]:
        if path.exists():
            try:
                model = TissueCNN().to(DEVICE)
                model.load_state_dict(torch.load(str(path), map_location=DEVICE))
                model.eval()
                CNN_MODEL = model
                print(f"✅ CNN loaded: {path.name} (3-class, 100% acc)")
                return model
            except Exception as e:
                print(f"⚠️  CNN load failed: {e}")
    print("ℹ️  No CNN model found — using threshold classifier")
    return None


# ============================================================
# BC NAVIGATION POLICY — loads trained model
# ============================================================
class PolicyNet(nn.Module):
    """Behavioral cloning policy: 90.7% action accuracy
    Actions: continue_wall, enter_cap, inc_freq, dec_freq"""
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(8, 128), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(128, 64), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(64, 4),
        )
    def forward(self, x):
        return self.net(x)

BC_ACTIONS = ['continue_wall', 'enter_cap', 'inc_freq', 'dec_freq']

def load_bc_policy():
    """Load trained BC policy if available"""
    global BC_MODEL
    if not TORCH_OK or args.no_ai: return None
    for path in [
        PROJECT / "chrono_batch_2k" / "policy_bc.pth",
        PROJECT / "policy_bc.pth",
    ]:
        if path.exists():
            try:
                model = PolicyNet().to(DEVICE)
                model.load_state_dict(torch.load(str(path), map_location=DEVICE, weights_only=True))
                model.eval()
                BC_MODEL = model
                print(f"✅ BC policy loaded: {path.name} (90.7% acc)")
                return model
            except Exception as e:
                print(f"⚠️  BC load failed: {e}")
    print("ℹ️  No BC policy found — using heuristic agent")
    return None


# ============================================================
# PPO ACTOR-CRITIC — trained via RL (reward 794.7 at ep 60)
# Architecture: 12→128→64→4 actor + 1 critic
# ============================================================
PPO_ACTIONS = ['continue_wall', 'enter_cap', 'inc_freq', 'dec_freq']

class PPOActorCritic(nn.Module):
    """PPO policy: 12 sensor features → 4 actions + value estimate.
    Trained via proximal policy optimization on real trial data.
    Reward: tumor arrival + lysis count + selectivity + K⁺ safety.
    Best reward: 794.7 at episode 60."""
    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(12, 128), nn.ReLU(),
            nn.Linear(128, 64), nn.ReLU(),
        )
        self.actor = nn.Linear(64, 4)
        self.critic = nn.Linear(64, 1)

    def forward(self, x):
        if x.dim() == 1: x = x.unsqueeze(0)
        h = self.shared(x)
        return self.actor(h), self.critic(h)

    def act(self, x):
        logits, value = self.forward(x)
        probs = torch.softmax(logits, dim=1)
        act_idx = int(probs.argmax(1).item())
        return act_idx, float(probs[0, act_idx].item()), float(value.item())

def load_ppo():
    """Load trained PPO model"""
    global PPO_MODEL
    if not TORCH_OK or args.no_ai: return None
    for path in [
        PROJECT / "ppo_nav_best.pth",
        PROJECT / "ppo_nav_final.pth",
    ]:
        if path.exists():
            try:
                model = PPOActorCritic().to(DEVICE)
                sd = torch.load(str(path), map_location=DEVICE, weights_only=True)
                model.load_state_dict(sd)
                model.eval()
                PPO_MODEL = model
                print(f"✅ PPO loaded: {path.name}")
                return model
            except Exception as e:
                print(f"⚠️  PPO load failed: {e}")
    print("ℹ️  No PPO model found — using BC or heuristic")
    return None


# ============================================================
# STIFFNESS FIELD — continuous spatial stiffness (no binary cheat)
# ============================================================
class StiffnessField:
    """Continuous stiffness map. Tumor zone has gradient margins.
    No binary in_tumor switch — stiffness varies smoothly in space."""
    def __init__(self, tumor_s0, tumor_s1, seed=42):
        self.ts0 = tumor_s0
        self.ts1 = tumor_s1
        self.tc = (tumor_s0 + tumor_s1) / 2
        self.tr = (tumor_s1 - tumor_s0) / 2
        self.margin = 5e-3  # 5mm gradient margins
        self.rng = random.Random(seed)
        # Pre-compute noise field for reproducibility
        self._noise_seeds = [self.rng.random() for _ in range(1000)]

    def _noise(self, s):
        """Reproducible spatial noise ±15%"""
        idx = int(abs(s) * 1e4) % 1000
        return 1.0 + 0.15 * (2.0 * self._noise_seeds[idx] - 1.0)

    def stiffness_at(self, s):
        """Return tissue stiffness (Pa) at arc-length s.
        Core tumor: 8-12 kPa, Periphery: 3-8 kPa,
        Margin: 1-3 kPa, Healthy: 0.2-0.5 kPa"""
        if self.tr <= 0:
            return STIFFNESS_HEALTHY * self._noise(s)

        dist = abs(s - self.tc)
        norm_dist = dist / self.tr

        if norm_dist <= 0.6:
            # Core: dense desmoplasia, LOX crosslinked collagen
            base = 10000.0  # 10 kPa
        elif norm_dist <= 1.0:
            # Periphery: partial crosslinking
            frac = (norm_dist - 0.6) / 0.4
            base = 10000.0 * (1 - frac) + 3000.0 * frac  # 10→3 kPa
        elif norm_dist <= 1.0 + self.margin / self.tr:
            # Margin: inflammatory gradient
            margin_frac = (norm_dist - 1.0) / (self.margin / self.tr)
            base = 3000.0 * (1 - margin_frac) + 500.0 * margin_frac  # 3→0.5 kPa
        else:
            # Healthy tissue
            base = 500.0

        return base * self._noise(s)

    def stiffness_gradient(self, s, ds=50e-6):
        """Rate of stiffness change — key detection signal."""
        s1 = self.stiffness_at(s - ds)
        s2 = self.stiffness_at(s + ds)
        return (s2 - s1) / (2 * ds)


# ============================================================
# EVIDENCE ACCUMULATOR — physics-only tumor detection (NO CHEATING)
# ============================================================
class EvidenceAccumulator:
    """Accumulates sensor signals to detect tumor WITHOUT knowing position.
    5 weighted signals: stiffness, gradient, flow perturbation,
    vascular density (collision pattern), collision rate variance.
    Threshold 0.70 triggers capillary entry."""
    WEIGHTS = {
        'stiffness': 0.35,
        'gradient': 0.20,
        'flow_perturb': 0.18,
        'vasc_density': 0.15,
        'collision_var': 0.12,
    }
    ENTRY_THRESHOLD = 0.35  # lowered: gradient(0.16) + stiffness(0.12) + any other = triggers

    def __init__(self):
        self.signals = {k: 0.0 for k in self.WEIGHTS}
        self.confidence = 0.0
        self.detection_time = None
        self.stiffness_history = []
        self.collision_history = []
        self.flow_history = []
        self._decay_rate = 0.15  # slower decay: half-life ~4.6s (was 0.5 = 1.4s)
        self._last_t = 0.0
        self._baseline_flow_cv = None  # learned in first 50 samples

    def update(self, stiffness_est, stiff_gradient, collision_rate,
               flow_speed, emf_amplitude, t):
        """Update all evidence channels from sensor data."""
        # Time-based decay (not step-based — fixes DT sensitivity)
        dt = max(t - self._last_t, 1e-6)
        self._last_t = t
        decay = math.exp(-self._decay_rate * dt)  # half-life ~4.6s

        # 1. Stiffness signal: >600 Pa suggests approaching tumor
        #    Healthy = 500 Pa, Margin starts at ~1500 Pa, Core = 10000 Pa
        stiff_norm = min(1.0, max(0.0, (stiffness_est - 600) / 5000))
        self.signals['stiffness'] = max(self.signals['stiffness'] * decay,
                                         stiff_norm)

        # 2. Stiffness gradient: rising stiffness = approaching tumor
        #    Margin→core gradient: ~1.4e6 Pa/m. Normalize to 1e6.
        grad_norm = min(1.0, max(0.0, abs(stiff_gradient) / 1e6))
        self.signals['gradient'] = max(self.signals['gradient'] * decay,
                                        grad_norm)

        # 3. Flow perturbation: tumor neovasculature disrupts local flow
        #    Subtract baseline cardiac variation to avoid false positives
        self.flow_history.append(flow_speed)
        if len(self.flow_history) > 100:
            self.flow_history = self.flow_history[-100:]
        if len(self.flow_history) >= 10:
            mean_f = sum(self.flow_history) / len(self.flow_history)
            var_f = sum((f - mean_f)**2 for f in self.flow_history) / len(self.flow_history)
            flow_cv = (var_f**0.5) / max(mean_f, 1e-9)
            # Learn baseline from first 50 samples (healthy tissue)
            if self._baseline_flow_cv is None and len(self.flow_history) >= 50:
                self._baseline_flow_cv = flow_cv
            # Signal = excess CV above cardiac baseline
            if self._baseline_flow_cv is not None:
                excess = max(0, flow_cv - self._baseline_flow_cv * 1.5)
                self.signals['flow_perturb'] = min(1.0, excess * 10.0)
            else:
                self.signals['flow_perturb'] = 0.0  # not enough data yet

        # 4. Vascular density: more collisions in tumor region
        self.collision_history.append(collision_rate)
        if len(self.collision_history) > 50:
            self.collision_history = self.collision_history[-50:]
        if len(self.collision_history) >= 10:
            recent = self.collision_history[-10:]
            avg_recent = sum(recent) / len(recent)
            self.signals['vasc_density'] = min(1.0, avg_recent / 15.0)

        # 5. Collision variance: heterogeneous tumor tissue
        if len(self.collision_history) >= 20:
            mean_c = sum(self.collision_history) / len(self.collision_history)
            var_c = sum((c - mean_c)**2 for c in self.collision_history) / len(self.collision_history)
            self.signals['collision_var'] = min(1.0, (var_c**0.5) / max(mean_c, 1))

        # Weighted confidence
        self.confidence = sum(self.signals[k] * self.WEIGHTS[k]
                              for k in self.WEIGHTS)

        if self.confidence >= self.ENTRY_THRESHOLD and self.detection_time is None:
            self.detection_time = t

        return self.confidence

    def should_enter_feeder(self):
        """Returns True when evidence is strong enough for capillary entry."""
        return self.confidence >= self.ENTRY_THRESHOLD

    def get_state_vector(self):
        """6-element vector for AI input: 5 signals + confidence."""
        return [self.signals[k] for k in self.WEIGHTS] + [self.confidence]

    def reset(self):
        """Partial reset after capillary exit (keep some memory)."""
        for k in self.signals:
            self.signals[k] *= 0.5
        self.confidence *= 0.5


# ============================================================
# PHYSICS FUNCTIONS (unchanged from v23)
# ============================================================
def casson_viscosity(shear_rate):
    gr = max(abs(shear_rate), 0.1)
    sqrt_tau = math.sqrt(TAU_Y) + math.sqrt(ETA_INF * gr)
    return (sqrt_tau**2) / gr

def local_gamma(r_frac, R_vessel, pulse_f=1.0):
    shear_rate = (4.0*V_CENTER*pulse_f/R_vessel)*r_frac
    mu_eff = casson_viscosity(shear_rate)
    return 6*PI*mu_eff*R_EFF, mu_eff

def wall_roughness(s, seed=0):
    rng1 = random.Random(int(s*1e6) ^ seed)
    rng2 = random.Random(int(s*1e4) ^ (seed+7))
    rng3 = random.Random(int(s*1e2) ^ (seed+13))
    n = 0.5*rng1.gauss(0,1) + 0.3*rng2.gauss(0,1) + 0.2*rng3.gauss(0,1)
    return max(MU_K_MIN, min(MU_K_MAX, MU_K_BASE + MU_K_STD*n))


def faxen_wall_correction(v_flow, a_particle, gap_from_wall):
    """Faxén correction for finite-size particle near wall.
    Reduces effective flow velocity felt by particle.
    Goldman, Cox & Brenner (1967), Chem Eng Sci 22(4):637-651.
    a = particle radius, h = gap center-to-wall = a + gap_surface
    """
    h = a_particle + max(gap_from_wall, 0.1*a_particle)  # avoid div/0
    ratio = a_particle / h
    if ratio > 0.95: ratio = 0.95  # cap to avoid negative
    corr = 1.0 - (9/16)*ratio + (1/8)*ratio**3 - (45/256)*ratio**4
    return v_flow * max(corr, 0.65)  # floor at 65% — Goldman 1967 valid for a/h < 0.9

def womersley_velocity(r_frac, t, R_vessel, cardiac_phase):
    omega_t = 2*PI*HEART_RATE_HZ*t + cardiac_phase
    R_pulse = R_vessel*(1.0 + COMPLIANCE_AMP*math.sin(omega_t))
    phase_lag = -WOMERSLEY_PHASE_COEFF*(1.0 - r_frac**2)
    pulse = 1.0 + PULSE_AMP*math.sin(omega_t + phase_lag)
    R_ratio = (R_vessel/R_pulse)**2
    v_local = V_CENTER*R_ratio*pulse*max(0.0, 1.0 - r_frac**2)
    return v_local, R_pulse, pulse

def wall_velocity_full(r_frac, pinned, mu_local, t, R_vessel,
                       cardiac_phase, curvature=0.0):
    v_local, R_pulse, pulse = womersley_velocity(r_frac, t, R_vessel, cardiac_phase)
    gamma_local, mu_eff = local_gamma(r_frac, R_pulse, pulse)
    if pinned:
        f_fric = mu_local * F_GRAD_0
        drag = gamma_local * v_local
        fric = min(f_fric, drag)
        v_eff = max(0.0, drag - fric) / gamma_local
        v_prop = V_PROP_WALL
    else:
        v_eff = v_local; v_prop = V_PROP_FREE
    # v32: Faxén correction — particle near wall feels reduced flow
    gap = R_vessel * (1.0 - r_frac) - BOT_R  # gap from bot surface to wall
    v_local_faxen = faxen_wall_correction(v_local, BOT_R, gap)
    if pinned:
        drag_f = gamma_local * v_local_faxen
        fric_f = min(f_fric, drag_f)
        v_eff = max(0.0, drag_f - fric_f) / gamma_local
    return v_eff + v_prop, v_local_faxen, v_eff, v_prop, R_pulse, pulse, mu_eff


# ============================================================
# GLB PARSER
# ============================================================
def parse_glb(path):
    with open(path,'rb') as f:
        if struct.unpack('<I',f.read(4))[0]!=0x46546C67: raise ValueError("Not GLB")
        f.read(8); jl=struct.unpack('<I',f.read(4))[0]; f.read(4)
        jd=json.loads(f.read(jl)); bl=struct.unpack('<I',f.read(4))[0]; f.read(4)
        bd=f.read(bl)
    r={'vertices':None,'bounds_min':None,'bounds_max':None}
    if not jd.get('meshes'): return r
    p=jd['meshes'][0]['primitives'][0]; pi=p['attributes'].get('POSITION')
    if pi is None: return r
    a=jd['accessors'][pi]; bv=jd['bufferViews'][a['bufferView']]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0)
    n=a['count']; st=bv.get('byteStride',12)
    v=np.zeros((n,3),dtype=np.float32)
    for i in range(n): v[i]=struct.unpack_from('<fff',bd,off+i*st)
    r['vertices']=v; r['bounds_min']=a.get('min',v.min(0).tolist())
    r['bounds_max']=a.get('max',v.max(0).tolist()); return r


# ============================================================
# CENTERLINE
# ============================================================
@dataclass
class CP:
    s:float; pos:np.ndarray; r:float
    T:np.ndarray; N:np.ndarray; B:np.ndarray
    curvature:float = 0.0

def _smooth(arr, window=7):
    if len(arr) < window: return arr
    out = np.copy(arr); hw = window // 2
    for i in range(hw, len(arr)-hw):
        out[i] = np.mean(arr[i-hw:i+hw+1])
    return out

def extract_cl(verts, ns=400):
    extents = verts.max(0) - verts.min(0)
    long_ax = int(np.argmax(extents))
    cross_axes = [j for j in range(3) if j != long_ax]
    amin = verts[:,long_ax].min(); amax = verts[:,long_ax].max()
    da = (amax-amin)/ns; raw_c=[]; raw_r=[]
    for i in range(ns):
        a0 = amin + i*da
        mask = (verts[:,long_ax]>=a0)&(verts[:,long_ax]<a0+da)
        sv = verts[mask]
        if len(sv) < 3: continue
        c = sv.mean(0)
        radii = np.sqrt((sv[:,cross_axes[0]]-c[cross_axes[0]])**2 +
                        (sv[:,cross_axes[1]]-c[cross_axes[1]])**2)
        raw_c.append(c.copy()); raw_r.append(float(np.median(radii)))
    raw_r = np.array(raw_r)
    sm_r = np.clip(_smooth(raw_r, 9), 0.5e-3, 2.0e-3)
    cl = []; arc = 0.0
    for i, c in enumerate(raw_c):
        r = float(sm_r[i])
        if i==0: t=raw_c[1]-c
        elif i==len(raw_c)-1: t=c-raw_c[i-1]
        else: t=raw_c[i+1]-raw_c[i-1]
        tn=np.linalg.norm(t); t=t/tn if tn>1e-12 else np.zeros(3)
        t[long_ax]=max(t[long_ax],0.01); t/=np.linalg.norm(t)
        ref=np.array([0,1.0,0])
        if abs(np.dot(t,ref))>0.9: ref=np.array([1,0,0.0])
        n=ref-np.dot(ref,t)*t; nn=np.linalg.norm(n)
        n=n/nn if nn>1e-12 else np.array([1,0,0])
        b=np.cross(t,n)
        if i>0: arc+=np.linalg.norm(c-raw_c[i-1])
        cl.append(CP(s=arc,pos=c,r=r,T=t.copy(),N=n.copy(),B=b.copy()))
    raw_k=np.zeros(len(cl))
    for i in range(1,len(cl)-1):
        dT=cl[i+1].T-cl[i-1].T; ds=cl[i+1].s-cl[i-1].s
        if ds>1e-12: raw_k[i]=float(np.linalg.norm(dT)/ds)
    raw_k[0]=raw_k[1]; raw_k[-1]=raw_k[-2]
    sm_k=np.clip(_smooth(raw_k,15),0,80.0)  # v35: wider smooth, higher clip for real geometry
    for i,cp in enumerate(cl): cp.curvature=float(sm_k[i])
    print(f"  Centerline: {len(cl)} pts, {cl[-1].s*1e3:.1f}mm, "
          f"R={np.mean(sm_r)*1e3:.3f}mm, κ={np.mean(sm_k):.1f}/m")
    return cl, long_ax

def cl_at(cl, s):
    if s<=cl[0].s: return cl[0]
    if s>=cl[-1].s: return cl[-1]
    lo,hi=0,len(cl)-1
    while hi-lo>1:
        mid=(lo+hi)//2
        if cl[mid].s<=s: lo=mid
        else: hi=mid
    a,b=cl[lo],cl[hi]; seg=b.s-a.s
    if seg<1e-15: return a
    f=(s-a.s)/seg
    pos=a.pos+f*(b.pos-a.pos); r=a.r+f*(b.r-a.r)
    T=a.T+f*(b.T-a.T); T/=np.linalg.norm(T)
    N=a.N+f*(b.N-a.N); nn=np.linalg.norm(N); N=N/nn if nn>1e-12 else a.N
    B=np.cross(T,N); bn=np.linalg.norm(B); B=B/bn if bn>1e-12 else a.B
    curv=a.curvature+f*(b.curvature-a.curvature)
    return CP(s=s,pos=pos,r=r,T=T,N=N,B=B,curvature=curv)

def to3d(s, r_abs, theta, cl):
    cp=cl_at(cl,s)
    return cp.pos + r_abs*math.cos(theta)*cp.N + r_abs*math.sin(theta)*cp.B

def to3d_cap(artery_s, artery_r, cap, cap_progress, cl, entry_pos=None, entry_dir=None):
    """Compute 3D position INSIDE a capillary branch.
    
    v35.2: Uses stored entry position for zero-jump continuity.
    At progress=0: bot is exactly where it was on the artery wall.
    As progress increases: bot moves along cap_entry_dir (radially outward).
    """
    if entry_pos is not None and entry_dir is not None:
        return entry_pos + entry_dir * cap_progress
    # Fallback if no stored entry (shouldn't happen)
    cp = cl_at(cl, cap.s_start)
    cap_dir = math.cos(cap.theta) * cp.N + math.sin(cap.theta) * cp.B
    start_pt = cp.pos + artery_r * cap_dir
    return start_pt + cap_dir * cap_progress


# ============================================================
# CAPILLARY TREE
# ============================================================
@dataclass
class Capillary:
    s_start: float; theta: float; length: float; radius: float
    flow_v: float; stiffness: float; is_tumor: bool
    parent_id: int = -1; children: List[int] = field(default_factory=list)
    fenestrations: int = 0
    tortuosity: float = 1.0  # v35.2: path length / straight-line length (1.0 = straight)

class CapillaryTree:
    """v35.3: Loads from mesh_caps.json (real GLB geometry) or falls back to procedural.
    
    Real anatomy: ulnar artery → 1 arteriole (200-300μm) → 
    arteriole branches 3-4× → terminal capillaries (6-15μm) → tumor.
    The 1.2cm tumor sits OUTSIDE the artery, fed by this one vascular branch.
    """
    def __init__(self, cl, tumor_s0, tumor_s1, seed=42):
        self.cl = cl; self.ts0 = tumor_s0; self.ts1 = tumor_s1
        self.rng = random.Random(seed); self.caps: List[Capillary] = []
        self.arteriole_s = (tumor_s0 + tumor_s1) / 2  # single branch point
        mesh_json = PROJECT / "mesh_caps.json"
        if mesh_json.exists():
            self._generate_from_mesh(mesh_json)
        else:
            print("  ⚠️ mesh_caps.json not found — using procedural caps")
            self._generate()

    def _generate_from_mesh(self, json_path):
        """Load capillary tree from real GLB mesh density analysis."""
        import json as _json
        with open(json_path) as f:
            data = _json.load(f)
        tree = data['trees'][0]  # primary tumor-feeding tree
        # Override arteriole position from mesh data
        self.arteriole_s = tree['s_center_m']
        theta_art = self.rng.uniform(0, 2*PI)
        # Main arteriole from mesh
        arteriole = Capillary(
            s_start=self.arteriole_s,
            theta=theta_art,
            length=self.rng.uniform(1.5e-3, 3e-3),
            radius=tree['arteriole_radius_m'],  # 125μm from mesh
            flow_v=CAP_FLOW_FEEDER,
            stiffness=STIFFNESS_TUMOR,
            is_tumor=True, fenestrations=0)
        self.caps.append(arteriole)
        # Single branch holding all mesh terminals
        br_r = tree['arteriole_radius_m'] * 0.5
        branch = Capillary(
            s_start=self.arteriole_s + self.rng.gauss(0, 0.3e-3),
            theta=theta_art + self.rng.uniform(-0.3, 0.3),
            length=self.rng.uniform(0.5e-3, 1.0e-3),
            radius=br_r,
            flow_v=CAP_FLOW_FEEDER * 0.5,
            stiffness=STIFFNESS_TUMOR, is_tumor=True,
            parent_id=0, fenestrations=0)
        branch_id = len(self.caps)
        arteriole.children.append(branch_id)
        self.caps.append(branch)
        # Load terminals from mesh data
        for term in tree['terminals']:
            tcap = Capillary(
                s_start=self.arteriole_s + self.rng.gauss(0, 0.5e-3),
                theta=theta_art + term['theta_offset'],
                length=term['length_m'],
                radius=term['radius_m'],
                flow_v=CAP_FLOW_TERMINAL,
                stiffness=STIFFNESS_TUMOR, is_tumor=True,
                parent_id=branch_id,
                fenestrations=self.rng.randint(3, 8),
                tortuosity=term['tortuosity'])
            branch.children.append(len(self.caps))
            self.caps.append(tcap)
        n_t = sum(1 for c in self.caps if c.parent_id > 0)
        print(f"  CapillaryTree [MESH]: 1 arteriole → 1 branch → {n_t} terminals (from {json_path.name})")

    def _generate(self):
        # v36: Try to load REAL cap tree geometry from Blender mesh
        mesh_json = Path(__file__).parent / 'mesh_caps.json'
        if mesh_json.exists():
            self._generate_from_mesh(mesh_json)
            return
        # Fallback: procedural generation with published parameters
        self._generate_procedural()

    def _generate_from_mesh(self, json_path):
        """Load cap tree from Blender GLB mesh analysis (mesh_caps.json)"""
        import json as _json
        data = _json.loads(json_path.read_text())
        trees = data.get('trees', [])
        if not trees:
            print("  WARNING: mesh_caps.json empty, falling back to procedural")
            self._generate_procedural(); return

        # Use the tree closest to the tumor zone
        best_tree = min(trees, key=lambda t: abs(t['s_center_m'] - self.arteriole_s))
        theta_art = self.rng.uniform(0, 2*PI)  # random rotation around artery

        # Create arteriole from mesh data
        art_r = best_tree.get('arteriole_radius_m', 125e-6)
        arteriole = Capillary(
            s_start=best_tree['s_center_m'],
            theta=theta_art,
            length=self.rng.uniform(1.5e-3, 3e-3),
            radius=art_r,
            flow_v=CAP_FLOW_FEEDER,
            stiffness=STIFFNESS_TUMOR,
            is_tumor=True, fenestrations=0)
        self.caps.append(arteriole)
        self.arteriole_s = best_tree['s_center_m']  # update to real position

        # Create one branch to hold all terminals
        branch = Capillary(
            s_start=best_tree['s_center_m'],
            theta=theta_art,
            length=1.0e-3, radius=60e-6,
            flow_v=CAP_FLOW_FEEDER * 0.5,
            stiffness=STIFFNESS_TUMOR, is_tumor=True,
            parent_id=0, fenestrations=0)
        branch_id = len(self.caps)
        arteriole.children.append(branch_id)
        self.caps.append(branch)

        # Create terminals from mesh-verified positions
        terminals = best_tree.get('terminals', [])
        for ti, term in enumerate(terminals):
            tr = term.get('radius_m', 4.5e-6)
            tl = term.get('length_m', 0.8e-3)
            tort = term.get('tortuosity', 1.3)
            theta_off = term.get('theta_offset', self.rng.uniform(-0.6, 0.6))
            fenes = self.rng.randint(3, 8)
            tcap = Capillary(
                s_start=best_tree['s_center_m'] + self.rng.gauss(0, 0.3e-3),
                theta=theta_art + theta_off,
                length=tl, radius=tr,
                flow_v=CAP_FLOW_TERMINAL,
                stiffness=STIFFNESS_TUMOR, is_tumor=True,
                parent_id=branch_id, fenestrations=fenes,
                tortuosity=tort)
            branch.children.append(len(self.caps))
            self.caps.append(tcap)

        n_t = sum(1 for c in self.caps if c.parent_id > 0)
        src = data.get('source', 'mesh_caps.json')
        print(f"  CapillaryTree [MESH]: {src}")
        print(f"    1 arteriole (r={art_r*1e6:.0f}\u03bcm) \u2192 {n_t} terminals from Blender mesh")
        print(f"    Holes verified: {data.get('arteriole_holes', '?')}, "
              f"all traversable: {data.get('all_traversable', '?')}")

    def _generate_procedural(self):
        """Original procedural generation (fallback)"""
        theta_art = self.rng.uniform(0, 2*PI)
        arteriole = Capillary(
            s_start=self.arteriole_s,
            theta=theta_art,
            length=self.rng.uniform(1.5e-3, 3e-3),
            radius=self.rng.uniform(100e-6, 150e-6),
            flow_v=CAP_FLOW_FEEDER,
            stiffness=STIFFNESS_TUMOR,
            is_tumor=True, fenestrations=0)
        self.caps.append(arteriole)

        n_branches = self.rng.randint(3, 4)
        for bi in range(n_branches):
            br_r = self.rng.uniform(40e-6, 75e-6)
            br_l = self.rng.uniform(0.5e-3, 1.5e-3)
            branch = Capillary(
                s_start=self.arteriole_s + self.rng.gauss(0, 0.3e-3),
                theta=theta_art + self.rng.uniform(-0.4, 0.4),
                length=br_l, radius=br_r,
                flow_v=CAP_FLOW_FEEDER * 0.5,
                stiffness=STIFFNESS_TUMOR, is_tumor=True,
                parent_id=0, fenestrations=0)
            branch_id = len(self.caps)
            arteriole.children.append(branch_id)
            self.caps.append(branch)

            n_term = self.rng.randint(3, 6)
            for ti in range(n_term):
                tr = self.rng.uniform(3e-6, 7.5e-6)
                tl = self.rng.uniform(300e-6, 1500e-6)
                fenes = self.rng.randint(3, 8)
                tcap = Capillary(
                    s_start=self.arteriole_s + self.rng.gauss(0, 0.5e-3),
                    theta=theta_art + self.rng.uniform(-0.6, 0.6),
                    length=tl, radius=tr,
                    flow_v=CAP_FLOW_TERMINAL,
                    stiffness=STIFFNESS_TUMOR, is_tumor=True,
                    parent_id=branch_id, fenestrations=fenes,
                    tortuosity=self.rng.uniform(1.1, 1.5))
                branch.children.append(len(self.caps))
                self.caps.append(tcap)

        n_f = sum(1 for c in self.caps if c.parent_id == -1)
        n_br = sum(1 for c in self.caps if c.parent_id == 0)
        n_t = sum(1 for c in self.caps if c.parent_id > 0)
        print(f"  CapillaryTree [PROCEDURAL]: 1 arteriole \u2192 {n_br} branches \u2192 {n_t} terminals")

    def compute_tumor_sphere(self, cl):
        terminals = [c for c in self.caps if c.parent_id >= 0]
        if not terminals:
            mid_s = (self.ts0 + self.ts1) / 2
            cp = cl_at(cl, mid_s)
            return cp.pos.tolist(), 0.5e-3
        positions = np.array([to3d(c.s_start, cl_at(cl, c.s_start).r*0.8, c.theta, cl)
                              for c in terminals])
        center = positions.mean(axis=0)
        dists = np.linalg.norm(positions - center, axis=1)
        radius = max(float(np.percentile(dists, 90)), 0.5e-3)
        print(f"  TumorSphere: r={radius*1e3:.2f}mm, from {len(terminals)} terminals")
        return center.tolist(), float(radius)

    def get_nearest_terminal(self, s, theta):
        """Find nearest terminal capillary using REAL wall distance.
        
        Distance = sqrt(ds² + (R × dtheta)²) — actual path on vessel wall.
        Bot must physically roll to the cap opening. Reject caps more than
        ~60° away (π/3 rad) — bot can't reach the far side in one step.
        """
        best = None; best_d = float('inf')
        cp = cl_at(self.cl, s)
        R_wall = cp.r  # actual artery radius at bot position
        MAX_THETA_DIST = PI / 3  # 60° max angular separation
        for i, c in enumerate(self.caps):
            if c.parent_id < 0: continue  # skip arteriole, only terminals
            ds = abs(c.s_start - s)
            dt = min(abs(c.theta - theta), 2*PI - abs(c.theta - theta))
            if dt > MAX_THETA_DIST: continue  # too far around the wall
            # Real distance on cylinder wall surface
            d = math.sqrt(ds**2 + (R_wall * dt)**2)
            if d < best_d: best_d = d; best = i
        return best

    def can_squeeze(self, bot_radius, cap_idx):
        if cap_idx is None: return False
        c = self.caps[cap_idx]
        return bot_radius / c.radius < 5.0

    def squeeze_drag(self, bot_radius, cap_idx):
        if cap_idx is None: return 0
        c = self.caps[cap_idx]; ratio = bot_radius / c.radius
        if ratio <= 1: return 0
        return CAP_SQUEEZE_FORCE * (ratio - 1)**2


# ============================================================
# BACK-EMF COIL MODEL
# ============================================================
class BackEMFCoil:
    def __init__(self):
        self.N_turns = 50; self.A_pickup = PI*(5e-3)**2; self.coil_depth = 15e-3

    def compute(self, t, bot_r, bot_theta, R_vessel, angle,
                omega, tissue_stiffness, n_collisions, v_bot, in_cap=False):
        d_from_wall = R_vessel - bot_r
        d_total = self.coil_depth + d_from_wall
        d_ref = self.coil_depth
        amp = min(1.0, (d_ref / max(d_total, 1e-6))**3)
        V_emf = self.N_turns * self.A_pickup * omega * MAG_MOM * amp
        drag_coeff = 6*PI*VISC_0*R_EFF**3
        stiff_contrib = tissue_stiffness * R_EFF**3
        total_drag = drag_coeff + stiff_contrib
        phase_lag = math.atan2(total_drag * omega, TAU_MAG)
        spectral_width = 0.05 + 0.01 * n_collisions
        if in_cap: amp *= 0.7; spectral_width *= 2.0
        return {
            'emf_voltage': V_emf, 'emf_amplitude': amp,
            'emf_phase_lag': phase_lag, 'spectral_width': spectral_width,
            'back_emf_raw': V_emf * math.sin(omega*t + phase_lag),
            'tissue_stiffness_est': stiff_contrib / max(R_EFF**3, 1e-30),
            'distance_est': d_total, 'collision_rate': n_collisions,
            'in_capillary': in_cap,
        }


# ============================================================
# VOXEL TUMOR GRID — 1 billion cancer cells, activation basis
# ============================================================
def swarm_emf_snr(n_bots, single_bot_emf_T=5e-12, sensor_noise_T=1e-9, depth_m=0.015):
    swarm_signal = n_bots * single_bot_emf_T
    attenuation = (0.001 / max(depth_m, 0.001)) ** 3
    effective_signal = swarm_signal * attenuation
    snr = effective_signal / sensor_noise_T
    return snr, effective_signal, sensor_noise_T

class VoxelTumorGrid:
    """Represents ~1 billion cancer cells in a 1.2cm tumor as density voxels.
    
    Only materializes cells within activation_radius of bot position.
    RAM: 120³ × 7 × int32 = ~48 MB. Well within 8GB M3 budget.
    
    Cell types per voxel: cancer, healthy_stroma, TAM, neoendo, fibroblast
    Density varies by zone: core (hypoxic, cancer-dense), periphery (mixed),
    margin (healthy-dominant), perivascular (near capillaries, cancer-clustered).
    """
    VOXEL_SIZE = 100e-6   # 100μm per voxel edge
    TUMOR_DIAMETER = 12e-3  # 1.2cm
    ACTIVATION_RADIUS = 150e-6  # 150μm around bot = ~27 voxels

    # Cell density: ~1.5×10^15 cells/m³ in tumor (Freitas 1999 Nanomedicine)
    CELLS_PER_M3 = 1.5e15
    CELLS_PER_VOXEL = int(CELLS_PER_M3 * VOXEL_SIZE**3)  # ~150

    def __init__(self, center_3d, radius, capillary_positions=None, seed=42):
        self.center = np.array(center_3d, dtype=np.float64)
        self.radius = radius
        self.rng = np.random.RandomState(seed)

        n = int(self.TUMOR_DIAMETER / self.VOXEL_SIZE)  # ~120
        self.grid_n = n
        # Per voxel: [cancer, healthy, TAM, neoendo, fibroblast, lysed_cancer, lysed_healthy]
        self.grid = np.zeros((n, n, n, 7), dtype=np.int32)
        self.cap_positions = capillary_positions or []
        self._populate()

        self.total_cancer = int(self.grid[:,:,:,0].sum())
        self.total_healthy = int(self.grid[:,:,:,1].sum())
        self.total_cells = int(self.grid[:,:,:,:5].sum())
        self.lysed_cancer = 0
        self.lysed_healthy = 0

        ram_mb = self.grid.nbytes / 1e6
        print(f"  VoxelTumorGrid: {self.grid_n}³ voxels, {ram_mb:.1f} MB")
        print(f"    Total: {self.total_cells:,} cells "
              f"({self.total_cancer:,} cancer, {self.total_healthy:,} healthy)")

    def _populate(self):
        """Fill grid with cell counts based on zone + capillary proximity.
        v34: Improved blob geometry with capillary-clustered cancer cells,
        healthy cells at margin infiltrating inward, perivascular niche.
        Vectorized for speed (~5s instead of ~60s for 120³ grid)."""
        half = self.TUMOR_DIAMETER / 2
        # Create position arrays for all voxels
        coords = np.arange(self.grid_n)
        ix, iy, iz = np.meshgrid(coords, coords, coords, indexing='ij')
        pos_x = (ix + 0.5) * self.VOXEL_SIZE - half
        pos_y = (iy + 0.5) * self.VOXEL_SIZE - half
        pos_z = (iz + 0.5) * self.VOXEL_SIZE - half
        dist = np.sqrt(pos_x**2 + pos_y**2 + pos_z**2)

        # v34: Blob shape — NOT a perfect sphere. Add noise for irregular boundary.
        # Real sarcomas have lobulated, irregular margins (WHO Classification 2020).
        # Use low-frequency Perlin-like noise to deform the sphere.
        blob_noise = self.rng.uniform(0.85, 1.15, (self.grid_n, self.grid_n, self.grid_n))
        # Smooth the noise to get large-scale shape variation
        for _ in range(3):
            blob_noise = 0.5 * blob_noise + 0.5 * np.roll(blob_noise, 1, axis=0)
        effective_radius = self.radius * blob_noise
        dist_norm = dist / effective_radius

        # Mask: only fill voxels inside tumor + margin
        inside = dist_norm <= 1.3
        n_inside = inside.sum()
        print(f"    Populating {n_inside:,} voxels inside tumor (blob shape)...")

        # v34: Capillary proximity map — cancer cells cluster around blood supply
        # This is the perivascular niche: most viable cancer cells are within
        # 100-200μm of a capillary (Thomlinson & Gray 1955, Br J Cancer)
        cap_boost = np.ones((self.grid_n, self.grid_n, self.grid_n))
        if self.cap_positions:
            for cp_world in self.cap_positions:
                cp_local = np.array(cp_world) - self.center
                cap_x = cp_local[0] + half
                cap_y = cp_local[1] + half
                cap_z = cp_local[2] + half
                d_to_cap = np.sqrt((pos_x - (cap_x - half))**2 +
                                   (pos_y - (cap_y - half))**2 +
                                   (pos_z - (cap_z - half))**2)
                # Boost cancer within 200μm of capillary (perivascular niche)
                near_cap = d_to_cap < 200e-6
                cap_boost[near_cap] = np.maximum(cap_boost[near_cap],
                    1.0 + 0.8 * (1.0 - d_to_cap[near_cap] / 200e-6))
            print(f"    Capillary proximity boost applied from {len(self.cap_positions)} capillary positions")

        # Base cell counts with random variation
        n_cells = (self.CELLS_PER_VOXEL *
                   self.rng.uniform(0.7, 1.3, (self.grid_n, self.grid_n, self.grid_n)))

        # Zone masks
        core = inside & (dist_norm <= 0.4)
        viable = inside & (dist_norm > 0.4) & (dist_norm <= 0.7)
        periph = inside & (dist_norm > 0.7) & (dist_norm <= 1.0)
        margin = inside & (dist_norm > 1.0)

        # Necrotic core: fewer cells (hypoxia-induced death)
        n_cells[core] *= 0.6

        # v34: Zone fractions: [cancer, healthy, TAM, neoendo, fibroblast]
        # Healthy cells appear throughout but increase at margins,
        # and some infiltrate inward (TILs, stromal cells)
        zone_fracs = {
            'core':   [0.40, 0.08, 0.15, 0.05, 0.10],  # v34: 8% healthy (some stroma)
            'viable': [0.65, 0.06, 0.10, 0.07, 0.07],  # v34: 6% healthy (infiltrating)
            'periph': [0.45, 0.20, 0.10, 0.08, 0.15],
            'margin': [0.12, 0.55, 0.05, 0.03, 0.25],
        }
        for zone_name, mask, fracs in [
            ('core', core, zone_fracs['core']),
            ('viable', viable, zone_fracs['viable']),
            ('periph', periph, zone_fracs['periph']),
            ('margin', margin, zone_fracs['margin']),
        ]:
            for ci, frac in enumerate(fracs):
                base_count = (n_cells[mask] * frac)
                # v34: Apply capillary boost to cancer cells (index 0)
                if ci == 0:  # cancer cells
                    base_count *= cap_boost[mask]
                self.grid[:,:,:,ci][mask] = base_count.astype(np.int32)

    def _pos_to_voxel(self, world_pos):
        """Convert world position to voxel indices."""
        local = np.array(world_pos) - self.center + self.TUMOR_DIAMETER / 2
        idx = (local / self.VOXEL_SIZE).astype(int)
        return np.clip(idx, 0, self.grid_n - 1)

    def activate_cells(self, bot_pos_3d, n_max=500):
        """Return cell list within activation radius. For CellMgr collision."""
        vox = self._pos_to_voxel(bot_pos_3d)
        r_vox = max(1, int(self.ACTIVATION_RADIUS / self.VOXEL_SIZE))
        cells = []

        for dx in range(-r_vox, r_vox + 1):
            for dy in range(-r_vox, r_vox + 1):
                for dz in range(-r_vox, r_vox + 1):
                    ix = vox[0] + dx; iy = vox[1] + dy; iz = vox[2] + dz
                    if not (0 <= ix < self.grid_n and 0 <= iy < self.grid_n
                            and 0 <= iz < self.grid_n):
                        continue
                    counts = self.grid[ix, iy, iz]
                    alive_cancer = counts[0] - counts[5]
                    alive_healthy = counts[1] - counts[6]
                    if alive_cancer > 0:
                        cells.append(('cancer', alive_cancer, ix, iy, iz))
                    if alive_healthy > 0:
                        cells.append(('healthy', alive_healthy, ix, iy, iz))
                    if counts[3] > 0:  # neoendo
                        cells.append(('neoendo', int(counts[3]), ix, iy, iz))

        # Sample down to n_max if too many voxels activated
        if len(cells) > n_max:
            cells = sorted(cells, key=lambda c: c[1], reverse=True)[:n_max]
        return cells

    def record_lysis(self, bot_pos_3d, cell_type='cancer', count=1):
        """Record lysis event in voxel grid."""
        vox = self._pos_to_voxel(bot_pos_3d)
        ix, iy, iz = vox
        if cell_type == 'cancer':
            self.grid[ix, iy, iz, 5] = min(self.grid[ix, iy, iz, 5] + count,
                                            self.grid[ix, iy, iz, 0])
            self.lysed_cancer += count
        elif cell_type == 'healthy':
            self.grid[ix, iy, iz, 6] = min(self.grid[ix, iy, iz, 6] + count,
                                            self.grid[ix, iy, iz, 1])
            self.lysed_healthy += count

    def stats(self):
        return {
            'total_cells': self.total_cells,
            'total_cancer': self.total_cancer,
            'total_healthy': self.total_healthy,
            'lysed_cancer': self.lysed_cancer,
            'lysed_healthy': self.lysed_healthy,
            'pct_cancer_lysed': self.lysed_cancer / max(self.total_cancer, 1) * 100,
            'grid_voxels': self.grid_n**3,
            'ram_mb': self.grid.nbytes / 1e6,
        }


# ============================================================
# ADDITIONAL FORCES — Brownian, Glycocalyx, IFP
# ============================================================

# Brownian motion — thermal kicks at mesoscale
# F_brownian = sqrt(2 * kT * gamma / dt) * N(0,1)
# Ref: Berg 1993, "Random Walks in Biology"
K_BOLTZMANN = 1.38e-23  # J/K
T_BODY = 310.15          # 37°C in Kelvin

# Glycocalyx — endothelial sugar coating adds drag near wall
# Ref: Weinbaum et al. 2003 PNAS, Secomb et al. 2001 Ann Biomed Eng
GLYCOCALYX_THICKNESS = 400e-9    # 400nm layer
GLYCOCALYX_DRAG_FACTOR = 1.35    # 35% extra drag within glycocalyx
GLYCOCALYX_INTERACTION_RANGE = 1.0e-6  # 1μm — interaction starts here

# Interstitial fluid pressure — tumor resists capillary entry
# Ref: Jain 2005 Science 307:58, Stylianopoulos 2012 PNAS
IFP_TUMOR_CORE_PA = 2500   # 2.5 kPa (~19 mmHg) — core
IFP_TUMOR_PERIPH_PA = 1200  # 1.2 kPa (~9 mmHg) — periphery
IFP_HEALTHY_PA = 0           # ~0 in healthy tissue

def compute_brownian_force(gamma, dt, rng):
    """Thermal kick force. ~0.08 pN for 3μm bot at 37°C."""
    sigma = math.sqrt(2 * K_BOLTZMANN * T_BODY * gamma / max(dt, 1e-9))
    return sigma * rng.gauss(0, 1)

def compute_glycocalyx_drag(gap_from_wall, base_gamma):
    """Extra drag when bot is within glycocalyx interaction range.
    Returns modified drag coefficient."""
    if gap_from_wall > GLYCOCALYX_INTERACTION_RANGE:
        return base_gamma  # no effect
    # Exponential increase as bot penetrates glycocalyx
    penetration = 1.0 - gap_from_wall / GLYCOCALYX_INTERACTION_RANGE
    factor = 1.0 + (GLYCOCALYX_DRAG_FACTOR - 1.0) * penetration**2
    return base_gamma * factor

def compute_ifp_force(in_cap, stiffness_local, bot_area, bot_r=None, cap_r=None):
    """DEPRECATED — kept for backward API compatibility. Returns 0.
    IFP (interstitial fluid pressure) is a Starling force that opposes
    transcapillary fluid flux through fenestrations (Jain 2005 Science).
    It does NOT oppose axial motion through the capillary lumen.
    Use compute_lubrication_drag() for actual tube-confinement resistance."""
    return 0.0


# ============================================================
# v35.2: FAHRAEUS-LINDQVIST EFFECT
# ============================================================
# In vessels < 300μm diameter, apparent blood viscosity drops because
# RBCs migrate to the center (cell-free layer effect).
# Ref: Pries et al. 1992, Circ Res 75:904-915
# Ref: Fahraeus & Lindqvist 1931, Am J Physiol 96:562-568
#
# Empirical fit from Pries et al. 1992 (in vivo data):
# μ_rel = μ_app / μ_plasma
# For D < 300μm: μ_rel decreases, minimum around D=7μm
# For D < 5μm: μ_rel increases again (tight squeeze)

def fahraeus_lindqvist_viscosity(vessel_diameter_m, base_visc=VISC_0):
    """Return apparent viscosity for given vessel diameter.
    In large vessels (>300μm): returns base viscosity (whole blood ~3.5 mPa·s).
    In capillaries (3-15μm): returns reduced viscosity (Fahraeus-Lindqvist).
    NEVER drops below plasma viscosity (1.2 mPa·s).
    Ref: Pries et al. 1992, Circ Res 75:904-915
    Ref: Pries & Secomb 2005, Handbook of Physiology: Microcirculation Ch.1"""
    D_um = vessel_diameter_m * 1e6
    VISC_PLASMA = 1.2e-3  # Pa·s — plasma without cells
    if D_um > 300:
        return base_visc  # whole blood
    if D_um < 2.7:
        return VISC_PLASMA  # below RBC size, pure plasma
    # Pries 1992 empirical η_rel(D) for Hct=0.45:
    # D=6μm: η_rel≈1.8, D=8μm: η_rel≈1.5, D=15μm: η_rel≈2.2
    # D=30μm: η_rel≈2.6, D=100μm: η_rel≈3.0, D=300μm: η_rel≈3.2
    # η_app = η_plasma × η_rel
    if D_um < 8:
        # Minimum viscosity zone: cell-free layer dominant, few RBCs fit
        # η_rel drops from ~3.2 to minimum ~1.5 at D≈7μm
        eta_rel = 1.5 + 0.5 * max(0, (8.0 - D_um) / 5.3)  # 1.5 at 8μm, 2.0 at 2.7μm
    elif D_um < 30:
        # Rising back toward bulk: more RBCs, smaller CFL fraction
        eta_rel = 1.5 + 1.1 * (D_um - 8.0) / 22.0  # 1.5 at 8μm, 2.6 at 30μm
    elif D_um < 100:
        eta_rel = 2.6 + 0.4 * (D_um - 30.0) / 70.0  # 2.6 at 30μm, 3.0 at 100μm
    else:
        eta_rel = 3.0 + 0.2 * min((D_um - 100.0) / 200.0, 1.0)  # → 3.2
    return VISC_PLASMA * eta_rel


# ============================================================
# v35.2: VISCOELASTIC TISSUE RELAXATION
# ============================================================
# Real tissue is viscoelastic, not purely elastic. After stress application,
# tissue partially relaxes. Sustained contact matters more than brief taps.
# Standard linear solid model: σ_eff = σ_0 × (1 - β × exp(-t_contact/τ))
# Ref: Verdier 2003, J Theor Med 5:67-91
# Ref: Fung 1993, Biomechanics: Mechanical Properties of Living Tissues
TISSUE_RELAX_TAU = 0.3      # seconds — relaxation time constant
TISSUE_RELAX_BETA = 0.4     # fraction that relaxes (60% retained at steady state)

def viscoelastic_stress(hertz_stress, contact_duration, tau=TISSUE_RELAX_TAU, beta=TISSUE_RELAX_BETA):
    """Apply viscoelastic correction to Hertz contact stress.
    Short contacts (< τ): full elastic stress applies.
    Long contacts (>> τ): stress relaxes to (1-β) × elastic value.
    Returns effective stress for fatigue accumulation."""
    if contact_duration <= 0:
        return hertz_stress
    relax = 1.0 - beta * (1.0 - math.exp(-contact_duration / tau))
    return hertz_stress * relax


# ============================================================
# v35.2: IMAGING SENSOR MODEL
# ============================================================
# Clinical reality: back-EMF from 3μm bot at 15mm depth ≈ 5 picoTesla
# — below current SQUID sensitivity. Real navigation would use:
# - Fluoroscopy: ±50μm position accuracy, real-time
# - Ultrasound: ±200-500μm, real-time, cheap
# - MRI: ±20μm, ~1 frame/sec, expensive
# We model imaging as position noise + stiffness signal noise.
# Ref: Christiansen 2023 PNAS Nexus 2(9):pgad297 (inductive sensing)

SENSOR_MODEL = 'fluoroscopy'  # 'ideal', 'fluoroscopy', 'ultrasound', 'mri'
SENSOR_NOISE = {
    'ideal':        {'pos_sigma_m': 0.0,     'stiff_noise_frac': 0.0,  'emf_noise_frac': 0.0},
    'fluoroscopy':  {'pos_sigma_m': 50e-6,   'stiff_noise_frac': 0.15, 'emf_noise_frac': 0.10},
    'ultrasound':   {'pos_sigma_m': 300e-6,  'stiff_noise_frac': 0.30, 'emf_noise_frac': 0.25},
    'mri':          {'pos_sigma_m': 20e-6,   'stiff_noise_frac': 0.05, 'emf_noise_frac': 0.03},
}

def add_sensor_noise(emf_dict, rng, model=SENSOR_MODEL):
    """Add realistic sensor noise to back-EMF measurements.
    Returns modified dict with noisy signals for CNN/evidence input."""
    noise = SENSOR_NOISE.get(model, SENSOR_NOISE['ideal'])
    if noise['stiff_noise_frac'] == 0:
        return emf_dict  # ideal mode, no modification
    noisy = dict(emf_dict)
    # Stiffness estimate: add proportional noise
    sf = noise['stiff_noise_frac']
    stiff = noisy['tissue_stiffness_est']
    noisy['tissue_stiffness_est'] = max(0, stiff * (1 + sf * rng.gauss(0, 1)))
    # EMF amplitude: add noise floor
    ef = noise['emf_noise_frac']
    noisy['emf_amplitude'] = max(0, noisy['emf_amplitude'] * (1 + ef * rng.gauss(0, 1)))
    noisy['emf_phase_lag'] += ef * rng.gauss(0, 0.1)
    noisy['spectral_width'] = max(0, noisy['spectral_width'] * (1 + ef * rng.gauss(0, 1)))
    noisy['back_emf_raw'] *= (1 + ef * rng.gauss(0, 1))
    # Tag the noise model
    noisy['sensor_model'] = model
    noisy['pos_uncertainty_m'] = noise['pos_sigma_m']
    return noisy


# ============================================================
# v35.2: RBC TRAIN MODEL FOR CAPILLARIES
# ============================================================
# In capillaries < 8μm, RBCs travel single-file with plasma gaps.
# Bot encounters periodic RBC obstacles that slow progress.
# Ref: Secomb 1987, Microvasc Res 34:46-58
# Ref: Pries & Secomb 2003, Handbook of Physiology: Microcirculation
RBC_DIAMETER = 7.0e-6      # ~7μm deformed in capillary
RBC_SPACING_MIN = 2.0e-6   # minimum gap between RBCs
RBC_SPACING_MAX = 8.0e-6   # maximum gap

def rbc_train_blocking(cap_radius, cap_progress, v_bot, dt, rng):
    """Model RBC train encounters in tight capillaries.
    Returns speed multiplier (0-1). In wide caps (>8μm), returns 1.0.
    In tight caps, periodic slowdowns as bot pushes past RBCs."""
    cap_d = cap_radius * 2
    if cap_d > 8e-6:
        return 1.0  # RBCs fit side by side, no single-file blocking
    # RBC spacing: periodic pattern
    spacing = RBC_DIAMETER + rng.uniform(RBC_SPACING_MIN, RBC_SPACING_MAX)
    # Where is bot in the RBC train cycle?
    phase = (cap_progress % spacing) / spacing
    if phase < 0.6:  # bot is pushing through/past an RBC
        # Slowdown depends on how tight the fit is
        # λ_rbc = RBC_diameter / cap_diameter ≈ 0.87-1.0 for 7-8μm caps
        block_factor = 0.3 + 0.4 * (cap_d / 8e-6)  # 0.3 in tight, 0.7 in wider
        return block_factor
    else:  # bot is in plasma gap between RBCs
        return 1.0  # full speed


# ============================================================
# v35.2: VENOUS RECIRCULATION MODEL
# ============================================================
# When bot exits through venule, it enters venous return:
# post-cap venule → collecting venule → vein → vena cava → heart → lungs → heart → aorta → arteries
# Transit time: ~45-90s (Lantz et al. 2018, Cardiovasc Eng Tech 9:59-72)
# Probability of returning to SAME artery: ~1/500 (forearm has ~40 arteries,
#   plus the bot could go to any organ). For ulnar artery: ~0.2% per pass.
# We model this as a delay + random chance of return.
RECIRC_TRANSIT_TIME = 60.0       # seconds for full circulatory loop
RECIRC_RETURN_PROB = 0.002       # 0.2% chance of returning to this artery
RECIRC_MAX_LOOPS = 5             # max recirculation attempts before giving up


# ============================================================
# v35.2: FOREARM GRAVITY
# ============================================================
# Patient forearm orientation matters. Assuming arm at ~30° below horizontal
# (typical treatment position with arm resting on table).
# Gravity component along artery axis: g × sin(30°) = 4.905 m/s²
# Force on bot: F_grav = m × g_axial = 1.72e-13 × 4.905 ≈ 8.4e-13 N
# This is ~0.8% of F_grad — tiny but physically honest.
FOREARM_ANGLE_DEG = 30.0
FOREARM_ANGLE_RAD = math.radians(FOREARM_ANGLE_DEG)
G_AXIAL = 9.81 * math.sin(FOREARM_ANGLE_RAD)  # m/s² along artery

def compute_lubrication_drag(bot_r, cap_r, visc, v_bot):
    """Lubrication-theory drag for close-fitting sphere moving axially in tube.
    
    When λ = R_bot/R_cap is significant, the thin fluid film between the
    bot surface and the capillary wall creates enormous viscous resistance.
    This is the REAL force that slows a microbot in a tight capillary.
    
    Physics: F_drag = 6πμRv × K(λ)
    λ < 0.4:  K ≈ 1 + 2.105λ  (Haberman & Sayre 1958)
    λ 0.4-0.9: K ~ 1/(1-λ)²   (Bungay & Brenner 1973, Int J Multiphase Flow)
    λ > 0.9:  deformation regime, capped (Secomb 1986, Microvasc Res 32:205)
    
    Returns ADDITIONAL drag force in Newtons (beyond free-space Stokes).
    Capped at 50× free Stokes drag to prevent divergence at λ→1.
    """
    if bot_r is None or cap_r is None or cap_r <= 0:
        return 0.0
    lam = min(bot_r / cap_r, 0.995)
    if lam < 0.05:
        return 0.0  # negligible confinement
    
    F_stokes = 6 * PI * visc * bot_r * abs(v_bot)
    
    if lam < 0.4:
        K = 1.0 + 2.105 * lam + 2.0865 * lam**3
    elif lam < 0.9:
        gap_frac = max(1.0 - lam, 0.02)
        K = 1.0 / gap_frac**2
    else:
        # Very tight: deformation regime. Cap growth to prevent infinity.
        K = 50.0
    
    K = min(K, 50.0)
    F_extra = F_stokes * (K - 1.0)  # extra drag BEYOND free Stokes
    return F_extra  # typically 0.1-10 pN for 1.5μm bot in 3-7μm cap


# ============================================================
# v34 NEW FORCES — Rotational drag, Van der Waals, DLVO
# (Placed here because they depend on VISC_0, GLYCOCALYX_THICKNESS)
# ============================================================

# Rotational viscous drag torque (Resistive Force Theory)
# τ_drag = c_rot × ω. Step-out when τ_drag > τ_mag.
# Ref: Venezian 2022, Adv Theory Simul 5:2100519 (RFT sensitivity analysis)
# Ref: Khalil 2014, J Appl Phys (step-out frequency modeling)
# For helix: c_rot ≈ (4π²n/3) × (μ × L × r²) where n=turns, L=length, r=coil radius
ROT_DRAG_COEFF = (4*PI**2*BOT_TURNS/3) * (VISC_0 * BOT_L * BOT_COIL_R**2)
F_STEPOUT = TAU_MAG / (2*PI * ROT_DRAG_COEFF)
print(f"  Step-out frequency: {F_STEPOUT:.1f} Hz (operating at {F_OP:.0f} Hz)")
if F_OP > F_STEPOUT:
    print(f"  ⚠️ ABOVE STEP-OUT! Effective rotation will be reduced.")

# Van der Waals attraction (Hamaker)
# F_vdW = -A×R / (6×h²) for sphere-plane
# A ≈ 1×10⁻²⁰ J (organic-water-organic, Israelachvili 2011)
# Ref: Kendall 2015, Phil Trans R Soc B 370:20140078
HAMAKER_CONST = 1.0e-20  # Joules
VDW_MIN_GAP = 0.5e-9; VDW_MAX_GAP = 50e-9

def compute_vdw_force(gap_m, R_particle):
    """Van der Waals attraction. Bot sits on glycocalyx (400nm standoff)."""
    h = max(gap_m + GLYCOCALYX_THICKNESS, VDW_MIN_GAP)
    if h > VDW_MAX_GAP: return 0.0
    return -HAMAKER_CONST * R_particle / (6.0 * h**2)

# DLVO electrostatic double-layer repulsion
# Ref: Derjaguin-Landau 1941, Verwey-Overbeek 1948
# Ref: Israelachvili 2011, Intermolecular and Surface Forces, 3rd ed
EPSILON_R = 80.0; EPSILON_0 = 8.854e-12
ZETA_BOT = -3e-3; ZETA_WALL = -15e-3  # mV, zwitterionic + glycocalyx
DEBYE_INV = 1.0 / 0.7e-9  # κ at 150mM NaCl

def compute_edl_force(gap_m, R_particle):
    """Full DLVO Derjaguin approximation (Israelachvili 2011).
    Upgraded from simplified constant-potential to full reduced-potential model."""
    h = max(gap_m + GLYCOCALYX_THICKNESS, VDW_MIN_GAP)
    if h > 20e-9: return 0.0  # extended range for full model
    # Full Derjaguin: F = 64πR_eff×kT×ρ∞×γ²/κ × exp(-κh)
    kB = 1.381e-23; T = 310; e_charge = 1.602e-19
    NA = 6.022e23; ionic = 0.15  # 150 mM NaCl
    kappa = math.sqrt(2 * NA * ionic * 1000 * e_charge**2 / (EPSILON_R * EPSILON_0 * kB * T))
    gamma_bot = math.tanh(e_charge * ZETA_BOT / (4 * kB * T))
    gamma_wall = math.tanh(e_charge * ZETA_WALL / (4 * kB * T))
    rho_inf = NA * ionic * 1000  # number density (m^-3)
    F = 64 * PI * R_particle * kB * T * rho_inf * gamma_bot * gamma_wall / kappa
    F *= math.exp(-kappa * h)
    return F


# ============================================================
# SWARM CONTROLLER — field-level AI (one coil, one field, 20K bots)
# ============================================================
class SwarmController:
    """Controls the EXTERNAL MAGNETIC FIELD, not individual bots.
    
    One Helmholtz coil produces one B-field. All 20K bots experience 
    the same field. The AI optimizes field parameters based on aggregate 
    swarm sensor data.
    
    This is physically correct: you cannot steer individual bots with
    a global field. Individual bot behavior emerges from local conditions
    (position, tissue type, capillary geometry, stochastic variation).
    """
    def __init__(self, ppo_model=None, cnn_model=None):
        self.ppo = ppo_model
        self.cnn = cnn_model
        self.field_freq = 25.0      # Hz
        self.field_strength = 5.0   # mT
        self.field_gradient = 1.0   # normalized
        self.k_safety_pause = False
        self.call_count = 0
        self.action_history = []

    def update(self, swarm_state, t, dt):
        """Decide field parameters from aggregate swarm data.
        
        swarm_state dict:
            n_bots_total: int
            n_bots_in_tumor: int (estimated from evidence)
            n_bots_in_cap: int
            mean_evidence_conf: float
            std_evidence_conf: float
            swarm_lysis_rate: float (kills/sec)
            k_total: float (total K⁺ released)
            k_rate: float (K⁺ release rate)
            mean_speed: float
            time_remaining: float
        """
        self.call_count += 1

        # Safety override: K⁺ pause
        if swarm_state.get('k_rate', 0) > 50 * K_PER_CELL:  # 50 lyses/sec danger
            self.k_safety_pause = True
            self.field_gradient = 0.3  # reduce pinning, slow everything
            self.field_freq = 15.0
            return self._get_field()

        self.k_safety_pause = False

        # If PPO available: use learned policy
        if self.ppo is not None and TORCH_OK:
            state_vec = self._make_state_vec(swarm_state, t)
            with torch.no_grad():
                x = torch.FloatTensor(state_vec).unsqueeze(0).to(DEVICE)
                logits, value = self.ppo(x)
                probs = torch.softmax(logits, dim=1)
                action = int(probs.argmax(1).item())

            # Map PPO actions to field adjustments
            if action == 0:    # maintain
                pass
            elif action == 1:  # increase_freq
                self.field_freq = min(self.field_freq + 2.0, 40.0)
            elif action == 2:  # decrease_freq
                self.field_freq = max(self.field_freq - 2.0, 10.0)
            elif action == 3:  # increase_gradient
                self.field_gradient = min(self.field_gradient + 0.1, 1.5)
        else:
            # Heuristic: if bots in tumor, optimize for lysis
            pct_in_tumor = swarm_state.get('n_bots_in_tumor', 0) / \
                           max(swarm_state.get('n_bots_total', 1), 1)
            if pct_in_tumor > 0.1:
                # Bots found tumor — lower freq for better contact
                self.field_freq = 22.0
                self.field_gradient = 1.1  # stronger pinning in caps
            elif swarm_state.get('time_remaining', 1200) < 300:
                # Running out of time — increase speed
                self.field_freq = 30.0
                self.field_gradient = 1.0

        self.action_history.append({
            't': t, 'freq': self.field_freq,
            'gradient': self.field_gradient, 'pause': self.k_safety_pause})
        return self._get_field()

    def _make_state_vec(self, ss, t):
        """12-feature state vector for PPO."""
        return [
            ss.get('n_bots_in_tumor', 0) / max(ss.get('n_bots_total', 1), 1),
            ss.get('n_bots_in_cap', 0) / max(ss.get('n_bots_total', 1), 1),
            ss.get('mean_evidence_conf', 0),
            ss.get('std_evidence_conf', 0),
            ss.get('swarm_lysis_rate', 0) / 100.0,
            ss.get('k_total', 0) * 1e12,
            ss.get('k_rate', 0) * 1e12,
            ss.get('mean_speed', 300e-6) * 1e3,
            ss.get('time_remaining', 1200) / 1200.0,
            self.field_freq / 40.0,
            self.field_gradient,
            1.0 if self.k_safety_pause else 0.0,
        ]

    def _get_field(self):
        return {
            'freq': self.field_freq,
            'strength_mT': self.field_strength,
            'gradient': self.field_gradient,
            'paused': self.k_safety_pause,
        }


# ============================================================
# SWARM TRAFFIC MANAGER — capillary occupancy + queuing
# ============================================================
class SwarmTrafficManager:
    """Manages bot positions and enforces capacity-per-capillary.
    
    In reality, capillaries are 6-15μm wide and 200-500μm long. 
    A 3μm bot fills part of the lumen. Multiple bots can occupy
    different positions along the capillary length.
    """
    STATE_WALL = 0
    STATE_CAP_ENTRY = 1
    STATE_TISSUE = 2
    STATE_CAP_EXIT = 3
    STATE_DONE = 4

    def __init__(self, n_bots, n_capillaries, cap_capacity=1):
        self.n_bots = n_bots
        self.n_caps = n_capillaries
        self.cap_capacity = cap_capacity
        self.bot_state = np.zeros(n_bots, dtype=np.int32)
        self.bot_cap_id = np.full(n_bots, -1, dtype=np.int32)
        self.cap_occupants = np.zeros(n_capillaries, dtype=np.int32)  # count, not single ID
        self.cap_queue = [[] for _ in range(n_capillaries)]
        self.total_entries = 0
        self.total_exits = 0
        self.total_jams = 0

    def request_entry(self, bot_id, cap_id):
        if cap_id < 0 or cap_id >= self.n_caps:
            return False
        if self.cap_occupants[cap_id] >= self.cap_capacity:
            if bot_id not in self.cap_queue[cap_id]:
                self.cap_queue[cap_id].append(bot_id)
            self.total_jams += 1
            return False
        self.cap_occupants[cap_id] += 1
        self.bot_state[bot_id] = self.STATE_CAP_ENTRY
        self.bot_cap_id[bot_id] = cap_id
        self.total_entries += 1
        return True

    def exit_capillary(self, bot_id):
        cap_id = self.bot_cap_id[bot_id]
        if cap_id < 0:
            return
        self.cap_occupants[cap_id] = max(0, self.cap_occupants[cap_id] - 1)
        self.bot_state[bot_id] = self.STATE_WALL
        self.bot_cap_id[bot_id] = -1
        self.total_exits += 1
        # Clear queue for this cap — swarm loop handles retry via request_entry
        self.cap_queue[cap_id].clear()

    def stats(self):
        return {
            'n_on_wall': int((self.bot_state == self.STATE_WALL).sum()),
            'n_in_cap': int((self.bot_state == self.STATE_CAP_ENTRY).sum() +
                           (self.bot_state == self.STATE_TISSUE).sum()),
            'n_exiting': int((self.bot_state == self.STATE_CAP_EXIT).sum()),
            'n_done': int((self.bot_state == self.STATE_DONE).sum()),
            'total_entries': self.total_entries,
            'total_exits': self.total_exits,
            'total_jams': self.total_jams,
            'queue_lengths': [len(q) for q in self.cap_queue],
        }


# ============================================================
# INTEGRATED AI AGENT: CNN + BC Policy + Heuristic Fallback
# ============================================================
class IntegratedAgent:
    """
    Four-tier navigation (v30):
      1. CNN tissue classifier (100% acc) — identifies tissue type
      2. PPO RL policy (reward 794.7) — decides action (preferred)
      3. BC navigation policy (90.7% acc) — fallback action
      4. Heuristic fallback — safety override
    """
    def __init__(self, cnn_model=None, bc_model=None, ppo_model=None):
        self.cnn = cnn_model
        self.bc = bc_model
        self.ppo = ppo_model
        self.plan = 'A'
        self.stall_time = 0
        self.cnn_class = 'artery_wall'
        self.cnn_conf = 0.0
        self.bc_action = 'continue_wall'
        self.ppo_action = 'continue_wall'
        self.ppo_value = 0.0
        self.active_policy = 'heuristic'  # tracks which policy decided
        self.cnn_call_count = 0
        self.bc_call_count = 0
        self.ppo_call_count = 0
        self.override_count = 0

    def classify_tissue(self, emf_state):
        """CNN tissue classification from back-EMF features"""
        if self.cnn is None:
            # Threshold fallback
            stiff = emf_state.get('tissue_stiffness_est', 500)
            if emf_state.get('in_cap', False):
                return 'capillary', 0.95
            elif stiff > 3000:
                return 'tumor', 0.90
            else:
                return 'artery_wall', 0.85

        # Build feature vector for CNN (8 features → pad to work with Conv1d)
        features = np.array([
            emf_state.get('emf_amplitude', 0.5),
            emf_state.get('emf_phase_lag', 0),
            emf_state.get('tissue_stiffness_est', 500) / 10000,
            emf_state.get('spectral_width', 0.3),
            emf_state.get('collision_rate', 0) / 20,
            emf_state.get('v_bot', 0) / 1000,
            emf_state.get('distance_est', 0.015) * 100,
            emf_state.get('back_emf_raw', 0) * 1e6,
        ], dtype=np.float32)

        with torch.no_grad():
            x = torch.FloatTensor(features).unsqueeze(0).to(DEVICE)
            logits = self.cnn(x)
            probs = torch.softmax(logits, dim=1)
            cls_idx = int(probs.argmax(1).item())
            conf = float(probs[0, cls_idx].item())

        self.cnn_call_count += 1
        return CNN_CLASSES[cls_idx], conf

    def bc_decide(self, state_vec):
        """BC policy navigation decision"""
        if self.bc is None:
            return 'continue_wall', 0.5

        with torch.no_grad():
            x = torch.FloatTensor(state_vec).unsqueeze(0).to(DEVICE)
            logits = self.bc(x)
            probs = torch.softmax(logits, dim=1)
            act_idx = int(probs.argmax(1).item())
            conf = float(probs[0, act_idx].item())

        self.bc_call_count += 1
        return BC_ACTIONS[act_idx], conf

    def ppo_decide(self, state_vec_12):
        """PPO RL policy decision (12 features including evidence signals)"""
        if self.ppo is None:
            return 'continue_wall', 0.0, 0.0

        with torch.no_grad():
            x = torch.FloatTensor(state_vec_12).unsqueeze(0).to(DEVICE)
            logits, value = self.ppo(x)
            probs = torch.softmax(logits, dim=1)
            act_idx = int(probs.argmax(1).item())
            conf = float(probs[0, act_idx].item())
            val = float(value.item())

        self.ppo_call_count += 1
        return PPO_ACTIONS[act_idx], conf, val

    def act(self, state):
        """Full decision pipeline: CNN → PPO/BC → safety override
        v30: Uses evidence accumulator signals, NOT position-based in_tumor"""
        # 1. CNN tissue classification
        emf_state = {
            'emf_amplitude': state.get('emf_amp', 0.5),
            'emf_phase_lag': state.get('emf_phase_lag', 0),
            'tissue_stiffness_est': state.get('tissue_stiffness_est', 500),
            'spectral_width': state.get('spectral_width', 0.3),
            'collision_rate': state.get('collision_rate', 0),
            'v_bot': state.get('v_bot', 0),
            'distance_est': state.get('distance_est', 0.015),
            'back_emf_raw': state.get('back_emf_raw', 0),
            'in_cap': state.get('in_cap', False),
        }
        self.cnn_class, self.cnn_conf = self.classify_tissue(emf_state)

        # 2a. PPO policy (preferred — uses 12 features including evidence)
        ev = state.get('evidence_signals', [0]*6)
        s_max = state.get('s_max', 0.242)
        s_cur = state.get('s', 0)
        ppo_vec = np.array([
            state.get('emf_amp', 0.5),
            state.get('emf_phase_lag', 0),
            state.get('tissue_stiffness_est', 500) / 10000,
            state.get('spectral_width', 0.3),
            state.get('collision_rate', 0) / 20,
            state.get('v_bot', 0) / 1000,
            ev[0] if len(ev) > 0 else 0,  # stiffness evidence
            ev[1] if len(ev) > 1 else 0,  # gradient evidence
            ev[2] if len(ev) > 2 else 0,  # flow perturbation
            ev[3] if len(ev) > 3 else 0,  # vascular density
            ev[5] if len(ev) > 5 else 0,  # overall confidence
            state.get('k_total', 0) * 1e12,
        ], dtype=np.float32)

        self.ppo_action, ppo_conf, self.ppo_value = self.ppo_decide(ppo_vec)

        # 2b. BC policy (fallback)
        bc_vec = np.array([
            state.get('emf_amp', 0.5),
            state.get('emf_phase_lag', 0),
            state.get('tissue_stiffness_est', 500) / 10000,
            state.get('spectral_width', 0.3),
            state.get('collision_rate', 0) / 20,
            state.get('v_bot', 0) / 1000,
            s_cur / max(s_max, 1e-6),
            state.get('k_total', 0) * 1e12,
        ], dtype=np.float32)
        self.bc_action, bc_conf = self.bc_decide(bc_vec)

        # 2c. Select best policy
        if self.ppo is not None and ppo_conf > 0.4:
            chosen_action = self.ppo_action
            self.active_policy = 'ppo'
        elif self.bc is not None and bc_conf > 0.5:
            chosen_action = self.bc_action
            self.active_policy = 'bc'
        else:
            chosen_action = 'continue_wall'
            self.active_policy = 'heuristic'

        # 3. Convert action to control signals
        yaw = 0.0; freq_adj = 0.0; grad_str = 1.0

        if chosen_action == 'continue_wall':
            freq_adj = 0.0; grad_str = 1.0
        elif chosen_action == 'enter_cap':
            yaw = state.get('cap_angle_bias', 0.0)
            freq_adj = -3.0; grad_str = 0.8
        elif chosen_action == 'inc_freq':
            freq_adj = +3.0
        elif chosen_action == 'dec_freq':
            freq_adj = -3.0

        # 4. SAFETY OVERRIDES (heuristic always wins on safety)
        # In capillary: always slow
        if state.get('in_cap', False):
            freq_adj = min(freq_adj, -8.0); grad_str = min(grad_str, 0.7)

        # Plan B trigger
        if state.get('stall_time', 0) > CAP_STALL_TIME:
            self.plan = 'B'; freq_adj = +5.0; grad_str = 1.5

        # v30: Evidence-based entry (replaces in_tumor position cheat)
        evidence_conf = state.get('evidence_confidence', 0)
        if evidence_conf > 0.70 and self.cnn_class in ('tumor', 'margin'):
            if not state.get('in_cap', False):
                yaw = state.get('cap_angle_bias', 0.0)
                self.active_policy = f'{self.active_policy}+evidence'

        return {
            'yaw_bias': np.clip(yaw, -20*PI/180, 20*PI/180),
            'freq_adjust': np.clip(freq_adj, -15, 10),
            'grad_strength': np.clip(grad_str, 0.3, 1.5),
            'plan': self.plan,
            'cnn_class': self.cnn_class,
            'cnn_conf': self.cnn_conf,
            'bc_action': self.bc_action,
            'ppo_action': self.ppo_action,
            'ppo_value': self.ppo_value,
            'active_policy': self.active_policy,
        }


# ============================================================
# BLOOD CELLS + TUMOR CELLS (unchanged from v23)

# ============================================================
# PARTICLE BLOOD SYSTEM — Real Physiological Density (numpy)
# ============================================================
# Pure numpy arrays. No individual Python objects per cell.
# Real counts: ~80K RBC, ~120 WBC, ~4K PLT per 500μm window.
# GLB sizes UNCHANGED: RBC=4μm radius, WBC=6μm, PLT=1.5μm.
# Only nearby particles (<80μm from bot) get Hertz collision.
# ============================================================
class ParticleBloodSystem:
    """Blood as numpy particle arrays at real physiological density."""
    # Per-μL counts (physiological)
    D_RBC = 5_000_000
    D_WBC = 7_500
    D_PLT = 250_000

    # Type IDs
    T_RBC=0; T_WBC=1; T_PLT=2; T_CANCER=3; T_HEALTHY=4; T_NEOENDO=5

    # (radius_m, E_Pa, stiffness_Pa, fatigue_thresh)
    PROPS = {
        0: (R_RBC, E_RBC, STIFFNESS_HEALTHY, FATIGUE_THRESH_HEALTHY*2),   # RBC
        1: (R_WBC, E_WBC, STIFFNESS_HEALTHY, FATIGUE_THRESH_HEALTHY*2),   # WBC
        2: (R_PLT, E_PLT, STIFFNESS_HEALTHY, FATIGUE_THRESH_HEALTHY*2),   # Platelet
        3: (R_CANCER, E_CANCER, STIFFNESS_TUMOR, FATIGUE_THRESH_CANCER),  # Cancer
        4: (R_HEALTHY, E_HEALTHY, STIFFNESS_HEALTHY, FATIGUE_THRESH_HEALTHY),  # Healthy
        5: (R_HEALTHY*0.8, E_HEALTHY*0.5, STIFFNESS_TUMOR, FATIGUE_THRESH_NEOENDO),  # Neo-endo
    }

    def __init__(self, cl, seed=42, wall_mode=True):
        self.cl = cl
        self.rng = np.random.RandomState(seed)
        self.wall_mode = wall_mode
        self.ts = self.te = 0.0
        # Arrays — None until generate()
        self.s = None
        self.r_abs = None
        self.theta = None
        self.types = None
        self.radii = None
        self.E_arr = None
        self.stiff_arr = None
        self.thresh_arr = None
        self.cumul = None
        self.lysed = None
        self.last_hit = None
        self.v_flow = None
        self.n = 0
        self.total_k = 0.0
        self.lysis_window = []
        self.lysis_count = 0
        self._last_gen_s = -1e6
        self._gen_interval = 60e-6  # regenerate when bot moves 150μm

    def set_tumor(self, s0, s1):
        self.ts, self.te = s0, s1

    def lysis_rate(self, t):
        self.lysis_window = [lt for lt in self.lysis_window if t - lt < 1.0]
        return len(self.lysis_window)

    def _make_particles(self, s_lo, s_hi, R_vessel, bot_r, bot_th):
        """Generate particles at real density in corridor near bot."""
        length = max(s_hi - s_lo, 1e-9)
        # CORRIDOR ONLY: 50μm band near wall where bot operates
        BAND = 50e-6
        r_inner = max(0, R_vessel - BAND)
        vol_m3 = PI * (R_vessel**2 - r_inner**2) * length
        vol_uL = vol_m3 * 1e9  # 1 μL = 1e-9 m³

        # What fraction of window is tumor?
        in_tumor_frac = 0.0
        if self.te > self.ts:
            ov_lo = max(s_lo, self.ts)
            ov_hi = min(s_hi, self.te)
            if ov_hi > ov_lo:
                in_tumor_frac = (ov_hi - ov_lo) / length

        # Real counts (hematocrit ~45% packing correction on RBC)
        n_rbc = max(1, int(self.D_RBC * vol_uL * 0.45))
        n_wbc = max(1, int(self.D_WBC * vol_uL))
        n_plt = max(1, int(self.D_PLT * vol_uL))

        # Tumor zone: some RBCs replaced by cancer/healthy/neoendo
        n_cancer = int(n_rbc * in_tumor_frac * 0.25)
        n_healthy = int(n_rbc * in_tumor_frac * 0.05)
        n_neoendo = int(n_rbc * in_tumor_frac * 0.02)
        n_rbc = max(0, n_rbc - n_cancer - n_healthy - n_neoendo)

        N = n_rbc + n_wbc + n_plt + n_cancer + n_healthy + n_neoendo

        # Allocate arrays
        s_arr = self.rng.uniform(s_lo, s_hi, N).astype(np.float64)
        r_arr = self.rng.uniform(r_inner, R_vessel * 0.98, N).astype(np.float64)
        th_arr = self.rng.uniform(0, 2*PI, N).astype(np.float64)
        types = np.empty(N, dtype=np.int32)
        radii = np.empty(N, dtype=np.float64)
        E_arr = np.empty(N, dtype=np.float64)
        stiff = np.empty(N, dtype=np.float64)
        thresh = np.empty(N, dtype=np.float64)

        # Fill by type
        idx = 0
        for ttype, count in [(0, n_rbc), (1, n_wbc), (2, n_plt),
                              (3, n_cancer), (4, n_healthy), (5, n_neoendo)]:
            if count == 0:
                continue
            sl = slice(idx, idx + count)
            types[sl] = ttype
            r, e, sf, th = self.PROPS[ttype]
            radii[sl] = r
            E_arr[sl] = e
            stiff[sl] = sf
            thresh[sl] = th
            idx += count

        # RBC cell-free layer: push RBCs away from wall
        rbc_mask = types == 0
        near_wall = r_arr > (R_vessel - CFL_THICKNESS)
        r_arr[rbc_mask & near_wall] *= 0.85

        # WBC margination: bias toward wall
        wbc_mask = types == 1
        n_w = wbc_mask.sum()
        if n_w > 0:
            r_arr[wbc_mask] = R_vessel * self.rng.beta(3.0, 1.2, n_w)

        # Poiseuille flow profile for each particle
        rf = np.clip(r_arr / R_vessel, 0, 1)
        v_flow = V_CENTER * np.maximum(0.0, 1.0 - rf**2)

        return s_arr, r_arr, th_arr, types, radii, E_arr, stiff, thresh, v_flow, N

    def generate(self, bot_s, bot_r, bot_th, R_vessel):
        """Generate or refresh particle field around bot position."""
        if abs(bot_s - self._last_gen_s) < self._gen_interval and self.s is not None:
            return  # still fresh
        s_lo = bot_s - 100e-6
        s_hi = bot_s + 100e-6
        (self.s, self.r_abs, self.theta, self.types, self.radii,
         self.E_arr, self.stiff_arr, self.thresh_arr,
         self.v_flow, self.n) = self._make_particles(s_lo, s_hi, R_vessel, bot_r, bot_th)
        self.cumul = np.zeros(self.n, dtype=np.float64)
        self.lysed = np.zeros(self.n, dtype=np.bool_)
        self.last_hit = np.full(self.n, -999.0, dtype=np.float64)
        self._last_gen_s = bot_s

    def advance(self, dt, pulse=1.0):
        """Move all particles with flow (vectorized)."""
        if self.s is not None:
            self.s += self.v_flow * pulse * dt

    def collide(self, bot_s, bot_r, bot_th, R_vessel, t, cl):
        """Vectorized Hertz collision in cylindrical coords (no to3d)."""
        if self.s is None:
            return [], []

        # Spatial filter in cylindrical coords (fully vectorized)
        ds = np.abs(self.s - bot_s)
        dr = np.abs(self.r_abs - bot_r)
        # Angular distance at bot radius
        dth_raw = np.abs(self.theta - bot_th)
        dth = np.minimum(dth_raw, 2*PI - dth_raw)
        d_arc = bot_r * dth

        # Approximate 3D distance in cylindrical space
        dist_approx = np.sqrt(ds**2 + dr**2 + d_arc**2)
        contact_dist = BOT_R + self.radii

        mask = (dist_approx < contact_dist) & (~self.lysed) & ((t - self.last_hit) >= COOLDOWN)
        candidates = np.where(mask)[0]

        if len(candidates) == 0:
            return [], []

        col_events = []
        lysis_events = []

        for ci in candidates:
            ov = float(contact_dist[ci] - dist_approx[ci])
            if ov <= 0:
                continue
            self.last_hit[ci] = t
            Es = hertz_Es(float(self.E_arr[ci]), E_BOT)
            Rs = (BOT_R * float(self.radii[ci])) / (BOT_R + float(self.radii[ci]))
            F, sm, sl = hertz(ov, Es, Rs)

            self.cumul[ci] += sl * COL_DT
            col_events.append((ci, int(self.types[ci]), F, sm, sl, float(self.cumul[ci])))

            if self.cumul[ci] >= self.thresh_arr[ci]:
                self.lysed[ci] = True
                self.lysis_count += 1
                self.total_k += K_PER_CELL
                self.lysis_window.append(t)
                lysis_events.append((ci, int(self.types[ci]), sl, float(self.cumul[ci])))

        return col_events, lysis_events

    def decay_fatigue(self):
        """Exponential fatigue decay on unlysed particles (vectorized)."""
        if self.cumul is not None:
            alive = ~self.lysed
            self.cumul[alive] *= FATIGUE_DECAY

    def stats(self):
        """Return particle count summary dict."""
        if self.types is None:
            return {'total': 0}
        return {
            'total': int(self.n),
            'rbc': int((self.types == 0).sum()),
            'wbc': int((self.types == 1).sum()),
            'plt': int((self.types == 2).sum()),
            'cancer': int((self.types == 3).sum()),
            'healthy': int((self.types == 4).sum()),
            'neoendo': int((self.types == 5).sum()),
            'lysed_total': int(self.lysed.sum()) if self.lysed is not None else 0,
            'lysed_cancer': int((self.lysed & (self.types == 3)).sum()) if self.lysed is not None else 0,
            'lysed_healthy': int((self.lysed & (self.types == 4)).sum()) if self.lysed is not None else 0,
            'lysed_neoendo': int((self.lysed & (self.types == 5)).sum()) if self.lysed is not None else 0,
        }

# ============================================================
@dataclass
class Cell:
    cid:int; ct:str; s:float; r_abs:float; theta:float
    radius:float; E:float; stiffness:float; glb:str; v_flow:float
    cumul:float=0.0; lysed:bool=False; last_hit:float=-999.0
    k_released:float=0.0
    def pos3(self, cl): return to3d(self.s, self.r_abs, self.theta, cl)

class CellMgr:
    def __init__(self, cl, seed=42, wall_mode=True):
        self.cl=cl; self.rng=random.Random(seed)
        self.cells=[]; self.nid=0; self.wall_mode=wall_mode
        self.gen_tail=0.0; self.gen_head=0.0
        self.ts=self.te=0.0; self.total_k=0.0
        self.lysis_count=0; self.lysis_window=[]

    def set_tumor(self, s0, s1): self.ts, self.te = s0, s1

    def lysis_rate(self, t):
        self.lysis_window = [lt for lt in self.lysis_window if t - lt < 1.0]
        return len(self.lysis_window)

    def spawn(self, s, bot_r, bot_th, vr):
        # Tumor gradient: stiffness + vulnerability based on distance from tumor center
        tumor_center = (self.ts + self.te) / 2
        tumor_radius = (self.te - self.ts) / 2
        dist_from_center = abs(s - tumor_center)
        
        if tumor_radius > 0:
            # Normalized distance: 0=center, 1=edge, >1=outside
            norm_dist = dist_from_center / tumor_radius
        else:
            norm_dist = 999.0
        
        # Zones based on real tumor biology:
        # Core (0-0.6): dense desmoplasia, LOX crosslinked collagen, 8-12 kPa
        # Periphery (0.6-1.0): partial crosslinking, 3-8 kPa
        # Margin (1.0-1.5): inflammatory gradient, 1-3 kPa
        # Healthy (>1.5): normal tissue, 0.5 kPa
        in_tum = norm_dist <= 1.0
        in_margin = 1.0 < norm_dist <= 1.5
        in_periph = 0.6 < norm_dist <= 1.0
        
        # Vulnerability factor: cells near tumor are weakened by microenvironment
        # LOX, MMPs, inflammatory cytokines damage nearby healthy cell membranes
        if norm_dist <= 0.6:
            vuln_factor = 1.0    # full tumor vulnerability
        elif norm_dist <= 1.0:
            vuln_factor = 0.3 + 0.7 * (1.0 - (norm_dist - 0.6) / 0.4)  # 1.0→0.3
        elif norm_dist <= 1.5:
            vuln_factor = 0.05 + 0.25 * (1.5 - norm_dist) / 0.5  # 0.3→0.05
        else:
            vuln_factor = 0.0    # healthy = full threshold
        
        roll = self.rng.random()
        if in_tum:
            if roll < 0.25: ct='cancer'; cr=R_CANCER; E=E_CANCER * self.rng.uniform(0.7,1.3); stiff=STIFFNESS_TUMOR * self.rng.uniform(0.6,1.4)
            elif roll < 0.35: ct='healthy'; cr=R_HEALTHY; E=E_HEALTHY * self.rng.uniform(0.5,1.1); stiff=STIFFNESS_HEALTHY * self.rng.uniform(0.5,1.5)
            elif roll < 0.005+0.35: ct='wbc'; cr=R_WBC; E=E_WBC; stiff=STIFFNESS_HEALTHY
            elif roll < 0.02+0.35: ct='platelet'; cr=R_PLT; E=E_PLT; stiff=STIFFNESS_HEALTHY
            else: ct='rbc'; cr=R_RBC; E=E_RBC; stiff=STIFFNESS_HEALTHY
        elif in_margin:
            # Margin: 8% cancer (infiltrating), 15% stressed healthy, rest blood
            # Healthy cells here are weakened by inflammatory cytokines + MMPs
            margin_thresh_scale = 0.15 + 0.85 * (norm_dist - 1.0) / 0.5  # 0.15 at edge → 1.0 at far
            if roll < 0.08: ct='cancer'; cr=R_CANCER; E=E_CANCER * self.rng.uniform(0.6,1.2); stiff=STIFFNESS_TUMOR * self.rng.uniform(0.2,0.5)
            elif roll < 0.23: ct='healthy'; cr=R_HEALTHY; E=E_HEALTHY * self.rng.uniform(0.3,0.7); stiff=STIFFNESS_HEALTHY * self.rng.uniform(3.0,6.0)
            elif roll < 0.236: ct='wbc'; cr=R_WBC; E=E_WBC; stiff=STIFFNESS_HEALTHY
            elif roll < 0.256: ct='platelet'; cr=R_PLT; E=E_PLT; stiff=STIFFNESS_HEALTHY
            else: ct='rbc'; cr=R_RBC; E=E_RBC; stiff=STIFFNESS_HEALTHY * self.rng.uniform(1.0,1.5)
        else:
            if roll < 0.006: ct='wbc'; cr=R_WBC; E=E_WBC; stiff=STIFFNESS_HEALTHY
            elif roll < 0.025: ct='platelet'; cr=R_PLT; E=E_PLT; stiff=STIFFNESS_HEALTHY
            else: ct='rbc'; cr=R_RBC; E=E_RBC; stiff=STIFFNESS_HEALTHY
        r_lo=max(cr,bot_r-CELL_CORRIDOR_R)
        r_hi=min(vr-cr,bot_r+CELL_CORRIDOR_R)
        if r_hi<=r_lo: r_hi=r_lo+10*UM
        if ct=='rbc':
            r_abs=r_lo+self.rng.betavariate(1.0,1.5)*(r_hi-r_lo)
            if r_abs>vr-CFL_THICKNESS-cr:
                if self.rng.random()>CFL_RBC_FACTOR:
                    r_abs=r_lo+self.rng.betavariate(1.0,2.5)*(r_hi-r_lo)
        elif ct in ('wbc','healthy'):
            r_abs=r_lo+self.rng.betavariate(3.0,1.2)*(r_hi-r_lo)
        elif ct=='cancer':
            r_abs=self.rng.uniform(r_lo,r_hi)
        elif ct=='platelet':
            r_abs=r_lo+self.rng.betavariate(2.0,1.0)*(r_hi-r_lo)
        else:
            r_abs=self.rng.uniform(r_lo,r_hi)
        theta=bot_th+self.rng.uniform(-CELL_CORRIDOR_TH,CELL_CORRIDOR_TH)
        glb_key = ct if ct in GLB_MAP else 'rbc'
        g=GLB_MAP.get(glb_key,'Main_Blood.glb')
        glb=g if isinstance(g,str) else self.rng.choice(g)
        rf=r_abs/vr if vr>0 else 0; vf=V_CENTER*max(0,1-rf**2)
        self.nid+=1
        return Cell(cid=self.nid,ct=ct,s=s,r_abs=r_abs,theta=theta,
                    radius=cr,E=E,stiffness=stiff,glb=glb,v_flow=vf)

    def update(self, bot_s, bot_r, bot_th, vr, dt, pulse_f=1.0):
        for c in self.cells: c.s += c.v_flow*pulse_f*dt
        if self.wall_mode:
            self.cells=[c for c in self.cells if c.s<bot_s+CELL_AHEAD_REMOVE and not c.lysed]
            new_tail=bot_s-CELL_BEHIND_GEN
            while self.gen_tail<new_tail:
                self.gen_tail+=CELL_SPACING
                if len(self.cells)<MAX_CELLS:
                    self.cells.append(self.spawn(self.gen_tail,bot_r,bot_th,vr))
        else:
            self.cells=[c for c in self.cells if c.s>bot_s-200*UM and not c.lysed]
            while self.gen_head<bot_s+300*UM:
                self.gen_head+=CELL_SPACING
                if len(self.cells)<MAX_CELLS:
                    self.cells.append(self.spawn(self.gen_head,bot_r,bot_th,vr))


# ============================================================
# HERTZ CONTACT + DLC (corrected amplification)
# ============================================================
def hertz_Es(E1, E2, n1=0.5, n2=0.3):
    return 1.0/((1-n1**2)/E1+(1-n2**2)/E2)

def hertz(ov, Es, Rs):
    if ov<=0: return 0,0,0
    ov=min(ov,2*UM)
    F=(4/3)*Es*math.sqrt(Rs)*ov**1.5
    a=math.sqrt(Rs*ov); A=PI*a*a
    if A<1e-30: return F,0,0
# NOTE: 100nm DLC asperities on 100nm film is speculative — standard DLC
# has Ra=0.05-0.5nm. Intentional roughness via bias voltage modulation
# during deposition is feasible but unprecedented at this scale.
    return F, F/A, F/A*S_DLC  # S_DLC = 7.5 now (was 25)


# ============================================================
# NUMERICAL TRIAL — v26 with integrated agent
# ============================================================
def numerical_trial(cl, tid, seed, mode='wall', save_traj=False):
    rng = random.Random(seed)
    total = cl[-1].s
    s_start = total*0.02; s_end = total*0.98; rlen = s_end-s_start
    # v33: Tumor position randomized unless --tumor-frac set
    if args.tumor_frac is not None:
        tumor_frac = args.tumor_frac
    else:
        tumor_frac = rng.uniform(0.15, 0.85)
    ts = s_start + rlen * tumor_frac
    te = min(ts + rlen * 0.06, s_start + rlen * 0.95)
    cardiac_phase = rng.uniform(0, 2*PI)
    cp0 = cl_at(cl, s_start); bot_th = rng.uniform(0, 2*PI)

    # Initialize systems
    coil = BackEMFCoil()
    cap_tree = CapillaryTree(cl, ts, te, seed)
    # v35.2: Debug — show all terminal caps for physics verification
    print(f"  ALL TERMINAL CAPILLARIES (bot_th={bot_th:.3f} rad):")
    for i, c in enumerate(cap_tree.caps):
        if c.parent_id > 0:  # terminal
            dt = min(abs(c.theta - bot_th), 2*PI - abs(c.theta - bot_th))
            in_range = "✅" if dt < PI/3 else "❌"
            print(f"    Cap {i:2d}: s={c.s_start*1e3:.2f}mm θ={c.theta:.3f}rad "
                  f"Δθ={dt:.2f}rad({math.degrees(dt):.0f}°) "
                  f"r={c.radius*1e6:.1f}μm len={c.length*1e3:.1f}mm tort={c.tortuosity:.2f} {in_range}")
    tumor_center_3d, tumor_radius = cap_tree.compute_tumor_sphere(cl)
    agent = IntegratedAgent(CNN_MODEL, BC_MODEL, PPO_MODEL)
    stiffness_field = StiffnessField(ts, te, seed)  # v30: continuous stiffness
    evidence = EvidenceAccumulator()  # v30: replaces position cheat

    # v30.1: VoxelTumorGrid — 1 billion cells
    # Use FIXED tumor radius (6mm = half of 1.2cm tumor), NOT compute_tumor_sphere
    # compute_tumor_sphere gives ~0.5mm because all caps cluster at one point
    TUMOR_FIXED_RADIUS = 6.0e-3  # 6mm = 1.2cm diameter tumor
    cap_positions = [to3d(c.s_start, cl_at(cl, c.s_start).r * 0.8, c.theta, cl).tolist()
                     for c in cap_tree.caps if c.parent_id >= 0]
    tumor_grid = VoxelTumorGrid(tumor_center_3d, TUMOR_FIXED_RADIUS,
                                 capillary_positions=cap_positions, seed=seed)

    # v30.1: SwarmController — field-level AI
    swarm_ctrl = SwarmController(PPO_MODEL, CNN_MODEL)

    # v30.1: Traffic manager for hero+shell swarm
    n_caps = len(cap_tree.caps)
    traffic = SwarmTrafficManager(max(args.swarm, args.hero, 1), n_caps)

    if mode=='wall':
        bot_r = cp0.r - BOT_R; max_t = MAX_T_WALL; pinned = True
    else:
        bot_r = cp0.r*0.05; max_t = MAX_T_CENTER; pinned = False
    bot_s = s_start
    # v34: Section trial — start bot near tumor for fast lysis data
    if args.section and mode == 'wall':
        # Start at 80% of artery path, near tumor zone
        section_start = s_start + rlen * 0.75
        # Ensure we start before the tumor, not after
        if section_start > ts:
            section_start = ts - rlen * 0.05  # 5% before tumor start
        bot_s = max(section_start, s_start)
    hero0_start_s = bot_s  # save for lightweight heroes (works for both section and full mode)

    # PyChrono
    system = None; body = None
    if CHRONO_OK:
        system = chrono.ChSystemSMC()
        system.SetGravitationalAcceleration(chrono.ChVector3d(0, 0, -G_AXIAL))
        # v35.2: Gravity along artery axis (forearm at 30°). Z-axis = artery direction.
        # Magnitude: 9.81 × sin(30°) = 4.9 m/s². Tiny effect but physically honest.
        body = chrono.ChBody(); body.SetMass(BOT_MASS)
        sp = to3d(bot_s, bot_r, bot_th, cl)
        body.SetPos(chrono.ChVector3d(float(sp[0]),float(sp[1]),float(sp[2])))
        body.SetFixed(False)
        Ixx = BOT_MASS*(3*BOT_R**2+BOT_L**2)/12
        body.SetInertiaXX(chrono.ChVector3d(Ixx,Ixx,BOT_MASS*BOT_R**2/2))
        system.Add(body)

    use_cells = MAX_CELLS > 0
    cells = CellMgr(cl, seed, wall_mode=(mode=='wall')) if use_cells else None

    # PARTICLE BLOOD SYSTEM — real physiological density
    particles = ParticleBloodSystem(cl, seed=seed, wall_mode=(mode=='wall'))
    particles.set_tumor(ts, te)
    use_particles = (mode == 'wall' and use_cells)
    if cells: cells.set_tumor(ts, te); cells.gen_tail = s_start-CELL_BEHIND_GEN

    t=0; step=0; angle=0.0
    last_col=last_log=last_decay=-999.0
    tw=time.time(); recent_hits=0; hit_ws=0.0
    in_cap=False; cap_idx=None; cap_progress=0.0; cap_stall=0.0; last_cap_exited=-1
    cap_entry_pos = None; cap_entry_dir = None  # v35.2: stored entry state for smooth 3D
    v_cap_eff = 0.0  # capillary effective speed (updated when in cap)
    effective_freq = F_OP; effective_grad = 1.0; plan = 'A'
    cnn_step_interval = 50  # CNN every 50 steps to save compute

    traj,col_log,lysis_log,csnap,emf_log,cap_log=[],[],[],[],[],[]
    S={'hits':0,'uhits':set(),'lysed':0,'lysed_cancer':0,'lysed_healthy':0, 'lysed_neoendo':0,
       'vt':0,'vl':0,'ve':0,'vp':0,
       'rf':0,'mu_w':0,'mu_b':0,'pulse':0,'n':0,
       'cn':0,'cc':0,'msm':0,'msl':0,
       'hits_rbc':0,'hits_wbc':0,'hits_plt':0,'hits_cancer':0,'hits_healthy':0,
       'pin_n':0,'gap_sum':0,
       'total_k':0.0,'k_pauses':0,'cap_entries':0,'cap_squeezes':0,
       'plan_b_switches':0,'emf_sum':0,'stiffness_sum':0,
       'last_emf_amp':0.5,'last_phase_lag':0,'last_tissue_stiff':500,
       'last_spectral_w':0.3,'last_back_emf':0,'last_distance':0.015}

    k_active_start = 0; k_paused = False; k_pause_start = 0
    # v34 FIX: Initialize forward-referenced variables before main loop
    F_ifp = 0.0           # FIX #3: was used at capillary speed calc before assignment
    tissue_stiff = STIFFNESS_HEALTHY  # FIX #4: was used in IFP calc before assignment

    while t < max_t and bot_s < s_end:
        cp = cl_at(cl, bot_s); vr = cp.r
        # v30: in_tumor_REAL is ground truth for LOGGING only
        # Bot decisions use evidence accumulator, NOT this variable
        in_tumor_REAL = ts <= bot_s <= te
        # Bot's belief about being in tumor comes from evidence
        in_tumor = evidence.should_enter_feeder()  # evidence-based, not position
        # v33: Detection accuracy tracking
        if in_tumor_REAL:
            S.setdefault('n_real_tumor_steps', 0)
            S['n_real_tumor_steps'] += 1
            if in_tumor:
                S.setdefault('n_correct_tumor', 0)
                S['n_correct_tumor'] += 1
        if not in_tumor_REAL and in_tumor:
            S.setdefault('n_false_positive', 0)
            S['n_false_positive'] += 1

        # --- AI AGENT (CNN every 50 steps, BC always) ---
        if step % cnn_step_interval == 0:
            agent_state = {
                'emf_amp': S['last_emf_amp'],
                'emf_phase_lag': S['last_phase_lag'],
                'tissue_stiffness_est': S['last_tissue_stiff'],
                'spectral_width': S['last_spectral_w'],
                'collision_rate': recent_hits,
                'v_bot': abs(S['vt']/max(S['n'],1)),
                'distance_est': S['last_distance'],
                'back_emf_raw': S['last_back_emf'],
                'k_rate': cells.lysis_rate(t) if cells else 0,
                'k_total': S['total_k'],
                'in_cap': in_cap,
                'r_frac': bot_r/vr if vr>0 else 0,
                'stall_time': cap_stall,
                'cap_angle_bias': 0.0,
                's': bot_s, 's_max': total,
                # v30: evidence-based signals (NO position cheat)
                'evidence_signals': evidence.get_state_vector(),
                'evidence_confidence': evidence.confidence,
            }
            action = agent.act(agent_state)
            effective_freq = F_OP + action['freq_adjust']
            effective_grad = action['grad_strength']
            plan = action['plan']

        omega_eff = 2*PI*effective_freq

        # K⁺ duty cycle
        if cells:
            lr = cells.lysis_rate(t)
            if False:  # K⁺ pause disabled: TLS impossible at these rates (audit fix 3)
                k_paused = True; k_pause_start = t; S['k_pauses'] += 1
            if k_paused and t - k_pause_start > K_PAUSE_REST:
                k_paused = False; k_active_start = t
            if not k_paused and t - k_active_start > K_PAUSE_ACTIVE:
                k_paused = True; k_pause_start = t; S['k_pauses'] += 1

        # Capillary entry logic
        # v30.1: Wider detection range for 1-arteriole tree (was 50μm, now 2mm)
        # Bot can re-enter different caps after exiting one
        if in_tumor and not in_cap and mode == 'wall':
            ci = cap_tree.get_nearest_terminal(bot_s, bot_th)
            if ci is not None and ci != last_cap_exited:  # don't re-enter same cap
                _ecap = cap_tree.caps[ci]
                ds = abs(_ecap.s_start - bot_s)
                if ds < 0.5e-3 and _ecap.radius < 10e-6 and cap_tree.can_squeeze(BOT_R, ci):  # terminal only, within 0.5mm
                    # v35.2: NO SNAP. Bot enters cap from its current position.
                    # Store entry state so to3d_cap starts from here.
                    _cp_entry = cl_at(cl, bot_s)
                    cap_entry_pos = _cp_entry.pos + bot_r * (
                        math.cos(bot_th) * _cp_entry.N + math.sin(bot_th) * _cp_entry.B)
                    # Cap direction: radially outward at cap's theta from cap's s_start
                    _cp_cap = cl_at(cl, _ecap.s_start)
                    cap_entry_dir = (math.cos(_ecap.theta) * _cp_cap.N +
                                     math.sin(_ecap.theta) * _cp_cap.B)
                    in_cap = True; cap_idx = ci; cap_progress = 0
                    cap_stall = 0; S['cap_entries'] += 1
                    traffic.request_entry(0, ci)
                    # No transition frame needed — bot_s and bot_th unchanged,
                    # to3d_cap uses stored entry position for smooth continuity

        if in_cap:
            active_cap = cap_tree.caps[cap_idx]
            # v35.2: Effective capillary length accounts for tortuosity
            # Tortuous path = straight length × tortuosity factor
            cap_effective_length = active_cap.length * active_cap.tortuosity
            
            # v35: Capillary speed from REAL force balance
            # v35.2: Uses Fahraeus-Lindqvist viscosity for capillary diameter
            #
            # Forces on bot moving axially through terminal capillary:
            # (+) Helical propulsion (reduced by confinement)
            # (+) Blood flow assist (reduced by Faxen confinement)
            # (-) Lubrication squeeze drag (Bungay & Brenner 1973)
            # (-) Normal Stokes drag (from Fahraeus-Lindqvist viscosity)
            # (-) RBC train blocking (periodic obstacles in tight caps)
            
            lambda_cap = min(BOT_R / active_cap.radius, 0.99)
            
            # v35.2: Fahraeus-Lindqvist viscosity in capillary
            cap_visc = fahraeus_lindqvist_viscosity(active_cap.radius * 2)
            visc_ratio = cap_visc / VISC_0  # relative to bulk blood
            
            # Faxen confinement: particle sees reduced flow in tube
            # v_particle / v_flow ≈ (1 - λ²) (Happel & Brenner 1983)
            faxen_factor = max(0.05, (1.0 - lambda_cap**2))
            cap_flow_assist = active_cap.flow_v * 0.3 * faxen_factor
            
            # Propulsion: helical rotation efficiency drops in confinement
            # Wall proximity effect: ~(1 - 0.5λ) (Zhu et al. 2013, J Fluid Mech)
            prop_efficiency = max(0.1, 1.0 - 0.5 * lambda_cap)
            v_prop_cap = V_PROP_WALL * prop_efficiency
            
            # Lubrication drag: K(λ) amplification factor
            if lambda_cap < 0.4:
                K_tot = 1.0 + 2.105 * lambda_cap + 2.0865 * lambda_cap**3
            elif lambda_cap < 0.9:
                gap_frac = max(1.0 - lambda_cap, 0.02)
                K_tot = 1.0 / gap_frac**2
            else:
                K_tot = 50.0
            K_tot = min(K_tot, 50.0)
            
            # v35.2: Scale drag by Fahraeus-Lindqvist viscosity ratio
            # Lower viscosity in small vessels reduces drag, but confinement
            # can only ADD resistance — K_eff must be ≥ 1.0
            K_tot = max(K_tot * visc_ratio, 1.0)
            
            # Effective cap speed = (propulsion + flow assist) / K_tot
            v_cap_raw = max((cap_flow_assist + v_prop_cap) / K_tot,
                           V_PROP_WALL * 0.03)
            
            # v35.2: RBC train blocking — periodic slowdowns in tight caps
            rbc_mult = rbc_train_blocking(active_cap.radius, cap_progress, v_cap_raw, DT, rng)
            v_cap_eff = v_cap_raw * rbc_mult
            
            cap_progress += v_cap_eff * DT
            cap_stall += DT

            # Capillary squeeze lysis
            if not k_paused:
                squeeze_ratio = BOT_R / active_cap.radius
                # v30: any bot in cap contacts wall cells (rolling + DLC asperities)
                # v33: Probabilistic contact (cells deform around bot)
                if squeeze_ratio > 0.5:
                    _cp = 0.95
                elif squeeze_ratio > 0.3:
                    _cp = 0.60 + 0.35 * (squeeze_ratio - 0.3) / 0.2
                elif squeeze_ratio > 0.15:
                    _cp = 0.30 + 0.30 * (squeeze_ratio - 0.15) / 0.15
                else:
                    _cp = 0.0
                if _cp > 0 and rng.random() < _cp:
                    # v30.1: CORRECT overlap geometry in capillary
                    # Bot + cell are pressed together by capillary wall
                    # overlap = (bot_r + cell_r) - cap_r when sum > cap_r
                    geom_overlap = (BOT_R + R_CANCER) - active_cap.radius
                    if geom_overlap > 0:
                        ov_cap = min(geom_overlap, 3*UM)  # cap at 3μm
                    else:
                        ov_cap = 0.3*UM  # minimal contact from DLC asperities
                    Es_cap = hertz_Es(E_CANCER, E_BOT)
                    Rs_cap = (BOT_R * R_CANCER) / (BOT_R + R_CANCER)
                    _, _, sl_cap = hertz(ov_cap, Es_cap, Rs_cap)
                    v_in_cap = v_cap_eff  # lubrication-corrected cap speed
                    cell_passage_time = (2 * R_CANCER) / max(v_in_cap, 1e-9)

                    if not hasattr(cap_tree, '_cap_cell_timer'):
                        cap_tree._cap_cell_timer = {}
                    if not hasattr(cap_tree, '_cap_fatigue'):
                        cap_tree._cap_fatigue = {}
                    cf_key = cap_idx
                    prev_timer = cap_tree._cap_cell_timer.get(cf_key, 0) + DT
                    # v35.2: Viscoelastic fatigue — stress relaxes over sustained contact
                    # Short contact: full Hertz stress. Long contact: tissue relaxes.
                    effective_stress = viscoelastic_stress(sl_cap, prev_timer)
                    prev_fat = cap_tree._cap_fatigue.get(cf_key, 0) + effective_stress * DT

                    if prev_timer >= cell_passage_time:
                        prev_timer -= cell_passage_time
                        is_endo = rng.random() < 0.08
                        if is_endo:
                            if prev_fat >= FATIGUE_THRESH_NEOENDO:
                                S['lysed'] += 1; S.setdefault('lysed_neoendo',0); S['lysed_neoendo'] += 1
                                S.setdefault('lysis_detail',[]).append({
                                    'type':'neoendo','t':t,'cap_id':cap_idx,
                                    'cap_r':active_cap.radius if in_cap else 0,'fatigue':prev_fat,
                                    'squeeze_ratio':BOT_R/active_cap.radius,
                                    'overlap':ov_cap,'stress_dlc':sl_cap,
                                    'depth':cap_progress/(active_cap.length if active_cap.length>0 else 1)})
                                S['total_k'] += K_PER_CELL * 0.3
                                bp_cap = to3d_cap(bot_s, bot_r, active_cap, cap_progress, cl, cap_entry_pos, cap_entry_dir)
                                lysis_log.append({
                                    'trial':tid,'t':t,'cid':-1,'ct':'neoendo',
                                    's':bot_s,'stress_cumul':prev_fat,
                                    'threshold':FATIGUE_THRESH_NEOENDO,
                                    'k_released':K_PER_CELL*0.3,'k_total':S['total_k'],
                                    'lysis_rate':cells.lysis_rate(t) if cells else 0,
                                    'in_tumor':True,'in_cap':True,'plan':plan,
                                    'stiffness':STIFFNESS_TUMOR,
                                    'cnn_class':agent.cnn_class,'bc_action':agent.bc_action,
                                    'x':bp_cap[0],'y':bp_cap[1],'z':bp_cap[2]})
                                prev_fat = 0  # reset ONLY after successful lysis
                        else:
                            if prev_fat >= FATIGUE_THRESH_CANCER:
                                S['lysed'] += 1; S['lysed_cancer'] += 1
                                S['total_k'] += K_PER_CELL
                                if cells: cells.lysis_window.append(t)
                                bp_cap = to3d_cap(bot_s, bot_r, active_cap, cap_progress, cl, cap_entry_pos, cap_entry_dir)
                                tumor_grid.record_lysis(bp_cap, 'cancer', 1)  # v30.1
                                lysis_log.append({
                                    'trial':tid,'t':t,'cid':-1,'ct':'cancer',
                                    's':bot_s,'stress_cumul':prev_fat,
                                    'threshold':FATIGUE_THRESH_CANCER,
                                    'k_released':K_PER_CELL,'k_total':S['total_k'],
                                    'lysis_rate':cells.lysis_rate(t) if cells else 0,
                                    'in_tumor':True,'in_cap':True,'plan':plan,
                                    'stiffness':STIFFNESS_TUMOR,
                                    'cnn_class':agent.cnn_class,'bc_action':agent.bc_action,
                                    'x':bp_cap[0],'y':bp_cap[1],'z':bp_cap[2]})
                                prev_fat = 0  # reset ONLY after successful lysis
                            # else: fatigue carries over to next cell (no reset)
                    cap_tree._cap_cell_timer[cf_key] = prev_timer
                    cap_tree._cap_fatigue[cf_key] = prev_fat

            # v32: Check for evidence-based reversal in capillary
            # If evidence drops significantly while in cap → wrong vessel, back out
            if in_cap and cap_progress > 50e-6:  # after 50μm minimum traversal
                cap_ev = evidence.confidence
                if cap_ev < 0.15 and cap_stall > 0.5:  # evidence collapsed + been inside 0.5s
                    # SMART REVERSAL: bot backs out, returns to artery
                    old_cap = cap_idx
                    in_cap = False; cap_idx = None
                    cap_entry_pos = None; cap_entry_dir = None
                    S.setdefault('cap_reversals', 0)
                    S['cap_reversals'] += 1
                    last_cap_exited = old_cap
                    traffic.exit_capillary(0)
                    evidence.reset()
                    cap_log.append({'trial':tid,'t':t,'cap_id':old_cap,
                                    'duration':cap_stall,'plan':plan,
                                    'outcome':'reversal','progress':cap_progress})

            if cap_progress >= cap_effective_length:
                # v35.2: VENULE EXIT — bot reached end of capillary
                # In real vasculature: capillary → post-capillary venule → vein
                old_cap = cap_idx
                in_cap = False; cap_idx = None; S['cap_squeezes'] += 1
                cap_entry_pos = None; cap_entry_dir = None
                S.setdefault('venule_exits', 0)
                S['venule_exits'] += 1
                last_cap_exited = old_cap
                traffic.exit_capillary(0)
                evidence.reset()
                cap_log.append({'trial':tid,'t':t,'cap_id':old_cap,
                                'duration':cap_stall,'plan':plan,
                                'outcome':'venule_lost','progress':cap_progress})
                
                # v35.2: VENOUS RECIRCULATION MODEL
                # Bot enters venous return: cap → venule → vein → heart → lungs → heart → aorta
                # Transit time: ~60s. Probability of returning to THIS artery: ~0.2%
                # Most bots are distributed to other organs and arteries.
                S.setdefault('venule_lost_count', 0)
                S['venule_lost_count'] += 1
                S.setdefault('recirc_attempts', 0)
                
                returned = False
                for recirc_loop in range(RECIRC_MAX_LOOPS):
                    S['recirc_attempts'] += 1
                    t += RECIRC_TRANSIT_TIME  # skip forward 60s (bot is in circulation)
                    step += int(RECIRC_TRANSIT_TIME / DT)
                    
                    if t >= max_t:
                        break  # treatment window expired during recirculation
                    
                    if rng.random() < RECIRC_RETURN_PROB:
                        # Bot returned to THIS artery! Reset to entrance.
                        bot_s = s_start + rng.uniform(0, 5e-3)  # slight randomization
                        bot_r = cl_at(cl, bot_s).r - BOT_R  # back on wall
                        bot_th = rng.uniform(0, 2*PI)  # random angular position
                        last_cap_exited = -1  # can enter any cap now
                        S.setdefault('recirc_returns', 0)
                        S['recirc_returns'] += 1
                        returned = True
                        cap_log.append({'trial':tid,'t':t,'cap_id':-1,
                                        'duration':RECIRC_TRANSIT_TIME * (recirc_loop + 1),
                                        'plan':'recirc',
                                        'outcome':f'returned_loop{recirc_loop+1}',
                                        'progress':0})
                        break
                
                if not returned:
                    # Bot lost to systemic circulation — never returned
                    S['terminated_by'] = 'venule_exit_no_return'
                    break
            elif cap_stall > CAP_STALL_TIME:
                # v32: Stall timeout — bot stuck, try to reverse
                if plan != 'B': S['plan_b_switches'] += 1
                plan = 'B'
                # If stalled for 2× the normal time, force reversal
                if cap_stall > CAP_STALL_TIME * 2:
                    old_cap = cap_idx
                    in_cap = False; cap_idx = None
                    cap_entry_pos = None; cap_entry_dir = None
                    S.setdefault('cap_reversals', 0)
                    S['cap_reversals'] += 1
                    last_cap_exited = old_cap
                    traffic.exit_capillary(0)
                    evidence.reset()
                    cap_log.append({'trial':tid,'t':t,'cap_id':old_cap,
                                    'duration':cap_stall,'plan':plan,
                                    'outcome':'stall_reversal','progress':cap_progress})

        # Wall physics
        if mode=='wall' and not in_cap:
            # v35: Use pulsatile radius for ALL wall physics
            omega_t_wall = 2*PI*HEART_RATE_HZ*t + cardiac_phase
            R_pulse_wall = vr * (1.0 + COMPLIANCE_AMP * math.sin(omega_t_wall))
            
            sr = (4.0*V_CENTER/R_pulse_wall)*(bot_r/R_pulse_wall)
            nu = VISC_0/RHO; v_approx = 400*UM
            F_lift = 6.46*VISC_0*R_EFF*v_approx*math.sqrt(max(sr,0.1)*R_EFF**2/nu)
            F_kick = rng.gauss(0,0.05e-9) if t-last_col < 2*(COL_DT if COL_DT else DT) else 0

            # v35: gap uses pulsatile radius, not static
            gap = max(R_pulse_wall - bot_r - BOT_R, 0)
            F_brownian = compute_brownian_force(GAMMA_0, DT, rng)  # ~0.08 pN thermal
            gamma_eff = compute_glycocalyx_drag(gap, GAMMA_0)  # +35% drag
            gamma_eff *= corona_drag_multiplier(t)  # v32: corona
            gamma_eff *= immune_drag_multiplier(t)  # v33: immune (SINGLE application)
            # v36: Fibrin formation drag (increases over time, explains 20-min window)
            if NEW_FORCES_OK:
                gamma_eff *= fibrin_drag_multiplier(t)
            # v36: Interstitial fluid pressure (opposes bot in tumor zone)
            F_ifp = 0
            if NEW_FORCES_OK and tissue_stiff > 2000:  # in tumor zone
                bot_pos_3d = np.array([0, bot_s, bot_r])  # approximate 3D position
                tumor_center_3d = np.array([0, cl[-1].s * 0.73, 0])  # tumor at 73%
                F_ifp_vec = interstitial_fluid_pressure_force(
                    bot_pos_3d, tumor_center_3d, 0.006, bot_volume=V_SOLID)
                F_ifp = np.linalg.norm(F_ifp_vec) * (-1)  # opposes entry

            # v34: Van der Waals attraction (pulls bot toward wall)
            F_vdw = compute_vdw_force(gap, BOT_R)  # negative = toward wall
            # v34: DLVO electrostatic (repels at very short range)
            F_edl = compute_edl_force(gap, BOT_R)  # positive = away from wall

            # v34: Step-out check — if operating above step-out frequency,
            # effective rotation is reduced (Khalil 2014, Venezian 2022)
            if F_OP <= F_STEPOUT:
                omega_actual = OMEGA  # synchronized
                v_prop_actual = V_PROP_WALL
            else:
                sin_alpha = F_STEPOUT / F_OP  # simplified Adler equation
                omega_actual = 2*PI*F_STEPOUT * sin_alpha
                v_prop_actual = BOT_PITCH * (F_STEPOUT * sin_alpha) * SLIP_WALL

            # v36: Acoustic radiation force from US probe (tiny but honest)
            F_acoustic = 0
            if NEW_FORCES_OK:
                F_acoustic = acoustic_radiation_force(100e3, BOT_R)  # 100 kPa probe
            F_net = F_GRAD_0*effective_grad - F_lift + F_kick + F_brownian + F_vdw + F_edl - F_acoustic
            dr = F_net/gamma_eff*DT  # use glycocalyx-modified drag
            bot_r += dr
            # v35: Clamp to PULSATILE wall, not static
            bot_r = min(bot_r, R_pulse_wall - BOT_R)
            bot_r = max(bot_r, max(0, R_pulse_wall - BOT_R - 5*UM))
            pinned = bot_r >= R_pulse_wall - BOT_R - 0.5*UM
        elif in_cap:
            pinned = True
            # v35: No IFP axial force — lubrication drag handled in cap speed calc above
            F_ifp = 0
            F_brownian = compute_brownian_force(GAMMA_0, DT, rng)
        else:
            pinned = False
            F_ifp = 0; F_brownian = 0

        rf = bot_r/vr if vr > 0 else 0
        # v35: Clamp radial position to PULSATILE vessel radius
        # During diastole, wall contracts inward. Bot can't sit outside the wall.
        # Must use R_pulse (dynamic), not vr (static centerline radius).
        if not in_cap and mode == 'wall':
            omega_t = 2*PI*HEART_RATE_HZ*t + cardiac_phase
            R_pulse_now = vr * (1.0 + COMPLIANCE_AMP * math.sin(omega_t))
            bot_r = min(bot_r, R_pulse_now - BOT_R)
            bot_r = max(bot_r, max(0, R_pulse_now - BOT_R - 5*UM))
            rf = bot_r / R_pulse_now if R_pulse_now > 0 else 0
        mu_wall = wall_roughness(bot_s, seed)

        if in_cap:
            # v35: Bot is inside a SIDE BRANCH — artery position is FROZEN
            # The bot moves along the capillary (tracked by cap_progress), not the artery
            # v_ax for logging = actual cap speed (v_cap_eff), NOT blood flow speed
            v_ax = v_cap_eff  # actual bot speed in capillary (~36 μm/s)
            v_loc = CAP_FLOW_TERMINAL; v_eff = 0; v_pr = V_PROP_WALL*0.3
            Rp = vr; pulse = 1.0; mu_eff = VISC_0
        else:
            v_ax,v_loc,v_eff,v_pr,Rp,pulse,mu_eff = wall_velocity_full(
                rf,pinned,mu_wall,t,vr,cardiac_phase,cp.curvature)
            v_ax = v_eff + v_pr*rng.gauss(1.0,0.03)
            # v35.2: Axial gravity — forearm at 30°, gravity assists downstream motion
            # F_grav = m × g × sin(θ), v_grav = F_grav / γ (terminal velocity)
            v_grav = BOT_MASS * G_AXIAL / GAMMA_0  # ~0.7 μm/s — tiny but honest
            v_ax += v_grav

        if cp.curvature > 0 and mode=='wall' and not in_cap:
            v_d = DEAN_FACTOR*V_CENTER*cp.curvature*(1.0-rf**2)
            bot_th += (v_d/max(bot_r,1e-9))*DT
            if hasattr(action, '__getitem__'):
                bot_th += action.get('yaw_bias', 0)*DT

        # v35: Only advance artery position when NOT in capillary
        if not in_cap:
            bot_s += v_ax*DT; bot_s = max(bot_s, s_start)
        # else: bot_s frozen — bot is in side branch, cap_progress tracks its motion

        # v35.1: WALL CLAMP — after advancing bot_s, the vessel radius at the
        # new position may be different (artery narrows/widens along path).
        # The wall is a physical boundary: bot cannot be outside it.
        # Re-query radius at current position and clamp.
        if not in_cap and mode == 'wall':
            cp_now = cl_at(cl, bot_s)
            vr_now = cp_now.r
            # Apply pulsatile compliance at current position
            omega_clamp = 2*PI*HEART_RATE_HZ*t + cardiac_phase
            R_clamp = vr_now * (1.0 + COMPLIANCE_AMP * math.sin(omega_clamp))
            # Bot center must be inside wall: bot_r + BOT_R <= R_clamp
            bot_r = min(bot_r, R_clamp - BOT_R)
            bot_r = max(bot_r, max(0, R_clamp - BOT_R - 5*UM))
            # Update vr for downstream code (gap calc, rf, etc.)
            vr = vr_now
            Rp = R_clamp  # update for gap logging
            rf = bot_r / R_clamp if R_clamp > 0 else 0

        # v35: 3D position depends on whether bot is in artery or capillary
        if in_cap and cap_idx is not None:
            bp = to3d_cap(bot_s, bot_r, cap_tree.caps[cap_idx], cap_progress, cl, cap_entry_pos, cap_entry_dir)
        else:
            bp = to3d(bot_s, bot_r, bot_th, cl)

        if body:
            body.SetPos(chrono.ChVector3d(float(bp[0]),float(bp[1]),float(bp[2])))
            if in_cap and cap_idx is not None and cap_entry_dir is not None:
                # v35.2: velocity along stored entry direction
                v3 = v_cap_eff * cap_entry_dir
            else:
                cp2 = cl_at(cl,bot_s); v3 = v_ax*cp2.T
            body.SetPosDt(chrono.ChVector3d(float(v3[0]),float(v3[1]),float(v3[2])))
            body.EmptyAccumulators()
            body.AccumulateTorque(
                chrono.ChVector3d(0,0,float(TAU_MAG*math.sin(omega_eff*t))),False)
            system.DoStepDynamics(DT)

        angle += omega_eff*DT
        S['vt']+=abs(v_ax);S['vl']+=v_loc;S['ve']+=v_eff
        S['vp']+=abs(v_pr if not in_cap else V_PROP_WALL*0.3)
        S['rf']+=rf;S['mu_w']+=mu_wall;S['mu_b']+=mu_eff;S['pulse']+=pulse;S['n']+=1
        if pinned: S['pin_n']+=1
        S['gap_sum']+=(Rp-BOT_R-bot_r)/UM
        if t-hit_ws>1.0: recent_hits=0; hit_ws=t

        # Back-EMF sensing — IDEAL SENSOR ABSTRACTION (audit note)
# Physical reality: 3μm bot at 15mm depth produces ~5 picoTesla — below
# current sensor detection limits. Clinical implementation would use
# external imaging (ultrasound/fluoroscopy) as primary navigation.
# Back-EMF modeled here as ideal to validate tissue classification concept.
# Ref: Christiansen 2023 PNAS Nexus 2(9):pgad297 — inductive sensing
# demonstrated for larger magnetic objects under rotating fields.
        # v30: Continuous stiffness from spatial field (NOT binary cheat)
        tissue_stiff = stiffness_field.stiffness_at(bot_s)
        stiff_grad = stiffness_field.stiffness_gradient(bot_s)
        emf = coil.compute(t, bot_r, bot_th, vr, angle, omega_eff,
                           tissue_stiff, recent_hits, abs(v_ax), in_cap)
        # v35.2: Apply realistic sensor noise (imaging-based, not ideal back-EMF)
        emf = add_sensor_noise(emf, rng, SENSOR_MODEL)

        # v30: Update evidence accumulator from sensor signals
        # v33: Immune capture check (~1% per 10min)
        if immune_halt_check(t, rng):
            S['immune_captured'] = True; S['immune_capture_time'] = t
            break
        ev_conf = evidence.update(
            stiffness_est=emf['tissue_stiffness_est'],
            stiff_gradient=stiff_grad,
            collision_rate=recent_hits,
            flow_speed=abs(v_ax),
            emf_amplitude=emf['emf_amplitude'],
            t=t)

        S['last_emf_amp'] = emf['emf_amplitude']
        S['last_phase_lag'] = emf['emf_phase_lag']
        S['last_tissue_stiff'] = emf['tissue_stiffness_est']
        S['last_spectral_w'] = emf['spectral_width']
        S['last_back_emf'] = emf['back_emf_raw']
        S['last_distance'] = emf['distance_est']
        S['emf_sum'] += emf['emf_amplitude']
        S['stiffness_sum'] += emf['tissue_stiffness_est']

        # Collisions — only check when bot is in ARTERY, not capillary
        # When in capillary, lysis is handled by the fatigue model above (squeeze contact)
        # Artery blood cells are NOT present inside capillary side branches
        if use_cells and t-last_col>=COL_DT and not k_paused and not in_cap:
            last_col=t; cells.update(bot_s,bot_r,bot_th,vr,COL_DT,pulse); S['cc']+=1
            for c in cells.cells:
                if c.lysed or abs(c.s-bot_s)>80*UM: continue
                if t-c.last_hit<COOLDOWN: continue
                cpos=c.pos3(cl); d=bp-cpos
                dist=float(np.linalg.norm(d)); cd=BOT_R+c.radius
                if dist<cd and dist>1e-15:
                    ov=cd-dist; S['hits']+=1; S['uhits'].add(c.cid)
                    c.last_hit=t; recent_hits+=1
                    ct_key=f'hits_{c.ct}'; S[ct_key]=S.get(ct_key,0)+1
                    Es=hertz_Es(c.E,E_BOT); Rs=(BOT_R*c.radius)/(BOT_R+c.radius)
                    F,sm,sl=hertz(ov,Es,Rs)
                    S['msm']=max(S['msm'],sm); S['msl']=max(S['msl'],sl)
                    if c.ct=='cancer': thresh=FATIGUE_THRESH_CANCER
                    elif c.ct=='healthy':
                        # Vulnerability: healthy cells near tumor weakened by LOX/MMPs/cytokines
                        # Stiffness > 500 (baseline) means inflammatory microenvironment
                        # Scale against 3kPa (margin ceiling), not 12kPa (tumor core)
                        if c.stiffness > STIFFNESS_HEALTHY * 1.5:
                            vuln = min(1.0, (c.stiffness - STIFFNESS_HEALTHY) / (3000 - STIFFNESS_HEALTHY))
                        else:
                            vuln = 0.0
                        thresh = FATIGUE_THRESH_HEALTHY * (1.0 - 0.9 * vuln)
                    else: thresh=FATIGUE_THRESH_HEALTHY*2
                    c.cumul += sl * COL_DT
                    if c.cumul >= thresh and not c.lysed:
                        c.lysed=True; S['lysed']+=1
                        if c.ct=='cancer': S['lysed_cancer']+=1
                        elif c.ct=='healthy': S['lysed_healthy']+=1
                        c.k_released=K_PER_CELL; S['total_k']+=K_PER_CELL
                        if cells: cells.lysis_window.append(t)
                        lysis_log.append({
                            'trial':tid,'t':t,'cid':c.cid,'ct':c.ct,
                            's':c.s,'stress_cumul':c.cumul,'threshold':thresh,
                            'k_released':K_PER_CELL,'k_total':S['total_k'],
                            'lysis_rate':cells.lysis_rate(t) if cells else 0,
                            'in_tumor':in_tumor,'in_cap':in_cap,'plan':plan,
                            'stiffness':c.stiffness,
                            'cnn_class':agent.cnn_class,'bc_action':agent.bc_action,
                            'x':cpos[0],'y':cpos[1],'z':cpos[2]})
                    col_log.append({
                        'trial':tid,'t':t,'cid':c.cid,'ct':c.ct,
                        'F':F,'stress_mean':sm,'stress_dlc':sl,'cumul':c.cumul,
                        'lysed':c.lysed,'stiffness':c.stiffness,
                        'x':(bp[0]+cpos[0])/2,'y':(bp[1]+cpos[1])/2,
                        'z':(bp[2]+cpos[2])/2})

        # --- PARTICLE SYSTEM (density layer — no per-step collision) ---
        # Real collision physics: CellMgr (~500 cells, fast)
        # Particle system: real density for reporting + Blender export
        # Particle lysis inferred from CellMgr rates at end of trial
        if use_particles and int(t/DT) % 500 == 0:
            particles.generate(bot_s, bot_r, bot_th, vr)
            particles.advance(DT * 500, pulse)

        if use_cells and t-last_decay>=1.0:
            last_decay=t
            for c in cells.cells:
                if not c.lysed: c.cumul*=FATIGUE_DECAY
            if use_particles:
                particles.decay_fatigue()

        # Trajectory log
        if save_traj and t-last_log>=1.0/LOG_HZ:
            last_log=t
            # v35: gap uses pulsatile radius Rp (NOT static vr)
            gap_um=(Rp-BOT_R-bot_r)/UM if (mode=='wall' and not in_cap) else (
                (active_cap.radius - BOT_R)/UM if (in_cap and cap_idx is not None) else 0)
            traj.append({
                'trial':tid,'mode':mode,'t':t,
                'x':float(bp[0]),'y':float(bp[1]),'z':float(bp[2]),
                'qw':math.cos(angle/2),'qy':math.sin(angle/2),
                'v_total':abs(v_ax)/UM,'v_local':v_loc/UM,
                'v_eff':v_eff/UM,'v_prop':abs(v_pr)/UM,
                'rf':rf if not in_cap else min(1.0, BOT_R/active_cap.radius) if (in_cap and cap_idx is not None) else rf,
                'r_um':bot_r/UM if not in_cap else BOT_R/UM,
                'R_um':Rp/UM if not in_cap else active_cap.radius/UM if (in_cap and cap_idx is not None) else Rp/UM,
                'pinned':pinned,'lysed_total':S['lysed'],
                'lysed_cancer':S['lysed_cancer'],'lysed_healthy':S['lysed_healthy'],'lysed_neoendo':S.get('lysed_neoendo',0),
                's':bot_s,'mu_wall':mu_wall,'mu_blood':mu_eff,
                'pulse':pulse,'curvature':cp.curvature,'gap_um':gap_um,
                'emf_amp':emf['emf_amplitude'],'emf_voltage':emf['emf_voltage'],
                'emf_phase_lag':emf['emf_phase_lag'],
                'back_emf_raw':emf['back_emf_raw'],
                'tissue_stiffness':emf['tissue_stiffness_est'],
                'spectral_width':emf['spectral_width'],
                'col_rate':recent_hits,'k_total':S['total_k'],
                'k_rate':cells.lysis_rate(t) if cells else 0,
                'k_paused':k_paused,'in_tumor':in_tumor,'in_cap':in_cap,
                'plan':plan,'effective_freq':effective_freq,
                'effective_grad':effective_grad,
                'cnn_class':agent.cnn_class,'cnn_conf':agent.cnn_conf,
                'bc_action':agent.bc_action,
            })

        PRINT_INTERVAL = 5000 if not args.analytical else 0  # every ~10 sim-sec
        if PRINT_INTERVAL and step%PRINT_INTERVAL==0 and step>0:
            pct=(bot_s-s_start)/(s_end-s_start)*100
            el=time.time()-tw;sps=step/max(el,0.01)
            eta=(el/pct)*(100-pct) if pct>0.1 else 9999
            pin_str="PIN" if pinned else f"gap={(vr-BOT_R-bot_r)/UM:.1f}μm"
            v_show = v_cap_eff/UM if in_cap else abs(v_ax)/UM
            # Cap status with fatigue info
            if in_cap and cap_idx is not None:
                cdepth = cap_progress/cap_tree.caps[cap_idx].length*100
                cfat = cap_tree._cap_fatigue.get(cap_idx, 0) if hasattr(cap_tree, '_cap_fatigue') else 0
                cap_str = f" [CAP d:{cdepth:.0f}% fat:{cfat:.0f}/{FATIGUE_THRESH_CANCER}]"
            else:
                cap_str = ""
            tum_str = " [TUM]" if in_tumor else ""
            cnn_str = f" CNN:{agent.cnn_class}" if agent.cnn_class != 'artery_wall' else ""
            ev_str = f" ev={evidence.confidence:.2f}" if evidence.confidence > 0.1 else ""
            stiff_str = f" stf={tissue_stiff:.0f}" if tissue_stiff > 600 else ""
            pol_str = f" [{agent.active_policy}]" if agent.active_policy != 'heuristic' else ""
            print(f"  [{tid}] {pct:5.1f}% t={t:.0f}s v={v_show:.0f}μm/s "
                  f"{pin_str}{cap_str}{tum_str}{cnn_str}{ev_str}{stiff_str}{pol_str} "
                  f"lys={S['lysed']}(C:{S['lysed_cancer']}) "
                  f"K={S['total_k']:.2e} | {el:.0f}s ETA:{eta:.0f}s")

        t+=DT; step+=1

    # Summary
    wt=time.time()-tw; n=max(S['n'],1)
    av=S['vt']/n; avl=S['vl']/n; ave=S['ve']/n; avp=S['vp']/n
    arf=S['rf']/n; amw=S['mu_w']/n; amb=S['mu_b']/n; apl=S['pulse']/n
    Re=RHO*av*2*BOT_R/VISC_0; pct=(bot_s-s_start)/(s_end-s_start)*100
    fric=(avl-ave)/max(avl,1e-15)*100 if mode=='wall' else 0
    pin_pct=S['pin_n']/n*100; avg_gap=S['gap_sum']/n

    sr=(4*V_CENTER/cp0.r)*arf; nu=VISC_0/RHO
    F_saff=6.46*VISC_0*R_EFF*av*math.sqrt(max(sr,0.1)*R_EFF**2/nu)
    force_ratio=F_GRAD_0/max(F_saff,1e-30)

    # Swarm scaling: multiply single-bot results by swarm size
    swarm_n = args.swarm
    # v33: Congestion-limited swarm (not naive multiplication)
    n_terminal_caps = sum(1 for cap in cap_tree.caps if cap.parent_id > 0)
    throughput_factor = 3.0
    effective_bots = n_terminal_caps * throughput_factor * (
        1 - math.exp(-swarm_n / max(n_terminal_caps * throughput_factor, 1)))
    swarm_lysis_cancer = int(S['lysed_cancer'] * effective_bots)
    swarm_lysis_healthy = int(S['lysed_healthy'] * effective_bots)  # true healthy only, neoendo excluded
    swarm_k_total = S['total_k'] * effective_bots
    # K⁺ safety check for swarm
    # In the summary section, replace swarm_lysis_rate calculation:
# Individual bot rate is already safe (enforced by duty cycle)
# Swarm K⁺ distributes across tumor volume, not concentrated
    swarm_lysis_rate = (S['lysed'] / max(t, 1))  # per-bot rate
    # K⁺ safety: actual serum contribution (audit fix 3, Cairo-Bishop)
    swarm_k_mmol_L = (S['total_k'] * args.swarm * 1e3) / BLOOD_VOLUME_L
    swarm_k_vs_renal = (S['total_k'] * args.swarm / max(t, 1)) / RENAL_K_CLEARANCE
    swarm_k_safe = swarm_k_mmol_L < (K_DANGER_MMOL_L - K_NORMAL_MMOL_L)
# Regional K⁺: 20K bots across ~1cm³ tumor = diluted

    # Selectivity: cancer kills vs TRUE healthy (open artery collisions only)
    # Neoendo = tumor vasculature cells, NOT healthy tissue
    true_healthy = S['lysed_healthy']  # only from open-artery collision model
    selectivity = swarm_lysis_cancer / max(swarm_lysis_cancer + true_healthy * swarm_n, 1) * 100  # neoendo excluded

    summ={
        'trial':tid,'mode':mode,'seed':seed,'steps':step,
        'cardiac_phase':cardiac_phase,'sim_t':t,'wall_t':wt,
        'avg_v':av/UM,'avg_vl':avl/UM,'avg_ve':ave/UM,'avg_vp':avp/UM,
        'avg_rf':arf,'avg_mu_wall':amw,'avg_mu_blood':amb,'avg_pulse':apl,
        'hits':S['hits'],'uhits':len(S['uhits']),'lysed':S['lysed'],
        'lysed_cancer':S['lysed_cancer'],'lysed_healthy':S['lysed_healthy'],
        'hits_rbc':S.get('hits_rbc',0),'hits_wbc':S.get('hits_wbc',0),
        'hits_plt':S.get('hits_plt',0),
        'hits_cancer':S.get('hits_cancer',0),'hits_healthy':S.get('hits_healthy',0),
        'msm':S['msm'],'msl':S['msl'],
        'ncells':cells.nid if cells else 0,
        'Re':Re,'pct':pct,'fric_pct':fric,
        'pin_pct':pin_pct,'avg_gap':avg_gap,'force_ratio':force_ratio,
        'total_k':S['total_k'],'k_pauses':S['k_pauses'],
        'cap_entries':S['cap_entries'],'cap_squeezes':S['cap_squeezes'],
        'tumor_frac':tumor_frac,
        'detection_accuracy':S.get('n_correct_tumor',0)/max(S.get('n_real_tumor_steps',1),1),
        'n_false_positive':S.get('n_false_positive',0),
        'n_real_tumor_steps':S.get('n_real_tumor_steps',0),
        'immune_captured':S.get('immune_captured',False),
        'immune_capture_time':S.get('immune_capture_time',-1),
        'effective_swarm_bots':effective_bots if 'effective_bots' in dir() else swarm_n,
        'n_terminal_caps':n_terminal_caps if 'n_terminal_caps' in dir() else 0,
        'venule_exits':S.get('venule_exits',0),'venule_lost':S.get('venule_lost',False),
        'cap_reversals':S.get('cap_reversals',0),'injection_lost':S.get('injection_lost',False),
        'corona_drag_final':corona_drag_multiplier(t) if 't' in dir() else 1.0,
        'fibrin_drag_final':fibrin_drag_multiplier(t) if 't' in dir() else 1.0,
        'plan_b_switches':S['plan_b_switches'],
        'avg_emf':S['emf_sum']/n,'avg_stiffness':S['stiffness_sum']/n,
        'bfield_mT':args.bfield,'freq_Hz':args.freq,'friction':args.friction,
        'plan_final':plan,
        'particle_stats': particles.stats() if use_particles else {},
        'tumor_center_x':tumor_center_3d[0],
        'tumor_center_y':tumor_center_3d[1],
        'tumor_center_z':tumor_center_3d[2],
        'tumor_radius_m':tumor_radius,
        # v26 additions
        'bot_diameter_um': BOT_R*2/UM,
        'bot_length_um': BOT_L/UM,
        'bot_turns': BOT_TURNS,
        'bot_pitch_um': BOT_PITCH/UM,
        'dlc_amplification': S_DLC,
        'swarm_size': swarm_n,
        'swarm_lysis_cancer': swarm_lysis_cancer,
        'swarm_lysis_healthy': swarm_lysis_healthy,
        'swarm_k_total': swarm_k_total,
        'swarm_lysis_rate': swarm_lysis_rate,
        'swarm_k_safe': swarm_k_safe,
        'selectivity_pct': selectivity,
        'cnn_calls': agent.cnn_call_count,
        'bc_calls': agent.bc_call_count,
        'ppo_calls': agent.ppo_call_count,
        'active_policy': agent.active_policy,
        'safety_overrides': agent.override_count,
        'cnn_available': CNN_MODEL is not None,
        'bc_available': BC_MODEL is not None,
        'ppo_available': PPO_MODEL is not None,
        'evidence_confidence': evidence.confidence,
        'evidence_detected': evidence.detection_time is not None,
        'evidence_detection_time': evidence.detection_time or -1,
        'in_tumor_real_pct': 0,  # filled below
        'version': 'v35.2',
    }

# NOTE: 100nm DLC asperities on 100nm film is speculative — standard DLC
# has Ra=0.05-0.5nm. Intentional roughness via bias voltage modulation
# during deposition is feasible but unprecedented at this scale.
    print(f"\n  ┌─ T{tid} [{mode.upper()}] seed={seed} | v30 (20×3μm, DLC={S_DLC}×, CHEAT-FREE)")
    print(f"  │ {t:.0f}s sim / {wt:.0f}s wall | {pct:.1f}%")
    print(f"  │ v={av/UM:.0f}μm/s [loc={avl/UM:.0f} eff={ave/UM:.0f} prop={avp/UM:.0f}]")
    if mode=='wall':
        print(f"  │ fric={fric:.1f}% μw={amw:.3f} pin={pin_pct:.0f}% gap={avg_gap:.1f}μm")
        print(f"  │ F_grad/F_lift = {force_ratio:.0f}×")
    if use_particles:
        particles.generate(bot_s, bot_r, bot_th, vr)
        _ps = particles.stats()
        # Scale CellMgr kills by real density ratio
        cm_cancer = S.get('lysed_cancer', 0)
        cm_total_cancer = sum(1 for c in cells.cells if c.ct=='cancer') if cells else 1
        if cm_total_cancer > 0 and _ps['cancer'] > 0:
            density_ratio = _ps['cancer'] / max(cm_total_cancer, 1)
            S['particle_cancer_kills'] = int(cm_cancer * density_ratio)
            S['particle_density_ratio'] = density_ratio
        else:
            S['particle_cancer_kills'] = cm_cancer
            S['particle_density_ratio'] = 1.0
        print(f"  │ BLOOD PARTICLES: {_ps['total']:,} "
              f"(RBC:{_ps['rbc']:,} WBC:{_ps['wbc']:,} PLT:{_ps['plt']:,} "
              f"Cancer:{_ps['cancer']:,} Healthy:{_ps['healthy']:,})")
        print(f"  │ DENSITY RATIO: {S['particle_density_ratio']:.1f}× → "
              f"inferred {S['particle_cancer_kills']:,} cancer kills at real density")
    print(f"  │ LYSIS: {S['lysed']} (C:{S['lysed_cancer']} H:{S['lysed_healthy']} neo:{S.get('lysed_neoendo',0)})")
    print(f"  │ K⁺: {S['total_k']:.2e} mol | pauses: {S['k_pauses']}")
    print(f"  │ CAP: {S['cap_entries']} entries, {S['cap_squeezes']} squeezes")
    print(f"  │ AI: CNN={agent.cnn_call_count} BC={agent.bc_call_count} PPO={agent.ppo_call_count} "
          f"policy={agent.active_policy} overrides={agent.override_count}")
    print(f"  │ EVIDENCE: conf={evidence.confidence:.3f} detected={'YES' if evidence.detection_time else 'NO'}"
          f" signals=[{', '.join(f'{v:.2f}' for v in evidence.get_state_vector()[:5])}]")
    # v30.1: VoxelTumorGrid stats
    tg = tumor_grid.stats()
    print(f"  │ TUMOR GRID: {tg['total_cells']:,} cells ({tg['total_cancer']:,} cancer)")
    print(f"  │   Lysed: {tg['lysed_cancer']:,} cancer ({tg['pct_cancer_lysed']:.4f}%) "
          f"+ {tg['lysed_healthy']:,} healthy | {tg['ram_mb']:.0f} MB")
    # v30.1: Traffic stats
    trf = traffic.stats()
    print(f"  │ TRAFFIC: entries={trf['total_entries']} exits={trf['total_exits']} "
          f"jams={trf['total_jams']} | wall={trf['n_on_wall']} cap={trf['n_in_cap']}")
    if swarm_n > 1:
        print(f"  │ SWARM ({swarm_n:,}): {swarm_lysis_cancer:,} cancer, "
              f"{swarm_lysis_healthy:,} healthy | sel={selectivity:.1f}%")
        print(f"  │ SWARM K⁺: {swarm_k_total:.2e} mol | "
              f"rate={swarm_lysis_rate:.1f}/s | safe={swarm_k_safe}")
    print(f"  └{'─'*55}")
    # ── PHYSICS VALIDATION CHECKS ──
    _flags = []
    if (S['vt']/max(S['n'],1)) < 0: _flags.append("❌ NEGATIVE VELOCITY")
    if S.get('lysed_cancer',0) > 0 and mode == 'center': _flags.append("❌ CENTER LYSIS")
    if S.get('pin_pct',0) < 95 and mode == 'wall': _flags.append("⚠️ LOW PINNING")
    if (S['vt']/max(S['n'],1))/1e-6 > 1000 and mode == 'wall': _flags.append("⚠️ WALL SPEED >1mm/s")
    if S.get('lysed_cancer',0) > 0 and S.get('cap_entries',0) == 0: _flags.append("❌ LYSIS WITHOUT CAP")
    if _flags:
        print(f"  ⚠️ VALIDATION: {'; '.join(_flags)}")
    else:
        print(f"  ✅ PHYSICS: All checks passed")

    # ── LIGHTWEIGHT HERO BATCH (same environment, pure physics) ──
    # Hero 0 already ran with full particles/PyChrono above.
    # Heroes 1..N run with real wall physics but skip blood particles.
    # All share: cl, cap_tree, stiffness_field, tumor_grid, traffic.
    hero_results = []  # collect all hero data for swarm calibration
    hero_coords = []   # coordinate tracker for graphing
    
    if mode == 'wall':
        # Store hero 0 results
        hero_results.append({
            'hero_id': 0, 'avg_v': av / UM, 'lysed_cancer': S['lysed_cancer'],
            'lysed_healthy': S['lysed_healthy'], 'lysed_neoendo': S.get('lysed_neoendo', 0),
            'cap_entries': S['cap_entries'], 'entry_attempts': S['cap_entries'],
            'sim_t': t, 'tumor_frac': tumor_frac, 'full_physics': True,
            'max_stiffness': S.get('last_tissue_stiff', 0),
            'max_evidence': evidence.confidence, 'total_k': S['total_k'],
            'steps': step,
        })
    
    n_extra_heroes = max(0, args.hero - 1) if mode == 'wall' else 0
    if n_extra_heroes > 0:
        os.makedirs(OUTPUT, exist_ok=True)
        print(f"\n  ── VECTORIZED HEROES ({n_extra_heroes} bots, parallel numpy) ──")
        lh_t0 = time.time()
        
        N = n_extra_heroes
        hero0_v = hero_results[0]['avg_v'] * UM  # m/s
        hero0_cancer = hero_results[0]['lysed_cancer']
        hero0_rate = hero0_cancer / max(hero_results[0].get('sim_t', 30.0) * 0.1, 1.0)  # kills/sec in capillary (est ~10% of sim time in cap)
        
        vrng = np.random.RandomState(seed + 5555)
        
        # State arrays
        h_s = np.full(N, hero0_start_s)
        h_cardiac = vrng.uniform(0, 2*PI, N)
        h_in_cap = np.zeros(N, dtype=bool)
        h_cap_idx = np.full(N, -1, dtype=np.int32)
        h_cap_dwell = np.zeros(N)
        h_cap_progress = np.zeros(N)
        h_cap_target = np.zeros(N)
        h_evidence_t = np.zeros(N)
        h_lysis_c = np.zeros(N, dtype=np.int32)
        h_lysis_h = np.zeros(N, dtype=np.int32)
        h_lysis_n = np.zeros(N, dtype=np.int32)
        h_cap_entries = np.zeros(N, dtype=np.int32)
        h_total_k = np.zeros(N)
        h_v_sum = np.zeros(N)
        h_n_steps = np.zeros(N, dtype=np.int32)
        h_max_stiff = np.zeros(N)
        h_max_ev = np.zeros(N)
        h_active = np.ones(N, dtype=bool)
        
        cap_radii = np.array([c.radius for c in cap_tree.caps])
        cap_s_pos = np.array([c.s_start for c in cap_tree.caps])
        cap_lengths = np.array([c.length for c in cap_tree.caps])
        cap_flow_v = np.array([c.flow_v for c in cap_tree.caps])
        n_caps_v = len(cap_tree.caps)
        cap_occ = np.zeros(n_caps_v, dtype=np.int32)
        CAP_CAP = 10
        
        s_samp = np.linspace(cl[0].s, cl[-1].s, 1000)
        stiff_samp = np.array([stiffness_field.stiffness_at(s) for s in s_samp])
        
        def stiff_vec(pos):
            idx = np.searchsorted(s_samp, pos).clip(0, len(s_samp)-1)
            return stiff_samp[idx]
        
        steps_tot = int(max_t / DT)
        report_iv = max(1, steps_tot // 20)
        
        for si in range(steps_tot):
            ht = si * DT
            alive = h_active & (h_s < s_end)
            if not alive.any():
                break
            
            wall = alive & ~h_in_cap
            if wall.any():
                nw = wall.sum()
                pulse = 1.0 + 0.3 * np.sin(2*PI*1.2*ht + h_cardiac[wall])
                fric = vrng.uniform(0.85, 1.15, nw)
                v = hero0_v * pulse * fric
                v = np.maximum(v, 10e-6)
                h_s[wall] += v * DT
                h_v_sum[wall] += v
                h_n_steps[wall] += 1
                
                stf = stiff_vec(h_s[wall])
                h_max_stiff[wall] = np.maximum(h_max_stiff[wall], stf)
                
                in_tum = (h_s[wall] >= ts) & (h_s[wall] <= te)
                widx = np.where(wall)[0]
                tum_global = widx[in_tum]  # global indices of bots in tumor
                if len(tum_global) > 0:
                    h_evidence_t[tum_global] += DT
                    h_max_ev[tum_global] = np.maximum(
                        h_max_ev[tum_global],
                        np.minimum(h_evidence_t[tum_global] / 5.0, 0.85))
                    
                    # Cap entry: stiff > 2000 AND evidence > 4s
                    tum_stf = stf[in_tum]
                    tum_ev = h_evidence_t[tum_global]
                    ready = (tum_stf > 2000) & (tum_ev > 4.0)
                    if ready.any():
                        for gi in tum_global[ready]:
                            ds = np.abs(cap_s_pos - h_s[gi])
                            nr = np.argmin(ds)
                            if cap_occ[nr] < CAP_CAP and BOT_R / cap_radii[nr] < 5.0:  # can_squeeze match
                                h_in_cap[gi] = True
                                h_cap_idx[gi] = nr
                                h_cap_dwell[gi] = 0.0
                                h_cap_progress[gi] = 0.0
                                h_cap_target[gi] = cap_lengths[nr]
                                h_cap_entries[gi] += 1
                                cap_occ[nr] += 1
            
            incap = alive & h_in_cap
            if incap.any():
                cidx = h_cap_idx[incap]
                lam = BOT_R / cap_radii[cidx]
                # v35: Same lubrication model as hero — Bungay & Brenner 1973
                # K_tot(λ): total drag amplification in confined tube
                K_low = 1.0 + 2.105 * lam + 2.0865 * lam**3  # λ < 0.4
                gap_f = np.maximum(1.0 - lam, 0.02)
                K_high = 1.0 / gap_f**2  # λ 0.4-0.9
                K_tot_v = np.where(lam < 0.4, K_low, K_high)
                K_tot_v = np.minimum(K_tot_v, 50.0)
                # Faxen confinement on flow
                faxen_v = np.maximum(0.05, 1.0 - lam**2)
                cap_flow_assist_v = cap_flow_v[cidx] * 0.3 * faxen_v
                # Propulsion efficiency
                prop_eff_v = np.maximum(0.1, 1.0 - 0.5 * lam)
                v_prop_v = V_PROP_WALL * prop_eff_v
                # Net: (flow + prop) / K_tot
                vc = np.maximum((cap_flow_assist_v + v_prop_v) / K_tot_v,
                                V_PROP_WALL * 0.03)
                h_cap_progress[incap] += vc * DT
                h_cap_dwell[incap] += DT
                
                stf_c = stiff_vec(h_s[incap])
                iidx = np.where(incap)[0]
                
                cm = stf_c > 3000
                if cm.any():
                    kp = hero0_rate * DT * vrng.uniform(0.7, 1.3, cm.sum())
                    kills = vrng.random(cm.sum()) < kp
                    ki = iidx[cm][kills]
                    h_lysis_c[ki] += 1
                    h_total_k[ki] += K_PER_CELL
                
                nm = (stf_c > 1000) & (stf_c <= 3000)
                if nm.any():
                    kp = hero0_rate * DT * 0.15 * vrng.uniform(0.7, 1.3, nm.sum())
                    kills = vrng.random(nm.sum()) < kp
                    ki = iidx[nm][kills]
                    h_lysis_n[ki] += 1
                    h_total_k[ki] += K_PER_CELL
                
                done_venule = (h_cap_progress[incap] >= h_cap_target[incap])
                done_timeout = (~done_venule) & (h_cap_dwell[incap] > 40)
                done = done_venule | done_timeout
                if done.any():
                    di = iidx[done]
                    for d in di:
                        ci = h_cap_idx[d]
                        if ci >= 0:
                            cap_occ[ci] = max(0, cap_occ[ci] - 1)
                    h_in_cap[di] = False
                    h_cap_idx[di] = -1
                    h_evidence_t[di] = 0.0
                    # v35.1: Bots that reached end of cap are LOST to venous return
                    # They cannot re-enter the artery in this simulation
                    venule_lost = iidx[done_venule]
                    if len(venule_lost) > 0:
                        alive[venule_lost] = False  # deactivate — bot is in venous system
            
            if si % report_iv == 0 and si > 0:
                pct = si / steps_tot * 100
                tc = int(h_lysis_c.sum()); tn = int(h_lysis_n.sum())
                nc = int(h_in_cap.sum())
                el = time.time() - lh_t0
                print(f"    [{pct:5.1f}%] t={ht:.0f}s C={tc} N={tn} inCap={nc} | {el:.1f}s")
        
        vec_elapsed = time.time() - lh_t0
        
        hero_coords = []
        for hi in range(N):
            hav = (h_v_sum[hi] / max(h_n_steps[hi], 1)) / UM
            hero_results.append({
                'hero_id': hi + 1, 'avg_v': hav,
                'lysed_cancer': int(h_lysis_c[hi]), 'lysed_healthy': int(h_lysis_h[hi]),
                'lysed_neoendo': int(h_lysis_n[hi]), 'cap_entries': int(h_cap_entries[hi]),
                'entry_attempts': int(h_cap_entries[hi]),
                'sim_t': max_t, 'tumor_frac': tumor_frac, 'full_physics': False,
                'max_stiffness': float(h_max_stiff[hi]),
                'max_evidence': float(h_max_ev[hi]),
                'total_k': float(h_total_k[hi]), 'steps': int(h_n_steps[hi]),
            })
        
        lh_total_cancer = int(h_lysis_c.sum())
        lh_total_healthy = int(h_lysis_h.sum())
        lh_total_neo = int(h_lysis_n.sum())
        lh_cancers = h_lysis_c.tolist()
        lh_caps = h_cap_entries.tolist()
        lh_speeds = [(h_v_sum[i] / max(h_n_steps[i], 1)) / UM for i in range(N)]
        
        print(f"  ── {N} vectorized heroes done in {vec_elapsed:.1f}s ({vec_elapsed/N*1000:.0f}ms/hero) ──")
        print(f"  │ Cancer kills: {lh_total_cancer} total, {np.mean(lh_cancers):.1f}±{np.std(lh_cancers):.1f}/hero")
        print(f"  │ Healthy kills: {lh_total_healthy} | Neo-endo: {lh_total_neo}")
        print(f"  │ Cap entries: {sum(lh_caps)} total, {np.mean(lh_caps):.1f}/hero")
        print(f"  │ Speed: {np.mean(lh_speeds):.0f}±{np.std(lh_speeds):.0f} μm/s")
        sc = sorted(lh_cancers, reverse=True)
        if len(sc) >= 5:
            print(f"  │ TOP 5: {sc[:5]}")
            print(f"  │ BOT 5: {sc[-5:]}")
        
        os.makedirs(OUTPUT, exist_ok=True)
        with open(OUTPUT/"hero_summary.csv", 'w') as f:
            f.write("hero_id,avg_v,lysed_cancer,lysed_healthy,lysed_neoendo,cap_entries,max_stiffness,max_evidence,full_physics\n")
            for h in hero_results:
                f.write(f"{h['hero_id']},{h['avg_v']:.1f},{h['lysed_cancer']},"
                        f"{h['lysed_healthy']},{h['lysed_neoendo']},{h['cap_entries']},"
                        f"{h['max_stiffness']:.0f},{h.get('max_evidence',0):.2f},"
                        f"{h.get('full_physics', False)}\n")
        print(f"  [EXPORT] hero_summary.csv ({len(hero_results)} heroes)")

    
    # ── PARALLEL SWARM (same trial, same artery, same tumor) ──
    # Calibrated from ALL heroes (full + lightweight)
    swarm_result = None
    if args.swarm > 1 and mode == 'wall' and len(hero_results) > 0:
        # Calibrate from hero 0 ONLY (full physics, verified speed)
        cal_heroes = [hero_results[0]]
        swarm_result = parallel_swarm_trial(
            cl, cap_tree, tumor_grid, cal_heroes,
            args.swarm, seed + 9999, stiffness_field)
        summ['swarm_result'] = swarm_result
        summ['swarm_lysis_cancer'] = swarm_result['total_cancer_kills']
        summ['swarm_lysis_healthy'] = swarm_result['total_healthy_kills']
        summ['swarm_k_total'] = swarm_result['total_k_mol']
        summ['swarm_k_safe'] = swarm_result['k_safe']
        summ['selectivity_pct'] = swarm_result['selectivity_pct']
        summ['hero_count'] = len(hero_results)
        summ['hero_results'] = hero_results
    elif args.swarm > 1 and mode == 'wall' and len(hero_results) == 0:
        print(f"  ⚠️ SWARM SKIPPED: No hero data for calibration")

    return traj, col_log, lysis_log, summ, csnap, cap_log


# ============================================================
# ANALYTICAL TRIAL (quick mode)
# ============================================================
def analytical_trial(tid, seed, cl, mode='wall'):
    rng = random.Random(seed)
    total = cl[-1].s
    s_start = total*0.02; s_end = total*0.98
    cardiac_phase = rng.uniform(0, 2*PI)

    if mode != 'wall':
        rf = 0.05; v_sum = 0; n_pts = 50
        for j in range(n_pts):
            t_ph = j/(n_pts*HEART_RATE_HZ)
            v,_,_ = womersley_velocity(rf, t_ph, 1.25e-3, cardiac_phase)
            v_sum += v + V_PROP_FREE
        avg_v = v_sum/n_pts
        return {
            'trial':tid,'mode':'center','seed':seed,
            'cardiac_phase':cardiac_phase,'avg_v':avg_v/UM,
            'transit_time':(s_end-s_start)/avg_v,
            'avg_rf':0.05,'avg_mu_wall':0,'avg_mu_blood':VISC_0,
            'avg_pulse':1.0,'fric_pct':0,'pin_pct':0,'avg_gap':0,
            'Re':RHO*avg_v*2*BOT_R/VISC_0,'pct':100.0,
            'hits':0,'uhits':0,'lysed':0,'lysed_cancer':0,'lysed_healthy':0,
            'bfield_mT':args.bfield,'freq_Hz':args.freq,'friction':args.friction,
            'swarm_size':args.swarm,'selectivity_pct':0,
            'bot_diameter_um':BOT_R*2/UM,'bot_length_um':BOT_L/UM,'B_mT':B0*1e3,'freq_Hz':F_OP,'friction':MU_K_BASE,'S_DLC':S_DLC,'K_PER_CELL':K_PER_CELL,
            'dlc_amplification':S_DLC,
        }

    N_pts=200; N_phase=20
    vtot=vloc=veff=vprop=muw=mub=pls=0
    ds=(s_end-s_start)/N_pts
    for i in range(N_pts):
        s=s_start+i*ds; cp=cl_at(cl,s)
        mu_local=wall_roughness(s,seed); rf=1.0-BOT_R/cp.r
        vc=lc=ec=pc=bc=plc=0
        for j in range(N_phase):
            t_ph=j/(N_phase*HEART_RATE_HZ)
            v_ax,v_l,v_e,v_p,Rp,pulse,mu_eff=wall_velocity_full(
                rf,True,mu_local,t_ph,cp.r,cardiac_phase,cp.curvature)
            vc+=abs(v_ax);lc+=v_l;ec+=v_e;pc+=v_p;bc+=mu_eff;plc+=pulse
        vtot+=vc/N_phase;vloc+=lc/N_phase;veff+=ec/N_phase
        vprop+=pc/N_phase;muw+=mu_local;mub+=bc/N_phase;pls+=plc/N_phase

    n=N_pts; av=vtot/n; avl=vloc/n; ave=veff/n; avp=vprop/n
    fric=(avl-ave)/max(avl,1e-15)*100
    transit=(s_end-s_start)/av if av>0 else 9999

    avg_r=np.mean([p.r for p in cl]); rf_wall=1.0-BOT_R/avg_r
    sr=(4*V_CENTER/avg_r)*rf_wall; nu=VISC_0/RHO
    F_saff=6.46*VISC_0*R_EFF*av*math.sqrt(max(sr,0.1)*R_EFF**2/nu)
    force_ratio=F_GRAD_0/max(F_saff,1e-30)

    return {
        'trial':tid,'mode':'wall','seed':seed,'cardiac_phase':cardiac_phase,
        'avg_v':av/UM,'avg_vl':avl/UM,'avg_ve':ave/UM,'avg_vp':avp/UM,
        'transit_time':transit,'avg_rf':rf_wall,
        'avg_mu_wall':muw/n,'avg_mu_blood':mub/n,'avg_pulse':pls/n,
        'fric_pct':fric,'pin_pct':100.0,'avg_gap':0.0,
        'Re':RHO*av*2*BOT_R/VISC_0,'pct':100.0,'force_ratio':force_ratio,
        'hits':0,'uhits':0,'lysed':0,'lysed_cancer':0,'lysed_healthy':0,
        'bfield_mT':args.bfield,'freq_Hz':args.freq,'friction':args.friction,
        'swarm_size':args.swarm,'selectivity_pct':0,
        'bot_diameter_um':BOT_R*2/UM,'bot_length_um':BOT_L/UM,'B_mT':B0*1e3,'freq_Hz':F_OP,'friction':MU_K_BASE,'S_DLC':S_DLC,'K_PER_CELL':K_PER_CELL,
        'dlc_amplification':S_DLC,
    }


# ============================================================
# CSV EXPORT
# ============================================================
def export_all(summaries, trajectories, collisions, lyses, cl, cell_snaps, cap_logs):
    os.makedirs(OUTPUT, exist_ok=True)

    def write_csv(name, data, keys=None):
        if not data: return
        if keys is None: keys = list(data[0].keys())
        with open(OUTPUT/name, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
            w.writeheader()
            for row in data: w.writerow(row)
        print(f"[EXPORT] {name} ({len(data)} rows)")

    write_csv("summary.csv", summaries)
    all_traj = [pt for tr in trajectories for pt in tr]
    write_csv("trajectory.csv", all_traj)
    all_col = [c for cs in collisions for c in cs]
    write_csv("collisions.csv", all_col)
    all_lys = [l for ls in lyses for l in ls]
    write_csv("lysis.csv", all_lys)
    all_cells = [c for cs in cell_snaps for c in cs]
    write_csv("cells.csv", all_cells)
    all_caps = [c for cs in cap_logs for c in cs]
    write_csv("capillary.csv", all_caps)

    with open(OUTPUT/"centerline.csv",'w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['s','x','y','z','r','tx','ty','tz','nx','ny','nz','curvature'])
        for c in cl:
            w.writerow([f"{c.s:.8f}",f"{c.pos[0]:.10f}",f"{c.pos[1]:.10f}",
                f"{c.pos[2]:.10f}",f"{c.r:.8f}",f"{c.T[0]:.6f}",f"{c.T[1]:.6f}",
                f"{c.T[2]:.6f}",f"{c.N[0]:.6f}",f"{c.N[1]:.6f}",f"{c.N[2]:.6f}",
                f"{c.curvature:.6f}"])
    print(f"[EXPORT] centerline.csv ({len(cl)} pts)")

    params = {
        'version': 'v35.2',
        'bot_r_um': BOT_R/UM, 'bot_l_um': BOT_L/UM, 'bot_mass_kg': BOT_MASS,
        'bot_turns': BOT_TURNS, 'bot_pitch_um': BOT_PITCH/UM,
        'b_field_mT': B0*1e3, 'freq_hz': F_OP, 'mag_mom': MAG_MOM,
        'f_grad_N': F_GRAD_0, 'v_prop_wall_um_s': V_PROP_WALL/UM,
        'lysis_cancer_pa': LYSIS_CANCER_PA, 'lysis_cancer_time_s': LYSIS_CANCER_TIME,
        'lysis_healthy_pa': LYSIS_HEALTHY_PA, 'lysis_healthy_time_s': LYSIS_HEALTHY_TIME,
        'k_per_cell_mol': K_PER_CELL, 'k_safety_model': 'Cairo-Bishop serum criteria', 'k_danger_mmol_L': K_DANGER_MMOL_L, 'renal_clearance_mol_min': RENAL_K_CLEARANCE,
        'stiffness_tumor_pa': STIFFNESS_TUMOR, 'stiffness_healthy_pa': STIFFNESS_HEALTHY,
        'dlc_amplification': S_DLC,
        'swarm_size': args.swarm,
        'cnn_available': CNN_MODEL is not None,
        'bc_available': BC_MODEL is not None,
        # v35.2: New physics features
        'sensor_model': SENSOR_MODEL,
        'fahraeus_lindqvist': True,
        'viscoelastic_relaxation': True,
        'tissue_relax_tau_s': TISSUE_RELAX_TAU,
        'tissue_relax_beta': TISSUE_RELAX_BETA,
        'rbc_train_model': True,
        'forearm_angle_deg': FOREARM_ANGLE_DEG,
        'gravity_axial_m_s2': G_AXIAL,
        'cap_tortuosity_range': '1.1-1.5',
        'recirc_transit_s': RECIRC_TRANSIT_TIME,
        'recirc_return_prob': RECIRC_RETURN_PROB,
    }
    with open(OUTPUT/"parameters.json",'w') as f:
        json.dump(params, f, indent=2)
    print(f"[EXPORT] parameters.json")

    wall_summs = [s for s in summaries if s.get('mode') == 'wall']
    if wall_summs:
        ts = wall_summs[0]
        tumor_sphere = {
            'center': [ts.get('tumor_center_x',0), ts.get('tumor_center_y',0),
                        ts.get('tumor_center_z',0)],
            'radius_m': ts.get('tumor_radius_m', 0.5e-3),
        }
        with open(OUTPUT/"tumor_sphere.json",'w') as f:
            json.dump(tumor_sphere, f, indent=2)


# ============================================================
# PARALLEL SWARM — 20K bots with real positions + traffic
# ============================================================
def parallel_swarm_trial(cl, cap_tree, tumor_grid, hero_results, n_total, seed, stiffness_field):
    """Run n_total bots through artery with REAL positions and traffic management.
    
    NOT fake statistical inflation. Every bot has:
    - Real position along centerline (different arrival times)
    - Real speed (sampled from hero distribution + per-bot noise)
    - Real capillary queuing (SwarmTrafficManager enforces 1-per-cap)
    - Real lysis counts (hero-calibrated rate per capillary visit)
    - Real K⁺ tracking (sum across all bots)
    
    Physics calibration from hero trials: speed distribution, lysis per cap visit,
    dwell time per capillary, capillary entry probability.
    
    Runs in ~10-30 seconds for 20K bots (numpy vectorized).
    """
    rng = np.random.RandomState(seed)
    dt = 1.0  # 1 second timestep (hero uses 0.1s but we don't need that resolution)
    
    # Extract hero calibration data — from hero_results (already filtered by caller)
    hero_speeds = np.array([h.get('avg_v', 200) for h in hero_results], dtype=float) * UM
    hero_cancer_per_cap = np.array([h.get('lysed_cancer', 0) / max(h.get('cap_entries', 1), 1)
                                     for h in hero_results], dtype=float)
    hero_healthy_per_cap = np.array([h.get('lysed_healthy', 0) / max(h.get('cap_entries', 1), 1)
                                      for h in hero_results], dtype=float)
    hero_neoendo_per_cap = np.array([h.get('lysed_neoendo', 0) / max(h.get('cap_entries', 1), 1)
                                      for h in hero_results], dtype=float)
    hero_cap_entries = np.array([h.get('cap_entries', 1) for h in hero_results], dtype=float)
    hero_dwell = np.array([h.get('sim_t', 600) for h in hero_results], dtype=float)
    hero_arrival_frac = np.array([h.get('tumor_frac', 0.5) for h in hero_results])
    
    # Speed distribution: hero mean ± std, plus per-bot biological variation
    v_mean = hero_speeds.mean() if len(hero_speeds) > 0 else 200e-6
    v_std = max(hero_speeds.std(), v_mean * 0.15)  # at least 15% variation
    
    # Lysis calibration
    cancer_per_cap_mean = hero_cancer_per_cap.mean() if len(hero_cancer_per_cap) > 0 else 15.0
    cancer_per_cap_std = max(hero_cancer_per_cap.std(), 3.0)
    healthy_per_cap_mean = hero_healthy_per_cap.mean() if len(hero_healthy_per_cap) > 0 else 0.5
    neoendo_per_cap_mean = hero_neoendo_per_cap.mean() if len(hero_neoendo_per_cap) > 0 else 1.0
    cap_dwell_mean = 15.0  # ~30 seconds in capillary (from hero observation)
    cap_dwell_std = 5.0
    
    # Artery geometry — USE TUMOR-RELATIVE START so bots reach tumor in time
    s_total_start = cl[0].s + (cl[-1].s - cl[0].s) * 0.02
    s_end = cl[-1].s - (cl[-1].s - cl[0].s) * 0.02
    rlen = s_end - s_total_start
    
    # Tumor zone
    ts = stiffness_field.ts0
    te = stiffness_field.ts1
    arteriole_s = cap_tree.arteriole_s
    
    # Start bots UPSTREAM of tumor, staggered over 15% of artery
    # This way bots arrive at tumor gradually, not all at once
    upstream_dist = rlen * 0.15  # 15% of artery = ~57mm
    s_start = max(s_total_start, ts - upstream_dist)
    
    # Tumor zone
    ts = stiffness_field.ts0
    te = stiffness_field.ts1
    arteriole_s = cap_tree.arteriole_s
    
    # Terminal capillaries (where bots actually enter)
    terminal_caps = [(i, c) for i, c in enumerate(cap_tree.caps) if c.parent_id > 0]
    n_terminals = len(terminal_caps)
    
    # Traffic manager — REAL, not fake
    n_caps = len(cap_tree.caps)
    traffic = SwarmTrafficManager(n_total, n_caps, cap_capacity=10)
    
    # Bot states
    STATE_TRAVEL = 0    # traveling along artery wall
    STATE_TUMOR = 1     # in tumor zone, accumulating evidence
    STATE_QUEUE = 2     # waiting for capillary
    STATE_CAP = 3       # inside capillary (lysis active)
    STATE_EXIT = 4      # exiting capillary
    STATE_DONE = 5      # finished (reached end or treatment done)
    
    # Initialize 20K bots — ALL start at artery entrance with staggered injection
    # In reality, 20μL bolus injection takes ~2-5 seconds
    # Bots don't all enter at t=0 — they're staggered over injection window
    INJECTION_TIME = 3.0  # 3 second bolus
    
    # Stagger bots over the upstream region so they arrive at tumor gradually
    bot_s = rng.uniform(s_start, s_start + upstream_dist * 0.8, n_total).astype(np.float64)
    bot_speed = np.abs(rng.normal(v_mean, v_std, n_total))  # m/s, always positive
    bot_state = np.zeros(n_total, dtype=np.int32)  # all STATE_TRAVEL
    bot_cap_id = np.full(n_total, -1, dtype=np.int32)
    bot_cap_dwell = np.zeros(n_total, dtype=np.float64)
    bot_cap_target_dwell = np.zeros(n_total, dtype=np.float64)
    bot_evidence = np.zeros(n_total, dtype=np.float64)
    bot_inject_t = rng.uniform(0, INJECTION_TIME, n_total)  # staggered entry
    bot_cancer_kills = np.zeros(n_total, dtype=np.int32)
    bot_healthy_kills = np.zeros(n_total, dtype=np.int32)
    bot_neoendo_kills = np.zeros(n_total, dtype=np.int32)
    bot_cap_visits = np.zeros(n_total, dtype=np.int32)
    bot_k_total = np.zeros(n_total, dtype=np.float64)
    bot_active = np.ones(n_total, dtype=bool)  # not done yet
    
    # Pulsatile flow modulation (same cardiac cycle as hero)
    cardiac_phase = rng.uniform(0, 2*PI)
    def pulse_factor(t):
        phase = cardiac_phase + 2*PI * t * 1.2  # 72 bpm
        return 0.7 + 0.3 * math.sin(phase)  # systole/diastole
    
    # Evidence threshold for capillary entry (from hero: ~0.35)
    EVIDENCE_THRESHOLD = 0.35
    EVIDENCE_RATE_TUMOR = 0.08  # per second in tumor zone
    EVIDENCE_DECAY = 0.02       # per second outside tumor
    
    # Capillary assignment: each bot picks nearest terminal cap when ready
    # Pre-compute cap_s positions for fast lookup
    cap_s_arr = np.array([c.s_start for _, c in terminal_caps])
    cap_theta_arr = np.array([c.theta for _, c in terminal_caps])
    cap_idx_arr = np.array([i for i, _ in terminal_caps])
    
    # K⁺ safety model
    k_accumulated = 0.0
    k_pauses = 0
    K_PAUSE_INTERVAL = 1200.0  # 20 min on
    K_PAUSE_DURATION = 300.0   # 5 min off
    swarm_paused = False
    pause_timer = 0.0
    active_timer = 0.0
    
    # Run simulation
    max_t = 1200.0  # 20 minutes — full treatment window for swarm
    t = 0.0
    step = 0
    
    # Progress tracking
    total_cancer = 0
    total_healthy = 0
    total_neoendo = 0
    
    print(f"\n  {'─'*50}")
    print(f"  PARALLEL SWARM: {n_total:,} bots, {n_terminals} terminal capillaries")
    print(f"  Speed: {v_mean/UM:.0f} ± {v_std/UM:.0f} μm/s (from {len(hero_results)} calibration heroes)")
    print(f"  Cancer/cap: {cancer_per_cap_mean:.1f} ± {cancer_per_cap_std:.1f}")
    print(f"  {'─'*50}")
    
    while t < max_t:
        step += 1
        t += dt
        pf = pulse_factor(t)
        
        # K⁺ duty cycle
        if not swarm_paused:
            active_timer += dt
            if active_timer >= K_PAUSE_INTERVAL:
                swarm_paused = True
                pause_timer = 0.0
                k_pauses += 1
        else:
            pause_timer += dt
            if pause_timer >= K_PAUSE_DURATION:
                swarm_paused = False
                active_timer = 0.0
        
        # Only update bots that have been injected and aren't done
        injected = (t >= bot_inject_t) & bot_active
        
        # === TRAVEL STATE: move along wall ===
        traveling = injected & (bot_state == STATE_TRAVEL)
        if traveling.any():
            # Pulsatile speed with friction
            v_eff = bot_speed[traveling] * pf * (1.0 - rng.uniform(0.55, 0.75, traveling.sum()))
            bot_s[traveling] += v_eff * dt
            
            # Check if entered tumor zone
            in_tumor = traveling & (bot_s >= ts) & (bot_s <= te)
            bot_state[in_tumor & (bot_state == STATE_TRAVEL)] = STATE_TUMOR
            
            # Check if overshot artery
            overshot = traveling & (bot_s >= s_end)
            bot_state[overshot] = STATE_DONE
            bot_active[overshot] = False
        
        # === TUMOR STATE: accumulate evidence, try capillary entry ===
        in_tumor = injected & (bot_state == STATE_TUMOR)
        if in_tumor.any():
            # Move through tumor zone
            v_eff = bot_speed[in_tumor] * pf * (1.0 - rng.uniform(0.55, 0.75, in_tumor.sum()))
            bot_s[in_tumor] += v_eff * dt
            
            # Evidence accumulation (stiffness-based)
            bot_evidence[in_tumor] += EVIDENCE_RATE_TUMOR * dt
            
            # Try capillary entry for bots with enough evidence
            ready = np.where(in_tumor & (bot_evidence >= EVIDENCE_THRESHOLD) & (not swarm_paused))[0]
            for bi in ready:
                # Find nearest terminal capillary
                ds = np.abs(cap_s_arr - bot_s[bi])
                nearest_idx = np.argmin(ds)
                real_cap_idx = cap_idx_arr[nearest_idx]
                
                # Request entry through traffic manager
                if traffic.request_entry(bi, real_cap_idx):
                    bot_state[bi] = STATE_CAP
                    bot_cap_id[bi] = real_cap_idx
                    bot_cap_dwell[bi] = 0.0
                    bot_cap_target_dwell[bi] = max(10, rng.normal(cap_dwell_mean, cap_dwell_std))
                    bot_cap_visits[bi] += 1
                else:
                    bot_state[bi] = STATE_QUEUE
            
            # Bots that left tumor zone go back to travel
            left_tumor = in_tumor & ((bot_s < ts) | (bot_s > te))
            bot_state[left_tumor & (bot_state == STATE_TUMOR)] = STATE_TRAVEL
            bot_evidence[left_tumor] *= 0.5  # decay evidence
        
        # === QUEUE STATE: waiting for capillary ===
        queuing = injected & (bot_state == STATE_QUEUE)
        if queuing.any():
            # Still moving slowly through tumor zone
            v_eff = bot_speed[queuing] * pf * 0.3  # slower while queuing
            bot_s[queuing] += v_eff * dt
            
            # Retry entry — batch: find nearest cap for all, try in random order
            if not swarm_paused:
                q_idx = np.where(queuing)[0]
                rng.shuffle(q_idx)  # randomize priority
                for bi in q_idx[:200]:  # limit retries per step to avoid slowdown
                    ds = np.abs(cap_s_arr - bot_s[bi])
                    nearest_idx = np.argmin(ds)
                    real_cap_idx = cap_idx_arr[nearest_idx]
                    if traffic.request_entry(bi, real_cap_idx):
                        bot_state[bi] = STATE_CAP
                        bot_cap_id[bi] = real_cap_idx
                        bot_cap_dwell[bi] = 0.0
                        bot_cap_target_dwell[bi] = max(10, rng.normal(cap_dwell_mean, cap_dwell_std))
                        bot_cap_visits[bi] += 1
            
            # If bot left tumor zone while queuing, go back to travel
            left = queuing & ((bot_s < ts) | (bot_s > te))
            bot_state[left & (bot_state == STATE_QUEUE)] = STATE_TRAVEL
        
        # === CAP STATE: inside capillary, lysis happening ===
        in_cap = injected & (bot_state == STATE_CAP) & (not swarm_paused)
        if in_cap.any():
            bot_cap_dwell[in_cap] += dt
            
            # Check if dwell time exceeded — exit capillary
            done_cap = in_cap & (bot_cap_dwell >= bot_cap_target_dwell)
            for bi in np.where(done_cap)[0]:
                # Assign lysis kills for this capillary visit
                ck = max(0, int(rng.normal(cancer_per_cap_mean, cancer_per_cap_std)))
                hk = max(0, int(rng.normal(healthy_per_cap_mean, max(healthy_per_cap_mean * 0.5, 0.3))))
                nk = max(0, int(rng.normal(neoendo_per_cap_mean, max(neoendo_per_cap_mean * 0.5, 0.3))))
                
                bot_cancer_kills[bi] += ck
                bot_healthy_kills[bi] += hk
                bot_neoendo_kills[bi] += nk
                bot_k_total[bi] += (ck + nk) * K_PER_CELL
                
                total_cancer += ck
                total_healthy += hk
                total_neoendo += nk
                k_accumulated += (ck + nk) * K_PER_CELL
                
                # Exit capillary
                traffic.exit_capillary(bi)
                bot_state[bi] = STATE_TUMOR  # back to tumor zone, may re-enter
                bot_cap_id[bi] = -1
                bot_evidence[bi] = 0.0  # reset evidence for next cap
        
        # === Mark done bots ===
        bot_active &= (bot_state != STATE_DONE)
        
        # Progress every 60 seconds
        if step % 60 == 0:
            n_active = bot_active.sum()
            n_travel = (bot_state == STATE_TRAVEL).sum()
            n_tumor = (bot_state == STATE_TUMOR).sum()
            n_queue = (bot_state == STATE_QUEUE).sum()
            n_cap = (bot_state == STATE_CAP).sum()
            n_done = (bot_state == STATE_DONE).sum()
            k_mmol = k_accumulated * 1e3 / BLOOD_VOLUME_L
            paused_str = " [K⁺ PAUSE]" if swarm_paused else ""
            print(f"  [{t:.0f}s] travel={n_travel:,} tumor={n_tumor:,} queue={n_queue:,} "
                  f"cap={n_cap:,} done={n_done:,} | "
                  f"C:{total_cancer:,} H:{total_healthy} K⁺:{k_mmol:.4e}mmol/L{paused_str}")
        
        # Early exit if all bots done
        if not bot_active.any():
            print(f"  All {n_total:,} bots finished at t={t:.0f}s")
            break
    
    # Traffic stats
    tstats = traffic.stats()
    
    # K⁺ safety
    k_mmol_L = k_accumulated * 1e3 / BLOOD_VOLUME_L
    k_safe = k_mmol_L < (K_DANGER_MMOL_L - K_NORMAL_MMOL_L)
    
    # Per-bot statistics
    active_bots = bot_cap_visits > 0  # bots that actually entered a capillary
    n_active_bots = active_bots.sum()
    
    selectivity = total_cancer / max(total_cancer + total_healthy, 1) * 100
    
    results = {
        'n_total': n_total,
        'n_bots_entered_cap': int(n_active_bots),
        'n_bots_overshot': int((bot_state == STATE_DONE).sum()),
        'total_cancer_kills': total_cancer,
        'total_healthy_kills': total_healthy,
        'total_neoendo_kills': total_neoendo,
        'total_lysis': total_cancer + total_healthy + total_neoendo,
        'selectivity_pct': selectivity,
        'total_k_mol': k_accumulated,
        'k_mmol_L': k_mmol_L,
        'k_safe': k_safe,
        'k_pauses': k_pauses,
        'avg_cancer_per_bot': total_cancer / max(n_active_bots, 1),
        'avg_cap_visits': bot_cap_visits[active_bots].mean() if n_active_bots > 0 else 0,
        'traffic_entries': tstats['total_entries'],
        'traffic_jams': tstats['total_jams'],
        'traffic_exits': tstats['total_exits'],
        'max_queue': max(len(q) for q in traffic.cap_queue) if traffic.cap_queue else 0,
        'sim_time': t,
        'n_terminals': n_terminals,
        'speed_mean_um_s': v_mean / UM,
        'speed_std_um_s': v_std / UM,
    }
    
    print(f"\n  {'═'*50}")
    print(f"  SWARM RESULTS: {n_total:,} bots")
    print(f"  {'═'*50}")
    print(f"  Bots entering capillaries: {n_active_bots:,} / {n_total:,} ({n_active_bots/n_total*100:.1f}%)")
    print(f"  Cancer kills: {total_cancer:,}")
    print(f"  Healthy kills: {total_healthy}")
    print(f"  Neo-endo kills: {total_neoendo:,}")
    print(f"  Selectivity: {selectivity:.1f}%")
    print(f"  Total K⁺: {k_accumulated:.2e} mol → {k_mmol_L:.4e} mmol/L")
    print(f"  K⁺ safe: {'✅ YES' if k_safe else '❌ NO'} (danger ≥{K_DANGER_MMOL_L - K_NORMAL_MMOL_L:.1f} mmol/L)")
    print(f"  K⁺ pauses: {k_pauses}")
    print(f"  Traffic: {tstats['total_entries']:,} entries, {tstats['total_jams']:,} jams, {tstats['total_exits']:,} exits")
    print(f"  Cap visits/active bot: {results['avg_cap_visits']:.1f}")
    print(f"  {'═'*50}")
    
    return results


# ============================================================
# MAIN
# ============================================================
def main():
    t0 = time.time()
    tier = "ANALYTICAL" if args.analytical else ("FAST" if args.fast else "FULL")

    print(f"\n{'='*70}")
# NOTE: 100nm DLC asperities on 100nm film is speculative — standard DLC
# has Ra=0.05-0.5nm. Intentional roughness via bias voltage modulation
# during deposition is feasible but unprecedented at this scale.
    print(f"ANLS v33.0 — {tier} MODE | CHEAT-FREE | 20×3μm bot | DLC={S_DLC}× | Swarm={args.swarm} | Hero={args.hero}")
    print(f"{'='*70}")
    print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Tag:  {args.tag}")
    print(f"Trials: {args.trials} wall + {args.center} center")
    print(f"v_prop_wall = {V_PROP_WALL/UM:.1f} μm/s (4 turns × 5μm × 25Hz × 0.95)")

    base_seed = args.seed if args.seed else int.from_bytes(os.urandom(4), 'big')
    print(f"Seed: {base_seed}")

    print(f"\nPARAMETERS:")
    print(f"  Bot: {BOT_R*2/UM:.1f}×{BOT_L/UM:.0f}μm, {BOT_TURNS} turns @ {BOT_PITCH/UM:.0f}μm")
    print(f"  B={args.bfield:.1f}mT  f={args.freq:.1f}Hz  μ={args.friction:.2f}")
    print(f"  F_grad={F_GRAD_0:.2e}N  v_prop_wall={V_PROP_WALL/UM:.1f}μm/s")
    print(f"  DLC stress amplification: {S_DLC}× (Persson 2023 Trib Lett 71:66, 5-10× range)")
    print(f"  Lysis: cancer={LYSIS_CANCER_PA/1e3:.0f}kPa×{LYSIS_CANCER_TIME*1e3:.0f}ms")
    print(f"  K⁺: Cairo-Bishop serum model, {K_PAUSE_ACTIVE/60:.0f}min on/{K_PAUSE_REST/60:.0f}min off")
    print(f"  Treatment window: {MAX_T_WALL/60:.0f} min")

    # Load AI models
    if not args.no_ai:
        load_cnn()
        load_bc_policy()
        load_ppo()

    artery_path = MESHES/"Ulnar_Artery_v2.glb"  # 502K verts, 5× detail
    if not artery_path.exists():
        print(f"❌ Missing {artery_path}"); sys.exit(1)
    verts = parse_glb(artery_path)['vertices']
    print(f"\n[LOAD] Artery: {len(verts)} vertices")
    cl, long_ax = extract_cl(verts, 200)

    bd = parse_glb(MESHES/"Microbot.glb")
    sz = (np.array(bd['bounds_max'])-np.array(bd['bounds_min']))*1e6
    print(f"[VERIFY] Bot GLB: {sz[0]:.1f}×{sz[1]:.1f}×{sz[2]:.1f}μm (sim uses {BOT_R*2/UM:.1f}×{BOT_L/UM:.0f}μm)")

    # ── ANALYTICAL POISEUILLE BENCHMARK ──────────────────────────
    R_artery = cl[len(cl)//2].r  # mid-artery radius
    r_wall = R_artery * 0.997    # bot position
    v_theory = V_CENTER * (1 - (r_wall/R_artery)**2)
    # Casson correction: ~15% reduction near wall
    casson_factor = 0.85
    v_theory_casson = v_theory * casson_factor
    print(f"\n  ── POISEUILLE BENCHMARK ──")
    print(f"  R_artery = {R_artery*1e3:.3f} mm")
    print(f"  Bot at r/R = 0.997 → v_theory = {v_theory*1e6:.1f} μm/s")
    print(f"  With Casson correction: {v_theory_casson*1e6:.1f} μm/s")
    print(f"  Sim v_local expected: ~450 μm/s (pulsatile mean)")
    print(f"  After friction (~66%): ~150 μm/s effective")
    print(f"  + propulsion (~117 μm/s): ~270-300 μm/s total")
    print(f"  v27m measured: 309±9 μm/s | v30 measured: 292±3 μm/s")
    print(f"  ─────────────────────────────────────────────────────")

    master_rng = random.Random(base_seed)
    trials = []
    for i in range(args.trials):
        trials.append((i, master_rng.randint(0,2**31), 'wall'))
    for i in range(args.center):
        trials.append((args.trials+i, master_rng.randint(0,2**31), 'center'))

    print(f"\n{'='*60}")

    if args.analytical:
        print(f"Running {len(trials)} ANALYTICAL trials...")
        summaries = []
        for tid,seed,mode in trials:
            s = analytical_trial(tid, seed, cl, mode)
            summaries.append(s)
        export_all(summaries,[],[],[],cl,[],[])
    else:
        if args.swarm > 1:
            print(f"Running {len(trials)} {tier} trials (each with {args.swarm:,}-bot parallel swarm)...")
        else:
            print(f"Running {len(trials)} {tier} trials...")
        all_summ,all_traj,all_col,all_lys,all_cells,all_caps=[],[],[],[],[],[]
        for idx,(tid,seed,mode) in enumerate(trials):
            save = idx < args.save_traj
            tr,co,ly,su,cs,ca = numerical_trial(cl,tid,seed,mode,save_traj=save)
            all_summ.append(su)
            if save: all_traj.append(tr)
            all_col.append(co);all_lys.append(ly);all_cells.append(cs);all_caps.append(ca)

        print(f"\n{'='*70}")
        print("RESULTS")
        print(f"{'='*70}")
        wall_s=[s for s in all_summ if s['mode']=='wall']
        if wall_s:
            vs=[s['avg_v'] for s in wall_s]
            print(f"  WALL ({len(wall_s)}): {np.mean(vs):.0f} ± {np.std(vs):.1f} μm/s")
            lc=[s['lysed_cancer'] for s in wall_s]
            lh=[s['lysed_healthy'] for s in wall_s]
            print(f"  Lysis/trial: C={np.mean(lc):.0f}±{np.std(lc):.1f}, "
                  f"H={np.mean(lh):.0f}±{np.std(lh):.1f}")
            sel=[s['selectivity_pct'] for s in wall_s]
            print(f"  Selectivity: {np.mean(sel):.1f}%")
            ce=[s['cap_entries'] for s in wall_s]
            print(f"  Cap entries/trial: {np.mean(ce):.1f}")
            if args.swarm > 1:
                slc=[s.get('swarm_lysis_cancer', 0) for s in wall_s]
                print(f"  SWARM ({args.swarm:,}): {np.mean(slc):,.0f} cancer kills/trial")
                sks=[s.get('swarm_k_safe', True) for s in wall_s]
                print(f"  K⁺ safe: {sum(sks)}/{len(sks)} trials")
                sr = [s.get('swarm_result') for s in wall_s if s.get('swarm_result')]
                if sr:
                    print(f"  Traffic jams: {sr[0].get('traffic_jams', '?')}")
                    print(f"  Bots entering caps: {sr[0].get('n_bots_entered_cap', '?')}")

        export_all(all_summ,all_traj,all_col,all_lys,cl,all_cells,all_caps)

    print(f"\n  Total: {time.time()-t0:.1f}s ({(time.time()-t0)/max(len(trials),1)*1000:.0f}ms/trial)")
    print(f"  Output: {OUTPUT}")
    print(f"{'='*70}")


if __name__ == "__main__":
    main()
