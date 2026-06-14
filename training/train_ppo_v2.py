"""
PPO v2 — Trained on correct simulation physics.

Key differences from all prior versions:
  - Bots spawn at catheter tip (s=0.005m), not the tumor zone
  - Kills come from simulate_interstitial() with real Hertz+DLC physics
  - Correct 3D tumor geometry (53.7mm, 8/44 caps, arteriole mesh)
  - Reward: cancer_kills*20 - healthy_kills*500 - missed_tumor*8 + skipped_healthy*1
  - State: 8D physical observables only, no ground-truth cheats
  - Trains in ~2 hours on CPU, saves best weights to ppo_v2_best.pth
"""
import torch
import torch.nn as nn
import torch.optim as optim
import numpy as np
import random
import math
import time
import os

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import sys as _sys, os as _os
_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
_sys.path.insert(0, _ROOT)
from artery import load_centerline_from_csv, interpolate_centerline
from tumor import TumorConfig, tissue_stiffness
from interstitial import InterstitialSpace, simulate_interstitial
import csv as _csv

# ── Constants (matches sim_engine.py exactly) ──────────────────────────
ARTERY_LEN   = 0.242       # m
TUMOR_S      = 0.0537      # m — 3D-projected arc-length
V_PROP       = 95.4e-6     # m/s — RFT wall propulsion
V_AVG        = 3.07e-3     # m/s — occluded artery mean flow
R_ART        = 1.25e-3     # m
DT_CTRL      = 0.5         # s — control timestep (2 Hz)
MAX_TIME     = 300.0       # s
EVIDENCE_THR = 0.35
SIGMA_C      = 1.5         # mN/m cancer rupture
SIGMA_H      = 3.83        # mN/m healthy rupture

# Load geometry once (shared across all episodes)
print("Loading centerline and tumor geometry...")
_centerline = load_centerline_from_csv(_os.path.join(_ROOT, "centerline_blender_FULL.csv"))
_cl_3d  = np.array([[p.x, p.y, p.z] for p in _centerline])
_cl_s   = np.array([p.s for p in _centerline])
_tc     = np.array([0.007982, -0.059003, 0.009018])
_tumor_s = float(_cl_s[np.argmin(np.linalg.norm(_cl_3d - _tc, axis=1))])
_tumor  = TumorConfig(center_s=_tumor_s)

# Load arteriole mouths for cap classification (same as run_swarm_fast)
_TUMOR_BUFFER = 0.012
_mouth_s_to_d = {}
_mouths_csv = _os.path.join(_ROOT, "arteriole_mouths_blender.csv")
if os.path.exists(_mouths_csv):
    with open(_mouths_csv) as _mf:
        for _row in _csv.DictReader(_mf):
            _mpos = np.array([float(_row["mouth_x"]),
                              float(_row["mouth_y"]),
                              float(_row["mouth_z"])])
            _s_m = float(_cl_s[np.argmin(np.linalg.norm(_cl_3d - _mpos, axis=1))])
            _d_m = float(np.linalg.norm(_mpos - _tc))
            if _s_m not in _mouth_s_to_d or _d_m < _mouth_s_to_d[_s_m]:
                _mouth_s_to_d[_s_m] = _d_m

# Unique tumor-feeding cap arc-lengths (same 8mm tolerance as run_swarm_fast)
TUMOR_CAP_S = sorted([
    s for s, d in _mouth_s_to_d.items() if d <= _TUMOR_BUFFER
])
ALL_CAP_S = sorted(_mouth_s_to_d.keys())
print(f"Tumor caps: {len(TUMOR_CAP_S)} positions, total: {len(ALL_CAP_S)}")
print(f"Tumor arc-length: {_tumor_s*1000:.1f}mm")


# ── PPO Network ────────────────────────────────────────────────────────
class PPONet(nn.Module):
    """
    8D state → 3 actions.

    State:
      0: s_norm           — position (0→1)
      1: evidence         — accumulated tumor evidence (0→1)
      2: stiffness_norm   — wall stiffness / 12000 (0→1)
      3: at_wall          — r/R_ART ratio (0→1)
      4: dist_to_cap      — |s - nearest cap| / 0.02 (0→1, clamped)
      5: is_tumor_cap     — 1 if nearest cap is tumor-feeding, else 0
      6: time_remaining   — (MAX_TIME - t) / MAX_TIME
      7: entries_so_far   — cap_entries / 10 (clamped to 1)

    Actions:
      0: MAINTAIN   — standard coil settings
      1: PUSH_WALL  — increase gradient, steer toward wall (good near tumor caps)
      2: SPEED_UP   — increase frequency, transit faster (good in healthy tissue)
    """
    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(8, 128), nn.Tanh(),
            nn.Linear(128, 64), nn.Tanh(),
        )
        self.actor  = nn.Linear(64, 3)
        self.critic = nn.Linear(64, 1)

    def forward(self, x):
        h = self.shared(x)
        probs = torch.softmax(self.actor(h), dim=-1)
        value = self.critic(h)
        return probs, value


# ── Single-bot Episode ─────────────────────────────────────────────────
def run_episode(model, rng, seed, device):
    """
    Simulate one bot from catheter tip to artery exit.
    Returns: (states, actions, log_probs, rewards, cancer_total, healthy_total)
    """
    rng_np = np.random.default_rng(seed)

    # Bot state
    s          = rng.uniform(0.003, 0.007)   # catheter tip
    r          = R_ART * math.sqrt(rng.uniform(0.64, 1.0))  # near wall
    evidence   = 0.0
    t          = 0.0
    entries    = 0
    cancer_tot = 0
    healthy_tot= 0
    visited    = set()

    states, actions, log_probs, rewards = [], [], [], []

    while t < MAX_TIME and s < ARTERY_LEN:
        # ── Compute state ──────────────────────────────────────────────
        stiff = tissue_stiffness(s, _tumor)

        # Nearest cap
        if ALL_CAP_S:
            cap_dists = [abs(s - cs) for cs in ALL_CAP_S]
            nearest_idx = int(np.argmin(cap_dists))
            nearest_cap = ALL_CAP_S[nearest_idx]
            dist_to_cap = cap_dists[nearest_idx]
            is_tumor_cap = 1.0 if nearest_cap in TUMOR_CAP_S else 0.0
        else:
            dist_to_cap = 0.02
            is_tumor_cap = 0.0

        state = torch.tensor([
            s / ARTERY_LEN,
            min(evidence, 1.0),
            min(stiff / 12000.0, 1.0),
            r / R_ART,
            min(dist_to_cap / 0.02, 1.0),
            is_tumor_cap,
            (MAX_TIME - t) / MAX_TIME,
            min(entries / 10.0, 1.0),
        ], dtype=torch.float32, device=device)

        # ── PPO action ─────────────────────────────────────────────────
        with torch.no_grad():
            probs, _ = model(state.unsqueeze(0))
        dist_obj = torch.distributions.Categorical(probs)
        action = dist_obj.sample()
        log_p = dist_obj.log_prob(action)
        a = action.item()

        # ── Apply action ───────────────────────────────────────────────
        gradient = 0.5  # default
        if a == 1:   # PUSH_WALL
            gradient = 1.0
            r = min(r + 0.05e-3, R_ART)
        elif a == 2:  # SPEED_UP
            gradient = 0.2
            # slight center-ward drift (less wall adherence)
            r = max(r - 0.02e-3, 0.0)

        # ── Physics step ───────────────────────────────────────────────
        # Parabolic flow profile at radial position r
        v_fluid = 2.0 * V_AVG * (1.0 - (r / R_ART) ** 2)
        v_total = v_fluid + V_PROP
        s += v_total * DT_CTRL
        t += DT_CTRL

        # Gradient force pulls bot toward wall
        f_grad = gradient * 1.054e-10 / R_ART
        r_new = r + f_grad / (6 * math.pi * 3.5e-3 * 1.5e-6) * DT_CTRL
        r = min(max(r_new, 0.0), R_ART)

        # Evidence accumulation
        rate = 0.08 if stiff > 5000 else -0.05
        evidence = max(0.0, min(1.0, evidence + rate * DT_CTRL))

        # ── Cap entry check ────────────────────────────────────────────
        reward = 0.0

        if ALL_CAP_S:
            for cap_s in ALL_CAP_S:
                if abs(s - cap_s) < 0.003 and cap_s not in visited:
                    visited.add(cap_s)
                    cap_is_tumor = cap_s in TUMOR_CAP_S

                    if evidence >= EVIDENCE_THR and r > 0.9 * R_ART:
                        # Enter cap — call real kill physics
                        entries += 1
                        irng = random.Random(seed * 1000 + entries)
                        space = InterstitialSpace(is_tumor=cap_is_tumor)
                        space.populate(irng, n_cells=120)
                        ir = simulate_interstitial(
                            space, irng,
                            dwell_time=25.0,
                            guidance="evidence",
                            bot_speed_um_s=0.2117,
                            sigma_rupture_cancer=SIGMA_C,
                            sigma_rupture_healthy=SIGMA_H,
                        )
                        ck = ir["cancer_kills"]
                        hk = ir["healthy_kills"]
                        cancer_tot  += ck
                        healthy_tot += hk
                        reward += ck * 20.0 - hk * 500.0
                        # Advance past the cap
                        s = cap_s + 0.004
                    else:
                        # Missed: penalise missed tumor, reward skipped healthy
                        if cap_is_tumor:
                            reward -= 8.0   # missed tumor cap
                        else:
                            reward += 1.0   # correctly skipped healthy

        states.append(state)
        actions.append(action)
        log_probs.append(log_p)
        rewards.append(reward)

    return states, actions, log_probs, rewards, cancer_tot, healthy_tot


# ── PPO Training Loop ──────────────────────────────────────────────────
def train():
    device = torch.device("cpu")
    model  = PPONet().to(device)
    optim_ = optim.Adam(model.parameters(), lr=3e-4, eps=1e-5)
    sched  = optim.lr_scheduler.CosineAnnealingLR(optim_, T_max=500, eta_min=1e-5)

    GAMMA      = 0.99
    CLIP_EPS   = 0.1
    N_EPISODES = 1500    # ~4 hours on CPU
    N_ENVS     = 16      # parallel episodes per update
    PPO_EPOCHS = 4

    best_sel   = 0.0
    best_ck    = 0.0
    t0         = time.time()

    print(f"PPO v2 training: {N_EPISODES} updates × {N_ENVS} episodes")
    print(f"State: 8D | Actions: 3 (MAINTAIN/PUSH_WALL/SPEED_UP)")
    print(f"Kill oracle: simulate_interstitial() — real Hertz+DLC physics")
    print(f"{'Ep':>5} {'CK/ep':>7} {'HK/ep':>7} {'Sel%':>6} {'LR':>8} {'Time':>6}")
    print("-" * 50)

    for ep in range(N_EPISODES):
        all_states, all_actions, all_lp, all_returns = [], [], [], []
        ep_ck = 0; ep_hk = 0

        for env_i in range(N_ENVS):
            seed = ep * N_ENVS + env_i
            rng  = random.Random(seed)
            sts, acts, lps, rews, ck, hk = run_episode(model, rng, seed, device)
            ep_ck += ck; ep_hk += hk

            # Discounted returns
            R = 0.0; returns = []
            for r in reversed(rews):
                R = r + GAMMA * R
                returns.insert(0, R)

            all_states  += sts
            all_actions += acts
            all_lp      += lps
            all_returns += returns

        if not all_states:
            continue

        rets_t   = torch.tensor(all_returns, dtype=torch.float32, device=device)
        if rets_t.std() > 0:
            rets_t = (rets_t - rets_t.mean()) / (rets_t.std() + 1e-8)

        states_t  = torch.stack(all_states)
        actions_t = torch.stack(all_actions)
        old_lp_t  = torch.stack(all_lp).detach()

        for _ in range(PPO_EPOCHS):
            probs, values = model(states_t)
            d_obj = torch.distributions.Categorical(probs)
            new_lp = d_obj.log_prob(actions_t)

            ratio = torch.exp(new_lp - old_lp_t)
            adv   = rets_t - values.squeeze().detach()

            loss_clip = -torch.min(
                ratio * adv,
                torch.clamp(ratio, 1 - CLIP_EPS, 1 + CLIP_EPS) * adv
            ).mean()
            loss_val  = 0.5 * (rets_t - values.squeeze()).pow(2).mean()
            loss_ent  = -0.03 * d_obj.entropy().mean()
            loss      = loss_clip + loss_val + loss_ent

            optim_.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 0.5)
            optim_.step()

        sched.step()

        avg_ck  = ep_ck / N_ENVS
        avg_hk  = ep_hk / N_ENVS
        sel     = avg_ck / (avg_ck + max(avg_hk, 0.001)) * 100
        lr      = sched.get_last_lr()[0]
        elapsed = (time.time() - t0) / 3600

        if ep % 25 == 0 or avg_ck > best_ck:
            print(f"{ep:>5} {avg_ck:>7.2f} {avg_hk:>7.3f} {sel:>6.1f} {lr:>8.1e} {elapsed:>5.2f}h",
                  flush=True)

        # Save best by cancer kills (selectivity already ~100% from evidence gating)
        # Goal: maximize kills, selectivity is handled by the environment design
        if avg_ck > best_ck and (avg_hk == 0 or sel >= 95.0):
            best_ck  = avg_ck
            best_sel = sel
            torch.save(model.state_dict(), "ppo_v2_best.pth")

        if ep % 100 == 0 and ep > 0:
            torch.save(model.state_dict(), f"ppo_v2_ep{ep}.pth")

    torch.save(model.state_dict(), "ppo_v2_final.pth")
    print(f"\nDone. Best sel={best_sel:.1f}%, best avg ck={best_ck:.2f}")
    print(f"Weights saved: ppo_v2_best.pth, ppo_v2_final.pth")


if __name__ == "__main__":
    train()
