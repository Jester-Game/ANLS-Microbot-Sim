"""ANLS PPO CONTROLLER DEPLOYMENT — loading the policy and turning a state into a coil command.

Production path is v3real_action(): the global-coil controller. It senses ONLY the aggregate
back-EMF phase of the whole bolus and issues ONE gradient+frequency command for the entire swarm at
2 Hz, because a single external Helmholtz coil physically cannot address bots individually. That
constraint is real and must not be "optimised" away.

HONEST STATUS: the SENSING model is realistic (back-EMF phase lag, no ground-truth stiffness
cheat), but the TRAINED POLICY is near-degenerate: its softmax sits near [0.32, 0.28, 0.40] almost
independently of state. Measured contribution is about -3% kills and +0.6 pp selectivity. The
~98% selectivity comes from GEOMETRIC capillary gating, NOT from AI steering. Do not claim the AI
navigates by EMF without retraining first, and retrain only against a sim whose kill pipeline is
fixed, or it will learn from the wrong signal.
"""

# PPO deployment controllers.
#
# PRODUCTION (2026-06-17): sim_engine.run_swarm_fast now uses v3real_action() — the
# v3-REAL global-coil controller (training/train_ppo_v3_real.py, ppo_v3_real_best.pth).
# It senses ONLY aggregate back-EMF phase and gates wall-adhesion to the EMF-sensed
# tumor zone; with it OFF the swarm gets 0 kills (control is essential — no rig).
# The ppo_continuous_control() path below (v2/v3, 8D/9D) is now LEGACY, kept for
# reference and A/B. The audit note below describes why the OLD v3 was replaced.
#
# AUDIT NOTE (2026-06-17): the SENSING model is realistic (back-EMF phase lag,
# no ground-truth stiffness cheat). The TRAINED v3 POLICY, however, is
# near-degenerate: softmax sits at ~[0.32, 0.28, 0.40] (MAINTAIN/PUSH_WALL/
# SPEED_UP) almost independently of state, so argmax defaults to SPEED_UP.
# Measured contribution at the locked benchmark (seed42, 500 bots, 200s):
#   use_ai=True  -> 1584c/20h, sel 98.8%
#   use_ai=False -> 1625c/30h, sel 98.2%
# i.e. enabling the policy changes kills by ~-3% and selectivity by ~+0.6pp —
# marginal. The swarm's ~98% selectivity is produced by GEOMETRIC capillary
# gating (cap_tumor from the 3D mesh in sim_engine.run_swarm_fast), NOT by AI
# steering. Likely cause: geometry makes selectivity "free", so the RL reward
# offered no gradient to learn steering. Do not claim the AI navigates by EMF
# without retraining first. (Retraining is a user-gated decision.)

import torch
import os

_ppo_model = None

def load_ppo():
    global _ppo_model
    if _ppo_model is not None:
        return _ppo_model
    pth = os.path.join(os.path.dirname(__file__), "ppo_bc_pretrained.pth")
    if not os.path.exists(pth):
        return None
    try:
        import sys
        sys.path.insert(0, os.path.dirname(__file__))
        from ai_models import PPOAgent
        model = PPOAgent(state_dim=12, hidden=[128,64], n_actions=4)
        state = torch.load(pth, map_location="cpu", weights_only=True)
        model.load_state_dict(state)
        model.eval()
        _ppo_model = model
        print("  PPO agent loaded from ppo_bc_pretrained.pth")
        return model
    except Exception as e:
        print(f"  PPO load error: {e}")
        return None


def load_real_ppo(path="ppo_real_best.pth"):
    """Load the 23-dim RealPPO model."""
    model = RealPPO()
    try:
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        model.eval()
        print(f"  ✅ RealPPO loaded from {path}")
        return model
    except Exception as e:
        print(f"  ❌ RealPPO load failed: {e}")
        return None


# ═══ CONTINUOUS COIL CONTROL ═══
# PPO runs at 2Hz control rate — adjusts field continuously
# NOT just at branch points. The coil is ALWAYS active.
CONTROL_DT = 0.5  # 2 Hz control rate

_coil_model = None
_coil_loaded = False

def build_ppo_state(bot, stiffness, r_ratio, time_remaining, config, *args):
    """Build 10D state from raw physical observables (Task 3).
    ERADICATED GROUND-TRUTH CHEAT: Bots only sense EMF and estimated proximity.
    """
    import numpy as np
    
    # 1. Swarm Lock-In EMF Magnitude (B_swarm ~ 14.1 nT)
    base_mag = 14.1e-9  
    dephasing = 1.0 - 0.2 * min(1.0, stiffness / 12000.0)
    emf_mag = base_mag * dephasing
    
    # 2. Phase Lag (proportional to resistive torque / stiffness)
    base_lag = 5.0
    lag_sensitivity = 40.0 / 12000.0
    emf_phase = base_lag + lag_sensitivity * stiffness
    
    # 3. Estimated Proximity (Derivative of evidence)
    # We map 'evidence' to a pseudo-distance: 1.0 (far) to 0.0 (near)
    ev = getattr(bot, 'evidence', 0.0)
    est_dist = max(0.0, 1.0 - ev * 2.0)
    
    # Handle both 'v' and 'velocity' for bot speed
    v = getattr(bot, 'velocity', getattr(bot, 'v', 95e-6))
    
    # Return exactly 10D
    return np.array([
        min(emf_mag / 15e-9, 1.0),                 # 1. EMF Mag
        (emf_phase - 5.0) / 40.0,                  # 2. EMF Phase
        min(ev / 2.0, 1.0),                        # 3. Evidence
        min(est_dist, 1.0),                        # 4. Estimated Proximity (No Ground Truth!)
        min(r_ratio, 1.0),                         # 5. Wall proximity (r/R)
        min(v / 200e-6, 1.0),                      # 6. Velocity
        min(getattr(bot, 'cap_entries', 0.0) / 5.0, 1.0), # 7. Cap entries
        getattr(bot, 'gradient', 0.5),             # 8. Gradient
        getattr(bot, 'frequency', 25.0) / 50.0,    # 9. Frequency
        max(0.0, time_remaining / 1200.0)          # 10. Time remaining
    ], dtype=np.float32)

# Deployment PPO version: 'v3' (9D EMF-sensing, default) or 'v2' (8D, legacy).
# v3 is the physically-realistic model — navigates by back-EMF phase lag only.
# Set ANLS_PPO=v2 to fall back to the legacy direct-stiffness model.
import os as _os_mod
PPO_VERSION = _os_mod.environ.get('ANLS_PPO', 'v3')

# EMF phase-lag normalization range (healthy -> tumor), for the v3 state.
_EMF_PHASE_MIN = None
_EMF_PHASE_MAX = None
def _emf_phase_norm(stiffness):
    """Back-EMF phase lag normalized to [0,1] over healthy->tumor range."""
    global _EMF_PHASE_MIN, _EMF_PHASE_MAX
    from emf_environment import EMFSensor
    if _EMF_PHASE_MIN is None:
        s = EMFSensor()
        _EMF_PHASE_MIN = s.phase_lag(2000 + 0.5 * max(5000 - 500, 0))
        _EMF_PHASE_MAX = s.phase_lag(2000 + 0.5 * max(12000 - 500, 0))
    E_wall = 2000.0 + 0.5 * max(stiffness - 500.0, 0.0)
    phase = EMFSensor().phase_lag(E_wall)
    norm = (phase - _EMF_PHASE_MIN) / max(_EMF_PHASE_MAX - _EMF_PHASE_MIN, 1e-9)
    return float(min(max(norm, 0.0), 1.0)), phase


def load_coil_ppo():
    """Load the deployment PPO (v2 8D default, or v3 9D if ANLS_PPO=v3).
    Falls back to heuristic if weights are unavailable."""
    global _coil_model, _coil_loaded
    if _coil_loaded:
        return _coil_model
    _coil_loaded = True
    import torch
    import torch.nn as nn

    if PPO_VERSION == 'v3':
        # 9D EMF-sensing network — defined here so deployment is self-contained.
        class PPONetV3(nn.Module):
            def __init__(self):
                super().__init__()
                self.shared = nn.Sequential(
                    nn.Linear(9, 128), nn.Tanh(),
                    nn.Linear(128, 64), nn.Tanh())
                self.actor  = nn.Linear(64, 3)
                self.critic = nn.Linear(64, 1)
            def forward(self, x):
                h = self.shared(x)
                return torch.softmax(self.actor(h), dim=-1), self.critic(h)
        try:
            model = PPONetV3()
            model.load_state_dict(torch.load('ppo_v3_best.pth',
                                             map_location='cpu', weights_only=True))
            model.train(False)
            _coil_model = model
            print('  ✅ PPO v3 loaded (9D EMF-sensing, 3 actions)')
        except Exception as e:
            print(f'  ℹ️ PPO v3 not ready ({e}), using heuristic')
            _coil_model = None
        return _coil_model

    # Inference network (8D state, 3 actions) — defined here so deployment
    # does not depend on the training scripts. Matches train_ppo_v2.PPONet.
    class PPONet(nn.Module):
        def __init__(self):
            super().__init__()
            self.shared = nn.Sequential(
                nn.Linear(8, 128), nn.Tanh(),
                nn.Linear(128, 64), nn.Tanh())
            self.actor  = nn.Linear(64, 3)
            self.critic = nn.Linear(64, 1)
        def forward(self, x):
            h = self.shared(x)
            return torch.softmax(self.actor(h), dim=-1), self.critic(h)

    try:
        model = PPONet()
        state = torch.load('ppo_v2_best.pth', map_location='cpu', weights_only=True)
        model.load_state_dict(state)
        model.train(False)  # inference mode, avoids eval() hook warning
        _coil_model = model
        print('  ✅ PPO v2 loaded (8D, 3 actions — catheter-spawn trained)')
    except Exception as e:
        print(f'  ℹ️ PPO v2 not ready ({e}), using heuristic')
        _coil_model = None
    return _coil_model

def ppo_continuous_control(bot, stiffness, t, config, cap_positions, tumor, rng):
    """Continuous coil control at 2Hz using PPO v2 (8D state, 3 actions).
    Returns: steer_bias (float) — lateral force toward (+) or away from (-) wall."""
    import torch, math

    model = load_coil_ppo()
    if model is None:
        return 0.0  # heuristic mode — no steering bias

    from constants import ARTERY_LENGTH
    ARTERY_LEN = ARTERY_LENGTH
    R_ART = 1.25e-3

    # Nearest cap (same logic as training environment)
    if cap_positions:
        cap_dists = [abs(bot.s - cp) for cp in cap_positions]
        nearest_cap = cap_positions[int(min(range(len(cap_dists)), key=cap_dists.__getitem__))]
        dist_to_cap = min(cap_dists)
    else:
        dist_to_cap = 0.02
        nearest_cap = bot.s

    if PPO_VERSION == 'v3':
        # 9D EMF-sensing state — bot infers tumor proximity from back-EMF phase lag
        phase_norm, phase = _emf_phase_norm(stiffness)
        prev = getattr(bot, '_prev_emf_phase', phase)
        emf_deriv = float(min(max((phase - prev) / 0.5 / 0.5, -1.0), 1.0))
        bot._prev_emf_phase = phase
        v_norm = min(getattr(bot, 'velocity', getattr(bot, 'v', 95e-6)) / 5e-3, 1.0)
        state = torch.tensor([
            min(bot.s / ARTERY_LEN, 1.0),                         # 0: s_norm
            phase_norm,                                            # 1: emf_phase
            min(max(emf_deriv + 0.5, 0.0), 1.0),                   # 2: emf_deriv
            min(getattr(bot, 'evidence', 0.0), 1.0),              # 3: evidence
            getattr(bot, 'r', R_ART * 0.9) / R_ART,              # 4: at_wall
            min(dist_to_cap / 0.02, 1.0),                         # 5: dist_to_cap
            v_norm,                                                # 6: v_norm
            max(0.0, (config.max_time - t) / config.max_time),    # 7: time_remaining
            min(getattr(bot, 'cap_entries', 0) / 10.0, 1.0),      # 8: entries_so_far
        ], dtype=torch.float32)
    else:
        state = torch.tensor([
            min(bot.s / ARTERY_LEN, 1.0),                         # 0: s_norm
            min(getattr(bot, 'evidence', 0.0), 1.0),              # 1: evidence
            min(stiffness / 12000.0, 1.0),                        # 2: stiffness_norm
            getattr(bot, 'r', R_ART * 0.9) / R_ART,              # 3: at_wall
            min(dist_to_cap / 0.02, 1.0),                         # 4: dist_to_cap
            0.0,                                                    # 5: is_tumor_cap (runtime unknown)
            max(0.0, (config.max_time - t) / config.max_time),    # 6: time_remaining
            min(getattr(bot, 'cap_entries', 0) / 10.0, 1.0),      # 7: entries_so_far
        ], dtype=torch.float32)

    with torch.no_grad():
        probs, value = model(state.unsqueeze(0))
    action = probs.argmax().item()

    steer_bias = 0.0
    if action == 0:    # MAINTAIN — neutral, gradient force keeps bots at wall naturally
        pass
    elif action == 1:  # PUSH_WALL — stronger wall adherence near tumor caps
        steer_bias = 1.0
        bot.gradient = min(1.0, getattr(bot, 'gradient', 0.5) + 0.1)
    elif action == 2:  # SPEED_UP — faster transit through healthy tissue
        bot.frequency = min(50, getattr(bot, 'frequency', 25) + 2)
        # steer_bias stays 0 — bots stay at wall, just move faster axially

    bot._last_ppo_action = action
    bot._last_ppo_value = value.item()
    
    return steer_bias

# ═══ PPO v3-REAL: global-coil controller (realistic, non-rigged) ═══
# Senses ONLY aggregate back-EMF phase; outputs a global coil command. Trained by
# training/train_ppo_v3_real.py. Used by sim_engine.run_swarm_fast when use_ai=True.
_v3real_model = None
_v3real_loaded = False

def v3real_action(state9):
    """Global coil action from the v3-real policy given the 9D aggregate state.
    Returns 0=MAINTAIN, 1=PUSH_WALL, 2=SPEED_UP. Raises if weights are missing —
    a silent heuristic fallback would mask a load failure (no rigging)."""
    global _v3real_model, _v3real_loaded
    import torch, torch.nn as nn, os as _os
    if not _v3real_loaded:
        _v3real_loaded = True
        class _NetV3Real(nn.Module):
            def __init__(self):
                super().__init__()
                self.shared = nn.Sequential(nn.Linear(9, 128), nn.Tanh(),
                                            nn.Linear(128, 64), nn.Tanh())
                self.actor  = nn.Linear(64, 3)
                self.critic = nn.Linear(64, 1)
            def forward(self, x):
                h = self.shared(x)
                return torch.softmax(self.actor(h), dim=-1), self.critic(h)
        pth = _os.path.join(_os.path.dirname(__file__), "ppo_v3_real_best.pth")
        if not _os.path.exists(pth):
            raise FileNotFoundError(f"PPO v3-real weights missing: {pth} "
                                    f"(run training/train_ppo_v3_real.py)")
        m = _NetV3Real()
        m.load_state_dict(torch.load(pth, map_location="cpu", weights_only=True))
        m.eval()
        _v3real_model = m
        print("  ✅ PPO v3-real loaded (9D EMF, global coil)")
    with torch.no_grad():
        probs, _ = _v3real_model(torch.tensor(state9, dtype=torch.float32).unsqueeze(0))
    return int(probs.argmax().item())


def ppo_decide_entry(bot, stiffness, velocity, cap_proximity, n_nearby, time_remaining, rng):
    """Branch entry decision from PPO-controlled coil state.

    Deployment should use the continuous control outputs (gradient/frequency)
    rather than treating the last discrete action as a direct enter command.
    """
    gradient = getattr(bot, 'gradient', 0.5)
    frequency = getattr(bot, 'frequency', 25.0)
    p_entry = 0.03 * (1 + gradient * 3.0) * (frequency / 25.0)
    if getattr(bot, 'evidence', 0.0) < 0.15:
        p_entry *= 0.1
    return rng.random() < min(0.7, p_entry)
