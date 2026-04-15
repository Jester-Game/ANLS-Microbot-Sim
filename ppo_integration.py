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

def build_ppo_state(bot, stiffness, cap_proximity, n_nearby, time_remaining, rng):
    """Build 23D state from raw sensor data."""
    import numpy as np
    emf_mag = stiffness * 2.5e-12
    emf_phase = 7.4 if stiffness < 3000 else (7.4 + 22.6 * min(1, (stiffness-3000)/9000))
    emf_harm = 0.05 + 0.15 * min(1, stiffness/12000)
    emf_deriv = 0.0
    p_tumor = min(1, max(0, (stiffness-3000)/9000))
    return np.array([
        min(emf_mag*1e11/3000, 1),
        (emf_phase - 7) / 25,
        (emf_harm - 0.05) / 0.15,
        emf_deriv,
        p_tumor, 1-p_tumor, 0.1, 0.05,
        min(bot.s/0.2505, 1), max(0, 1-bot.s/0.2505),
        min(bot.evidence/2, 1), (bot.theta/(2*3.14159))%1,
        min(getattr(bot,'v',95e-6)/200e-6, 1), 0.8,
        getattr(bot,'field_angle',0.0)/(2*3.14159),
        getattr(bot,'frequency',25)/50,
        getattr(bot,'gradient',0.5),
        1.0 if stiffness>3000 else 0.0,
        min(cap_proximity/0.002, 1) if cap_proximity < 0.01 else 0.0,
        min(bot.cap_entries/5, 1),
        max(0, time_remaining/1200),
        getattr(bot,'coating_integrity',1.0),
        0.0,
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
        _coil_model = RealPPONet(23, 6)
        _coil_model.load_state_dict(torch.load('ppo_coil_best.pth', map_location='cpu'))
        _coil_model.eval()
        print('  ✅ PPO Coil active (23D, 6 actions, 2Hz continuous)')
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
    
    state = build_ppo_state(bot, stiffness, cap_prox, n_nearby, time_remaining, rng)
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
