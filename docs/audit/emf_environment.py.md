# Audit: `emf_environment.py`

**Scope**: the whole file (242 lines). This is the back-EMF sensing model that the deployment
controller depends on.
**Auditor rules applied**: verify, do not trust comments. Nothing deleted, only marked.
**Date of audit**: 2026-08-02. **Commit at audit time**: `791ea73`.
**File last modified**: 2026-06-17 (`855e04c`, "Group 4 audit (flow + sensing)").

All numeric claims below were executed, not estimated. The exact commands are reproduced in the
Verification Log at the end.

---

## What this file actually does in production

Two things live here and they have very different status.

1. **`EMFSensor.phase_lag`** is genuinely load-bearing. It defines the only sensory channel the
   deployment controller has. But `sim_engine.run_swarm_fast` does **not call the method** in the
   hot loop. It calls `phase_lag` exactly twice, at `sim_engine.py:1218-1219`, to fix the two
   normalization endpoints, and then reaches into the private attributes `_emf._torque_coupling`
   and `_emf.tau_magnetic` and reimplements `asin(min(ratio, 0.99))` inline at
   `sim_engine.py:1284-1285` and `sim_engine.py:1298`. Same for `training/train_ppo_v3_real.py`.
   So the formula exists in three places and only one of them is this file.

2. **`MicrobotGymEnv`** and the three EMF-amplitude methods (`single_bot_emf`, `aggregate_emf`,
   `emf_time_series`) are orphaned. Their only consumer, `training/train_ppo_v2_emf.py`, writes to
   `ppo_v2_best.pth`, and the file currently on disk has shape `shared.0.weight (128, 8)` and
   `actor.weight (3, 64)`, i.e. **8 inputs and 3 actions**. `MicrobotGymEnv` emits 19 inputs and 5
   actions. The weights this environment produced have been overwritten by a different trainer
   using the same filename. Nothing derived from `MicrobotGymEnv` survives in the repo.

---

## Module header

### Module docstring (lines 1-15)
- **Purpose**: state the physics of back-EMF stiffness sensing and cite its source.
- **Signature**: N-A (documentation).
- **Math / physics**: the docstring claims
  ```
  tau_resist = E_wall x A_contact x angular_displacement
  tau_magnetic = m x B = MAG_MOM * B_FIELD
  phase_lag   = arcsin(tau_resist / tau_magnetic)
  EMF_single  = MAG_MOM * omega * sin(phase_lag)
  EMF_aggregate = N_bots * EMF_single
  ```
  Line 2 of that block is correct and standard (magnetic torque on a dipole, `tau = m x B`, maximum
  `mB`). Line 3 is the standard step-out / phase-lag relation for a magnetically driven rotor,
  `tau_mag sin(phi) = tau_load`, which appears in the magnetic-helix literature (Ghosh & Fischer
  2009; Mahoney et al. 2011). **Line 1 is dimensionally wrong.** `E_wall [Pa] x A_contact [m^2] x
  angle [dimensionless]` has units of newtons, not newton-metres. A torque needs a further lever
  arm. As written the stated model cannot produce a torque.
  Line 4 is not an EMF. `m * omega * sin(phi)` has units A.m^2/s. To become a voltage it needs the
  pickup-coil geometry factor `mu0 * N_turns * A_coil / (2 pi d^3)`; to become a tesla it needs
  `mu0 / (2 pi d^3)` and no `omega`. The code already disclaims this at lines 40-42, but the
  docstring header does not.
- **Citation status**: **CITED-BUT-UNVERIFIED, and probably wrong.** "Fischer & Ghosh 2011, Nano
  Letters 11:1529" could not be resolved. The two Fischer/Ghosh papers I can identify are
  Ghosh & Fischer, *Nano Lett.* **2009**, 9, 2243-2245 (propulsion of nanostructured propellers)
  and Fischer & Ghosh, *Nanoscale* **2011**, 3, 557-563. Neither volume/page matches `11:1529`, and
  neither is a back-EMF tissue-stiffness sensing paper. Web search for a Ghosh/Fischer back-EMF
  phase-lag stiffness-sensing result returned nothing. **I could not verify this citation exists.**
  This matters because it is the *only* citation in the file, and it is attached to the equation
  block that defines the paper's entire sensing claim.
- **Correctness**: dimensional error in line 1 as above; unit mislabel in line 4.
- **Called by**: N-A.
- **VERDICT**: **FIX + CITE**. (a) Correct the `tau_resist` line to a dimensionally valid torque,
  e.g. `tau_resist = E_wall * A_contact * delta * R_lever` with each factor named and sourced, or
  state plainly that `_torque_coupling` is a single lumped calibration coefficient with units m^3
  and no derivation. (b) Resolve or replace "Nano Letters 11:1529". If no source exists for
  back-EMF stiffness sensing, say so explicitly and label the model as proposed rather than cited.

### `import` block (lines 16-21)
- **Purpose**: pull physical constants and the tissue stiffness field.
- **Correctness**: `BOT_R`, `EVIDENCE_THRESHOLD` and `V_CENTER` are imported and **never used**
  anywhere in the file (verified by grep: they appear only on lines 19-20). `EVIDENCE_THRESHOLD`
  is especially misleading, because `MicrobotGymEnv` accumulates an `evidence` variable and then
  never gates anything on it. `MAG_MOM`, `B_FIELD`, `OMEGA`, `FREQ` are used.
- **VERDICT**: **QUARANTINE the three unused names** (mark with a `# UNUSED` comment; do not
  delete, per project rule).

---

## `class EMFSensor` (line 23)

### `EMFSensor.__init__` (line 26)
- **Purpose**: precompute the maximum magnetic torque and the wall-stiffness-to-torque coupling
  that converts a tissue stiffness into a measurable phase lag.
- **Signature**: `() -> None`. Sets `self.tau_magnetic [N.m]` and `self._torque_coupling [m^3]`.
- **Math / physics**:
  - `tau_magnetic = MAG_MOM * B_FIELD`. This is the standard maximum torque on a magnetic dipole
    in a uniform field, `|tau| = |m x B| = mB sin(theta)`, at `theta = 90 deg`. **Matches the
    standard form.** Measured: `MAG_MOM = 1.2214512e-11 A.m^2`, `B_FIELD = 5e-3 T`,
    `tau_magnetic = 6.107256e-14 N.m`.
  - `_torque_coupling = 0.5 * tau_magnetic / 7750`. Measured `= 3.9401652e-18`, units m^3.
    Algebraically this makes `tau_resist / tau_magnetic = E_wall / 15500` exactly, as the comment
    on line 29 claims. Verified: at `E_wall = 7750 Pa` the ratio is exactly 0.5000 and
    `phase = 30.000 deg`; at `E_wall = 4250 Pa` the ratio is 0.2742 and `phase = 15.914 deg`.
    The comment's arithmetic is correct.
- **Citation status**: **UNCITED.** This is the single most important number in the file and it has
  no source and no derivation. It is a back-fit: one free parameter chosen so that the tumor
  produces exactly 30 degrees. Note the comment on line 28 slightly overstates the procedure. It
  says the sensor is "calibrated so phase lag spans 15.9 deg to 30 deg", but only one target was
  set (30 deg at the tumor). The 15.9 deg healthy value is a *consequence* of the linear `E_wall`
  map, not a second calibration point. There is no cited measurement anywhere saying a helical
  microbot in 12 kPa tumor ECM lags by 30 degrees.
- **Correctness**: no coding bug. But the magnitude does not survive a cross-check against the
  project's own physics. Using this repo's own constants:

  | torque term | value (N.m) | source |
  |---|---|---|
  | `tau_magnetic` | 6.107e-14 | `MAG_MOM * B_FIELD` |
  | `tau_resist` at tumor (this model) | **3.054e-14** | `7750 * _torque_coupling` |
  | viscous rotational drag at 25 Hz, RFT | 6.814e-17 | `(C_N sin^2 a + C_T cos^2 a) R^2 L * omega`, using `constants._C_N`, `_C_T`, `_HELIX_ALPHA` |
  | wall friction, `mu * F_grad * R` | 4.743e-17 | `MU_WALL(0.30) * F_GRAD_0(1.054e-10) * BOT_R(1.5e-6)` |

  The RFT viscous number 6.814e-17 N.m independently reproduces the "rotlet torque = 6.99e-17 Nm"
  figure that CLAUDE.md lists as a hard physics rule, to within 2.5 percent, so the cross-check
  machinery is sound. The modelled resisting torque is therefore **448x the viscous torque and 644x
  the friction torque** computed from this project's own cited constants. On its own the viscous
  term gives a phase lag of 0.064 deg and the friction term 0.045 deg, against the modelled 30 deg.
  I am not claiming 30 deg is impossible. I am stating that **no combination of the constants
  already in `constants.py` produces it**, and nothing in the repo explains the ~500x gap.

  Why this is not cosmetic: the production path normalizes phase between `_PHASE_MIN` and
  `_PHASE_MAX`, so a monotone rescaling of the coupling leaves the *normalized* signal unchanged.
  But `sim_engine.py:1222` adds `EMF_NOISE = 0.05 rad` of absolute measurement noise. The measured
  healthy-to-tumor phase span is **0.2458 rad (14.09 deg)**, so the noise is **20.3 percent of the
  full span**, which is workable. If the coupling were instead set by the friction estimate above,
  the span would shrink by ~644x to about 0.4 mrad while the 0.05 rad noise stayed put, and the
  signal-to-noise ratio would fall to roughly 0.008. **The entire sensing premise of the paper
  rests on this one uncited constant.**
- **Called by**: `sim_engine.py:1217` (production), `ppo_integration.py:140,144`,
  `training/train_ppo_v3_real.py:85`, `training/train_ppo_v3.py:61`,
  `training/train_ppo_real.py:14`, `emf_environment.py:92,236`.
- **VERDICT**: **CITE (blocking for the paper).** Either derive `_torque_coupling` from a stated
  contact mechanics model with real geometry (Hertz or JKR contact of the helix ridge on the
  endothelium, with a named contact area and lever arm), or find a measurement of phase lag versus
  substrate stiffness for a magnetic helix. Also add the sensitivity sweep: report kills and
  selectivity at 0.1x, 1x and 10x `_torque_coupling` so a reader can see how much of the result
  depends on it.

### `EMFSensor.phase_lag` (line 33)
- **Purpose**: convert local wall stiffness into the phase lag between the driving field and the
  bot's rotation. This is the deployment controller's only sensory input.
- **Signature**: `phase_lag(E_wall [Pa]) -> phi [rad]`.
- **Math / physics**: `phi = arcsin(min(E_wall * _torque_coupling / tau_magnetic, 0.99))`, which
  reduces exactly to `arcsin(min(E_wall / 15500, 0.99))`. This is the **synchronous-rotation
  phase-lag relation** for a magnetically driven rotor below step-out, standard form
  `tau_mag sin(phi) = tau_load`. The *structure* matches the standard model. The *load term*
  deviates: the standard load is viscous, `tau_load = xi_rot * omega`, and this implementation
  substitutes a purely elastic term `E_wall * const`.
- **Citation status**: **UNCITED** for the elastic load substitution; the `arcsin` structure is
  standard and traceable, but not to the reference given in the header.
- **Correctness**: three findings.
  1. **No frequency dependence.** `phase_lag` does not depend on `omega` or `FREQ` at all. In the
     standard model `phi = arcsin(xi_rot omega / mB)`, so phase lag is proportional to drive
     frequency at small angles. This matters directly, because the production controller
     *changes the drive frequency*: `sim_engine.py:1318` sets `_swarm_frequency = 35.0` on the
     SPEED_UP action and scales `base_speed` by `freq/25`. If phase scaled with frequency as the
     standard model says, the healthy-tissue phase at 35 Hz would be **22.57 deg**, versus
     15.91 deg at 25 Hz. That 6.7 deg frequency-induced shift is **47 percent of the entire
     14.09 deg healthy-to-tumor contrast**. In other words, in the real device the controller's own
     speed-up action would substantially corrupt the signal it navigates by, and the simulation
     cannot see that because its sensor is frequency-blind. This is the most consequential physics
     defect in the file.
  2. **Silent clamp instead of step-out.** `min(ratio, 0.99)` silently saturates instead of
     modelling loss of synchrony. Verified that this is **unreachable in production**: the clamp
     requires `E_wall > 15345 Pa`, i.e. `tissue_stiffness > 27190 Pa`, and `tumor.py:tissue_stiffness`
     is bounded above by `TUMOR_STIFFNESS = 12000 Pa`. So it is currently harmless, but it is a
     silent fallback that will hide a real physical regime if anyone raises the stiffness.
  3. **Bypassed by its own production caller.** The docstring says "PRODUCTION signal (PPO v3)".
     That is true of the *formula*, not the *method*: `sim_engine.py:1284` and `:1298` duplicate the
     arithmetic inline against the private attributes. Any future edit to `phase_lag` will silently
     fail to propagate to the benchmark. No divide-by-zero risk (`tau_magnetic` is a nonzero
     constant). Negative `E_wall` would give a negative ratio and a valid negative `arcsin`; callers
     never produce one.
- **Called by**: `sim_engine.py:1218,1219`; `ppo_integration.py:144`;
  `training/train_ppo_v3_real.py:87`; `training/train_ppo_v3.py:62,63`;
  `training/train_ppo_real.py:100`; `emf_environment.py:43,128,240`.
- **VERDICT**: **FIX.** (a) Add the frequency term, `phi = arcsin((E_wall * k + xi_rot * omega) /
  (m B))`, so the SPEED_UP action costs signal quality the way it would in hardware, then re-run the
  3-seed benchmark and report the honest change. (b) Replace the `0.99` clamp with an explicit
  step-out branch that flags loss of synchrony rather than saturating. (c) Make
  `sim_engine.run_swarm_fast` call a vectorized method on `EMFSensor` instead of reimplementing it,
  so there is one definition of the sensor.

### `EMFSensor.single_bot_emf` (line 39)
- **Purpose**: a scalar proxy for one bot's rotational EMF contribution.
- **Signature**: `single_bot_emf(E_wall [Pa]) -> [A.m^2/s]`.
- **Math / physics**: `MAG_MOM * OMEGA * sin(phi)`. This is the quadrature amplitude of the
  rotating dipole's rate of change. It is **not** the induced EMF (missing
  `mu0 N_turns A_coil / (2 pi d^3)`) and **not** a B-field (that is
  `constants.SINGLE_BOT_EMF_T = 0.724e-12 T`, computed from `B = (mu0/4pi)(2m/d^3)` at d = 15 mm and
  Wolfram-verified on 2026-05-30). Measured values: 2.4757e-10 at `E_wall = 2000`, 5.2608e-10 at
  4250 (healthy), 9.5933e-10 at 7750 (tumor).
- **Citation status**: **N-A** for the citation itself; the docstring at lines 40-42 correctly and
  honestly disclaims the quantity and points to `constants.AGGREGATE_EMF_T` for the detectability
  figure. Credit where due: that is exactly the right kind of marking.
- **Correctness**: the value is dimensionally not a tesla, yet the self-test at line 242 prints it
  with a `T` suffix (`EMF_1={emf:.2e}T`). That is a unit mislabel that will mislead anyone who runs
  the module. Downstream, `_get_state` line 150 normalizes it by `1e-6`, a divisor with no
  dimensional meaning, which produces the saturation bug documented under `_get_state`.
- **Called by**: `emf_environment.py:48,127,239`; `training/train_ppo_v3.py:64,65`;
  `training/train_ppo_real.py:100`. **No production caller.**
- **VERDICT**: **FIX the `T` label at line 242**, then **QUARANTINE** (mark the method as
  non-production; the docstring already half does this).

### `EMFSensor.aggregate_emf` (line 46)
- **Purpose**: swarm-level version of the above, with a noise model.
- **Signature**: `aggregate_emf(E_wall [Pa], n_bots [count]) -> [A.m^2/s]`.
- **Math / physics**: `single * N + eta * sqrt(N)` where `eta ~ Normal(0, 0.1 * single)`. The stated
  model (coherent signal adds as N, independent noise adds as sqrt(N), so SNR grows as sqrt(N)) is
  the **standard coherent-averaging / lock-in result and the implementation matches it**:
  `SNR = single*N / (0.1*single*sqrt(N)) = 10*sqrt(N)`, i.e. 1414 at N = 20000.
- **Citation status**: **UNCITED** for the 10 percent per-bot noise figure (line 51). No source, no
  measurement, no instrument spec.
- **Correctness**: three issues.
  1. Uses the **global** `np.random`, not `self.np_rng` or any seeded generator, so results are not
     reproducible under any seed the caller sets.
  2. `np.random.normal(0, single * 0.1)` raises `ValueError` for negative scale if `E_wall < 0`.
     No caller does that today, so this is latent only.
  3. Physically, "coherent addition" presumes all N bots see the same stiffness and rotate in
     phase. In the real artery the bolus is spread across 242 mm of healthy and tumor tissue.
     `sim_engine.py:1297` handles this correctly by taking `np.mean(stiffs)` over active bots
     before computing the phase, so this method's assumption is already superseded in production.
- **Called by**: only `emf_environment.py:241` (the `__main__` self-test). **Nothing else in the
  repo.**
- **VERDICT**: **QUARANTINE** (mark unused), and **CITE** the 0.1 noise fraction if it is ever
  revived.

### `EMFSensor.emf_time_series` (line 54)
- **Purpose**: generate a sampled EMF waveform intended as CNN input.
- **Signature**: `emf_time_series(E_wall [Pa], n_bots, duration [s], sample_rate [Hz]) ->
  (t [s], signal [A.m^2/s])`.
- **Math / physics**: `MAG_MOM * OMEGA * n_bots * sin(2 pi FREQ t + phi)`. Correct sinusoid at the
  drive frequency with the stiffness-dependent phase offset. Same amplitude-unit caveat as
  `single_bot_emf`.
- **Citation status**: **UNCITED** for the 5 percent noise fraction (line 61) and for the
  `duration=0.1 s`, `sample_rate=1000 Hz` defaults.
- **Correctness**: two real bugs.
  1. **Off-by-one sampling rate.** `np.linspace(0, duration, int(duration*sample_rate))` produces
     100 points *inclusive of both endpoints* over [0, 0.1], so the spacing is 0.1/99 = 1.0101 ms
     and the true sample rate is **990.0 Hz, not the requested 1000 Hz**. The correct form is
     `np.linspace(0, duration, n, endpoint=False)` or `np.arange(0, duration, 1/sample_rate)`. For
     a CNN trained on a nominally 1 kHz raw waveform this is a systematic 1 percent time-base
     error.
  2. `signal.max()` on an empty array raises `ValueError` if `duration * sample_rate < 1`. Latent.
  Also uses global `np.random` (unseedable), same as `aggregate_emf`.
- **Called by**: **nothing, anywhere in the repository.** Verified by repo-wide grep.
- **VERDICT**: **QUARANTINE** (mark dead), and note the 990 Hz bug in the marking so it is not
  revived silently.

---

## `class MicrobotGymEnv` (line 65)

Headline finding for the whole class: it is advertised as the EMF-sensing training environment, but
it **hands the policy ground-truth tissue stiffness in four separate state dimensions** while its
three EMF dimensions are saturated or dead. Any policy trained here learns from ground truth and
ignores EMF. Details under `_get_state`.

### `MicrobotGymEnv.__init__` (line 87)
- **Purpose**: build the 1D training track: tumor field, branch positions, branch labels.
- **Signature**: `(n_bots=20000, seed=42) -> None`.
- **Math / physics**: none beyond table lookup.
- **Citation status**: **UNCITED** throughout.
  - `TumorConfig(center_s=0.050)` (line 91): hardcoded, whereas both the deployment
    (`sim_engine`, `tumor_s_absolute=0.050`) and `train_ppo_v3_real.py:78` derive `_tumor_s` by
    projecting the real mesh tumor centre `[0.007982, -0.059003, 0.009018]` onto the centreline.
    Numerically close, but derived versus hardcoded.
  - `branch_s` (lines 95-100): 33 hardcoded arc-lengths, no comment, no source file named. The mesh
    file `arteriole_mouths_blender.csv` contains **51 mouths**, and the deployment path resolves
    **44 caps**. Neither is 33. The provenance of this list is undocumented.
  - **`branch_tumor` (line 101) contradicts the project's own tumor map.** `[True]*5 + [False]*28`
    marks {47.0, 51.7, 51.7, 51.7, 55.7} mm as tumor. `sim_engine.py:253,750,835` and CLAUDE.md
    both define the authoritative tumor gate set as
    **{47.84, 50.97, 53.08, 53.69, 66.07, 69.63, 72.52, 76.83} mm**. So this environment labels
    0.0661 m and 0.0797 m branches as **healthy** when the deployment treats 66.07, 69.63, 72.52
    and 76.83 mm as **tumor**. A policy trained here is trained to *avoid* four caps that the
    deployment wants entered. This is a training/deployment label inversion, not a rounding issue.
  - `branch_r` (lines 102-107): 33 radii, **never read anywhere in the file or the repo**.
- **Correctness**: `self.np_rng = np.random.default_rng(seed)` (line 90) is created and **never
  used**. Only `self.rng` (Python `random`) is consulted, at line 169 and line 185. The numpy noise
  in `EMFSensor` uses the global generator. So seeding is partial and the environment is not fully
  reproducible.
- **Called by**: `training/train_ppo_v2_emf.py:62`, and `emf_environment.py:216`.
- **VERDICT**: **FIX the `branch_tumor` labels** to the authoritative 8-gate set before this
  environment is ever used again; **QUARANTINE `branch_r` and `np_rng`**; **CITE** the provenance of
  `branch_s`.

### `MicrobotGymEnv.reset` (line 110)
- **Purpose**: return the environment to episode start.
- **Signature**: `() -> state [19-vector, dimensionless]`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: resets every mutable field including `emf_prev`, so no state leaks between
  episodes. **No bug found.** One note: it does not reseed `self.rng`, so successive episodes from
  one instance draw a continuing random stream. That is normal RL practice, not a defect.
- **Called by**: `training/train_ppo_v2_emf.py`, `emf_environment.py:108,217`.
- **VERDICT**: **KEEP.**

### `MicrobotGymEnv._get_state` (line 122)
- **Purpose**: build the 19-dimensional observation.
- **Signature**: `() -> np.float32[19]`, all entries dimensionless in [0, 1].
- **Math / physics**: `E_wall = 2000.0 + 0.5 * max(0, stiff - 500.0)` [Pa from Pa], then feature
  normalization. There is no named physical model here.
- **Citation status**: **UNCITED**, and this is a widely-copied uncited map. The affine relation
  `E_wall = 2000 + 0.5*(stiffness - 500)` appears verbatim in **six** places:
  `emf_environment.py:124` and `:168`, `ppo_integration.py:143,146`, `sim_engine.py:1283,1297`,
  `training/train_ppo_v3.py:38`, `training/train_ppo_v3_real.py:86`. It converts bulk tissue
  stiffness to an effective "wall stiffness" seen by the bot and has no derivation and no source.
  The 500 Pa offset is suspicious: `TumorConfig.stiffness_healthy` is **5000** Pa, and 500 Pa is the
  loose-ECM figure mentioned in `tumor.py`'s docstring and `constants.py`'s ECM_RATIO note. It looks
  like a leftover from an earlier stiffness scale.
- **Correctness**: measured, not inferred. Running the environment:
  - **`state[12]` (EMF amplitude) is permanently 1.0.** `emf_amp = single_bot_emf * 20000` ranges
    from 4.95e-6 (stiff = 500) to 1.92e-5 (stiff = 12000), and the normalizer is `1e-6`, so
    `min(amp/1e-6, 1.0)` saturates at 1.0 for every reachable stiffness. Verified across
    stiff = {500, 5000, 12000}: all 1.0. **The EMF amplitude feature carries zero information.**
  - **`state[14]` (EMF gradient) is 1.0 on the first observation then 0.0 almost everywhere.** The
    first call has `emf_prev = 0`, so the "gradient" is the full amplitude and saturates: a spurious
    spike at every reset. Then, over 5000 steps in a healthy stretch at s = 0.15, it was **0.0 for
    5000/5000 steps**. Inside the tumor stiffness ramp the maximum reached is **0.0207**, i.e. 2
    percent of range. Analytically this matches: `d(stiff)/ds = 8.75e6 Pa/m` at the steepest point
    of the sigmoid, times `ds = 1.908e-7 m/step`, propagated through `d(phi)/d(E_wall)` and the
    `1e-7` normalizer, gives 0.0207. The feature is effectively dead outside a narrow band and
    spuriously saturated at reset.
  - **`state[3]` is noiseless ground-truth stiffness.** `min(E_wall/12000, 1.0)` is a strictly
    monotone, noise-free function of `tissue_stiffness`: 0.354 at healthy, 0.646 at tumor. So are
    `state[0]` (`stiff/12000`) and `state[1]` (`stiff/20000`). `state[2]` (evidence) is an
    integrator over the same noiseless quantity. **Four of nineteen dimensions leak ground truth.**
    The class docstring calls dims 12-14 the EMF channel and the file is named the EMF environment,
    but a policy trained here has no reason to use EMF at all: dim 0 is strictly better than the
    EMF signal, being noise-free.
  - **Five dimensions are hardcoded constants**: `state[4] = 0.5` (flow), `state[5] = 0.1`
    (collision freq), `state[8] = 0.5` (wall adhesion), `state[10] = 0.5` (bot velocity),
    `state[16] = 0.0` (UNET probability placeholder). Verified at runtime.
  - **Two pairs are exact duplicates**: `state[15] == state[9]` (both `min(n_nearby/10, 1)`) and
    `state[17] == state[7]` (both `min(nearest_dist/0.005, 1)`). Verified by inspection and by the
    printed state vector.
  - Net: of 19 advertised dimensions, 5 are constants, 2 are duplicates, 1 is permanently
    saturated, 1 is dead almost everywhere, leaving **about 10 informative dimensions**, four of
    which are ground-truth stiffness.
  - **`state[13]` is the one functional EMF feature**, spanning 0.1852 (healthy) to 0.3491 (tumor)
    under the `/1.5` normalizer. It uses only 16 percent of its [0, 1] range, which is wasteful for
    a tanh network but not wrong.
  - **Side effect in an observation function**: line 130 mutates `self.emf_prev`. Calling
    `_get_state()` for inspection silently corrupts the next gradient feature. `step()` calls it
    once per step so the intended path is fine, but this is fragile.
  - Line 134 `min(dists) if dists else 1.0`: `dists` is built from the hardcoded 33-element
    `branch_s`, so the `else` branch is **unreachable**.
- **Called by**: `emf_environment.py:120,203`.
- **VERDICT**: **FIX.** Rescale `state[12]` (normalizer ~2e-5 not 1e-6) and `state[14]` (~2e-9 not
  1e-7); seed `emf_prev` from the first real reading instead of 0 to kill the reset spike; remove
  or clearly mark the ground-truth stiffness leak in dims 0/1/3 if this is to be called an
  EMF-sensing environment; mark dims 4/5/8/10/16 as placeholders in the docstring; mark 15 and 17
  as duplicates of 9 and 7. **CITE** the `2000 + 0.5*(stiff-500)` map, once, in `constants.py`,
  and have all six call sites import it rather than re-typing it.

### `MicrobotGymEnv.step` (line 159)
- **Purpose**: advance the bot, accumulate evidence, hand out reward on branch encounters.
- **Signature**: `step(action [0-4]) -> (state[19], reward [dimensionless], done [bool], info)`.
- **Math / physics**: pure kinematics, `s += speed*dt` with `speed = 95.4e-6 m/s`, `dt = 2e-3 s`,
  plus a leaky evidence integrator `evidence += (dt/0.5)*(signal - evidence)`.
- **Citation status**: **UNCITED** throughout. `speed = 95.4e-6` is a hand-copied duplicate of
  `constants.V_PROP_WALL_RFT` (which is RFT-derived and cited to Lighthill 1976 / Rodenborn 2013);
  `dt = 2e-3` duplicates `constants.DT`; the evidence time constant 0.5 s, the observation noise
  `gauss(0, 0.03)`, the 0.002 m branch capture window, and the whole reward schedule
  (`randint(15,25)`, `-5.0`, `-3.0`, `+0.5`) have no sources.
- **Correctness**: five substantive defects, all measured.
  1. **Three of the five actions are exact no-ops.** Ran 500 steps under actions 0, 2, 3, 4 from
     an identical seed and compared `(s, t, full state vector)`: action 0 == action 2 == action 3
     == action 4, byte for byte. INC_FREQ, DEC_FREQ and REVERSE_GRADIENT, which the class docstring
     advertises as the physical control levers, change nothing. Only ENTER (action 1) has an
     effect, and only at a branch. **The action space is effectively binary, not 5-way.**
  2. **The bot moves at propulsion speed only, with no blood flow.** `speed = 95.4e-6 m/s` gives
     `ds = 1.908e-7 m/step`, so traversing the 0.2505 m artery takes **2625.8 s**. The episode caps
     at `t >= 1200 s`, at which point `s = 0.11448 m`. Consequences:
     - The `s >= 0.2505` termination at line 200 is **unreachable**. Every episode ends by timeout.
     - **19 of the 33 branches are never reached in any episode** (every branch at
       s >= 0.1158 m). Only 14 are trainable.
     - The deployment moves bots *with* the blood (~3 mm/s occluded), which CLAUDE.md states as a
       hard rule ("Bot moves WITH flow"). This environment omits flow entirely, so its transit
       physics are ~33x slower than the system it is training a policy for.
  3. **Evidence integrator reads ground truth, not EMF.** Line 169:
     `signal = min(E_wall/12000, 1.0) + gauss(0, 0.03)`. That is normalized ground-truth wall
     stiffness with 3 percent noise, **not** the EMF phase. The v3 design explicitly claims the bot
     "senses only aggregate back-EMF"; this environment does not. Its evidence time constant
     (0.5 s) also disagrees with deployment (`sim_engine.py:1221`, `TAU_EV = 3.08 s`).
  4. **`healthy_kills` is never incremented.** It is set to 0 in `reset` (line 115) and appears
     nowhere else. Entering a healthy branch yields reward `-5.0` and zero recorded harm. **The
     environment has no off-target harm model at all**, so a policy trained here optimizes an
     objective with no selectivity term, while the whole paper's claim is 98.7 percent selectivity.
  5. **Kills are a magic random draw.** `kills = self.rng.randint(15, 25)` per tumor entry, with no
     connection to the membrane-tension rupture model in `interstitial.py` that produces the actual
     reported kill numbers.
  Minor: line 177 `np.argmin(dists) if dists else -1` and the `nearest >= 0` guard at line 179 are
  **unreachable branches** (`branch_s` is a non-empty literal, `argmin` is always >= 0).
  One genuine positive: `self.visited` (line 179-180) prevents a branch being scored twice.
  `run_swarm_fast` has **no** such guard, which CLAUDE.md itself flags as the source of 1.9x-5.9x
  re-entry inflation in the headline kill numbers. The toy environment is stricter than production
  on exactly the point that most damages the production numbers.
- **Called by**: `training/train_ppo_v2_emf.py`, `emf_environment.py:226`.
- **VERDICT**: **FIX or QUARANTINE.** If this environment is retired, mark it clearly as
  superseded by `training/train_ppo_v3_real.py` and stop advertising a 5-action space that is a
  2-action space. If it is revived: add flow advection, make actions 2/3/4 actually change the
  dynamics, drive evidence from the EMF phase rather than ground truth, add healthy-kill accounting,
  and replace the `randint(15,25)` kill stub with the interstitial model.

### `MicrobotGymEnv.state_dim` (line 205)
- **Purpose**: advertise the observation width to the trainer.
- **Signature**: `-> int` (19).
- **Math / physics**: N-A. **Citation status**: N-A.
- **Correctness**: returns a hardcoded 19 rather than measuring the vector, so it will silently
  disagree with `_get_state` if a dimension is ever added. It currently agrees (verified: 19).
- **Called by**: not referenced anywhere in the repo; `training/train_ppo_v2_emf.py` hardcodes 19
  in its network definition instead.
- **VERDICT**: **QUARANTINE** (unused), or FIX to `len(self._get_state())` if kept, though note
  that would trigger the `emf_prev` side effect.

### `MicrobotGymEnv.n_actions` (line 209)
- **Purpose**: advertise the action-space size.
- **Signature**: `-> int` (5).
- **Correctness**: returns 5, but only 2 actions are distinguishable (see `step`, defect 1). The
  number is honest about the interface and dishonest about the dynamics.
- **Called by**: nothing in the repo.
- **VERDICT**: **QUARANTINE** (unused) and mark that 3 of the 5 are inert.

### `__main__` self-test (lines 214-242)
- **Purpose**: smoke test the environment and print a sensor sweep.
- **Correctness**: two problems.
  1. **Unit mislabel at line 242**: prints `EMF_1={emf:.2e}T` and `EMF_20K={agg:.2e}T`. Neither is
     in tesla; both are in A.m^2/s. The real tesla figure is
     `constants.SINGLE_BOT_EMF_T = 0.724e-12 T` per bot / `AGGREGATE_EMF_T = 14.5 nT` for the swarm.
     Anyone running this file to sanity-check detectability gets a number 3 orders of magnitude off
     in a unit it is not measured in.
  2. The random-policy episode runs to the 1200 s timeout, which at `dt = 2e-3` is **600,000
     steps**. Running the module as a script is slow enough to look hung.
- **Called by**: only `python emf_environment.py`.
- **VERDICT**: **FIX the `T` suffix** (label it `[A.m^2/s]` or drop the unit), and cap the demo
  episode length.

---

## Summary

### Counts
- **Items audited**: 14 (1 module docstring, 1 import block, 1 class-level data table set,
  5 `EMFSensor` members, 6 `MicrobotGymEnv` members, 1 `__main__` block).
- **KEEP**: 1 (`reset`)
- **FIX**: 6 (module docstring, `phase_lag`, `emf_time_series` bug, `_get_state`, `step`,
  `__main__` unit label; `single_bot_emf` also carries a FIX for line 242)
- **QUARANTINE**: 6 (`single_bot_emf`, `aggregate_emf`, `emf_time_series`, `branch_r` + `np_rng` +
  3 unused imports, `state_dim`, `n_actions`)
- **CITE**: 2 blocking (`_torque_coupling`, the `E_wall = 2000 + 0.5*(stiff-500)` map), plus the
  header citation which must be resolved or withdrawn.

### Top defects, most serious first

1. **`emf_environment.py:31` — `_torque_coupling` is a back-fitted magic number, and it is
   ~500x larger than anything this project's own physics supports.**
   Measured `tau_resist` at the tumor is 3.054e-14 N.m, versus 6.814e-17 N.m for RFT viscous drag at
   25 Hz and 4.743e-17 N.m for `MU_WALL * F_GRAD_0 * BOT_R`. That is 448x and 644x respectively.
   The RFT viscous figure independently reproduces CLAUDE.md's own "rotlet torque = 6.99e-17 Nm"
   rule to 2.5 percent, so the cross-check is trustworthy. The single free parameter was chosen to
   put the tumor at exactly 30 degrees, and nothing in the repo justifies that target. Why it
   matters: `sim_engine.py:1222` injects 0.05 rad of absolute phase noise against a measured
   healthy-to-tumor span of 0.2458 rad (noise is 20.3 percent of span). Shrink the coupling to the
   friction-derived scale and the SNR falls to ~0.008, meaning the sensing modality the entire paper
   is built on stops working. **The paper's central claim is one uncited constant deep.**

2. **`emf_environment.py:33-37` — the phase-lag model has no frequency dependence, but the
   production controller changes frequency.**
   The standard relation is `phi = arcsin(xi_rot * omega / (mB))`, proportional to drive frequency.
   This implementation drops `omega` entirely. `sim_engine.py:1318` commands 35 Hz on SPEED_UP. If
   phase scaled correctly with frequency, healthy tissue at 35 Hz would read **22.57 deg** versus
   15.91 deg at 25 Hz, a 6.7 deg shift that is **47 percent of the whole 14.09 deg healthy-to-tumor
   contrast**. The real device's own control action would corrupt its own sensor, and the simulation
   is structurally blind to it.

3. **`emf_environment.py:1-15` — the only citation in the file could not be verified, and the
   equation it is attached to is dimensionally wrong.**
   "Fischer & Ghosh 2011, Nano Letters 11:1529" does not match the Fischer/Ghosh papers I can
   identify (Ghosh & Fischer, *Nano Lett.* 2009, 9, 2243; Fischer & Ghosh, *Nanoscale* 2011, 3, 557),
   neither of which is about back-EMF stiffness sensing. Separately,
   `tau_resist = E_wall x A_contact x angular_displacement` has units of newtons, not newton-metres.

4. **`emf_environment.py:101` — `branch_tumor` contradicts the project's authoritative tumor map.**
   This file labels 5 branches at {47.0, 51.7, 51.7, 51.7, 55.7} mm as tumor. `sim_engine.py:253`,
   `:750`, `:835` and CLAUDE.md all define the tumor gates as
   {47.84, 50.97, 53.08, 53.69, 66.07, 69.63, 72.52, 76.83} mm. The 66.07, 69.63, 72.52 and 76.83 mm
   caps are labelled **healthy** here. A policy trained in this environment is trained to skip four
   caps the deployment wants entered. Compounding it, the branch list has 33 entries where the mesh
   has 51 mouths and the deployment resolves 44 caps, with no comment naming the source.

5. **`emf_environment.py:122-157` — the "EMF sensing" observation leaks ground-truth stiffness in
   4 dims while 1 EMF dim is permanently saturated and another is dead.**
   Measured: `state[12] == 1.0` for every reachable stiffness (normalizer is 1e-6, values are
   ~5e-6 to 1.9e-5); `state[14] == 0.0` for 5000/5000 steps in healthy tissue and peaks at 0.0207
   in the tumor ramp, plus a spurious 1.0 spike at every reset. Meanwhile `state[0]`, `state[1]`,
   `state[2]` and `state[3]` are noise-free monotone functions of `tissue_stiffness`. A policy
   trained here will learn from ground truth and ignore EMF, so nothing trained in this environment
   can support a claim about back-EMF navigation.

6. **`emf_environment.py:159-203` — 3 of 5 actions are exact no-ops, and 19 of 33 branches are
   unreachable.**
   Verified byte-identical rollouts for actions 0, 2, 3, 4. At `speed = 95.4e-6 m/s` with no blood
   flow, 1200 s of episode covers 0.11448 m, so the `s >= 0.2505` terminal at line 200 never fires
   and every branch at s >= 0.1158 m is never visited. `healthy_kills` is never incremented, so the
   environment has no off-target harm signal at all.

7. **`sim_engine.py:1284-1285,1298` vs `emf_environment.py:33-37` — the sensor formula is
   duplicated into the production hot loop against private attributes.**
   `phase_lag` is called only twice in production, for the normalization endpoints. Any edit to
   `phase_lag` silently fails to reach the benchmark. Three independent copies of the same
   arithmetic now exist (this file, `sim_engine`, `train_ppo_v3_real`).

8. **`emf_environment.py:54-62` — `emf_time_series` samples at 990 Hz while claiming 1000 Hz.**
   `np.linspace(0, 0.1, 100)` is endpoint-inclusive, spacing 1.0101 ms. Also unreached by any
   caller in the repo, and uses the unseeded global `np.random`.

9. **`emf_environment.py:242` — the self-test prints A.m^2/s values with a tesla suffix.**
   Prints ~9.6e-10 "T" per bot; the real dipole figure is `constants.SINGLE_BOT_EMF_T = 0.724e-12 T`.

10. **`emf_environment.py:36` — `min(ratio, 0.99)` is a silent clamp where the physics is step-out.**
    Currently unreachable (needs stiffness > 27190 Pa, ceiling is 12000 Pa), so harmless today, but
    it will hide loss of synchrony rather than report it.

11. **Orphaned training pipeline.** `training/train_ppo_v2_emf.py` trains a 19-input/5-action net on
    `MicrobotGymEnv` and saves `ppo_v2_best.pth`. The file on disk has `shared.0.weight (128, 8)`
    and `actor.weight (3, 64)`, so it was written by a different trainer with the same filename.
    `ppo_integration.py:189-208` builds an 8-input/3-action net to load it, inside a broad
    `except Exception` that falls back to a heuristic and prints an informational message. So a user
    setting `ANLS_PPO=v2` would get no PPO at all and only a soft notice.

### Uncited numbers, listed explicitly

Twenty-eight distinct uncited values. Grouped by how much damage each does to the paper.

**Blocking (the sensing claim depends on them):**
1. `emf_environment.py:31` — the `0.5` and `7750` that set `_torque_coupling = 3.9402e-18 m^3`.
   No derivation, no measurement, no source.
2. `emf_environment.py:28` — the `30 deg` tumor calibration target (and the `15.9 deg` healthy value
   presented as if it were a second target).
3. `emf_environment.py:124,168` (and 4 other files) — `E_wall = 2000.0 + 0.5*max(0, stiff - 500.0)`:
   the offset `2000`, the slope `0.5`, and the floor `500`. Six duplicated copies, zero sources.
   The `500` looks like a leftover from the loose-ECM stiffness scale (`TumorConfig.stiffness_healthy`
   is 5000).

**Sensor model:**
4. `emf_environment.py:36` — the `0.99` arcsin clamp.
5. `emf_environment.py:51` — `0.1`, the per-bot 10 percent noise fraction.
6. `emf_environment.py:61` — `0.05`, the 5 percent time-series noise fraction.
7. `emf_environment.py:54` — `duration=0.1 s` and `sample_rate=1000 Hz` defaults.
8. `emf_environment.py:46,87` — `n_bots=20000` default (mirrors `constants.SWARM_COUNT` but is
   retyped rather than imported).

**Environment geometry and labels:**
9. `emf_environment.py:91` — `TumorConfig(center_s=0.050)` hardcoded rather than mesh-derived.
10. `emf_environment.py:95-100` — 33 `branch_s` arc-lengths, no named source.
11. `emf_environment.py:101` — the `[True]*5` tumor labelling, which contradicts the authoritative
    8-gate set.
12. `emf_environment.py:102-107` — 33 `branch_r` radii, never read.
13. `emf_environment.py:179` — `0.002 m` branch capture window.
14. `emf_environment.py:200` — `0.2505 m` artery-end threshold (unreachable) and `1200 s` timeout.

**Kinematics and evidence:**
15. `emf_environment.py:161` — `dt = 2e-3` (duplicate of `constants.DT`).
16. `emf_environment.py:162` — `speed = 95.4e-6` (hand-copied duplicate of
    `constants.V_PROP_WALL_RFT`, which *is* cited to Lighthill 1976 / Rodenborn 2013; the copy is not).
17. `emf_environment.py:170` — evidence time constant `0.5 s` (deployment uses 3.08 s).
18. `emf_environment.py:169` — evidence observation noise `gauss(0, 0.03)`.

**Reward shaping (no physical basis, and it defines what the policy optimizes):**
19. `emf_environment.py:185` — `randint(15, 25)` kills per tumor entry.
20. `emf_environment.py:190` — `-5.0` healthy-entry penalty.
21. `emf_environment.py:194` — `-3.0` missed-tumor penalty.
22. `emf_environment.py:197` — `+0.5` correct-skip reward.

**State normalizers (each one silently sets a feature's dynamic range):**
23. `:138` `12000`, `:139` `20000`, `:140` `2.0`, `:141` `12000`.
24. `:144` `60`, `:145` `0.005`, `:147` `10`, `:149` `1200`.
25. `:150` `1e-6` (causes permanent saturation), `:151` `1.5`, `:152` `1e-7` (causes a dead feature).
26. `:153` `10`, `:155` `0.005`, `:156` `0.2505`.

**Hardcoded placeholder features presented as observations:**
27. `:142` `0.5` flow velocity, `:143` `0.1` collision frequency, `:146` `0.5` wall adhesion,
    `:148` `0.5` bot velocity.
28. `:154` `0.0` UNET tumor probability (labelled a placeholder in the comment, which is honest).

---

## Verification Log

Every number in this report was produced by one of the following, run against the repo at commit
`791ea73` with `env -u PYTHONPATH OMP_NUM_THREADS=1 /Users/sid/miniforge3/envs/chrono_env/bin/python`.

**Sensor calibration and phase sweep**
```
MAG_MOM 1.2214512237157122e-11   B_FIELD 0.005   OMEGA 157.07963267948966
tau_mag 6.107256118578561e-14    torque_coupling 3.9401652377926206e-18
stiff=500   E_wall=2000.0  ratio=0.1290  phase= 7.414 deg  emf=2.4757e-10
stiff=2000  E_wall=2750.0  ratio=0.1774  phase=10.219 deg  emf=3.4041e-10
stiff=5000  E_wall=4250.0  ratio=0.2742  phase=15.914 deg  emf=5.2608e-10
stiff=8000  E_wall=5750.0  ratio=0.3710  phase=21.775 deg  emf=7.1176e-10
stiff=12000 E_wall=7750.0  ratio=0.5000  phase=30.000 deg  emf=9.5933e-10
0.99 clamp needs E_wall > 15345.0  ->  stiff > 27190.0   (ceiling is 12000, unreachable)
state12 at stiff 500/5000/12000: emf_amp 4.9514e-06 / 1.0522e-05 / 1.9187e-05 -> all saturate to 1.0
state13 range: 0.18517 (healthy) .. 0.34907 (tumor)
```

**Torque cross-check against the project's own constants**
```
alpha_deg      = 27.95
C_rot          = 4.3378e-19 N.m.s
tau_visc@25Hz  = 6.8138e-17 N.m   (CLAUDE.md rotlet rule: 6.99e-17, agrees to 2.5%)
tau_friction   = 4.7430e-17 N.m   (MU_WALL * F_GRAD_0 * BOT_R)
tau_magnetic   = 6.1073e-14 N.m
tau_model_tumor= 3.0536e-14 N.m   -> 448.2x viscous, 643.8x friction
phi_visc_only  = 0.0639 deg ; phi_fric_only = 0.0445 deg  (vs modelled 30 deg)
span h->t 25Hz = 0.2458 rad = 14.09 deg ; EMF_NOISE 0.05 rad = 20.3% of span
if phi ~ f: healthy at 25 Hz -> 15.91 deg ; at 35 Hz -> 22.57 deg
```

**Gym environment behaviour**
```
action 0 == 2: True ; action 0 == 3: True ; action 0 == 4: True   (500 steps, seed 1, full state compared)
state dim 19
state [0.4167 0.25 0. 0.3542 0.5 0.1 0. 1. 0.5 0. 0.5 1. 1. 0.1852 1. 0. 0. 1. 1.]
constant dims 4,5,8,10,16 = 0.5 0.1 0.5 0.5 0.0
state12 over 20000 steps: 1.0 at every sample ; state14: 1.0 at reset then 0.0
max state14 inside tumor ramp: 0.02066573 (analytic prediction 0.0207) ; nonzero 18344/30000
nonzero state14 in healthy stretch s=0.15: 0 / 5000
s at t=1200s: 0.11448 m  (termination threshold 0.2505 m, unreachable)
time to reach 0.2505 m: 2625.79 s
33 branches -> 19 unreachable, 14 reachable
```

**Weight-shape check**
```
ppo_v2_best.pth: shared.0.weight (128, 8)  actor.weight (3, 64)
MicrobotGymEnv emits 19 dims / 5 actions -> shapes cannot match
arteriole_mouths_blender.csv: 51 mouths (52 lines incl. header)
sim_engine tumor gate set: {0.04784, 0.05097, 0.05308, 0.05369, 0.06607, 0.06963, 0.07252, 0.07683}
```

**Citation search (WebSearch, 2026-08-02)**
Queries "Nano Letters 2011 volume 11 page 1529" and "Ghosh Fischer magnetic nanopropeller back-EMF
phase lag stiffness sensing" returned no match for the cited article and no back-EMF stiffness
sensing result from either author. Recorded as unverified, not as disproven.

Sources consulted for the citation check:
- [Ambarish Ghosh (Wikipedia)](https://en.wikipedia.org/wiki/Ambarish_Ghosh)
- [Nano Letters (Wikipedia)](https://en.wikipedia.org/wiki/Nano_Letters)
- [Selecting for Function: Solution Synthesis of Magnetic Nanopropellers, Nano Lett.](https://pubs.acs.org/doi/10.1021/nl402897x)
