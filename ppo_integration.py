# NEEDS RETRAINING on interstitial model (23-dim state, 6 actions)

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

def load_coil_ppo():
    """Load PPO v2 (8D/3A, trained on correct catheter-spawn physics).
    Falls back to heuristic if weights not yet available."""
    global _coil_model, _coil_loaded
    if _coil_loaded:
        return _coil_model
    _coil_loaded = True
    import torch
    import torch.nn as nn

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

    ARTERY_LEN = 0.242
    R_ART = 1.25e-3

    # Nearest cap (same logic as training environment)
    if cap_positions:
        cap_dists = [abs(bot.s - cp) for cp in cap_positions]
        nearest_cap = cap_positions[int(min(range(len(cap_dists)), key=cap_dists.__getitem__))]
        dist_to_cap = min(cap_dists)
    else:
        dist_to_cap = 0.02
        nearest_cap = bot.s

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
