# Audit: `ppo_integration.py` + `ai_models.py`

Scope: the deployed controller and its networks.
Auditor run date: 2026-08-02. Repo `/Users/sid/Downloads/ANLS_Rebuild`, branch `main`, HEAD `791ea73`.
Interpreter used for every measurement below:
`env -u PYTHONPATH OMP_NUM_THREADS=1 /Users/sid/miniforge3/envs/chrono_env/bin/python`

Everything stated as "MEASURED" was actually run in this session. Everything I did not run is
labelled UNVERIFIED. No file in the repository was modified except this report.

---

## 0. The headline claim, verified and quantified

The task brief said "the trained policy is known to be near-degenerate; verify and quantify that
claim rather than repeat it." I ran it. **The claim is true of the legacy policy and FALSE of the
policy actually in production.** The module docstring conflates the two.

### 0.1 What the docstring says

`ppo_integration.py:8-13`:

> HONEST STATUS: the SENSING model is realistic ... but the TRAINED POLICY is near-degenerate: its
> softmax sits near [0.32, 0.28, 0.40] almost independently of state. Measured contribution is
> about -3% kills and +0.6 pp selectivity. The ~98% selectivity comes from GEOMETRIC capillary
> gating, NOT from AI steering.

That paragraph sits directly under the sentence "Production path is `v3real_action()`", so a reader
(and a paper reviewer) will read it as a statement about the production policy. It is not.

### 0.2 MEASURED softmax statistics per checkpoint

20,000 states drawn uniformly from the 9D unit cube (numpy default_rng seed 0), forward pass in
inference mode:

| checkpoint | loaded by | mean softmax | per-action std | argmax share (0/1/2) | policy entropy (max = ln3 = 1.0986) |
|---|---|---|---|---|---|
| `ppo_v3_real_best.pth` | `v3real_action` (PRODUCTION) | [0.0103, 0.4164, 0.5734] | [0.008, 0.374, 0.378] | 0.0% / 41.7% / 58.3% | **0.370** |
| `ppo_v3_real_final.pth` | nothing | [0.238, 0.020, 0.742] | [0.029, 0.032, 0.025] | 0.0% / 0.03% / **99.97%** | 0.625 |
| `ppo_v3_best.pth` | `load_coil_ppo()` (LEGACY, default `ANLS_PPO=v3`) | **[0.3198, 0.2707, 0.4095]** | [0.009, 0.011, 0.014] | 0% / 0% / **100%** | **1.0833** |
| `ppo_v2_best.pth` | `load_coil_ppo()` when `ANLS_PPO=v2` | [0.3258, 0.3418, 0.3324] | [0.012, 0.009, 0.011] | 14.3% / 62.0% / 23.7% | not computed |

Conclusions that follow directly from the table:

1. **The `[0.32, 0.28, 0.40]` figure in the docstring is `ppo_v3_best.pth`, to three decimals.** That
   checkpoint has entropy 1.0833 out of a maximum 1.0986, i.e. it is at **98.6% of a uniform random
   policy**, and its argmax is SPEED_UP for 100% of sampled states. That is a genuinely degenerate
   policy, and it is the one `load_coil_ppo()` loads by default. The audit note at lines 25-37 scopes
   this correctly ("the OLD v3"); the docstring at lines 8-13 does not.
2. **The production checkpoint is NOT degenerate.** Entropy 0.370 (34% of uniform), per-action std
   0.37 to 0.38, and its argmax genuinely switches between two actions as a function of state.
3. **`ppo_v2_best.pth` is also near-degenerate** (std about 0.01 across all three actions), so both
   legacy paths are.
4. `ppo_v3_real_final.pth` collapsed to SPEED_UP. The best-checkpoint gate in
   `training/train_ppo_v3_real.py:363-368` is what saved this run, and it is worth keeping.

### 0.3 What the production policy actually computes (MEASURED)

Single-dimension sweeps from a nominal healthy-stretch state
`[0.25, 0.0, 0.5, 0.0, 0.90, 0.5, 0.10, 0.80, 0.0]`, all other dims held fixed. The argmax only ever
flips on two of the nine inputs:

| swept dim | argmax at 0.00 / 0.25 / 0.50 / 0.75 / 1.00 |
|---|---|
| 1 `emf_phase` | 2 / 2 / **1** / 1 / 1 |
| 3 `evidence`  | 2 / 2 / **1** / 1 / 1 |
| 0, 2, 4, 5, 6, 7, 8 | 2 / 2 / 2 / 2 / 2 (no flip) |

On 200,000 samples from the reachable deployment manifold, mean input value conditioned on the
chosen action:

```
 emf_phase   mean|PUSH=0.557  mean|SPEED=0.266  delta=+0.291
 evidence    mean|PUSH=0.565  mean|SPEED=0.238  delta=+0.327
 dist_cap    mean|PUSH=0.462  mean|SPEED=0.645  delta=-0.183
 emf_deriv   mean|PUSH=0.499  mean|SPEED=0.502  delta=-0.003   (input is inert)
 (all others |delta| < 0.10)
```

**Agreement with the hand-written BC warm-start oracle**
(`training/train_ppo_v3_real.py:241-246`, `1 if (evidence > 0.30 or phase_norm > 0.50) else 2`)
on the same 200,000 states: **86.9%**. The learned policy is, to first order, the oracle heuristic
re-expressed as a 9-input network with slightly different thresholds. PPO refined the BC clone; it
did not discover a different strategy. That is an honest and defensible thing to write in a paper,
but it must be written that way, not as "the agent learned to navigate by EMF".

**Action 0 (MAINTAIN) is dead.** Never the argmax in 220,000 sampled states; maximum probability
0.0825 over the full unit cube and 0.0504 on the realistic manifold. The deployed controller is a
two-action switch, not a three-action controller. Every place in the codebase and docs that describes
"3 actions" overstates the realised action space.

### 0.4 MEASURED behaviour and ablations in the real simulator

Sanity config from `CLAUDE.md` (`seed=42, dt=2e-3, max_time=120, n_swarm=300,
tumor_s_absolute=0.050`, single-thread). Baseline reproduced exactly:

| run | cancer / healthy | selectivity | cap entries | control-step action counts (MAINTAIN/PUSH/SPEED) |
|---|---|---|---|---|
| trained policy (`use_ai=True`) | **1389c / 18h** | **98.72%** | 735 | **0 / 30 / 210** |
| `use_ai=False` | 0c / 0h | n/a | 0 | n/a |
| forced ALWAYS_PUSH_WALL | 145c / 0h | **99.32%** | 356 | n/a |
| forced ALWAYS_MAINTAIN | 0c / 0h | n/a | 0 | n/a |
| forced ALWAYS_SPEED_UP | 0c / 0h | n/a | 0 | n/a |

Read this carefully, because it cuts both ways:

* The trained policy **beats every constant-action baseline on kills by 9.6x** (1389 vs 145). It is
  not a no-op. The docstring's "-3% kills" figure is stale and belongs to the legacy setup.
* But on **selectivity**, the metric `CLAUDE.md` says is the trustworthy one, a constant PUSH_WALL is
  **better** (99.32% vs 98.72%). The policy's entire measured advantage lives in the kill count,
  which the same `CLAUDE.md` documents as carrying 1.9x-5.9x re-entry inflation and as being
  83.4% sourced from a hardcoded 72% fallback field (the live run printed exactly that warning:
  "tumor grid returned EMPTY on 473 = 83.4%"). **The AI's advantage is measured in the units the
  project has already declared untrustworthy.** No paper claim about controller efficacy should be
  made until the kill pipeline is fixed and this table is regenerated.
* `use_ai=False` giving 0 kills does NOT demonstrate that the *policy* is essential. With AI off,
  `_swarm_gradient` is never raised above its initial 0.5, so `r_eq = 0.75R` never reaches the
  `0.90R` entry gate, and nothing can enter any capillary. That ablation tests the *actuator*, not
  the *policy*. The correct policy ablation is the ALWAYS_PUSH_WALL row above, and it should be the
  one quoted.

### 0.5 MEASURED train/deploy state mismatch on dim 6

Training (`train_ppo_v3_real.py:177-188`) feeds `v_norm = clip(v_total/5e-3)` where
`v_total = v_fluid + v_prop` and `v_fluid = 2*v_avg*(1-(r/R)^2)`.
Deployment (`sim_engine.py:1319`) feeds `clip(2.0 * v_mean / 5e-3)` with **no parabolic
`(1-rf^2)` attenuation and no `v_prop` term**. Observed range in the live run: dim 6 in
[0.585, 1.000], mean **0.933**, i.e. pinned near saturation. With mean `rf = 0.676`, the
training-consistent value would be about 0.54x that.

Replaying the 240 recorded control states through the same network with dim 6 rescaled:

| dim-6 treatment | PUSH / SPEED counts |
|---|---|
| as deployed | 30 / 210 |
| x0.54 (training-consistent form) | 39 / 201 |
| forced to 0 | 77 / 163 |

So the mismatch suppresses PUSH_WALL by roughly 23% relative, and up to 61% at the extreme. That is
a real behavioural change caused by a units/formula inconsistency between the training env and the
deployment env, not by anything the policy learned. It belongs on the defect list.

---

## 1. `ppo_integration.py`

### `_ppo_model` (line 42)
- **Purpose**: process-wide cache so the 12D legacy `PPOAgent` is deserialised once.
- **Signature**: `Optional[PPOAgent]`, dimensionless.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: no bug. Note it caches only successes, so a failed load retries on every call.
- **Called by**: `load_ppo()` only.
- **VERDICT**: KEEP (but see `load_ppo` verdict; the whole chain is unused).

### `load_ppo()` (line 44)
- **Purpose**: load the behaviour-cloning-pretrained 12D/4-action navigation agent.
- **Signature**: `() -> Optional[PPOAgent]`. No units.
- **Math / physics**: none. Pure I/O plus `ai_models.PPOAgent` construction with
  `state_dim=12, hidden=[128,64], n_actions=4`.
- **Citation status**: N-A.
- **Correctness**: MEASURED to work: prints "PPO agent loaded from ppo_bc_pretrained.pth" and returns
  a `PPOAgent`. Two problems.
  (a) The `try/except Exception` at lines 62-64 swallows *any* failure and returns `None`, which the
  project rule "No try/except/pass anywhere" is aimed at. It prints, so it is not fully silent, but a
  caller that does not check for `None` cannot distinguish "no weights" from "corrupt weights".
  (b) `sys.path.insert(0, ...)` at line 53 mutates global import state as a side effect of a loader.
- **Called by**: imported at `sim_engine.py:88`. **MEASURED: never actually called anywhere in the
  repository** (grep found the import and no call site).
- **VERDICT**: QUARANTINE. Mark as unused-by-production; it is a dead import in `sim_engine.py`.

### `load_real_ppo(path="ppo_real_best.pth")` (line 67)
- **Purpose**: intended to load a "23-dim RealPPO" model.
- **Signature**: `(str) -> Optional[nn.Module]`.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: **BROKEN. MEASURED: `load_real_ppo()` raises `NameError: name 'RealPPO' is not
  defined`.** `RealPPO` is defined in `training/train_ppo_real.py:65` and is neither imported nor
  defined in this module. The instantiation on line 69 sits *outside* the `try`, so the exception
  is not even caught by the handler below it. Additional inconsistencies: the docstring says 23-dim
  while `training/train_ppo_real.py` is the only definition of `RealPPO`, and the default filename
  `ppo_real_best.pth` is written by `training/retrain_ppo.py:248` with an unrelated architecture.
- **Called by**: nothing. MEASURED via grep across all `*.py`.
- **VERDICT**: QUARANTINE. Mark clearly as broken and unused. Do not delete (project rule), but it
  must not be presented as a working loader.

### `CONTROL_DT = 0.5` (line 83)
- **Purpose**: nominally the 2 Hz coil control period.
- **Signature**: seconds.
- **Math / physics**: `f_ctrl = 1/CONTROL_DT = 2 Hz`. Consistent with `DT_CTRL = 0.5` in
  `training/train_ppo_v3_real.py:67`.
- **Citation status**: **UNCITED**. No source is given for why 2 Hz is the achievable update rate of
  an external Helmholtz driver. This is a hardware claim and needs a coil-inductance / slew-rate
  argument or a citation.
- **Correctness**: no bug, but it is **dead**: `sim_engine.py:381` hardcodes `int(0.5 / config.dt)`
  and `sim_engine.py:1224` hardcodes `int(0.5 / dt)` rather than importing this constant. Three
  independent copies of the same number is a drift hazard.
- **Called by**: nothing. MEASURED via grep.
- **VERDICT**: FIX. Either make `sim_engine` import `CONTROL_DT` (single source of truth) or mark
  this constant as superseded. Also CITE the 2 Hz figure.

### `_coil_model` (line 85), `_coil_loaded` (line 86)
- **Purpose**: cache plus "already attempted" flag for the legacy coil policy.
- **Signature**: `Optional[nn.Module]`, `bool`.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: `_coil_loaded` is set `True` before the load is attempted (line 154), so a failed
  load is cached as `None` permanently. That is deliberate and correct for a one-shot warning.
- **Called by**: `load_coil_ppo`.
- **VERDICT**: KEEP.

### `build_ppo_state(bot, stiffness, r_ratio, time_remaining, config, *args)` (line 88)
- **Purpose**: assemble the legacy observation vector from raw observables, deliberately excluding
  ground-truth tissue type.
- **Signature**:
  `bot` (object with `evidence` [dimensionless 0..2], `velocity`/`v` [m/s], `cap_entries` [count],
  `gradient` [dimensionless 0..1], `frequency` [Hz]),
  `stiffness` [Pa], `r_ratio` [dimensionless r/R], `time_remaining` [s], `config` (unused),
  `*args` (unused) -> `np.ndarray` shape (10,) float32, all entries dimensionless in [0,1].
- **Math / physics**, as implemented:
  - `emf_mag = 14.1e-9 * (1 - 0.2*min(1, stiffness/12000))` [T]. A linear de-phasing knock-down of a
    fixed 14.1 nT aggregate field.
  - `emf_phase = 5.0 + (40/12000)*stiffness` [degrees]. A **linear** phase-vs-stiffness law.
  - `est_dist = max(0, 1 - 2*evidence)`.
  This is **not** the production sensing model. Production
  (`emf_environment.EMFSensor.phase_lag`) is `phi = arcsin(E_wall * k / tau_mag)` with
  `E_wall = 2000 + 0.5*max(stiffness-500, 0)`, an **arcsine** law on a *transformed* stiffness. The
  two disagree in shape and in argument. So this function implements a different, simpler physics
  than the module's own production path.
- **Citation status**: **UNCITED** for every number in it: `14.1e-9` T, the `0.2` de-phasing
  coefficient, the `12000` Pa normaliser, `5.0` deg base lag, `40.0/12000` deg/Pa sensitivity, the
  `ev*2.0` evidence-to-distance map, `95e-6` m/s default velocity, `5.0` cap-entry normaliser,
  `200e-6` m/s velocity normaliser, `50.0` Hz frequency normaliser, `1200.0` s window. The 14.1 nT
  number is close to but not equal to the `AGGREGATE_EMF_T` 14.5 nT referenced in
  `emf_environment.py:41-42`, and nothing here points at that derivation.
- **Correctness**:
  (a) **Dimension contract violated.** Docstring and code produce **10** elements, but the only
  in-repo model built for a "PPO state" in this module is `PPOAgent(state_dim=12)` from `load_ppo()`.
  Feeding this output to that model would be a shape error. `training/retrain_coil_final.py:20` sets
  `STATE_DIM = 10`, so the 10 is intentional for *that* trainer, and `load_ppo`'s 12 is the odd one
  out. The two are imported side by side at `sim_engine.py:88` and are mutually incompatible.
  (b) `config` and `*args` are accepted and never used, so callers get no error for passing wrong
  arguments.
  (c) `import numpy as np` inside the function body on every call.
  (d) No divide-by-zero risk (all divisors are literals).
- **Called by**: `training/retrain_coil_final.py:110` (a training script). Imported but **never
  called** in `sim_engine.py`.
- **VERDICT**: CITE, and mark as training-only. It is not the deployed sensing model and must not be
  described as such in any paper figure.

### `PPO_VERSION` (line 130) and `_os_mod` (line 129)
- **Purpose**: environment switch (`ANLS_PPO`) selecting the legacy 9D v3 network or the legacy 8D v2
  network.
- **Signature**: `str`, default `'v3'`.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: The default `'v3'` routes `load_coil_ppo()` to `ppo_v3_best.pth`, which I MEASURED
  to be the near-degenerate checkpoint (entropy 98.6% of uniform, argmax always SPEED_UP). So the
  legacy path silently ships the known-bad policy. Also `import os as _os_mod` duplicates the
  module-level `import os` on line 40.
- **Called by**: `load_coil_ppo` (line 159), `ppo_continuous_control` (line 231).
- **VERDICT**: FIX. Mark `ANLS_PPO=v3` as selecting a degenerate checkpoint, or default the legacy
  switch to a value that makes the degeneracy explicit. A reader flipping this env var today gets a
  policy that is statistically a coin flip and will not know it.

### `_EMF_PHASE_MIN` (133), `_EMF_PHASE_MAX` (134)
- **Purpose**: cached normalisation endpoints for the back-EMF phase lag.
- **Signature**: radians (lazily filled, `None` until first `_emf_phase_norm` call).
- **Math / physics**: endpoints are `phase_lag(4250 Pa)` (healthy, stiffness 5000) and
  `phase_lag(7750 Pa)` (tumor, stiffness 12000), matching `sim_engine.py:1218-1219` and
  `training/train_ppo_v3_real.py:89-90` exactly. I verified the arithmetic:
  `2000 + 0.5*max(5000-500,0) = 4250` and `2000 + 0.5*max(12000-500,0) = 7750`.
- **Citation status**: **CITED-BUT-UNVERIFIED**. `emf_environment.py:14` cites
  Fischer and Ghosh 2011, Nano Letters 11:1529 for the EMF model as a whole. I did not obtain that
  paper, so I cannot confirm that `phi = arcsin(tau_resist/tau_mag)` with
  `tau_resist = E_wall * k` is the form used there, nor that the 15.9-to-30 degree span is theirs.
  Separately, `_torque_coupling = 0.5*tau_mag/7750` in `emf_environment.py:31` is described in-code
  as "calibrated" so that the span lands on 15.9-to-30 degrees. **A constant chosen to produce a
  desired output range is a fit, not a derivation**, and it needs to be labelled as such.
  The stiffness-to-`E_wall` map `2000 + 0.5*(E-500)` is **UNCITED** everywhere it appears (here,
  `sim_engine.py:1287`, `train_ppo_v3_real.py:87`, `emf_environment.py:124`). Four copies, no source.
- **Correctness**: the guard `if _EMF_PHASE_MIN is None` sets both together, so there is no
  half-initialised state. `max(..., 1e-9)` on line 145 protects the division.
- **Called by**: `_emf_phase_norm`.
- **VERDICT**: CITE. Specifically: cite or derive `E_wall = 2000 + 0.5*(E_tissue - 500)`, and relabel
  `_torque_coupling` as a calibration.

### `_emf_phase_norm(stiffness)` (line 135)
- **Purpose**: map local tissue stiffness to a [0,1] tumor-proximity signal via back-EMF phase lag.
- **Signature**: `stiffness` [Pa] -> `(norm [dimensionless 0..1], phase [rad])`.
- **Math / physics**: `phi = arcsin(min(E_wall*k/tau_mag, 0.99))`, then
  `norm = clip((phi - phi_min)/(phi_max - phi_min), 0, 1)`. Matches
  `training/train_ppo_v3.py:67-73` and `train_ppo_v3_real.py:86-90`. This is a phase-lag model of a
  torque-driven rotor against an elastic load; it is the standard step-out / phase-lag relation for a
  magnetically driven swimmer, and the implementation is internally consistent with the training env.
- **Citation status**: CITED-BUT-UNVERIFIED (same Fischer and Ghosh 2011 reference; formula not
  checked against the source).
- **Correctness**:
  (a) **Constructs a fresh `EMFSensor()` on every call** (line 144) inside what is nominally a 2 Hz
  control loop. `EMFSensor` is stateless so this is not a correctness bug, only waste.
  (b) The `min(ratio, 0.99)` clamp inside `phase_lag` silently saturates at 81.9 degrees rather than
  raising. For the production stiffness range the ratio is far below 1, so it never fires, but it is
  a silent saturation nonetheless.
  (c) Division protected by `max(..., 1e-9)`.
- **Called by**: `ppo_continuous_control` (line 233) only, i.e. the legacy path.
- **VERDICT**: KEEP, with the citation caveat above. Hoist the `EMFSensor()` construction.

### `load_coil_ppo()` (line 149), and the nested `PPONetV3` (161) / `PPONet` (186)
- **Purpose**: load the legacy 2 Hz coil controller (9D v3 or 8D v2), self-contained so deployment
  does not import training code.
- **Signature**: `() -> Optional[nn.Module]`. Networks: `R^9 -> (softmax R^3, R^1)` and
  `R^8 -> (softmax R^3, R^1)`. All inputs dimensionless.
- **Math / physics**: standard actor-critic MLP, `Linear(9,128) - Tanh - Linear(128,64) - Tanh`,
  then separate linear actor (3 logits, softmax) and critic (scalar). Architecture is byte-identical
  to `training/train_ppo_v3.py:107-120`, which I checked line by line. This is the PPO architecture
  family of Schulman et al. 2017.
- **Citation status**: CITED for the algorithm family only in `ai_models.py:103`
  (Schulman et al. 2017). The **hidden widths 128 and 64 are UNCITED** and are not the subject of any
  sweep I could find in the repo.
- **Correctness**:
  (a) Relative paths `'ppo_v3_best.pth'` / `'ppo_v2_best.pth'` (lines 174, 200) are resolved against
  the **current working directory**, unlike `load_ppo` and `v3real_action` which correctly use
  `os.path.dirname(__file__)`. Running the sim from any other directory silently falls back to the
  heuristic. That is exactly the kind of silent fallback the project bans.
  (b) `except Exception` then `_coil_model = None` then `ppo_continuous_control` returns `0.0`
  steering. A missing-weights condition therefore degrades to "no control" with only an info-level
  print.
  (c) The default `v3` branch loads the MEASURED-degenerate checkpoint (section 0.2).
- **Called by**: `ppo_continuous_control` (line 215).
- **VERDICT**: FIX. Use `__file__`-relative paths, and make a load failure raise, matching the
  (correct) behaviour of `v3real_action`. Then CITE the layer widths or state them as arbitrary.

### `ppo_continuous_control(bot, stiffness, t, config, cap_positions, tumor, rng)` (line 210)
- **Purpose**: legacy per-bot 2 Hz control. Returns a lateral steering bias and mutates the bot's
  commanded gradient/frequency.
- **Signature**: `bot` (mutated), `stiffness` [Pa], `t` [s], `config`, `cap_positions` [list of m],
  `tumor` (**unused**), `rng` (**unused**) -> `steer_bias` [dimensionless, 0 or 1].
- **Math / physics**: no physics of its own. It assembles the 9D (or 8D) observation and applies:
  `MAINTAIN` = no-op; `PUSH_WALL` = `steer_bias = 1.0` and `gradient += 0.1` capped at 1.0;
  `SPEED_UP` = `frequency += 2` capped at 50 Hz. The caller converts `steer_bias` to a force via
  `steer_force = _steer * F_GRAD_0` and then `bot.r += steer_force*DT/GAMMA_0`
  (`sim_engine.py:385-388`), which is an **overdamped Stokes drift** `v = F/gamma`. That is the
  correct low-Reynolds form, but the increments `+0.1` per step on gradient and `+2 Hz` per step on
  frequency are pure ratchets with no relaxation, so under repeated PUSH_WALL/SPEED_UP the commanded
  gradient and frequency saturate at their caps within 5 and 13 control steps respectively and never
  come back down. There is no physical model for how a coil command decays.
- **Citation status**: **UNCITED** for `ARTERY_LEN = 0.242` m (line 219), `R_ART = 1.25e-3` m
  (line 220), the `0.02` m cap-distance normaliser, the `5e-3` m/s velocity normaliser, the `10.0`
  cap-entry normaliser, `0.1` gradient step, `2` Hz frequency step, `50` Hz frequency cap,
  `95e-6` m/s default velocity, `0.5` s derivative window, `0.5` derivative scale.
- **Correctness**:
  (a) **`R_ART = 1.25e-3` m contradicts the project's own measured geometry.** I MEASURED
  `centerline_blender_FULL.csv`: mean radius **1.3316e-3 m**, max **1.8371e-3 m**.
  `constants.ARTERY_RADIUS = 1.332e-3` is the geometric radius; `ARTERY_RADIUS_EFF = 1.252e-3` is the
  *flow-effective* (r^-4-weighted Hagen-Poiseuille) radius. Line 220 uses the flow-effective value as
  a **geometric wall-proximity normaliser**. Those are different quantities.
  (b) Following from (a), state dims 3/4 (`at_wall = bot.r / R_ART`) are **not clipped** and can
  reach 1.837/1.25 = **1.47**, i.e. 47% outside the [0,1] range the network was trained on. Every
  other dimension is clipped; this one is not.
  (c) **`ARTERY_LEN = 0.242` is short.** I MEASURED the centerline's maximum arc length as
  **0.250457 m**. `constants.ARTERY_LENGTH = 0.242` carries the same value with the comment "242 mm
  arc-length along the curved centerline", which the data contradicts by 3.4%. Effect here is that
  `s_norm` saturates at 1.0 for the last 8.5 mm.
  (d) `nearest_cap` (line 225) is computed and never used. `tumor` and `rng` parameters are never
  used. `value` is read from the critic and stored but never consumed.
  (e) The v2 branch hardcodes `is_tumor_cap = 0.0` at line 256 with the comment "runtime unknown",
  which means at deployment that input is permanently off-distribution relative to training.
  (f) The returned `steer_bias` is **discarded in production**. `sim_engine.py:385` applies it only
  when `config.guidance == 'ppo'`. MEASURED via grep: **nothing anywhere in the repository ever sets
  `guidance='ppo'`**; the documented values are `'none'`, `'evidence'`, `'ai'`
  (`sim_engine.py:129, 391-397`). So the entire steering output of this function is dead code at
  runtime. Its only surviving effect is the mutation of `bot.gradient` / `bot.frequency`, which are
  read solely by `ppo_decide_entry`.
- **Called by**: `sim_engine.py:381-384`, inside the hero-bot loop, when `config.use_ai` is true.
- **VERDICT**: FIX. At minimum: clip dim 3/4, replace `R_ART`/`ARTERY_LEN` with the measured
  `constants` values (and reconcile `ARTERY_LENGTH` with the CSV), and mark the `guidance == 'ppo'`
  branch as unreachable so nobody believes the steering is active.

### `_v3real_model` (283), `_v3real_loaded` (284)
- **Purpose**: cache for the production policy.
- **Signature**: `Optional[nn.Module]`, `bool`.
- **Correctness**: `_v3real_loaded = True` is set before the load, but because the failure path
  *raises* rather than returning `None`, there is no cached-failure hazard. Correct.
- **Called by**: `v3real_action`.
- **VERDICT**: KEEP.

### `v3real_action(state9)` (line 286), and the nested `_NetV3Real` (294)
- **Purpose**: **the production controller.** Convert one aggregate 9D swarm observation into a
  single global coil command.
- **Signature**: `state9` (sequence of 9 floats, all dimensionless, nominally in [0,1]) ->
  `int` in {0 = MAINTAIN, 1 = PUSH_WALL, 2 = SPEED_UP}.
  Semantics of the 9 inputs, per `training/train_ppo_v3_real.py:29-38`:
  0 `s_norm` = arc length / 0.242 m; 1 `emf_phase` normalised over the healthy-to-tumor phase span;
  2 `emf_deriv` = d(phase)/dt scaled and offset by 0.5; 3 `evidence` = leaky-integrator belief;
  4 `wall_prox` = r/R; 5 `dist_to_cap` = distance / 0.02 m; 6 `v_norm` = v / 5e-3 m/s;
  7 `time_left` = fraction; 8 `entries` = count/10.
- **Math / physics**: same actor-critic MLP as above, `argmax` of the softmax (deterministic/greedy,
  correctly matching the `greedy=True` evaluation used to select the checkpoint at
  `train_ppo_v3_real.py:363-368`). Architecture verified byte-identical to
  `training/train_ppo_v3_real.py:129-140`.
- **Citation status**: CITED for PPO itself (Schulman et al. 2017, named in `ai_models.py:103`).
  The 128/64 widths, the 3-action discretisation, and the specific coil settings the actions map to
  (`gradient` 0.5/1.0/0.2 and `freq` 25/25/35 Hz, applied at `sim_engine.py:1317-1320`) are
  **UNCITED**.
- **Correctness**:
  (a) **This is the one function in the file that gets error handling right**: missing weights raise
  `FileNotFoundError` (lines 305-307) instead of silently degrading, and the path is `__file__`
  relative. That is the correct pattern and the rest of the module should copy it.
  (b) **No input validation.** `state9` is not length-checked, range-checked or clipped. The caller
  clips each element, but nothing in this function enforces the contract.
  (c) **Mean-field substitution is unjustified.** The training environment
  (`train_ppo_v3_real.run_episode`) simulates **exactly one bot**. Deployment feeds the **arithmetic
  mean over the whole swarm** of each quantity (`sim_engine.py:1311-1321`). For a nonlinear policy,
  `pi(E[x]) != E[pi(x)]`; a swarm split half-in-tumor and half-in-healthy tissue presents the same
  mean phase as a swarm uniformly in mid-stiffness tissue. This is the largest untested modelling
  assumption in the controller and it is not documented anywhere.
  (d) **Dim-6 train/deploy mismatch**, quantified in section 0.5: deployment omits the parabolic
  `(1 - rf^2)` factor and the `v_prop` term, pinning the input near 0.93 and suppressing PUSH_WALL by
  about 23% relative.
  (e) **Dim-3 noise mismatch.** In training, `evidence` integrates the **noisy** measured phase
  (`EMF_NOISE = 0.05` rad). In deployment (`sim_engine.py:1287-1290`), the per-bot `phase_norm_bot`
  is computed from `arcsin` of the **true** local stiffness with **no measurement noise added**, and
  only the separate aggregate signal `_pm` gets noise. So the deployed `evidence` input is cleaner
  than anything the policy saw in training, which is an optimistic bias.
  (f) `import torch, torch.nn as nn, os as _os` inside the function on every call.
  (g) MAINTAIN is unreachable in practice (section 0.3), so the deployed action space is 2, not 3.
- **Called by**: `sim_engine.py:1296, 1316`, in `run_swarm_fast`, when `config.use_ai` is true.
- **VERDICT**: FIX. Add a length/range assertion on `state9`; fix the dim-6 formula in the caller to
  match training; document the mean-field assumption and the dim-3 noise asymmetry as explicit
  modelling caveats; and correct the module docstring per section 0.1.

### `ppo_decide_entry(bot, stiffness, velocity, cap_proximity, n_nearby, time_remaining, rng)` (line 318)
- **Purpose**: legacy per-branch entry decision derived from the bot's commanded coil state.
- **Signature**: `bot` (reads `gradient` [0..1], `frequency` [Hz], `evidence` [0..1]);
  `stiffness` [Pa] **unused**, `velocity` [m/s] **unused**, `cap_proximity` [m] **unused**,
  `n_nearby` [count] **unused**, `time_remaining` [s] **unused**; `rng` -> `bool`.
- **Math / physics**:
  `p_entry = 0.03 * (1 + 3*gradient) * (frequency/25)`, then `p_entry *= 0.1` if `evidence < 0.15`,
  then `enter = rand() < min(0.7, p_entry)`.
  This is **not** a physical model. It is not Murray's law, not a flow-split fraction, not a
  streamline-capture probability. Compare the physics-only branch in the same caller
  (`sim_engine.py:459-467`), which does use a flow fraction. MEASURED validation of the arithmetic:
  with `gradient=0.5, frequency=25, evidence=0.5` the analytic value is 0.075 and 100,000 draws gave
  **0.07574**; with `evidence=0.05` the analytic value is 0.0075 and draws gave **0.00761**. The code
  computes what it says it computes; the issue is that what it says has no physical basis.
- **Citation status**: **UNCITED**. Every number: base rate `0.03`, gradient gain `3.0`, reference
  frequency `25.0` Hz, evidence cut-off `0.15`, suppression factor `0.1`, ceiling `0.7`.
- **Correctness**:
  (a) Five of the seven parameters are ignored, including `stiffness` and `cap_proximity`, which are
  the two quantities that ought to drive an entry decision. The signature advertises a
  physically-informed decision that the body does not make.
  (b) The evidence cut-off `0.15` is inconsistent with `constants.EVIDENCE_THRESHOLD = 0.35`, which
  is the threshold used everywhere else in the project. Two different evidence gates coexist.
  (c) Because `ppo_continuous_control` ratchets `gradient` to 1.0 and `frequency` to 50 Hz and never
  lowers them, the steady-state entry probability under sustained AI control is
  `min(0.7, 0.03*4*2) = 0.24`, eight times the un-driven `0.03`. That 8x is set entirely by uncited
  constants.
- **Called by**: `sim_engine.py:452`, only when `config.guidance == 'ai'` and `config.use_ai`.
  Not on the `run_swarm_fast` production path.
- **VERDICT**: CITE or QUARANTINE. As written it is a tuning knob dressed as a decision model. If it
  stays, mark it explicitly as a phenomenological placeholder and drop the unused parameters from the
  signature so no reader believes stiffness or proximity enter the decision.

---

## 2. `ai_models.py`

### `TORCH_AVAILABLE` (lines 26-32)
- **Purpose**: guard so the module imports on machines without PyTorch.
- **Signature**: `bool`.
- **Citation status**: N-A.
- **Correctness**: works as intended here, but it is **inconsistent with `ppo_integration.py:39`,
  which imports `torch` unconditionally at module scope**. Since `sim_engine.py:88` imports
  `ppo_integration` at module scope, the whole simulator hard-fails without PyTorch even when
  `use_ai=False`. The guard in this file buys nothing.
- **Called by**: the `if TORCH_AVAILABLE:` block at line 41 and `ModelLoader._load` line 203.
- **VERDICT**: KEEP, but note the guard is defeated by `ppo_integration`.

### Imported constants `CNN_CLASSES, BC_ACTIONS, PPO_STATE_DIM, PPO_HIDDEN` (line 34)
- **Purpose**: architecture hyperparameters, defined in `constants.py:233-236`.
- **Signature**: `4`, `4`, `12`, `[128, 64]`, all dimensionless.
- **Citation status**: **UNCITED**. No sweep, no reference. `PPO_HIDDEN = [128, 64]` is the same
  width pair used by every network in the project without justification.
- **Correctness**: `PPOAgent` defaults `n_actions=BC_ACTIONS` (line 106), i.e. the **behavioural
  cloning** action count is reused as the **PPO** action count. Numerically both are 4, so nothing
  breaks today, but the two action spaces are conceptually distinct and coupling them means changing
  the BC head silently changes the PPO head.
- **VERDICT**: FIX (decouple `BC_ACTIONS` from the PPO head) and CITE the widths.

### `class TissueCNN` (line 42)
- **Purpose**: classify local tissue type from 8 back-EMF-derived features.
- **Signature**: `forward: Tensor[N,8] -> Tensor[N,4]` (raw logits, no softmax). Inputs are described
  in the docstring as stiffness, phase lag, amplitude, frequency, flow velocity, evidence, distance,
  time; **no units are documented for any of them and no normalisation is specified**.
- **Math / physics**: none. MLP `8 -> 128 -> 64 -> 32 -> 4` with BatchNorm1d and Dropout(0.2/0.2/0.1).
  MEASURED parameter count: **12,068**.
- **Citation status**: N-A for architecture. **UNCITED** for the claimed "100% training accuracy".
- **Correctness**:
  (a) **Docstring contradicts the code.** Line 50 says "Architecture: 8 - 32 - 16 - 4 (simple MLP)".
  The code is 8-128-64-32-4 with BatchNorm and Dropout. Anyone reproducing from the docstring builds
  the wrong network.
  (b) `BatchNorm1d` means a forward pass with batch size 1 **raises** in training mode. It works in
  inference mode (running statistics), and `ModelLoader._load` does switch the model to inference
  mode, so the deployed path is safe. Any caller who forgets that switch gets a crash on
  single-sample inference.
  (c) "100% training accuracy (small dataset caveat)" with no held-out number is not a performance
  claim that can go in a paper.
  (d) MEASURED: this class **does** correctly load `tissue_cnn_v27m.pth` (final layer shape [4,32]).
- **Called by**: `ModelLoader.get_cnn` (line 232) and `training/train_ppo_real_coil.py:118-119`.
- **VERDICT**: FIX the docstring architecture line; CITE or drop the accuracy claim.

### `class BehavioralCloning` (line 66)
- **Purpose**: imitation-learning navigator over the same 8 features.
- **Signature**: `Tensor[N,8] -> Tensor[N,4]` logits over
  {continue, enter_cap, increase_freq, decrease_freq}.
- **Math / physics**: none. MLP `8 -> 128 -> 64 -> 4`, ReLU, Dropout(0.2). MEASURED parameters:
  **9,668**.
- **Citation status**: **UNCITED**. Behavioural cloning as a method has a standard reference
  (Pomerleau 1988 / Ross and Bagnell) and none is given. The "90.7% held-out accuracy" figure has no
  pointer to a log or a split definition.
- **Correctness**: MEASURED to load `policy_bc.pth` successfully. The docstring says the demos come
  "from successful trials" without defining the success criterion, which matters because a BC
  policy inherits its expert's biases.
- **Called by**: `ModelLoader.get_bc` (line 243) only. `ModelLoader` itself has **no callers**
  (MEASURED via grep), so this class is unreachable from any production path.
- **VERDICT**: QUARANTINE (unused) and CITE.

### `class PPOAgent` (line 88), `PPOAgent.forward` (117), `PPOAgent.act` (123)
- **Purpose**: the 12D/4-action legacy navigation agent.
- **Signature**: `forward: Tensor[N,12] -> (softmax probs Tensor[N,4], value Tensor[N,1])`.
  `act(state_tensor) -> (action int, probs np.ndarray[4], value float)`.
  The 12 inputs are listed in the docstring; **none carry units** and their normalisations are
  defined nowhere in this file.
- **Math / physics**: standard actor-critic. Shared trunk `12 -> 128 -> 64` with ReLU, actor head to 4
  logits with softmax, critic head to a scalar. MEASURED parameters: **10,245**. MEASURED: correctly
  loads both `ppo_bc_pretrained.pth` and `ppo_nav_best.pth`.
- **Citation status**: **CITED** at line 103: Schulman et al. 2017, "Proximal Policy Optimization
  Algorithms". The architecture is a conventional PPO actor-critic and is consistent with that
  paper's framing. Note the paper specifies the *algorithm*, not this network shape; the widths
  remain uncited.
- **Correctness**:
  (a) `act()` uses `torch.multinomial`, which draws from the **global torch RNG**. It does not accept
  a seed or an RNG. Any use of `act()` would make a run non-reproducible even with the sim's own seed
  fixed, which would break the project's single-thread reproducibility discipline. MEASURED: `act()`
  has **no callers**, so this is latent rather than active.
  (b) "Performance: peak reward 794.7, kills improved 22 to 42" (line 101) is an **UNCITED** claim
  with no pointer to a training log; reward units are arbitrary and the 22-to-42 comparison has no
  stated baseline.
  (c) `n_actions=BC_ACTIONS` default, see the constants entry above.
- **Called by**: `ppo_integration.load_ppo` (line 55), `training/train_ppo.py:8`,
  `training/train_ppo_3d.py:55`, `ModelLoader.get_ppo` (line 253). None of these is on the production
  path.
- **VERDICT**: KEEP the class (training scripts use it). FIX `act()` to take an explicit generator, or
  mark it as unused-and-non-reproducible. CITE or drop the reward numbers.

### `class ConvBlock` (line 131)
- **Purpose**: the standard U-Net double-convolution block.
- **Signature**: `Tensor[N,in_ch,H,W] -> Tensor[N,out_ch,H,W]`.
- **Math / physics**: `Conv3x3 - BN - ReLU - Conv3x3 - BN - ReLU`, `padding=1` so spatial size is
  preserved. This matches the Ronneberger et al. 2015 U-Net block except that the original uses
  unpadded (valid) convolutions and no batch norm; the padded plus BN variant is the common modern
  form.
- **Citation status**: **UNCITED**. No reference anywhere in the file to Ronneberger et al. 2015.
- **Correctness**: no bug.
- **Called by**: `UNet.__init__` only.
- **VERDICT**: CITE.

### `class UNet` (line 145)
- **Purpose**: ultrasound segmentation, 7-class.
- **Signature**: `Tensor[N,1,256,256] -> Tensor[N,7,256,256]` logits.
- **Math / physics**: textbook 4-level U-Net, channels 64/128/256/512, bottleneck 1024,
  `ConvTranspose2d` up-path with skip concatenation. MEASURED parameter count: **31,042,759**, which
  matches the module docstring's "31M params".
- **Citation status**: **UNCITED** (Ronneberger, Fischer, Brox 2015, MICCAI). The "99.1% val acc"
  claim at line 10 has no source, and per-pixel accuracy on a 7-class segmentation with a dominant
  background class is a near-meaningless metric; Dice or IoU per class is what a paper needs.
- **Correctness**: **BROKEN as a loader target. MEASURED:** loading
  `~/Downloads/ANLS_Mechanical_Lysis/models/unet_7k_best.pth` into a fresh `UNet` fails with
  `Missing key(s) in state_dict: "enc1.conv.0.weight", ...`. The saved checkpoint uses a different
  layer naming than this class. `get_unet()`'s own docstring (lines 261-263) admits this may happen;
  I confirmed that it does. So this class can never be populated with the trained weights that exist
  on disk.
- **Called by**: `ModelLoader.get_unet` (line 270) only, which itself has no callers.
- **VERDICT**: QUARANTINE (mark as architecture-mismatched with the shipped checkpoint) and CITE.

### `class ModelLoader` / `__init__` (line 191)
- **Purpose**: lazy, cached loader for the four legacy models.
- **Signature**: `project_dir: str = "~/Downloads/ANLS_Mechanical_Lysis"`.
- **Citation status**: N-A.
- **Correctness**: **The default `project_dir` points at a different project directory entirely**, not
  at this repository. MEASURED: that directory does exist on this machine and contains
  `ppo_nav_best.pth`, `tissue_cnn_v27m.pth`, `models/unet_7k_best.pth`, `models/policy_bc.pth`. So a
  default-constructed `ModelLoader` silently reaches outside the repo, which makes any result it
  produces non-reproducible from a clean checkout.
- **Called by**: **nothing. MEASURED via grep across all `*.py`: `ModelLoader` appears only inside
  `ai_models.py`.**
- **VERDICT**: QUARANTINE. Mark the whole class as unused, and mark the cross-project default path as
  a reproducibility hazard.

### `ModelLoader._load` (line 198)
- **Purpose**: instantiate a model class, load weights, cache.
- **Signature**: `(model_class, path: Path, key: str, **kwargs) -> Optional[nn.Module]`.
- **Correctness**:
  (a) `except Exception` then print then `return None` (lines 220-222). A shape mismatch, a corrupt
  file and a permissions error are all indistinguishable to the caller. This is the silent-fallback
  pattern the project bans.
  (b) The cache is keyed on `key` (`"CNN"`, `"PPO"`, ...), **not on `path`**, so two different files
  requested under the same key would return the first one loaded.
  (c) Failures are not cached, so a failing load re-reads from disk on every call.
  (d) `weights_only=True` is used, which is the safe deserialisation setting. Good.
- **Called by**: the four `get_*` methods.
- **VERDICT**: FIX (raise instead of returning `None`; key the cache on the resolved path).

### `ModelLoader.get_cnn` (224) / `get_bc` (236) / `get_ppo` (247) / `get_unet` (257)
- **Purpose**: resolve a model file from a hardcoded list of candidate sub-paths and load it.
- **Signature**: `() -> Optional[nn.Module]`.
- **Citation status**: N-A.
- **Correctness**: **The filename lists are stale. MEASURED with the default `project_dir`:**
  - `get_cnn()` searches `tissue_cnn_3class.pth`, `chrono_batch_2k/tissue_cnn_3class.pth`,
    `models/tissue_cnn.pth`. **None exists.** Returns `None` and prints "CNN model file not found",
    even though `tissue_cnn_v27m.pth` sits in that same directory and I MEASURED that `TissueCNN`
    loads it cleanly. A working model is unreachable because of a filename list.
  - `get_unet()` searches `data/frames/unet_best.pth`, `unet_best.pth`, `models/unet_best.pth`.
    **None exists**; the actual file is `models/unet_7k_best.pth`, and even that would fail on the key
    mismatch documented above.
  - `get_bc()` returns `None` under the default dir (no `policy_bc.pth` at the top level) but would
    succeed under `models/`, which is not in its search list.
  - `get_ppo()` succeeds (`ppo_nav_best.pth` is present and MEASURED-compatible with `PPOAgent`).
  - There is also a naming inconsistency: the search list asks for a **3-class** CNN file while
    `TissueCNN` is built with `n_classes=CNN_CLASSES=4`. Had `tissue_cnn_3class.pth` existed, the load
    would have failed on shape and been swallowed by `_load`'s broad except.
- **Called by**: nothing.
- **VERDICT**: QUARANTINE all four, and mark the stale filename lists so nobody concludes the models
  are missing when they are merely misnamed.

### `ModelLoader.status` (line 274)
- **Purpose**: report availability without loading.
- **Signature**: `() -> Dict[str, bool]`.
- **Correctness**: **Its pattern lists disagree with the `get_*` methods'.** `status` omits
  `models/tissue_cnn.pth` and `models/ppo_nav_best.pth`, and includes `chrono_batch_2k/...` paths
  that no longer exist. MEASURED against the default dir it returns
  `{'CNN': False, 'BC': False, 'PPO': True, 'UNet': False}` while a `models/` subdirectory holds
  loadable BC and CNN weights. So `status()` under-reports availability. Two separate hardcoded path
  lists for the same question is a maintenance defect regardless.
- **Called by**: nothing.
- **VERDICT**: QUARANTINE / FIX (single shared path table).

---

## Summary

### Counts

- Entries audited: **35** (11 functions plus 4 nested network classes in `ppo_integration.py`;
  6 classes plus 8 methods in `ai_models.py`; 8 module-level constant/global groups).
- KEEP: 5
- FIX: 12
- QUARANTINE (unused, mark it): 11
- CITE (needs a source before publication): 7
- Several entries carry two verdicts; the primary verdict is what is counted.

### Verified-good, so it is on the record

- `v3real_action` raises `FileNotFoundError` on missing weights instead of silently degrading, and
  resolves the path relative to `__file__`. This is the correct pattern and the rest of the module
  should be brought up to it.
- The production `_NetV3Real` architecture is byte-identical to `training/train_ppo_v3_real.PPONet`.
- The EMF normalisation endpoints in `ppo_integration._emf_phase_norm`, `sim_engine.py:1218-1219` and
  `train_ppo_v3_real.py:89-90` all evaluate to the same two numbers. I checked the arithmetic.
- The sanity benchmark reproduces `CLAUDE.md` exactly: **1389c / 18h / 98.72%**.
- `weights_only=True` is used on every `torch.load` in both files.

### Top defects, most serious first

1. **`ppo_integration.py:8-13` misattributes the degeneracy to the production policy.** MEASURED:
   `[0.32, 0.28, 0.40]` is `ppo_v3_best.pth` (legacy), whose entropy is 1.0833 of a maximum 1.0986,
   i.e. 98.6% of a uniform random policy. The production `ppo_v3_real_best.pth` has entropy 0.370 and
   genuinely switches action on the EMF inputs. **Why it matters**: a paper written from this
   docstring would understate the controller, and a reader who checks would then distrust everything
   else in the file. The stale "-3% kills, +0.6 pp selectivity" numbers must be replaced with the
   measured ablation table in section 0.4.
2. **`ppo_integration.py:286` plus `sim_engine.py:1311-1321`: the policy is trained on single-bot
   states and deployed on swarm means.** `train_ppo_v3_real.run_episode` simulates one bot. For a
   nonlinear policy `pi(E[x]) != E[pi(x)]`, and a bimodal swarm is indistinguishable from a uniform
   one under the mean. **Why it matters**: this is the central unvalidated assumption behind the
   "global coil controller" claim and it is documented nowhere.
3. **`sim_engine.py:1319` (state dim 6) does not match `train_ppo_v3_real.py:177-188`.** Deployment
   omits both the parabolic `(1 - rf^2)` factor and the `v_prop` term, pinning `v_norm` at a MEASURED
   mean of 0.933. MEASURED counterfactual on the 240 real control states: correcting it moves
   PUSH_WALL from 30 to 39 of 240 steps, and zeroing it moves it to 77. **Why it matters**: a units
   and formula inconsistency, not the learned policy, is setting roughly a quarter of the
   controller's wall-push decisions.
4. **`ppo_integration.py:67-77` `load_real_ppo` is dead on arrival.** MEASURED: raises
   `NameError: name 'RealPPO' is not defined`, and the failing line is outside its own `try`.
   **Why it matters**: it is presented as a working loader for a "23-dim RealPPO" model that does not
   exist in this module.
5. **`ppo_integration.py:220` `R_ART = 1.25e-3` is the flow-effective radius used as a geometric
   normaliser, and dims 3/4 are not clipped.** MEASURED centerline: mean radius 1.3316e-3 m, max
   1.8371e-3 m, so `at_wall = bot.r / R_ART` can reach **1.47**, far outside the [0,1] training range.
   Every other input in the same tensor is clipped. Related: `ARTERY_LEN = 0.242` versus a MEASURED
   centerline arc length of **0.250457 m** (3.4% short), which also contradicts the comment on
   `constants.ARTERY_LENGTH`.
6. **`ppo_integration.py:318` `ppo_decide_entry` is a tuning knob presented as a decision model.**
   Five of seven parameters, including `stiffness` and `cap_proximity`, are ignored. Its evidence
   cut-off of 0.15 contradicts `constants.EVIDENCE_THRESHOLD = 0.35`. Under sustained AI control the
   ratcheted gradient and frequency drive the entry probability from 0.03 to 0.24, an 8x change set
   entirely by uncited constants.
7. **Silent-fallback loaders violate the project's own no-silent-failure rule.**
   `ppo_integration.py:62-64` and `149-208` (relative paths resolved against the CWD, plus
   `except Exception` returning `None`) and `ai_models.py:220-222`. A run started from the wrong
   directory loses the coil policy and reports only an info-level line.
8. **`ai_models.py` loaders cannot find their own weights.** MEASURED: `get_cnn()` and `get_unet()`
   both return `None` under the default `project_dir` while loadable weights sit in that directory
   under different names, and `UNet` cannot load `models/unet_7k_best.pth` at all (state-dict key
   mismatch). `status()` uses a third, different path list and under-reports availability.
9. **`ai_models.py:50` docstring says the CNN is `8 - 32 - 16 - 4`; the code is
   `8 - 128 - 64 - 32 - 4` with BatchNorm and Dropout.** MEASURED parameter count 12,068. Anyone
   reproducing from the docstring builds a different model.
10. **The `use_ai=False` ablation does not test the policy.** With AI off the gradient never exceeds
    0.5, so `r_eq = 0.75R` never reaches the `0.90R` entry gate and no bot can enter any capillary.
    MEASURED: 0c/0h. The policy-vs-constant ablation (section 0.4) is the one to quote, and on
    selectivity a constant PUSH_WALL is better (99.32% vs 98.72%). The policy's 9.6x kill advantage is
    measured in the units `CLAUDE.md` already flags as inflated and 83.4% synthetic.
11. **MAINTAIN is unreachable.** MEASURED: 0 selections in 220,000 sampled states and 0 in the live
    120 s run. Every "3 actions" statement in the code and docs overstates the realised action space.
12. **`ANLS_PPO=v3` (the default) selects the degenerate checkpoint** in the legacy `load_coil_ppo`
    path, and `guidance == 'ppo'` at `sim_engine.py:385` is unreachable, so the entire steering output
    of `ppo_continuous_control` is discarded at runtime.

### Uncited numbers

Every one of these appears in the two files in scope with no derivation, no physical reasoning and no
literature reference. They are the weakest points of any paper built on this code.

**`ppo_integration.py`**

| line | value | what it claims to be |
|---|---|---|
| 83 | `CONTROL_DT = 0.5` s (2 Hz) | achievable coil control rate. Hardware claim, no slew-rate or inductance argument. |
| 95 | `14.1e-9` T | aggregate lock-in EMF magnitude (and it disagrees with the 14.5 nT in `emf_environment.py:41-42`). |
| 96 | `0.2` | de-phasing coefficient |
| 96, 116, 254 | `12000.0` Pa | stiffness normaliser |
| 100 | `5.0` deg | base phase lag |
| 101 | `40.0/12000` deg/Pa | phase sensitivity (linear law, contradicts the production arcsine law) |
| 107 | `2.0` | evidence-to-pseudo-distance gain |
| 110, 237 | `95e-6` m/s | default bot velocity fallback |
| 119 | `200e-6` m/s | velocity normaliser |
| 120 | `5.0` | cap-entry normaliser |
| 122 | `50.0` Hz | frequency normaliser |
| 123 | `1200.0` s | treatment-window normaliser |
| 141-143 | `2000.0`, `0.5`, `500.0` | the `E_wall = 2000 + 0.5*(E - 500)` stiffness-to-wall-modulus map. Four copies across the repo, no source for any. |
| 219 | `ARTERY_LEN = 0.242` m | contradicted by the MEASURED 0.250457 m centerline |
| 220 | `R_ART = 1.25e-3` m | flow-effective radius misused as a geometric radius (measured mean 1.3316e-3 m) |
| 235, 244, 247 | `0.5`, `0.02` m, `10.0` | derivative scale, cap-distance normaliser, entry-count normaliser |
| 237 | `5e-3` m/s | velocity normaliser (differs from line 119's 200e-6, in the same file) |
| 270, 272 | `0.1`, `2`, `50` | gradient step, frequency step, frequency cap, all monotone ratchets with no decay model |
| 326 | `0.03`, `3.0`, `25.0` | entry base rate, gradient gain, reference frequency |
| 327-329 | `0.15`, `0.1`, `0.7` | evidence cut-off (conflicts with `EVIDENCE_THRESHOLD = 0.35`), suppression factor, probability ceiling |
| 297-300 | `128`, `64` | hidden widths (all networks in both files) |
| via `sim_engine.py:1317-1320` | gradient `0.5 / 1.0 / 0.2`, freq `25 / 25 / 35` Hz | what the three actions physically command |

**`ai_models.py`**

| line | value | what it claims to be |
|---|---|---|
| 8, 71 | `90.7%` BC held-out accuracy | no log, no split definition |
| 9, 101 | `794.7` peak reward, `22 -> 42` kills | arbitrary reward units, no baseline, no log |
| 10 | `99.1%` U-Net val accuracy | per-pixel accuracy on 7 classes, not a usable segmentation metric |
| 18 | `evidence > 0.35` | described as the pipeline gate; does not match the deployed controller at all |
| 51 | `100%` CNN training accuracy | no held-out number |
| 56-58 | Dropout `0.2 / 0.2 / 0.1` | no sweep |
| 56-59 | widths `128 / 64 / 32` | no sweep; docstring claims `32 / 16` |
| 79-81 | widths `128 / 64`, Dropout `0.2` | no sweep |
| 108-115 | `PPO_HIDDEN = [128, 64]` | no sweep |
| 146-162 | U-Net channels `64/128/256/512/1024`, `n_classes=7`, `256x256` | standard, but Ronneberger et al. 2015 is never cited |
| 131-143 | padded conv plus BatchNorm variant of the U-Net block | deviates from the original valid-conv, no-BN form; deviation not documented |

**Total distinct uncited numeric constants in scope: 43** (30 in `ppo_integration.py`, 13 in
`ai_models.py`), plus 2 uncited architectural references (PPO widths, U-Net).

### What I did not verify

- I did not obtain Fischer and Ghosh 2011, Nano Letters 11:1529, so the back-EMF phase-lag formula in
  `emf_environment.py` remains CITED-BUT-UNVERIFIED. Someone must open that paper and confirm that
  `phi = arcsin(tau_resist / tau_magnetic)` with `tau_resist = E_wall * k` is the relation it gives.
- I did not obtain Schulman et al. 2017 to re-derive the PPO clipped objective; the training loop is
  outside my scope in any case.
- I did not retrain anything. The claim that the production policy is 86.9% equivalent to its own BC
  warm-start oracle is a measurement on the shipped weights, not a statement about what a retrain
  would produce.
- The ablation table in section 0.4 is a single seed (42) at 120 s and 300 bots. It should be repeated
  at the 3-seed, 1000-bot, 300 s reference configuration before any of it is quoted, and it must be
  regenerated after the kill pipeline is fixed, because at present 83.4% of interstitial visits fall
  back to a hardcoded field.
