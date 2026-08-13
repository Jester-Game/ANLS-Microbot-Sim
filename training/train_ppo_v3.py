"""
PPO v3 — Physically accurate training environment.

Fixes vs v2:
  1. v_prop uses viscosity-scaled RFT: V_PROP × (eta_blood / eta_local)
     - At wall plasma (1.2 mPa·s): 278 μm/s
     - At blood center (3.5 mPa·s): 95.4 μm/s
  2. Lateral force uses correct Stokes drag with local viscosity
  3. SPEED_UP only increases axial speed (freq), does NOT push off wall
  4. State uses EMF phase lag + derivative — physically measurable signals
  5. Removed is_tumor_cap ground truth — bot cannot know this in real life
  6. Frequency scaling in v_prop (SPEED_UP actually works)

State (9D — all physically observable from external sensors):
  0: s_norm         — arc-length position / artery_length
  1: emf_phase_norm — back-EMF phase lag (15.9°→30°, healthy→tumor)
  2: emf_deriv      — d(phase)/dt, detects stiffness transitions
  3: evidence       — internal Bayesian accumulator (0→1)
  4: at_wall        — r/R_ART, inferred from gradient force balance
  5: dist_to_cap    — distance to nearest known cap location (pre-op map)
  6: v_norm         — current axial velocity normalised
  7: time_remaining — fraction of treatment window left
  8: entries_so_far — cap entries / 10, clamped to 1

Actions (3 — one global coil command per control step):
  0: MAINTAIN   — gradient 0.5, freq 25 Hz — standard
  1: PUSH_WALL  — gradient 1.0, freq 25 Hz — stronger wall adhesion
  2: SPEED_UP   — gradient 0.5, freq 30 Hz — faster transit, neutral wall
"""
import torch, torch.nn as nn, torch.optim as optim
import numpy as np, random, math, time, os, csv as _csv

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import sys as _sys, os as _os
_ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
_sys.path.insert(0, _ROOT)
from artery import load_centerline_from_csv
from tumor import TumorConfig, tissue_stiffness
from interstitial import InterstitialSpace, simulate_interstitial
from emf_environment import EMFSensor

# ── Physical constants (match sim_engine.py exactly) ───────────────────
V_AVG        = 3.07e-3       # occluded flow mean (m/s)
# ARTERY_LEN and V_PROP_BASE were stale local copies (2026-08-12). Same class as the F_GRAD_0
# shadow: a training script quietly diverging from constants.py is how the deployed policy ends
# up trained on physics the sim no longer uses.
from constants import ARTERY_LENGTH as ARTERY_LEN, V_PROP_WALL_FULL as V_PROP_BASE
ETA_BLOOD    = 3.5e-3        # blood viscosity (Pa·s)
ETA_PLASMA   = 1.2e-3        # plasma viscosity near wall (Pa·s)
R_ART        = 1.25e-3       # artery radius (m)
R_EFF        = 1.8e-6        # effective bot radius for Stokes drag (m)
# MAG_MOM and F_GRAD_0 are now IMPORTED, not re-typed (2026-08-03). They were stale local copies:
# F_GRAD_0 sat at 1.054e-10 while constants.py had been corrected to 1.084038e-10 (+2.85%).
# KNOWN TRAIN/DEPLOY MISMATCH: the shipped policy ppo_v3_real_best.pth was trained against the OLD
# 1.054e-10. run_swarm_fast now deploys it at 1.084038e-10. The 3-seed benchmark below the fix is
# the measurement of whether that 2.85% gap matters; it is NOT closed until the policy is retrained.
from constants import MAG_MOM, F_GRAD_0
DT_CTRL      = 0.5           # control timestep (2 Hz coil)
MAX_TIME     = 300.0         # treatment window (s)
EVIDENCE_THR = 0.35
SIGMA_C      = 1.5           # mN/m cancer rupture
SIGMA_H      = 3.83          # mN/m healthy rupture
CFL_THRESH   = 5e-6          # cell-free layer thickness (m)

# EMF sensor for realistic sensing
_sensor = EMFSensor()
_PHASE_MIN = _sensor.phase_lag(2000 + 0.5 * max(5000 - 500, 0))  # healthy
_PHASE_MAX = _sensor.phase_lag(2000 + 0.5 * max(12000 - 500, 0)) # tumor
_EMF_MIN   = _sensor.single_bot_emf(2000 + 0.5 * max(5000 - 500, 0))
_EMF_MAX   = _sensor.single_bot_emf(2000 + 0.5 * max(12000 - 500, 0))

def get_emf_state(stiff):
    """Convert wall stiffness to physically measurable EMF signals."""
    E_wall = 2000.0 + 0.5 * max(stiff - 500.0, 0.0)
    phase  = _sensor.phase_lag(E_wall)
    # Normalise to [0, 1] over observed healthy→tumor range
    phase_norm = (phase - _PHASE_MIN) / max(_PHASE_MAX - _PHASE_MIN, 1e-9)
    return float(np.clip(phase_norm, 0.0, 1.0)), phase

# ── Geometry (loaded once) ─────────────────────────────────────────────
print("Loading geometry...")
_cl  = load_centerline_from_csv(_os.path.join(_ROOT, "centerline_blender_FULL.csv"))
_cl3 = np.array([[p.x, p.y, p.z] for p in _cl])
_cls = np.array([p.s for p in _cl])
_tc  = np.array([0.007982, -0.059003, 0.009018])
_tumor_s = float(_cls[np.argmin(np.linalg.norm(_cl3 - _tc, axis=1))])
_tumor   = TumorConfig(center_s=_tumor_s)

# Cap positions from arteriole mesh (pre-operative map — known before procedure)
_TUMOR_BUFFER = 0.012
_mouth_s_to_d = {}
_mouths_csv = _os.path.join(_ROOT, "arteriole_mouths_blender.csv")
if os.path.exists(_mouths_csv):
    with open(_mouths_csv) as f:
        for row in _csv.DictReader(f):
            mpos = np.array([float(row["mouth_x"]),
                             float(row["mouth_y"]),
                             float(row["mouth_z"])])
            sm  = float(_cls[np.argmin(np.linalg.norm(_cl3 - mpos, axis=1))])
            dm  = float(np.linalg.norm(mpos - _tc))
            if sm not in _mouth_s_to_d or dm < _mouth_s_to_d[sm]:
                _mouth_s_to_d[sm] = dm

TUMOR_CAPS = sorted(s for s, d in _mouth_s_to_d.items() if d <= _TUMOR_BUFFER)
ALL_CAPS   = sorted(_mouth_s_to_d.keys())
print(f"  Tumor caps: {len(TUMOR_CAPS)}, all caps: {len(ALL_CAPS)}")
print(f"  Tumor arc-length: {_tumor_s*1000:.1f}mm")
print(f"  EMF range: {math.degrees(_PHASE_MIN):.1f}° (healthy) → {math.degrees(_PHASE_MAX):.1f}° (tumor)")


# ── Network ────────────────────────────────────────────────────────────
class PPONet(nn.Module):
    """9D state → 3 actions."""
    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(9, 128), nn.Tanh(),
            nn.Linear(128, 64), nn.Tanh(),
        )
        self.actor  = nn.Linear(64, 3)
        self.critic = nn.Linear(64, 1)

    def forward(self, x):
        h = self.shared(x)
        return torch.softmax(self.actor(h), dim=-1), self.critic(h)


# ── Episode ────────────────────────────────────────────────────────────
def run_episode(model, rng, seed, device):
    s          = rng.uniform(0.003, 0.007)
    r          = R_ART * math.sqrt(rng.uniform(0.64, 1.0))
    evidence   = 0.0
    t          = 0.0
    entries    = 0
    cancer_tot = 0
    healthy_tot= 0
    visited    = set()
    prev_phase = _PHASE_MIN
    freq       = 25.0   # current rotation frequency (Hz)
    gradient   = 0.5    # current gradient field (0–1)

    states, actions, log_probs, rewards = [], [], [], []

    while t < MAX_TIME and s < ARTERY_LEN:
        # ── Sense: EMF phase lag (the ONLY signal from the coil sensor) ──
        stiff = tissue_stiffness(s, _tumor)
        phase_norm, phase_rad = get_emf_state(stiff)
        emf_deriv = float(np.clip((phase_rad - prev_phase) / DT_CTRL / 0.5, -1.0, 1.0))
        prev_phase = phase_rad

        # Evidence accumulates from EMF signal (above healthy baseline)
        rate = 0.08 if stiff > 5000 else -0.05
        evidence = float(np.clip(evidence + rate * DT_CTRL, 0.0, 1.0))

        # Nearest cap from pre-operative map
        if ALL_CAPS:
            dists      = [abs(s - cs) for cs in ALL_CAPS]
            near_cap   = ALL_CAPS[int(np.argmin(dists))]
            dist_cap   = min(dists)
        else:
            near_cap   = s
            dist_cap   = 0.02

        # Local viscosity (cell-free layer at wall)
        dist_wall = R_ART - r
        eta_local = ETA_PLASMA if dist_wall < CFL_THRESH else ETA_BLOOD

        # Axial velocity (current freq and viscosity)
        v_prop  = V_PROP_BASE * (ETA_BLOOD / eta_local) * (freq / 25.0)
        v_fluid = 2.0 * V_AVG * (1.0 - (r / R_ART) ** 2)
        v_total = v_fluid + v_prop

        # ── Build state ────────────────────────────────────────────────
        state = torch.tensor([
            s / ARTERY_LEN,               # 0: position
            phase_norm,                   # 1: EMF phase (tumor sensing)
            float(np.clip(emf_deriv + 0.5, 0, 1)),  # 2: EMF derivative
            evidence,                     # 3: Bayesian evidence
            r / R_ART,                    # 4: wall proximity
            float(np.clip(dist_cap / 0.02, 0, 1)),  # 5: nearest cap dist
            float(np.clip(v_total / 5e-3, 0, 1)),   # 6: axial velocity
            float(np.clip((MAX_TIME - t) / MAX_TIME, 0, 1)),  # 7: time left
            float(np.clip(entries / 10.0, 0, 1)),   # 8: entries so far
        ], dtype=torch.float32, device=device)

        # ── PPO action ─────────────────────────────────────────────────
        with torch.no_grad():
            probs, _ = model(state.unsqueeze(0))
        dist_obj = torch.distributions.Categorical(probs)
        action   = dist_obj.sample()
        log_p    = dist_obj.log_prob(action)
        a = action.item()

        # ── Coil command → physical effect ────────────────────────────
        # Helmholtz coil controls: gradient field and rotation frequency
        if a == 0:    # MAINTAIN
            gradient = 0.5; freq = 25.0
        elif a == 1:  # PUSH_WALL — stronger gradient, same freq
            gradient = 1.0; freq = 25.0
        elif a == 2:  # SPEED_UP — same gradient, higher freq → more thrust
            gradient = 0.5; freq = 30.0

        # Lateral force: F_grad = gradient × F_GRAD_0 (Helmholtz gradient field)
        # Steer toward wall (positive = outward)
        gamma_eff = 6.0 * math.pi * eta_local * R_EFF
        v_lat     = gradient * F_GRAD_0 / gamma_eff  # always toward wall
        r = float(np.clip(r + v_lat * DT_CTRL, 0.0, R_ART))

        # Advance bot
        s += v_total * DT_CTRL
        t += DT_CTRL

        # ── Cap entry ──────────────────────────────────────────────────
        reward = 0.0
        for cap_s in ALL_CAPS:
            if abs(s - cap_s) < 0.003 and cap_s not in visited:
                visited.add(cap_s)
                cap_is_tumor = cap_s in TUMOR_CAPS

                if evidence >= EVIDENCE_THR and r > 0.9 * R_ART:
                    # Enter — real kill physics
                    entries += 1
                    irng = random.Random(seed * 1000 + entries)
                    space = InterstitialSpace(is_tumor=cap_is_tumor)
                    space.populate(irng, n_cells=120)
                    ir = simulate_interstitial(
                        space, irng,
                        dwell_time=25.0, guidance="evidence",
                        bot_speed_um_s=0.2117,
                        sigma_rupture_cancer=SIGMA_C,
                        sigma_rupture_healthy=SIGMA_H,
                    )
                    ck = ir["cancer_kills"]
                    hk = ir["healthy_kills"]
                    cancer_tot += ck; healthy_tot += hk
                    reward += ck * 20.0 - hk * 500.0
                    s = cap_s + 0.004  # skip past cap
                else:
                    if cap_is_tumor:
                        reward -= 8.0   # missed tumor cap
                    else:
                        reward += 1.0   # correctly skipped healthy

        states.append(state)
        actions.append(action)
        log_probs.append(log_p)
        rewards.append(reward)

    return states, actions, log_probs, rewards, cancer_tot, healthy_tot


# ── Training ───────────────────────────────────────────────────────────
def train():
    device = torch.device("cpu")
    model  = PPONet().to(device)
    opt    = optim.Adam(model.parameters(), lr=3e-4, eps=1e-5)
    sched  = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=600, eta_min=1e-5)

    N_EPOCHS = 1500
    N_ENVS   = 16
    GAMMA    = 0.99
    CLIP     = 0.1
    best_ck  = 0.0; t0 = time.time()

    print(f"PPO v3: {N_EPOCHS} epochs × {N_ENVS} envs")
    print(f"State: 9D (EMF phase/deriv, no ground-truth cheat)")
    print(f"Actions: MAINTAIN / PUSH_WALL / SPEED_UP")
    print(f"Physics: v_prop = V_PROP × (eta_blood/eta_local) × (freq/25)")
    print(f"{'Ep':>5} {'CK/ep':>7} {'HK/ep':>7} {'Sel%':>6} {'LR':>8} {'h':>5}")
    print("-" * 45)

    for ep in range(N_EPOCHS):
        all_s, all_a, all_lp, all_ret = [], [], [], []
        ep_ck = 0; ep_hk = 0

        for env_i in range(N_ENVS):
            seed = ep * N_ENVS + env_i
            sts, acts, lps, rews, ck, hk = run_episode(
                model, random.Random(seed), seed, device)
            ep_ck += ck; ep_hk += hk
            R = 0.0; rets = []
            for r in reversed(rews):
                R = r + GAMMA * R; rets.insert(0, R)
            all_s += sts; all_a += acts; all_lp += lps; all_ret += rets

        if not all_s:
            continue

        rets_t = torch.tensor(all_ret, dtype=torch.float32)
        if rets_t.std() > 0:
            rets_t = (rets_t - rets_t.mean()) / (rets_t.std() + 1e-8)

        st_t   = torch.stack(all_s)
        act_t  = torch.stack(all_a)
        lp_old = torch.stack(all_lp).detach()

        for _ in range(4):
            probs, vals = model(st_t)
            d   = torch.distributions.Categorical(probs)
            lp  = d.log_prob(act_t)
            adv = rets_t - vals.squeeze().detach()
            rat = torch.exp(lp - lp_old)
            loss = (-torch.min(rat * adv,
                               torch.clamp(rat, 1-CLIP, 1+CLIP) * adv).mean()
                    + 0.5 * (rets_t - vals.squeeze()).pow(2).mean()
                    - 0.03 * d.entropy().mean())
            opt.zero_grad(); loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 0.5)
            opt.step()

        sched.step()
        avg_ck = ep_ck / N_ENVS
        avg_hk = ep_hk / N_ENVS
        sel    = avg_ck / (avg_ck + max(avg_hk, 0.001)) * 100
        lr     = sched.get_last_lr()[0]
        elapsed = (time.time() - t0) / 3600

        if ep % 25 == 0 or avg_ck > best_ck:
            print(f"{ep:>5} {avg_ck:>7.2f} {avg_hk:>7.3f} {sel:>6.1f}"
                  f" {lr:>8.1e} {elapsed:>5.2f}", flush=True)

        if avg_ck > best_ck and (avg_hk == 0 or sel >= 95.0):
            best_ck = avg_ck
            torch.save(model.state_dict(), "ppo_v3_best.pth")

        if ep % 100 == 0 and ep > 0:
            torch.save(model.state_dict(), f"ppo_v3_ep{ep}.pth")

    torch.save(model.state_dict(), "ppo_v3_final.pth")
    print(f"\nDone. Best avg ck={best_ck:.2f}")


if __name__ == "__main__":
    train()
