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

def build_ppo_state(bot, tissue_stiff, flow_vel, cap_proximity, cap_density, treatment_time_remaining):
    back_emf = min(tissue_stiff / 12000.0, 1.0)
    phase_lag = min(tissue_stiff / 20000.0, 1.0)
    evidence = min(bot.evidence / 2.0, 1.0)
    stiff_proxy = min(tissue_stiff / 15000.0, 1.0)
    flow_norm = min(abs(flow_vel) / 500e-6, 1.0)
    coll_freq = min(getattr(bot, "collision_count", 0) / 100.0, 1.0)
    t_since = min(getattr(bot, "time_since_cap", bot.time) / 60.0, 1.0)
    cap_prox = min(cap_proximity / 0.005, 1.0)
    wall_adh = 0.5  # KNOWN ISSUE: constant, wastes 1 of 12 PPO dims
    cap_dens = min(cap_density / 10.0, 1.0)
    bot_vel = min(abs(getattr(bot, "v", 170e-6)) / 300e-6, 1.0)
    remaining = min(treatment_time_remaining / 1200.0, 1.0)
    state = [back_emf, phase_lag, evidence, stiff_proxy, flow_norm,
             coll_freq, t_since, cap_prox, wall_adh, cap_dens, bot_vel, remaining]
    return torch.tensor([state], dtype=torch.float32)

def ppo_decide_entry(bot, tissue_stiff, flow_vel, cap_proximity, cap_density,
                      treatment_time_remaining, rng):
    ppo = load_ppo()
    if ppo is None:
        # Fallback matches evidence mode (not hard threshold)
        return bot.evidence >= 0.35  # same as EVIDENCE_THRESHOLD
    state = build_ppo_state(bot, tissue_stiff, flow_vel, cap_proximity,
                            cap_density, treatment_time_remaining)
    action = ppo.act(state)
    if action == 1:
        return True
    elif action == 2:
        bot.evidence *= 1.1
        return False
    else:
        return False

# ═══ REAL PPO (23-dim, trained on VoxelTumorGrid physics) ═══
import torch
import torch.nn as nn

class RealPPO(nn.Module):
    """23-dim state, 6 actions, trained with actual Hertz+DLC+viscoelastic feedback."""
    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(23, 256), nn.ReLU(),
            nn.Linear(256, 128), nn.ReLU(),
            nn.Linear(128, 64), nn.ReLU())
        self.actor = nn.Linear(64, 6)
        self.critic = nn.Linear(64, 1)
    def forward(self, x):
        s = self.shared(x)
        return torch.softmax(self.actor(s) + 1e-8, dim=-1), self.critic(s)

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
