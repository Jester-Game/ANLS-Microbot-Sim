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
    """Load coil PPO model once."""
    global _coil_model, _coil_loaded
    if _coil_loaded:
        return _coil_model
    _coil_loaded = True
    try:
        import torch
        from train_ppo_real_coil import RealPPONet
        _coil_model = RealPPONet(10, 6)
        _coil_model.load_state_dict(torch.load('ppo_v8_swarm_throughput.pth', map_location='cpu'))
        _coil_model.eval()
        print('  ✅ PPO Coil active (10D, 6 actions, 2Hz continuous)')
    except Exception as e:
        print(f'  ⚠️ PPO Coil load failed: {e}')
        _coil_model = None
    return _coil_model

def ppo_continuous_control(bot, stiffness, t, config, cap_positions, tumor, rng):
    """Continuous coil control — runs at 2Hz, adjusts field/freq/gradient.
    Returns: steer_bias (float) — lateral force bias toward/away from wall.
    Also modifies bot.frequency, bot.gradient, bot.field_angle."""
    import torch, math
    
    model = load_coil_ppo()
    if model is None:
        return 0.0  # no steering bias
    
    # Compute branch proximity
    cap_prox = min((abs(bot.s - cp) for cp in cap_positions), default=999) if cap_positions else 999
    n_nearby = sum(1 for cp in cap_positions if abs(bot.s - cp) < 0.01) if cap_positions else 0
    time_remaining = config.max_time - t
    
    # Task 3: Physical r_ratio (r/R) where R=1.25mm
    r_ratio = getattr(bot, 'r', 0.0) / 1.25e-3
    
    state = build_ppo_state(bot, stiffness, r_ratio, time_remaining, config)
    st = torch.tensor(state, dtype=torch.float32).unsqueeze(0)
    
    with torch.no_grad():
        probs, value = model(st)
    action = probs.argmax().item()
    
    # Apply coil adjustments
    steer_bias = 0.0
    if action == 0:    # MAINTAIN
        pass
    elif action == 1:  # ENTER — steer toward wall + nearest branch
        steer_bias = 1.0
        bot.gradient = min(1.0, getattr(bot, 'gradient', 0.5) + 0.05)
    elif action == 2:  # INCREASE_FREQ — more thrust
        bot.frequency = min(50, getattr(bot, 'frequency', 25) + 1)
    elif action == 3:  # DECREASE_FREQ — less drag
        bot.frequency = max(5, getattr(bot, 'frequency', 25) - 1)
    elif action == 4:  # STEER_WALL — push toward wall for branch entry
        steer_bias = 0.5
        bot.gradient = min(1.0, getattr(bot, 'gradient', 0.5) + 0.1)
    elif action == 5:  # STEER_CENTER — avoid wall, stay in flow
        steer_bias = -0.5
        bot.gradient = max(0.0, getattr(bot, 'gradient', 0.5) - 0.1)
    
    # Track last action for logging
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
