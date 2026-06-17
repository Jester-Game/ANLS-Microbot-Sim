"""
PPO v3-REAL — physically faithful training env where the AI genuinely matters.
================================================================================
Rebuilds train_ppo_v3.py after the 2026-06-17 audit found the old env gave the
agent NO control authority over the reward (evidence accumulated from
ground-truth stiffness independent of the action; bots slammed to the wall in one
step; entry was automatic). The policy therefore collapsed to a near-uniform
softmax. See ppo_integration.py header for the audit note.

WHAT CHANGED (and why it removes the "no-AI is rigged" problem):
  1. NO ground-truth evidence gate. Evidence is a leaky integrator of the
     bot's own NOISY EMF measurement — the agent's denoised belief, not truth.
  2. Genuine control authority. Field gradient sets a radial EQUILIBRIUM
     position r_eq = R*(0.55 + 0.40*gradient) that the bot relaxes toward over a
     drag-limited migration time TAU_R (reduced-order Segre-Silberberg balance:
     outward gradient force vs inward shear-induced lift). Cap entry requires
     r > 0.9R, which ONLY PUSH_WALL (gradient->1.0, r_eq=0.95R) reaches. A
     do-nothing policy enters NOTHING -> active control is physically required.
  3. Entry = wall-proximity (agent-controlled) AND cap geometry. Whether a cap is
     tumor-feeding is decided by the 3D mesh, never told to the agent.
  4. Sensing is realistic: aggregate back-EMF phase lag WITH measurement noise,
     plus its derivative and a denoised running estimate. No is_tumor_cap, no
     true stiffness in the state.
  5. Reward = cancer_kills*20 - healthy_kills*200 - dwell_cost per entry, so a
     tumor entry is strongly positive and a wasted healthy entry is net-negative.
     The agent must learn to spend its limited entries on tumor caps, timing
     PUSH_WALL to the EMF-sensed tumor zone.

State (9D, all externally measurable):
  0 s_norm        arc-length / artery length (catheter odometry)
  1 emf_phase     NOISY back-EMF phase lag, normalised healthy->tumor
  2 emf_deriv     d(phase)/dt (noisy) — detects stiffness transitions
  3 evidence      leaky integrator of measured phase (denoised belief, 0..1)
  4 wall_prox     r/R (inferable from gradient-force balance / drag telemetry)
  5 dist_to_cap   distance to nearest cap from the pre-operative map
  6 v_norm        axial velocity (normalised)
  7 time_left     fraction of treatment window remaining
  8 entries       cap entries so far / 10

Actions (global coil command):
  0 MAINTAIN   gradient 0.5, freq 25  -> r_eq 0.75R (off wall: usually no entry)
  1 PUSH_WALL  gradient 1.0, freq 25  -> r_eq 0.95R (reaches wall: can enter)
  2 SPEED_UP   gradient 0.2, freq 35  -> r_eq 0.63R (mid-stream, fast transit)

Usage: python train_ppo_v3_real.py [N_EPOCHS]   (default 1500; quick pass 400)
Writes ppo_v3_real_best.pth / ppo_v3_real_final.pth.
"""
import torch, torch.nn as nn, torch.optim as optim
import numpy as np, random, math, time, os, sys, csv as _csv

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
torch.set_num_threads(1)  # determinism + this is a small net

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)
from artery import load_centerline_from_csv
from tumor import TumorConfig, tissue_stiffness
from interstitial import InterstitialSpace, simulate_interstitial
from emf_environment import EMFSensor

# ── Physical constants (match sim_engine.run_swarm_fast) ───────────────────
ARTERY_LEN   = 0.242
ETA_BLOOD    = 3.5e-3
ETA_PLASMA   = 1.2e-3
V_PROP_BASE  = 95.4e-6        # RFT wall propulsion at eta=3.5 mPa·s
R_ART        = 1.25e-3
DT_CTRL      = 0.5            # 2 Hz coil control
MAX_TIME     = 300.0
SIGMA_C      = 1.5
SIGMA_H      = 3.83
CFL_THRESH   = 5e-6
TAU_R        = 2.0           # s, drag-limited radial migration time
ENTRY_WALL   = 0.90          # r/R needed to enter a cap
EMF_NOISE    = 0.05          # rad, EMF phase measurement noise (~2.9°)
DWELL_COST   = 3.0           # reward cost of spending an entry (25 s dwell)
W_CANCER     = 20.0
W_HEALTHY    = 200.0
K_GRAD       = 0.04          # per-second cost of field gradient (coil power / dB/dt
                             # safety limit — "use the minimum field necessary").
                             # Small enough never to forgo a tumor entry (+51), but
                             # over the long healthy stretch it makes always-push
                             # suboptimal -> agent gates the gradient to the EMF-
                             # sensed tumor zone (real navigation). 0.15 collapsed PPO.

_sensor = EMFSensor()
def _phase(stiff):
    E_wall = 2000.0 + 0.5 * max(stiff - 500.0, 0.0)
    return _sensor.phase_lag(E_wall)
_PHASE_MIN = _phase(5000.0)    # healthy baseline
_PHASE_MAX = _phase(12000.0)   # tumor core

# ── Geometry (loaded once) ─────────────────────────────────────────────────
print("Loading geometry...")
_cl  = load_centerline_from_csv(os.path.join(_ROOT, "centerline_blender_FULL.csv"))
_cl3 = np.array([[p.x, p.y, p.z] for p in _cl])
_cls = np.array([p.s for p in _cl])
_clr = np.array([p.r for p in _cl])
_tc  = np.array([0.007982, -0.059003, 0.009018])
_tumor_s = float(_cls[np.argmin(np.linalg.norm(_cl3 - _tc, axis=1))])
_tumor   = TumorConfig(center_s=_tumor_s)

# Local-radius occluded flow (matches deployment): Q fixed, v(s)=Q/(pi r(s)^2)
_ds   = np.diff(_cls)
_rmid = 0.5 * (_clr[1:] + _clr[:-1])
_R_eff4 = float(np.sum(_ds) / np.sum(_ds / _rmid**4))
_Q_occ  = 13.33 * math.pi * _R_eff4 / (8 * ETA_BLOOD * ARTERY_LEN)
def _v_avg_local(s):
    r_loc = float(np.interp(s, _cls, _clr))
    return _Q_occ / (math.pi * r_loc**2)

# Cap positions from arteriole mesh (pre-operative map — known before procedure)
_TUMOR_BUFFER = 0.012
_mouth_s_to_d = {}
_mouths_csv = os.path.join(_ROOT, "arteriole_mouths_blender.csv")
with open(_mouths_csv) as f:
    for row in _csv.DictReader(f):
        mpos = np.array([float(row["mouth_x"]), float(row["mouth_y"]), float(row["mouth_z"])])
        sm = float(_cls[np.argmin(np.linalg.norm(_cl3 - mpos, axis=1))])
        dm = float(np.linalg.norm(mpos - _tc))
        if sm not in _mouth_s_to_d or dm < _mouth_s_to_d[sm]:
            _mouth_s_to_d[sm] = dm
ALL_CAPS   = sorted(_mouth_s_to_d.keys())
TUMOR_CAPS = set(s for s, d in _mouth_s_to_d.items() if d <= _TUMOR_BUFFER)
print(f"  caps: {len(ALL_CAPS)} total, {len(TUMOR_CAPS)} tumor-feeding")
print(f"  tumor arc-length: {_tumor_s*1000:.1f}mm")
print(f"  EMF range: {math.degrees(_PHASE_MIN):.1f}° (healthy) -> {math.degrees(_PHASE_MAX):.1f}° (tumor)")


class PPONet(nn.Module):
    """9D state -> 3 actions (shared trunk, actor + critic heads)."""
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


def run_episode(model, rng, seed, device, greedy=False):
    s        = rng.uniform(0.003, 0.007)
    r        = R_ART * math.sqrt(rng.uniform(0.64, 1.0))  # starts near wall
    evidence = 0.0
    t        = 0.0
    entries  = 0
    cancer_tot = 0
    healthy_tot = 0
    visited  = set()
    prev_phase = _PHASE_MIN
    gradient = 0.5
    freq     = 25.0
    states, actions, log_probs, rewards = [], [], [], []

    while t < MAX_TIME and s < ARTERY_LEN:
        # ── Sense: NOISY back-EMF phase lag (the only tumor signal) ──
        stiff = tissue_stiffness(s, _tumor)
        phase_true = _phase(stiff)
        phase_meas = phase_true + rng.gauss(0.0, EMF_NOISE)
        phase_norm = float(np.clip((phase_meas - _PHASE_MIN) / max(_PHASE_MAX - _PHASE_MIN, 1e-9), 0.0, 1.0))
        emf_deriv  = float(np.clip((phase_meas - prev_phase) / DT_CTRL / 0.5, -1.0, 1.0))
        prev_phase = phase_meas
        # Denoised belief: leaky integrator of the measured phase (no ground truth)
        evidence = float(np.clip(0.85 * evidence + 0.15 * phase_norm, 0.0, 1.0))

        # Nearest cap from the pre-operative map
        dists    = [abs(s - cs) for cs in ALL_CAPS]
        near_i   = int(np.argmin(dists))
        dist_cap = dists[near_i]

        # Local flow + viscosity
        v_avg     = _v_avg_local(s)
        dist_wall = R_ART - r
        eta_local = ETA_PLASMA if dist_wall < CFL_THRESH else ETA_BLOOD
        v_prop    = V_PROP_BASE * (ETA_BLOOD / eta_local) * (freq / 25.0)
        v_fluid   = 2.0 * v_avg * (1.0 - (r / R_ART) ** 2)
        v_total   = v_fluid + v_prop

        state = torch.tensor([
            s / ARTERY_LEN,
            phase_norm,
            float(np.clip(emf_deriv + 0.5, 0, 1)),
            evidence,
            r / R_ART,
            float(np.clip(dist_cap / 0.02, 0, 1)),
            float(np.clip(v_total / 5e-3, 0, 1)),
            float(np.clip((MAX_TIME - t) / MAX_TIME, 0, 1)),
            float(np.clip(entries / 10.0, 0, 1)),
        ], dtype=torch.float32, device=device)

        with torch.no_grad():
            probs, _ = model(state.unsqueeze(0))
        if greedy:
            action = torch.argmax(probs, dim=-1).squeeze(0)
            log_p  = torch.log(probs.squeeze(0)[action] + 1e-9)
        else:
            d = torch.distributions.Categorical(probs)
            action = d.sample()
            log_p  = d.log_prob(action)
        a = int(action.item())

        # ── Coil command -> gradient + frequency ──
        if a == 0:   gradient, freq = 0.5, 25.0
        elif a == 1: gradient, freq = 1.0, 25.0
        else:        gradient, freq = 0.2, 35.0

        # Radial relaxation toward gradient-set equilibrium (the AI's real lever)
        r_eq = R_ART * (0.55 + 0.40 * gradient)
        r = float(np.clip(r + (r_eq - r) / TAU_R * DT_CTRL, 0.0, R_ART))

        s += v_total * DT_CTRL
        t += DT_CTRL

        # Field-usage cost (coil power / dB/dt safety): minimise gradient exposure
        reward = -K_GRAD * gradient * DT_CTRL

        # ── Cap entry: wall proximity (agent-controlled) AND geometry ──
        cs = ALL_CAPS[near_i]
        if abs(s - cs) < 0.003 and cs not in visited and r > ENTRY_WALL * R_ART:
            visited.add(cs)
            entries += 1
            irng  = random.Random(seed * 100000 + entries)
            space = InterstitialSpace(is_tumor=(cs in TUMOR_CAPS))
            space.populate(irng, n_cells=120)
            ir = simulate_interstitial(space, irng, dwell_time=25.0, guidance="evidence",
                                       bot_speed_um_s=0.2117,
                                       sigma_rupture_cancer=SIGMA_C, sigma_rupture_healthy=SIGMA_H)
            ck, hk = ir["cancer_kills"], ir["healthy_kills"]
            cancer_tot += ck; healthy_tot += hk
            reward += ck * W_CANCER - hk * W_HEALTHY - DWELL_COST
            s = cs + 0.004  # past the cap mouth

        states.append(state); actions.append(action)
        log_probs.append(log_p); rewards.append(reward)

    return states, actions, log_probs, rewards, cancer_tot, healthy_tot


def _oracle_action(state):
    """EMF-gated heuristic (uses only the realistic sensed signal, no ground truth):
    push wall when the denoised tumor belief OR instantaneous phase is high, else
    speed up. Used ONLY to warm-start PPO out of the 'never push' local optimum."""
    phase_norm = float(state[1]); evidence = float(state[3])
    return 1 if (evidence > 0.30 or phase_norm > 0.50) else 2


def bc_warmstart(model, device, n_iter=150):
    """Behaviour-clone the actor to the EMF-gated oracle, then PPO refines it.
    Collects (state, oracle_action) on-policy-ish via the oracle's own rollouts."""
    opt = optim.Adam(model.parameters(), lr=1e-3)
    print("BC warm-start (clone EMF-gated oracle)...", flush=True)
    for it in range(n_iter):
        S, A = [], []
        for env_i in range(8):
            seed = it * 8 + env_i + 900000
            rng = random.Random(seed)
            # Roll out the ORACLE to gather its state/action visitation
            sts = _oracle_rollout(rng, seed, device)
            S += [s for s, _ in sts]; A += [a for _, a in sts]
        if not S:
            continue
        st = torch.stack(S); at = torch.tensor(A, dtype=torch.long)
        probs, _ = model(st)
        loss = nn.functional.nll_loss(torch.log(probs + 1e-9), at)
        opt.zero_grad(); loss.backward(); opt.step()
        if it % 50 == 0:
            acc = (probs.argmax(-1) == at).float().mean().item()
            print(f"  bc it {it}: loss={loss.item():.3f} acc={acc:.2f}", flush=True)
    print("  BC done.", flush=True)


def _oracle_rollout(rng, seed, device):
    """Replay the env under the oracle policy; return [(state, action), ...]."""
    s = rng.uniform(0.003, 0.007); r = R_ART * math.sqrt(rng.uniform(0.64, 1.0))
    evidence = 0.0; t = 0.0; entries = 0; prev_phase = _PHASE_MIN
    gradient = 0.5; freq = 25.0; visited = set(); out = []
    while t < MAX_TIME and s < ARTERY_LEN:
        stiff = tissue_stiffness(s, _tumor)
        phase_meas = _phase(stiff) + rng.gauss(0.0, EMF_NOISE)
        phase_norm = float(np.clip((phase_meas - _PHASE_MIN) / max(_PHASE_MAX - _PHASE_MIN, 1e-9), 0, 1))
        emf_deriv = float(np.clip((phase_meas - prev_phase) / DT_CTRL / 0.5, -1, 1)); prev_phase = phase_meas
        evidence = float(np.clip(0.85 * evidence + 0.15 * phase_norm, 0, 1))
        dists = [abs(s - cs) for cs in ALL_CAPS]; near_i = int(np.argmin(dists)); dist_cap = dists[near_i]
        v_avg = _v_avg_local(s); eta = ETA_PLASMA if (R_ART - r) < CFL_THRESH else ETA_BLOOD
        v_total = 2.0 * v_avg * (1 - (r / R_ART) ** 2) + V_PROP_BASE * (ETA_BLOOD / eta) * (freq / 25.0)
        state = torch.tensor([s/ARTERY_LEN, phase_norm, float(np.clip(emf_deriv+0.5,0,1)), evidence,
                              r/R_ART, float(np.clip(dist_cap/0.02,0,1)), float(np.clip(v_total/5e-3,0,1)),
                              float(np.clip((MAX_TIME-t)/MAX_TIME,0,1)), float(np.clip(entries/10.0,0,1))],
                             dtype=torch.float32, device=device)
        a = _oracle_action(state); out.append((state, a))
        if a == 0:   gradient, freq = 0.5, 25.0
        elif a == 1: gradient, freq = 1.0, 25.0
        else:        gradient, freq = 0.2, 35.0
        r_eq = R_ART * (0.55 + 0.40 * gradient)
        r = float(np.clip(r + (r_eq - r) / TAU_R * DT_CTRL, 0, R_ART))
        s += v_total * DT_CTRL; t += DT_CTRL
        cs = ALL_CAPS[near_i]
        if abs(s - cs) < 0.003 and cs not in visited and r > ENTRY_WALL * R_ART:
            visited.add(cs); entries += 1; s = cs + 0.004
    return out


def train(n_epochs):
    device = torch.device("cpu")
    model  = PPONet().to(device)
    bc_warmstart(model, device)
    opt    = optim.Adam(model.parameters(), lr=1.5e-4, eps=1e-5)
    sched  = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=n_epochs, eta_min=1e-5)
    N_ENVS, GAMMA, CLIP = 16, 0.99, 0.1
    best_ck = -1.0; t0 = time.time()

    def greedy_score(n=24):
        ck = hk = 0
        for sd in range(n):
            *_, c, h = run_episode(model, random.Random(7_000_000 + sd), 7_000_000 + sd, device, greedy=True)
            ck += c; hk += h
        return ck / n, hk / n, ck / (ck + max(hk, 1e-9)) * 100

    print(f"PPO v3-REAL: {n_epochs} epochs x {N_ENVS} envs | TAU_R={TAU_R}s EMF_NOISE={EMF_NOISE}rad")
    print(f"{'Ep':>5} {'CK/ep':>7} {'HK/ep':>7} {'Sel%':>6} {'Ent':>5} {'LR':>8} {'h':>5}")
    print("-" * 52)

    for ep in range(n_epochs):
        all_s, all_a, all_lp, all_ret = [], [], [], []
        ep_ck = ep_hk = ep_ent = 0
        for env_i in range(N_ENVS):
            seed = ep * N_ENVS + env_i
            sts, acts, lps, rews, ck, hk = run_episode(model, random.Random(seed), seed, device)
            ep_ck += ck; ep_hk += hk; ep_ent += len(sts)
            R = 0.0; rets = []
            for rr in reversed(rews):
                R = rr + GAMMA * R; rets.insert(0, R)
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
            loss = (-torch.min(rat * adv, torch.clamp(rat, 1-CLIP, 1+CLIP) * adv).mean()
                    + 0.5 * (rets_t - vals.squeeze()).pow(2).mean()
                    - 0.005 * d.entropy().mean())
            opt.zero_grad(); loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 0.5)
            opt.step()
        sched.step()

        avg_ck = ep_ck / N_ENVS
        avg_hk = ep_hk / N_ENVS
        sel    = avg_ck / (avg_ck + max(avg_hk, 1e-3)) * 100
        # Save best by DETERMINISTIC (greedy) score — never ship a collapsed policy.
        if ep % 10 == 0:
            g_ck, g_hk, g_sel = greedy_score()
            if g_ck > best_ck and g_sel >= 95.0:
                best_ck = g_ck
                torch.save(model.state_dict(), os.path.join(_ROOT, "ppo_v3_real_best.pth"))
            print(f"{ep:>5} {avg_ck:>7.2f} {avg_hk:>7.3f} {sel:>6.1f} "
                  f"g[{g_ck:.1f}c/{g_sel:.0f}%] best={best_ck:.1f} "
                  f"{sched.get_last_lr()[0]:>8.1e} {(time.time()-t0)/3600:>5.2f}", flush=True)

    torch.save(model.state_dict(), os.path.join(_ROOT, "ppo_v3_real_final.pth"))
    print(f"\nDone. Best avg ck/ep={best_ck:.2f}  ({(time.time()-t0)/3600:.2f} h)")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    train(n)
