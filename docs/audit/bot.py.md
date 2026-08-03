# Audit: `bot.py` (504 lines)

Scope: per-bot state and the full force resolution used by the hero engine (`sim_engine.run_hero`).
Auditor ran the code. Every number below labelled MEASURED was produced by executing the real
functions with the real `constants.py` in `chrono_env`. Claims I could not check are labelled
NOT VERIFIED and are not asserted.

**What I could not do**: no network access in this session, so I could not open any of the cited
papers. Citation checking here means: does the equation in the code match the standard published
form of the named model, from my own knowledge of that model. Where the bibliographic entry itself
(volume/page) looked wrong I say so and mark it NOT VERIFIED rather than calling it fabricated.

---

## Headline finding (read this first)

`bot.py` presents itself as a physics-resolved force model. Measured, three of its four
"physics" layers are numerically inert or bypassed in the hero engine:

1. `compute_axial_velocity` **accepts `v_flow` and never reads it** (MEASURED: body contains zero
   references to the parameter; passing `v_flow=0` and `v_flow=999 m/s` returns bit-identical
   results). `sim_engine.py:331` computes `blood_velocity(...)` from `blood.py` and the value is
   silently discarded. The function substitutes its own parabolic profile built from the global
   `V_CENTER`, with a different pulsatility amplitude (0.30) than `blood.py` uses (0.60).
2. The advertised Coulomb wall friction removes **0.05 %** of the axial velocity (MEASURED:
   492.687 um/s at mu=0 vs 492.440 um/s at mu=0.30).
3. `faxen_wall_correction` returns the hardcoded floor **0.65** at every gap the hero bot ever
   occupies (MEASURED: floor active for gap < 0.88 um; hero bot is snapped to a 0.1 um gap).
   The Faxen polynomial is dead code.
4. `compute_wall_forces` **never reads its `bot` argument** (MEASURED: it accepts `bot=None`
   and runs). Its radial output is then overwritten every timestep by the geometric wall snap at
   `sim_engine.py:371`.

So the hero bot's axial motion reduces, in practice, to
`v_ax = 0.65 * V_CENTER * pulse * (1 - r_frac^2) + V_PROP + v_grav`.
That is defensible as a phenomenological model, but it is not what the docstrings claim, and the
docstring's calibration claim is wrong (see `compute_axial_velocity`).

---

## Module-level constants

### `STATE_TRAVEL = 0` (line 36)
- **Purpose**: state tag for a bot moving along the artery wall with flow.
- **Signature**: int, dimensionless enum value.
- **Math / physics**: none, a label.
- **Citation status**: N-A.
- **Correctness**: no issue. Plain int rather than an `enum.IntEnum`, so nothing prevents an
  invalid state value being assigned; not currently exploited.
- **Called by**: `sim_engine.py:72,308,373,491`, `bot.py:60,471,491`.
- **VERDICT**: KEEP

### `STATE_TUMOR = 1` (line 37)
- **Purpose**: state tag for a bot inside the tumor stiffness zone, accumulating evidence.
- **Signature**: int, dimensionless.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: no issue.
- **Called by**: `sim_engine.py:72,308,374,376,407,637`, `bot.py:471,491,494`.
- **VERDICT**: KEEP

### `STATE_QUEUE = 2` (line 38)
- **Purpose**: documented as "waiting for capillary entry".
- **Signature**: int, dimensionless.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: MEASURED, repo-wide grep finds `STATE_QUEUE` on exactly two lines, both inside
  `bot.py` (its own definition at line 38 and the name map at line 45). Nothing ever sets it,
  tests it, or transitions out of it. It is a documented state of the state machine that the state
  machine cannot enter, so the module docstring at lines 6-11 ("The bot has 5 states") is false:
  there are 4 reachable states.
- **Called by**: nothing.
- **VERDICT**: QUARANTINE. Mark it `# UNREACHABLE - no code path sets STATE_QUEUE (audit
  2026-08-02)` and fix the module docstring to say 4 reachable states. Do not delete.

### `STATE_CAP = 3` (line 39)
- **Purpose**: state tag for a bot inside a capillary/arteriole branch.
- **Signature**: int, dimensionless.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: no issue.
- **Called by**: `sim_engine.py:72,295,479,508`, `bot.py:420,497`.
- **VERDICT**: KEEP

### `STATE_DONE = 4` (line 40)
- **Purpose**: terminal state (exited, captured, or treatment window expired).
- **Signature**: int, dimensionless.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: no issue.
- **Called by**: `sim_engine.py:72,303,505`, `bot.py:137,459`.
- **VERDICT**: KEEP

### `STATE_NAMES` (line 42)
- **Purpose**: int state to human-readable string, used for CSV export and result summaries.
- **Signature**: `dict[int, str]`, dimensionless.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**: no issue. Contains the unreachable `STATE_QUEUE` entry (harmless).
- **Called by**: `sim_engine.py:165,784,790`.
- **VERDICT**: KEEP

---

## Class

### `BotState` (line 51, `@dataclass`)
- **Purpose**: the complete mutable state of one hero microbot for the duration of a trial.
- **Signature**: 22 declared fields. Units, as declared and as actually used:
  - `s` m (arc length along centerline), `r` m (radial distance from centerline, **not** gap),
    `theta` rad
  - `state` int, `time` s
  - `evidence` dimensionless in [0, 1]
  - `in_cap` bool, `cap_idx` int|None, `cap_progress` m (fraction in some call sites, see below),
    `cap_dwell` s, `cap_entries` count
  - `cancer_kills` / `healthy_kills` counts, `total_k_released` mol
  - `coating_integrity` dimensionless in [0, 1], `n_contacts` count,
    `visited_caps` set|None, `in_tissue` bool
  - `pinned` / `immune_captured` / `active` bool
  - `pos_3d` numpy float64[3], m
  - `trajectory` list
- **Math / physics**: none, a container.
- **Citation status**: N-A.
- **Correctness**: several real issues.
  1. **`gradient` and `frequency` are undeclared but load-bearing.** `compute_axial_velocity`
     reads `getattr(bot, 'gradient', 0.5)` (line 259) and `getattr(bot, 'frequency', 25.0)`
     (lines 278, 283). Those attributes are created only by `ppo_integration.py:270,272`. Any bot
     that never passes through the PPO path silently uses the 0.5 / 25.0 defaults, and the
     `getattr` default hides that. Same for `emf_signal` / `phase_lag`, which
     `sim_engine.py:404-405` assigns onto the dataclass. These are the actuator commands of the
     whole control system and they are not part of the declared state.
  2. **`total_k_released` is dead.** MEASURED: zero references in `sim_engine.py`. Hyperkalaemia
     is a stated safety endpoint (`K_PER_CELL`, `K_DANGER_MMOL_L` exist in `constants.py`), so a
     never-written field named `total_k_released` is a trap for anyone reading the state.
  3. **`visited_caps: object = None`** is typed `object` and defaults to `None`, so it must be
     externally initialised (`sim_engine.py:262` does `bot.visited_caps = set()`). Any other
     construction site gets `None` and the re-entry guard silently does not exist. Given that
     re-entry inflation of 1.9x to 5.9x is a known live problem in this project, a re-entry guard
     that defaults to "absent" is the wrong default.
  4. `r` is "radial distance from centerline", but a reader coming from `compute_wall_forces`
     will see `gap` used everywhere and can easily conflate the two. Sign convention (increasing
     `r` = toward wall) is correct and consistent with `sim_engine.py:325`, but is documented
     nowhere.
- **Called by**: `sim_engine.py:152,261`.
- **VERDICT**: FIX. (a) Declare `gradient: float = 0.5`, `frequency: float = 25.0`,
  `emf_signal: float = 0.0`, `phase_lag: float = 0.0` as real fields so the actuator state is
  auditable and the `getattr` defaults stop hiding un-actuated bots. (b) Change
  `visited_caps: object = None` to `visited_caps: set = field(default_factory=set)`.
  (c) Mark `total_k_released` `# NEVER WRITTEN (audit 2026-08-02)` or wire it to the kill path.
  (d) Add the sign convention for `r` to the field comment.

---

## Functions

### `update_coating(bot, dt)` (line 96)
- **Purpose**: decay the zwitterionic stealth coating so immune evasion falls with time in blood.
- **Signature**: `(BotState, dt: s) -> None`. Mutates `bot.coating_integrity` (dimensionless).
- **Math / physics**: first-order exponential decay,
  `tau = t_half / ln 2`, `C <- C * exp(-dt / tau)`.
  This is the standard radioactive-decay form and it is implemented correctly. Note the
  half-life-to-time-constant conversion is the right way round (MEASURED: at `dt = t_half` the
  factor is exactly 0.500000).
- **Citation status**: CITED-BUT-UNVERIFIED. Cabanach et al. 2020, Adv Mater 32:2003013 is named
  for zwitterionic stealth coatings. I could not open it. What I can say is that the decay *form*
  is generic first-order kinetics and does not need that paper; what needs the paper is the 96 h
  half-life value in `constants.ZWITTER_HALF_LIFE`, which lives outside this file.
- **Correctness**: the equation is right; **the docstring's own number is wrong**. Line 101 claims
  "At 20-min treatment: coating drops to ~99.97%". MEASURED: `exp(-1200 / 498595.4) = 0.997596`,
  i.e. **99.76 %**, not 99.97 %. The stated decrement is off by a factor of 10 (0.24 % vs 0.03 %).
  The 96 h claim on line 102 is exactly right. The same wrong "99.97%" text is duplicated verbatim
  in `immune.py:298`.
- **Called by**: `bot.py:468` only, inside `step()`, which is itself never called. `sim_engine.py`
  imports this at line 73 and then **does not call it**: production uses
  `immune.coating_degradation` at `sim_engine.py:290`, which is a line-for-line duplicate of this
  function (same `tau = ZWITTER_HALF_LIFE / math.log(2)`, same `* math.exp(-dt / tau)`).
- **VERDICT**: FIX the docstring number to 99.76 % in both copies, then QUARANTINE this copy:
  mark `# DUPLICATE of immune.coating_degradation; production uses that one (audit 2026-08-02)`.
  Two identical implementations of a safety-relevant decay is exactly how they drift apart.

### `check_immune_capture(bot, rng)` (line 110)
- **Purpose**: stochastically remove a bot from the population via macrophage capture.
- **Signature**: `(BotState, random.Random) -> bool` (True = captured). Mutates
  `immune_captured`, `active`, `state`.
- **Math / physics**: two-stage Bernoulli per timestep.
  `P(encounter) = 1e-5 * DT`; given an encounter, `P(evade) = ZWITTER_EVASION * coating_integrity`,
  else capture. Structurally this is a thinned Poisson process, which is the right model for
  patrol encounters, but the parameters do not hold up.
- **Citation status**: UNCITED. `1e-5` is written as a bare literal on line 124 with the comment
  "base encounter rate" and no source. It is numerically equal to `constants.IMMUNE_HALT_PROB`,
  which *is* commented (`per-timestep capture probability`, itself uncited), but the constant is
  **not imported here**, so the two can silently diverge.
- **Correctness**: three defects.
  1. **Unit/semantics mismatch with `constants.py`.** `IMMUNE_HALT_PROB` is documented as a
     *per-timestep* probability. Line 124 multiplies the same number by `DT`, treating it as a
     *per-second* rate. That is a factor-500 disagreement about what the number means.
     MEASURED consequence: `P(encounter) = 2e-8` per step, `E[encounters]` over a 600 000-step
     trial `= 0.012`, and total capture probability over the 20-minute window `= 0.0012`. Under
     the `constants.py` reading the bot would be captured with near-certainty; under the code's
     reading immune capture happens to roughly 1 bot in 830. One of the two is wrong and the
     paper cannot cite both.
  2. **Uses the module constant `DT`, not a passed `dt`.** The function has no `dt` parameter, so
     if a run uses `config.dt != 2e-3` the encounter rate is silently wrong.
  3. `bot.time` is not used, so the docstring's "Probability depends on ... time in blood" is only
     true indirectly through `coating_integrity`.
- **Called by**: `bot.py:464` only, inside dead `step()`. `sim_engine.py` imports it (line 73) and
  **does not call it**; production uses `immune.process_macrophage_interaction`
  (`sim_engine.py:298`).
- **VERDICT**: FIX then QUARANTINE. Fix = import `IMMUNE_HALT_PROB` instead of the literal and
  settle in one place whether it is per-step or per-second, with a citation. Quarantine = mark
  `# NOT ON PRODUCTION PATH; sim_engine uses immune.process_macrophage_interaction`.

### `compute_wall_forces(bot, gap, gamma_base)` (line 141)
- **Purpose**: net radial force pushing the bot onto the endothelium, plus the near-wall drag
  enhancement, for the hero engine's radial update.
- **Signature**: `(BotState, gap: m, gamma_base: kg/s) -> (F_net: N, gamma_eff: kg/s)`.
  Sign convention: `F_net > 0` = toward wall.
- **Math / physics**: a superposition, `F_net = F_grad + |F_vdw| - |F_edl|`, with
  `gamma_eff = gamma_base * K_glyco(gap) * K_lub(gap)`.
  - `F_grad = m . grad(B)` with `m = MAG_MOM`, `grad(B) = 8.875 T/m` **hardcoded on line 163**.
    This is the standard dipole-in-gradient force and MATCHES the standard form.
  - `F_vdw = -A R / (6 d^2)`, sphere-plane Derjaguin approximation. MATCHES the standard
    Hamaker/Derjaguin form.
  - `F_edl`: the DLVO constant-potential sphere-plane expression from `forces.py`. Its prefactor
    is a simplification of the Hogg-Healy-Fuerstenau form and is labelled "Simplified" in
    `forces.py`; I did not verify the prefactor against HHF.
  - `K_glyco = 1 + (L/d)^2` for `d < L` (Weinbaum brush), `K_lub` = Goldman near-wall series.
- **Citation status**: mixed.
  - `F_grad` form: CITED (Nelson 2010) and matches.
  - **`8.875` on line 163: UNCITED at this site.** It duplicates `constants.GRAD_B`, which is
    itself commented only as "from coil geometry" with no derivation. Worse, `constants.py:121`
    cites Gervasoni 2024 (ETH Navion) as "30 mT at 1 T/m". 8.875 T/m is **8.9x** the gradient of
    the system cited to justify it. Either the reference does not support the value or the
    derivation is missing. This is the single most load-bearing uncited number in the file: it
    sets the pinning force that the whole wall-crawling therapy depends on.
  - `F_vdw`: CITED (Israelachvili 2011) and matches.
  - `F_edl`: CITED-BUT-UNVERIFIED (Derjaguin & Landau 1941; Verwey & Overbeek 1948 named; the
    coded prefactor is an admitted simplification).
- **Correctness**: four issues, two of them significant.
  1. **The `bot` parameter is never read.** MEASURED: `compute_wall_forces(None, gap, GAMMA_0)`
     runs to completion. Consequence: the PPO's `bot.gradient` action, which
     `compute_axial_velocity` *does* honour (line 259, scaling `F_GRAD_0` by `gradient/0.5`), has
     **zero effect on the radial pinning force**. The controller can command more gradient and the
     radial physics ignores it while the axial friction physics obeys it. The two axes of the same
     bot disagree about how hard the magnet is pulling.
  2. **Two different values of the same magnetic force in one physics step.** Line 163 uses
     `MAG_MOM * 8.875 = 1.084e-10 N` (MEASURED). Line 259 uses `F_GRAD_0 = 1.054e-10 N`. 2.85 %
     apart. `constants.py:252-255` acknowledges this and calls both "valid"; for a paper, one
     number resolved once is required.
  3. **`abs()` destroys sign information.** Line 178 takes `abs(F_vdw)` and `abs(F_edl)` and hard-
     codes vdW attractive / EDL repulsive. `forces.dlvo_electrostatic_force` already returns
     `abs(F)`. If the zeta potentials were ever given opposite signs (a physically real case: a
     positively charged coating on negative endothelium) the double `abs` would report attraction
     as repulsion. Latent, not currently triggered, but it means the DLVO sign is asserted rather
     than computed.
  4. **DLVO is numerically zero at every operating gap.** MEASURED with `DEBYE_LENGTH = 1 nm`:
     `F_edl = 2.95e-9 N` at 1 nm gap, `3.6e-13 N` at 10 nm, `3.0e-52 N` at 100 nm, and exactly
     `0.0` (float underflow) at 500 nm. The hero bot sits at a 100 nm gap. So the electrostatic
     term is computed every timestep and contributes nothing. That is correct physics for blood's
     ionic strength, but the paper should not present DLVO as an active force in this regime.
  5. **`gamma_eff` is unbounded.** MEASURED: `gamma_eff / GAMMA_0` = 1.5 at 5 um gap, 16 at
     500 nm, 1 300 at 100 nm, 125 050 at 10 nm, and **1.25e7 at 1 nm**. `K_lub` is capped at 50
     inside `forces.py` but `K_glyco = (L/d)^2` is not capped at all, so the product diverges as
     `d^-2`. Nothing in `bot.py` clamps it. The hero engine never reaches 1 nm because of the
     snap at `sim_engine.py:371`, so this does not currently detonate, but it is a stiffness bomb
     one geometry change away.
  6. Dead import: `brownian_force_magnitude` is imported on line 158 and never used, because
     `F_brownian` is hardcoded to `0.0` on line 172. That zeroing is correctly explained
     (AUDIT S20, moved to `sim_engine`) so the *behaviour* is right; the import is litter.
- **Called by**: `sim_engine.py:310` (production hero loop), `bot.py:473` (dead `step`).
  **Effect on results**: the returned `F_net` drives `dr` at `sim_engine.py:325`, but
  `sim_engine.py:365-371` then clamps `bot.r` into a 5 um band at the wall and, whenever
  `pinned` (which is `gap < 5 um`, i.e. always, given the clamp), hard-assigns
  `bot.r = R_new - BOT_R - 0.1e-6`. So the radial force balance is overwritten by a geometric
  snap on every timestep. The function's output does not survive to influence the trajectory.
- **VERDICT**: FIX. (a) Read `bot.gradient` here so the radial and axial magnetic forces agree,
  or document explicitly that radial pinning is gradient-independent by design. (b) Import
  `GRAD_B` instead of the literal `8.875`, and give `GRAD_B` a real derivation or a citation that
  actually supports 8.875 T/m. (c) Reconcile `F_GRAD` and `F_GRAD_0` to one value. (d) Cap the
  `K_glyco * K_lub` product. (e) Mark the dead `brownian_force_magnitude` import.

### `faxen_wall_correction(v_flow, a_particle, gap)` (line 188)
- **Purpose**: reduce the ambient flow velocity a wall-adjacent particle experiences.
- **Signature**: `(v_flow: m/s, a_particle: m, gap: m) -> m/s`.
- **Math / physics**: with `h = a + max(gap, 0.1a)` and `lam = min(a/h, 0.95)`,
  `corr = 1 - (9/16)lam + (1/8)lam^3 - (45/256)lam^4`, returns `v_flow * max(corr, 0.65)`.
  This polynomial is the **Faxen method-of-reflections series** for a sphere translating parallel
  to a plane wall. It DEVIATES from the standard form in three ways.
  1. The standard series is `1 - (9/16)lam + (1/8)lam^3 - (45/256)lam^4 - (1/16)lam^5`.
     **The `-(1/16)lam^5` term is missing.**
  2. In the standard result the series is the **denominator of the drag**:
     `F = 6 pi mu a U / [1 - (9/16)lam + ...]`. It is a mobility reduction for a sphere moving
     through quiescent fluid. Here it is used as a **multiplier on the ambient fluid velocity**,
     which is a different physical quantity. Goldman, Cox & Brenner 1967 Part II (sphere freely
     suspended in a wall-bounded shear flow) is the correct source for a velocity-lag factor, and
     it is not this series.
  3. The series is asymptotic for `lam << 1`. At the hero bot's operating point `lam = 0.909`,
     well outside its validity range, which is precisely why the `0.65` floor exists.
- **Citation status**: CITED-BUT-UNVERIFIED, and the citation does not match the equation used.
  Goldman, Cox & Brenner 1967, Chem Eng Sci 22(4):637-651 is named. The polynomial written is
  Faxen's translational drag series, not a GCB shear-flow velocity ratio. **The `0.65` floor is
  UNCITED** and the `0.1 * a_particle` minimum-gap regulariser and the `0.95` lam cap are
  UNCITED.
- **Correctness**: the function is effectively a constant.
  MEASURED, `a = BOT_R = 1.5 um`:

  | gap | lam | raw polynomial | returned | floor active |
  |---|---|---|---|---|
  | 1 nm | 0.9091 | 0.4625 | **0.6500** | yes |
  | 100 nm | 0.9091 | 0.4625 | **0.6500** | yes |
  | 500 nm | 0.7500 | 0.5752 | **0.6500** | yes |
  | 880 nm | 0.6303 | 0.6490 | **0.6500** | yes |
  | 2 um | 0.4286 | 0.7628 | 0.7628 | no |
  | 10 um | 0.1304 | 0.9269 | 0.9269 | no |

  The floor is active for every gap below ~0.88 um. `sim_engine.py:371` pins the hero bot at a
  0.1 um gap. Therefore **in production this function always returns `0.65 * v_flow`**, and the
  polynomial, the `lam > 0.95` cap, and the `max(gap, 0.1a)` regulariser are all unreachable
  arithmetic. The number 0.65 is in the plausible range of published GCB velocity ratios for a
  near-contact sphere, but it is asserted here, not derived.
  No divide-by-zero risk (`h >= 1.1a > 0`).
- **Called by**: `bot.py:263` (`compute_axial_velocity`, pinned branch) only. Nothing else in the
  repo calls it.
- **VERDICT**: FIX. Either (a) replace the whole body with the honest statement
  `return v_flow * 0.65  # GCB 1967 Part II near-contact velocity ratio, <cite exact value>`,
  and cite the actual number, or (b) if the polynomial is meant to be live, use the correct
  GCB Part-II velocity-lag expression valid at `lam -> 1` and drop the floor. What must not
  survive into a paper is a cited-looking polynomial that never executes wrapped around an
  uncited constant that always does.

### `local_gamma(r_frac, R_vessel, pulse_f=1.0)` (line 203)
- **Purpose**: Stokes drag coefficient evaluated at the local blood shear rate, so that blood's
  shear thinning is felt by the bot.
- **Signature**: `(r_frac: dimensionless in [0,1], R_vessel: m, pulse_f: dimensionless)
  -> (gamma: kg/s, mu_eff: Pa.s)`.
- **Math / physics**: `shear_rate = (4 V_CENTER pulse / R_vessel) * r_frac`, then
  `mu_eff = casson(max(shear_rate, 0.01), TAU_Y, ETA_INF)`, then `gamma = 6 pi mu_eff BOT_R`.
  Casson is correctly named and `forces.casson_viscosity` matches the standard
  `eta = (sqrt(tau_y) + sqrt(eta_inf gamma_dot))^2 / gamma_dot`. The Stokes relation
  `gamma = 6 pi mu a` is standard.
  **The shear rate DEVIATES from Poiseuille given how `V_CENTER` is used elsewhere in this file.**
  For Poiseuille flow `v(r) = V_peak (1 - (r/R)^2)`, so
  `gamma_dot(r) = |dv/dr| = (2 V_peak / R) * r_frac`. The code uses `4 V_CENTER / R`. The `4 v/R`
  form is correct only if `v` is the **cross-section mean** (`gamma_dot_wall = 4 v_mean / R
  = 8 v_mean / D`). But `compute_axial_velocity` line 244 writes
  `v_local = V_CENTER * pulse * (1 - r_frac^2)`, which treats `V_CENTER` as the **peak**. The two
  functions in this same file therefore disagree by a factor of 2 about what `V_CENTER` means.
  `constants.py:160`'s wording, "mean centerline velocity", is itself ambiguous and does not
  settle it. `blood.shear_rate_at_wall` uses the same `4 v_center / R`, so the ambiguity is
  repo-wide.
- **Citation status**: Casson CITED (Pries 1992; Kim 2009 via `forces.py`) and matches.
  Stokes drag CITED and matches. **The shear-rate expression is UNCITED** and, on the peak
  reading, wrong by 2x. The `0.01 s^-1` shear floor is UNCITED (it is a numerical regulariser).
- **Correctness**:
  1. Factor-2 shear-rate ambiguity above. MEASURED impact is modest because Casson is flat at
     high shear: at `r_frac = 0.99`, code gives `743 s^-1 -> mu = 3.494 mPa.s`; the peak-consistent
     `372 s^-1` gives `3.710 mPa.s`. `mu` is **5.8 % low**, so drag is 5.8 % low and, in the
     pinned branch where the drag force and the drag coefficient both scale with `mu`, most of it
     cancels. It is small, but it is a stated Poiseuille formula that does not match the standard
     form, which is a defect by this project's own rules.
  2. **Hydrodynamic radius inconsistency.** MEASURED: `local_gamma` uses `BOT_R = 1.5e-6`, while
     `GAMMA_0 = 6 pi VISC_0 R_EFF` uses `R_EFF = 1.8e-6` (the documented 1.2x non-spherical
     shape correction). Same viscosity, `ratio = 1.200`. So the bot has a 1.8 um hydrodynamic
     radius on the radial axis and for gravity, and a 1.5 um hydrodynamic radius on the axial
     axis. Three drag bases in one bot (see `compute_axial_velocity`).
  3. `R_vessel <= 0` would divide by zero. Callers pass `cp.r` from the real centerline (min
     0.368 mm), so not currently reachable, but there is no guard.
  4. `pulse_f` multiplies the shear rate. That is right in direction (systolic shear is higher),
     and it does receive the real pulse from line 247.
- **Called by**: `bot.py:247` only.
- **VERDICT**: FIX. Settle in `constants.py` whether `V_CENTER` is peak or mean, in one line, with
  the Doppler source; then make `local_gamma` and `compute_axial_velocity` consistent with that
  choice (peak -> `2 V/R`, mean -> `4 V/R` and `v_local = 2 V (1 - rf^2)`). Also use one
  hydrodynamic radius (`R_EFF`) everywhere or document why the axes differ.

### `compute_axial_velocity(bot, v_flow, r_frac, R_vessel, gap, t, cardiac_phase, mu_wall)` (line 214)
- **Purpose**: the bot's downstream speed. This is the single most result-determining function in
  the file: it sets how fast the bot sweeps the artery and therefore how many branch mouths it
  encounters.
- **Signature**:
  `(BotState, v_flow: m/s [IGNORED], r_frac: dimensionless, R_vessel: m, gap: m, t: s,
    cardiac_phase: rad, mu_wall: dimensionless) -> v_ax: m/s`.
- **Math / physics**, as implemented:
  ```
  omega_t   = 2 pi f_HR t + cardiac_phase
  phase_lag = -0.35 (1 - r_frac^2)                      # WOMERSLEY_PHASE_COEFF
  pulse     = 1 + 0.30 sin(omega_t + phase_lag)          # PULSE_AMP
  v_local   = V_CENTER * pulse * max(0, 1 - r_frac^2)    # parabolic (Poiseuille)
  gamma_tot = local_gamma(r_frac, R_vessel, pulse) * K_lub(gap) * K_glyco(gap)

  pinned:   f_fric  = mu_wall * F_GRAD_0 * (bot.gradient / 0.5)      # Amontons-Coulomb
            v_faxen = 0.65 * v_local                                  # (see faxen entry)
            drag_f  = corona(gamma_tot * v_faxen, t)
            v_eff   = max(0, drag_f - min(f_fric, drag_f)) / gamma_tot
            v_prop  = V_PROP_WALL_FULL * (bot.frequency / 25)
  free:     v_eff   = v_local
            v_prop  = 0.3 * V_PROP_WALL_FULL * (bot.frequency / 25)

  v_grav = BOT_MASS * G_AXIAL / GAMMA_0
  return v_eff + v_prop + v_grav
  ```
  Named models: Poiseuille (parabolic term, MATCHES), simplified Womersley (phase-lag heuristic,
  DEVIATES from the Bessel-function solution but is the documented `alpha < 5` approximation;
  the lag structure is correct in sign, largest on the axis and zero at the wall),
  Amontons-Coulomb friction `f = mu N` (MATCHES the standard form), Stokes overdamped balance
  `gamma v = F` (MATCHES), RFT propulsion scaling `V ~ omega` (linear in frequency, MATCHES RFT
  below step-out).
- **Citation status**: mostly UNCITED at this site.
  - `V_PROP_WALL_FULL`: CITED upstream (RFT, Lighthill 1976 / Rodenborn 2013 via `constants.py`).
  - `mu_wall = 0.30`: CITED upstream (Bhushan 2005) but hardcoded as a **default argument here**
    rather than imported from `MU_WALL`, which *is* imported on line 27 and then never used.
  - `PULSE_AMP = 0.30` and `WOMERSLEY_PHASE_COEFF = 0.35`: **UNCITED** in `constants.py`
    (no reference on either line). And `PULSE_AMP = 0.30` contradicts the `SYSTOLIC_RATIO = 1.6`
    (amplitude 0.60) used by `forces.womersley_velocity`, which is what `blood.blood_velocity`
    feeds in through the ignored `v_flow`. Two pulsatility amplitudes, 2x apart, in one codebase.
  - the `0.3` free-swimming propulsion factor on line 284: **UNCITED magic number**, and it
    contradicts the file's own RFT chain. `V_PROP_WALL_FULL = V_PROP_FREE * WALL_ENHANCEMENT`
    with `WALL_ENHANCEMENT = 2.5`, so removing the wall enhancement means multiplying by
    `1/2.5 = 0.400`, not 0.300. MEASURED: code gives 28.61 um/s where RFT gives 38.15 um/s
    (`V_PROP_FREE` already exists in `constants.py` and is not used).
  - the `/ 0.5` gradient normaliser (line 259) and `/ 25.0` frequency normaliser (lines 278, 283):
    UNCITED, and the `25.0` duplicates `constants.FREQ`.
  - `G_AXIAL = g sin(30 deg)`: the 30-degree forearm inclination is UNCITED (a posture assumption),
    and it is applied as a constant axial projection even though the centerline is curved in 3D.
- **Correctness**: this is where the serious defects are.
  1. **`v_flow` is accepted and never used.** MEASURED: zero occurrences of `v_flow` in the
     function body; `compute_axial_velocity(bot, 0.0, ...)` and
     `compute_axial_velocity(bot, 999.0, ...)` return identical values. `sim_engine.py:331` passes
     `blood_velocity(bot.r, R_pulse, t)`. So `blood.py`'s flow model, including its
     `SYSTOLIC_RATIO = 1.6` pulsatility, is silently discarded and replaced by this function's own
     internal profile with `PULSE_AMP = 0.30`. Any future improvement to `blood.py` (Fahraeus-
     Lindqvist, occlusion, measured waveforms) will have **no effect on the hero bot** and nothing
     will warn you.
  2. **The docstring's calibration claim is false.** Line 231: "This produces avg_v ~ 167 um/s
     matching the verified 20K trial." MEASURED, evaluating this function at exactly the pinned
     position `sim_engine.py:371` assigns (`r = R - BOT_R - 0.1 um`) over all 394 real centerline
     radii in `centerline_blender_FULL.csv`: **mean 506.5 um/s, min 385.3, max 1511.2**. Not
     167 um/s, off by roughly 3x. (Caveat, stated honestly: this is a direct evaluation of the
     function at the sim's pinning rule, not a full `run_hero` trial, so the trial-average could
     differ if the bot spends time off the wall. It cannot: `sim_engine.py:365-371` clamps `r`
     into a 5 um band at the wall every step, so the bot is pinned by construction.)
  3. **The advertised force-based friction model is numerically inert.** MEASURED at the
     production operating point (`R = 1.332 mm`, pinned, gap 100 nm): `mu = 0.30` gives
     492.4404 um/s, `mu = 0.0` gives 492.6868 um/s. Friction removes **0.2463 um/s, 0.0500 %**.
     Reason: `gamma_tot` is amplified ~1300x by `K_lub * K_glyco`, so `drag_f ~ 5e-7 N` dwarfs
     `f_fric = 0.30 * 1.054e-10 = 3.2e-11 N` by four orders of magnitude. The entire pinned branch
     collapses to `v_eff = 0.65 * v_local`. This matters to the science because the paper's story
     is "magnetic pinning plus wall friction lets the bot linger and sense"; the code does not do
     that.
  4. **Protein corona is applied to the driving force but not to the drag coefficient.** Line 269
     scales `drag_f` by `(1 + 0.3 * corona_fraction)` while line 275 divides by the *unscaled*
     `gamma_total`. Algebraically `v_eff -> 1.3 * v_faxen` as `t -> inf`, i.e. **the bot ends up
     moving faster than the fluid that is dragging it**, which a passively dragged particle cannot
     do. Physically, a corona increases the hydrodynamic radius and therefore raises the driving
     drag *and* the resisting drag, so the terminal velocity should barely move. MEASURED
     magnitude at treatment scale: multiplier is 1.000721 at t = 1200 s, so the current error is
     **0.072 %**, negligible. But the sign of the model is wrong and it grows: 4.8 % at 24 h.
  5. **Gravity is wrong twice.** (a) It uses the **full bot mass, not the buoyant mass**. MEASURED:
     code gives `7.248 um/s`; the correct `(rho_bot - rho_blood) V g / gamma` gives `5.081 um/s`.
     The code overstates settling assistance by **1.43x**. Blood is not vacuum. (b) The comment on
     line 286 says "Gravity assist scaled by local drag" and the code divides by the **global**
     `GAMMA_0`, not `gamma_total`. The comment is false, and it is the third distinct drag basis in
     one function (`GAMMA_0` with `R_EFF` here, `local_gamma` with `BOT_R` for flow, `GAMMA_0`
     again in `compute_wall_forces`).
  6. **Dead computation in the free branch.** `K_lub`, `K_glyco` and `gamma_total` (lines 250-254)
     are computed unconditionally but only used in the `pinned` branch. In the free branch
     `v_eff = v_local` ignores all of it. Harmless, but it makes the function look like it resolves
     drag when it does not.
  7. **No step-out check.** `bot.frequency` can be driven to 50 Hz by
     `ppo_integration.py:272`, which doubles `v_prop` linearly with no torque limit. RFT is linear
     in `omega` only below the magnetic step-out frequency. `constants.ECM_STEPOUT_FREQ_HZ = 124.8`
     exists for ECM, but there is no blood-phase step-out constant and no check here. The
     controller can therefore buy unlimited propulsion.
  8. **Local re-imports shadow module-level imports** (lines 233-235 re-import
     `V_PROP_WALL_FULL`, `TAU_Y`, `ETA_INF`, `V_CENTER`). Same values today, so no bug, but it is
     two import paths for the same physics constants.
  9. `if bot.in_cap: return 0.0` (line 237) hard-zeros axial motion in a capillary. Real capillary
     flow is 0.8 to 3 mm/s (`CAP_FLOW_FEEDER` / `CAP_FLOW_TERMINAL` exist in `constants.py` and
     are not used here). Deliberate handoff to other code, but it means this function silently
     asserts capillary transport is handled elsewhere.
- **Called by**: `sim_engine.py:330` (production hero loop), `bot.py:480` (dead `step`).
- **VERDICT**: FIX, highest priority in this file.
  (a) Either consume `v_flow` or delete the parameter and stop passing `blood_velocity` into a
  black hole. Consuming it is the right fix: it is the only way `blood.py` reaches the hero bot.
  (b) Delete or correct the "~167 um/s" calibration claim; the measured number is ~507 um/s.
  (c) Apply the corona multiplier to `gamma_total`, not to `drag_f`, so the bot cannot outrun the
  fluid. (d) Use buoyant mass for `v_grav` and either use `gamma_total` or fix the comment.
  (e) Replace the `0.3` free-swim factor with `V_PROP_FREE` (or `1/WALL_ENHANCEMENT`).
  (f) Import `MU_WALL` and `FREQ` instead of hardcoding 0.30 and 25.0.
  (g) Add a step-out cap on `bot.frequency`. (h) Cite `PULSE_AMP` and `WOMERSLEY_PHASE_COEFF`, and
  reconcile `PULSE_AMP = 0.30` with `SYSTOLIC_RATIO = 1.6`.

### `update_evidence(bot, tissue_stiffness, dt, rng=None)` (line 292)
- **Purpose**: the sensing channel. Converts local tissue stiffness into the scalar the entry gate
  thresholds on, so this function *is* the tumor-vs-healthy discriminator.
- **Signature**: `(BotState, tissue_stiffness: Pa, dt: s, rng) -> None`. Mutates
  `bot.evidence` (dimensionless, [0, 1]).
- **Math / physics**, as implemented:
  ```
  E_wall       = 2000 + 0.5 * max(0, E_tissue - 5000)          # Pa
  signal_clean = min(E_wall / 12000, 1)                        # dimensionless
  signal       = max(0, signal_clean + N(0, 0.05 s) + N(0, 0.03) + N(0, 0.001))
  evidence    += (dt / 0.5) * (signal - evidence)              # first-order lowpass, tau = 0.5 s
  ```
  The EMA is a correct discrete first-order lowpass and the lock-in-amplifier analogy is fair.
  **Nothing else in the docstring is implemented.** The docstring derives a back-EMF phase lag
  `dphi = tau_resist / tau_magnetic = E_tissue A_contact / (m B)`; that expression is
  **dimensionally inconsistent** (`Pa * m^2 = N`, `m B = N.m`, so the ratio has units of 1/m, not
  radians). The later refinement `tau_resist = E_wall A_contact angular_displacement` is still `N`,
  not `N.m`; it needs a lever arm. Regardless, `MAG_MOM`, `B_FIELD` and `OMEGA` are imported at
  module level and **never referenced anywhere in this function or file** (MEASURED). The code is a
  linear rescale of stiffness, not a back-EMF model.
- **Citation status**: UNCITED where it counts.
  - `E_wall_base = 2000.0` (line 353): UNCITED literal. The comment attributes ~1-3 kPa normal
    endothelium to "Sack 2013, Soft Matter" (NOT VERIFIED, I could not open it).
  - `correlation = 0.5` (line 357): **UNCITED**. The comment says "~0.5 - partial transmission
    through basement membrane" with no source. This single number sets the entire tumor/healthy
    contrast.
  - `12000.0` normaliser (line 362): UNCITED literal. It equals `constants.TUMOR_STIFFNESS` but is
    written as a bare number, so changing `TUMOR_STIFFNESS` silently breaks the normalisation.
  - `E_healthy_base = 5000.0` (line 354): duplicates `constants.HEALTHY_STIFFNESS`, with a comment
    admitting it "must match". Hardcoded, will drift.
  - noise sigmas `0.05`, `0.03`, `0.001` (lines 368-372): all **UNCITED**.
  - `tau_avg = 0.5` (line 379): UNCITED.
  - "Fischer & Ghosh 2011, Nano Letters 11:1529" (line 323): CITED-BUT-UNVERIFIED. I could not
    open it, and I flag that the volume/page do not match the Fischer & Ghosh work I can identify
    from memory (their 2011 piece I know of is a Nanoscale review; the Nano Letters paper on
    magnetic nanopropellers I know is Ghosh & Fischer 2009, Nano Lett 9:2243). Either way, neither
    is a source for phase-sensitive stiffness sensing, which is what is being justified here.
    Treat this reference as unverified until someone opens it.
- **Correctness**:
  1. **The in-code worked example is wrong.** Line 359 states "At tumor (12kPa): E_wall = 2000 +
     0.5*(12000-500) = 7750 Pa -> signal=0.65". It substitutes 500 where the code uses 5000.
     MEASURED, the code's actual values:

     | tissue | E_wall | signal | vs threshold 0.35 |
     |---|---|---|---|
     | tumor 12 kPa | 5500 Pa | **0.4583** | +0.108 |
     | healthy 5 kPa | 2000 Pa | **0.1667** | -0.183 |
     | loose ECM 500 Pa | 2000 Pa | 0.1667 | -0.183 |
     | state-gate 3 kPa | 2000 Pa | 0.1667 | -0.183 |

     So the true tumor signal is 0.458, not 0.65, and the margin above the entry threshold is
     **0.108, not the ~0.30 the comment implies**. That is a nearly 3x overstatement of the safety
     margin of the discriminator, sitting in the docstring of the discriminator. MEASURED
     converged values with noise after 20 s: 0.4567 (tumor) and 0.1656 (healthy).
  2. **Discrimination is deterministic, not Bayesian.** With `tau_avg = 0.5 s` and `dt = 2 ms`,
     `alpha = 0.004`, so the EMA averages ~250 samples and the noise on `evidence` is ~0.0014 rms,
     three orders below the 0.29 gap between the tumor and healthy plateaus. "Evidence
     accumulation" and "Bayesian" are the wrong words: it is a lowpass filter of a deterministic
     function of stiffness with a fixed threshold. The paper should not describe it as Bayesian
     inference.
  3. **Zero contrast below 5 kPa.** Because of `max(0, E_tissue - 5000)`, every tissue softer than
     5 kPa maps to the identical `E_wall = 2000` and identical signal 0.1667. Loose ECM at 500 Pa
     is indistinguishable from healthy muscle at 5 kPa. Correct given the clamp, but it means the
     sensor has no dynamic range on the healthy side.
  4. **Asymmetric noise clipping** at line 375, `max(0, ...)`, introduces a positive bias whenever
     `signal_clean` approaches 0. Not reached here (minimum signal is 0.167), so no current effect.
  5. `bot.evidence = max(0, bot.evidence)` (line 387) can never fire, since `signal >= 0` and the
     EMA of non-negative inputs from a non-negative start is non-negative. Harmless dead guard.
  6. `import math` at line 327 is redundant (module already imports it at line 16) and `math` is
     never used in the function.
  7. `rng=None` default means the noise silently vanishes. `sim_engine.py:377` does pass `rng`, so
     production is fine; the dead `step()` at line 495 does not, so that path is noise-free.
- **Called by**: `sim_engine.py:377` (production), `bot.py:495` (dead `step`).
- **VERDICT**: FIX + CITE.
  (a) Fix the worked example on lines 359-361 to the measured 0.4583 / 0.1667 and restate the real
  margin (0.108). (b) Import `HEALTHY_STIFFNESS` and `TUMOR_STIFFNESS` instead of the literals
  5000.0 and 12000.0. (c) Cite or derive `E_wall_base = 2000`, `correlation = 0.5`, the three
  noise sigmas, and `tau_avg = 0.5`. `correlation = 0.5` is the highest-value uncited number in
  the file after `GRAD_B`. (d) Either implement the back-EMF phase-lag model the docstring
  describes (with a dimensionally correct torque expression) or delete that derivation and
  describe the code honestly as a linear stiffness map. (e) Verify the Fischer & Ghosh reference
  or drop it.

### `try_capillary_entry(bot, cap_positions, cap_radii, rng)` (line 390)
- **Purpose**: the branch-entry gate. Decides whether an evidence-satisfied bot commits into an
  arteriole mouth.
- **Signature**: `(BotState, cap_positions: list[m], cap_radii: list[m], rng) -> int | None`.
  Mutates `state`, `in_cap`, `cap_idx`, `cap_progress`, `cap_dwell`, `cap_entries`.
- **Math / physics**: no physics equation. Three geometric predicates:
  `evidence >= 0.35`, `|s_cap - s_bot| <= R_mouth`, and `BOT_R <= 0.95 * R_cap`.
- **Citation status**: UNCITED throughout. `EVIDENCE_THRESHOLD = 0.35` is imported but uncited in
  `constants.py`. The `0.95` confinement factor (line 416) is a bare literal. The `50e-6` fallback
  window (line 411) is a bare literal. Using the mouth **radius** as an **arc-length** capture
  window (line 411) is a modelling choice with no stated justification: dimensionally both are
  metres so there is no unit slip, but there is no argument that the axial capture length equals
  the mouth radius.
- **Correctness**: four issues, one a hard crash.
  1. **IndexError, confirmed by execution.** Line 411 guards the empty case
     (`cap_radii[nearest_idx] if cap_radii else 50e-6`) but line 416 then does an unguarded
     `cap_radii[nearest_idx]`. MEASURED:
     `try_capillary_entry(bot, [0.05], [], rng)` raises `IndexError: list index out of range`.
     So does the ragged case `cap_positions=[0.01, 0.05], cap_radii=[8e-6]`. The `50e-6` fallback
     on line 411 is therefore **unreachable in any surviving execution**: whenever it is used, the
     next line crashes. It is dead code protecting nothing.
  2. **No re-entry guard.** MEASURED: the substring `visited_caps` does not appear anywhere inside
     this function. `BotState.visited_caps` exists precisely to prevent re-entry, and
     `sim_engine.py` initialises it, but this function does not consult it, does not add to it, and
     does not check `bot.in_tissue`. Given the project's own recorded 1.9x to 5.9x re-entry
     inflation of kill counts, an entry gate with no visited-set check is directly implicated in
     the headline number being untrustworthy.
  3. **Entry is 1D in arc length; `theta` is ignored.** `distances = |cs - bot.s|` uses arc length
     only. A real arteriole mouth occupies a specific circumferential position on the lumen wall.
     As written, a bot on the far side of the vessel enters a mouth it is physically 2.6 mm of
     circumference away from. `BotState.theta` is tracked (and `sim_engine` even advances it with
     Dean flow and Brownian torque) and then discarded at the one place it would matter most.
  4. **The fit test compares the wrong length scale.** `BOT_R = 1.5 um` is the **helix radius**;
     the bot is `BOT_LENGTH = 20 um` long. MEASURED, the test admits any capillary of diameter
     >= 3.16 um. A 20 um long rigid helix does not navigate a 3.2 um capillary. The comparison is
     dimensionally consistent (radius vs radius) so it is not a unit error, but it under-constrains
     the geometry by ignoring the dominant dimension.
  5. Naming: `try_*` implies a pure attempt, but it mutates six fields of `bot` on success. Callers
     must not retry. Acceptable, but undocumented.
- **Called by**: `sim_engine.py:473`.
- **VERDICT**: FIX. (a) Guard line 416 the same way line 411 is guarded, or validate
  `len(cap_radii) == len(cap_positions)` on entry and fail loudly. (b) Consult and update
  `bot.visited_caps` here, and check `bot.in_tissue`. This is the single change most likely to
  move the honest kill number. (c) Gate on `theta` proximity to the mouth, or state explicitly in
  the paper that entry is modelled as axially gated only. (d) Cite the `0.95` confinement factor
  and reconsider it against `BOT_LENGTH`.

### `step(bot, centerline, flow_velocity, tissue_stiffness, gap, dt, rng)` (line 430)
- **Purpose**: a self-contained single-timestep integrator for one bot. Presented by the module
  docstring as "the core simulation loop for one bot".
- **Signature**: `(BotState, centerline, flow_velocity: m/s, tissue_stiffness: Pa, gap: m,
  dt: s, rng) -> None`.
- **Math / physics**: sequences `update_coating`, `check_immune_capture`, `compute_wall_forces`
  (overdamped `dr = F/gamma dt`), `compute_axial_velocity`, radial clamp, pin test, state
  transition, `update_evidence`, `to_3d`. The overdamped Euler step `dr = F/gamma * dt` is the
  correct low-Reynolds form.
- **Citation status**: N-A (orchestration), except the `3000` Pa tumor-state trigger on line 491,
  which is an **UNCITED literal** duplicated from `sim_engine.py:373`.
- **Correctness**: this function is dead, and if it were revived it would be wrong.
  1. **Never called.** MEASURED: `sim_engine.py:75` imports it as `bot_step` and that alias appears
     nowhere else in the repo. `run_hero` inlines its own version of this loop
     (`sim_engine.py:272-508`). Nothing else imports `bot`.
  2. **It would silently use default geometry.** Line 480 calls
     `compute_axial_velocity(bot, flow_velocity, gap=gap, t=bot.time)` without `r_frac` or
     `R_vessel`, so it takes the defaults `r_frac=0.99` and `R_vessel=1.332e-3` regardless of where
     the bot actually is. `sim_engine.py:329-333` correctly passes the live `rf_actual` and `cp.r`.
     So the dead copy and the live copy do different physics.
  3. **Stale `gap`.** `gap` is a function argument, computed by the caller before the move. Line
     488 tests `bot.pinned = gap < 0.5 * UM` after `bot.r` has been updated and clamped, using the
     pre-move gap. `sim_engine.py:369-370` recomputes gap after the clamp, and uses a `5.0 * UM`
     threshold, not `0.5 * UM`. Two different pinning criteria for the same bot, 10x apart.
  4. `update_evidence(bot, tissue_stiffness, dt)` at line 495 omits `rng`, so this path is
     noise-free while production is not.
  5. `flow_velocity` is passed straight into the parameter that `compute_axial_velocity` ignores,
     so it is doubly dead.
  6. No `dt` is threaded into `check_immune_capture`, which uses the global `DT`.
- **Called by**: nothing. Imported once, at `sim_engine.py:75`, and never invoked.
- **VERDICT**: QUARANTINE. Mark the function
  `# NOT ON PRODUCTION PATH. run_hero (sim_engine.py:272-508) inlines its own loop and this copy
  has diverged: default r_frac/R_vessel, stale gap, 0.5um vs 5um pin threshold, no rng.
  Do not use without reconciling. (audit 2026-08-02)`, and mark the unused import at
  `sim_engine.py:75`. Do not delete. Also correct the module docstring at lines 6-14, which
  describes this dead function as the core loop.

---

## Cross-cutting: unused module-level imports

MEASURED by AST analysis, these are imported at `bot.py:22-29` and never referenced anywhere in
the file:

`OMEGA`, `B_FIELD`, `EVIDENCE_RATE_TUMOR`, `MU_WALL`, `K_BOLTZMANN`, `T_BODY`, `HEMATOCRIT`.

Two of these matter beyond tidiness:
- `OMEGA` and `B_FIELD` are exactly the quantities the `update_evidence` docstring's back-EMF
  derivation is written in terms of (`tau_magnetic = m B`, rotation at `omega`). They are imported
  and never used, which is direct evidence that the documented model was never implemented.
- `MU_WALL` is imported while `compute_axial_velocity` hardcodes `mu_wall: float = 0.30` as a
  default argument. The cited constant sits unused next to its uncited duplicate.

**VERDICT**: CITE/FIX. Mark each unused import `# UNUSED (audit 2026-08-02)` rather than deleting,
per the no-deletion rule, and wire `MU_WALL` into the signature default.

---

## Summary

### Counts
- **Entries audited: 16** (6 module-level constants, 1 class, 9 functions).
- **KEEP: 5** (`STATE_TRAVEL`, `STATE_TUMOR`, `STATE_CAP`, `STATE_DONE`, `STATE_NAMES`)
- **FIX: 7** (`BotState`, `compute_wall_forces`, `faxen_wall_correction`, `local_gamma`,
  `compute_axial_velocity`, `update_evidence`, `try_capillary_entry`)
- **QUARANTINE: 3** (`STATE_QUEUE`, `step`, plus the duplicate pair
  `update_coating` / `check_immune_capture` which are also FIX-then-quarantine)
- **CITE: 1 cross-cutting item** (the 7 unused imports block) plus the uncited-number list below,
  which spans 5 of the FIX entries.

Note on double-counting: `update_coating` and `check_immune_capture` are counted once each under
QUARANTINE/FIX because they need a docstring or constant fix *and* a dead-path marker.

### Top defects, most serious first

1. **`bot.py:214-289` (signature line 214, body line 244).** `compute_axial_velocity` accepts
   `v_flow` and never reads it. MEASURED: identical output for `v_flow = 0` and `v_flow = 999`.
   `sim_engine.py:331` feeds it `blood.blood_velocity(...)`, which is discarded, and an internal
   parabola built from `V_CENTER` with `PULSE_AMP = 0.30` is used instead of `blood.py`'s
   `SYSTOLIC_RATIO = 1.6` (amplitude 0.60). **Why it matters**: the paper's blood flow model does
   not reach the hero bot. Two pulsatility amplitudes 2x apart coexist, and no future improvement
   to `blood.py` can change a hero result.

2. **`bot.py:231`.** The docstring asserts "This produces avg_v ~ 167 um/s matching the verified
   20K trial." MEASURED at the exact pinned position `sim_engine.py:371` enforces, over all 394
   real centerline radii: **mean 506.5 um/s** (min 385.3, max 1511.2). **Why it matters**: transit
   speed sets how many branch mouths a bot passes per unit time, so a 3x error in the stated
   calibration undermines every derived encounter and dose number. Either the docstring is stale
   or the calibration was never re-run after a change.

3. **`bot.py:390-427`, crash at line 416 and missing guard throughout.** `try_capillary_entry`
   raises `IndexError` (MEASURED) whenever `cap_radii` is empty or shorter than `cap_positions`,
   which makes the `50e-6` fallback on line 411 unreachable. Separately and more seriously, it
   **never consults `bot.visited_caps` or `bot.in_tissue`**, so the same bot can re-enter the same
   branch without limit. **Why it matters**: this is the entry gate. The project already records
   1.9x to 5.9x re-entry inflation of kill counts, and this is where that inflation is produced.

4. **`bot.py:353-362` and the wrong worked example at 359-361.** `update_evidence` implements
   `signal = min((2000 + 0.5*max(0, E - 5000)) / 12000, 1)` while its docstring derives a back-EMF
   phase-lag model that is dimensionally inconsistent (`Pa.m^2 / (A.m^2.T)` has units of 1/m, not
   radians) and is not implemented at all. MEASURED, the in-code example that claims tumor signal
   0.65 substitutes 500 where the code uses 5000; the real value is **0.4583**, so the margin over
   the 0.35 threshold is **0.108, not ~0.30**. **Why it matters**: this function *is* the
   tumor/healthy discriminator that produces the 98.7 % selectivity headline, and its documented
   safety margin is overstated nearly 3x. `MAG_MOM`, `B_FIELD` and `OMEGA` are imported and never
   used, which confirms the back-EMF model was never coded.

5. **`bot.py:257-289` and `bot.py:188-200`.** The advertised force-based Coulomb friction model
   changes the result by **0.0500 %** (MEASURED: 492.4404 um/s at mu=0.30 vs 492.6868 um/s at
   mu=0), and `faxen_wall_correction` returns its hardcoded `0.65` floor at every gap the hero bot
   occupies (MEASURED: floor active below 0.88 um gap; the bot is pinned at 0.1 um), so its cited
   Faxen polynomial never executes and is in any case missing the standard `-(1/16)lam^5` term and
   is the drag-mobility series, not a flow-velocity ratio. **Why it matters**: the pinned branch
   reduces to `v_eff = 0.65 * v_local`. The paper cannot claim a resolved friction and lubrication
   model on this code.

6. **`bot.py:163` (and `constants.py:76,121`).** `grad(B) = 8.875 T/m` is hardcoded here, and the
   reference offered for the magnetics (Gervasoni 2024, ETH Navion, "30 mT at 1 T/m") supports a
   gradient **8.9x smaller**. In the same physics step, line 163 uses `MAG_MOM * 8.875 =
   1.084e-10 N` while line 259 uses `F_GRAD_0 = 1.054e-10 N` for the same force. **Why it
   matters**: the pinning force is the premise of the entire wall-crawling therapy, and it is both
   uncited at the value that is used and internally inconsistent by 2.85 %.

7. **`bot.py:141` (unused `bot` arg) and `bot.py:259`.** `compute_wall_forces` never reads `bot`
   (MEASURED: runs with `bot=None`), so the PPO's `bot.gradient` command steers the axial friction
   but has **zero effect on radial pinning**. `sim_engine.py:365-371` then overwrites the radial
   result with a geometric snap every timestep anyway. **Why it matters**: the controller's action
   space is only half-connected to the physics, and the half that is connected is the half that
   barely matters (see defect 5).

8. **`bot.py:287`.** `v_grav = BOT_MASS * G_AXIAL / GAMMA_0` neglects buoyancy. MEASURED: 7.248
   um/s vs the correct buoyant 5.081 um/s, a **1.43x overstatement**. The adjacent comment claims
   the term is "scaled by local drag" while the code divides by the global `GAMMA_0`. **Why it
   matters**: a settling velocity computed as if the bot were falling in vacuum is a straightforward
   physics error in a paper, and it is 7 % of the bot's total speed budget.

9. **`bot.py:269-275`.** The protein corona multiplier is applied to the driving drag force but not
   to the drag coefficient, so algebraically `v_eff -> 1.3 * v_faxen`: the bot ends up outrunning
   the fluid dragging it. MEASURED magnitude at t = 1200 s is only **0.072 %** (4.8 % at 24 h), so
   this is currently harmless, but the model's sign is wrong.

10. **`bot.py:209` vs `bot.py:244`.** `local_gamma` uses `4 V_CENTER / R` (the mean-velocity
    Poiseuille wall shear rate) while `compute_axial_velocity` uses `V_CENTER (1 - rf^2)` (treating
    `V_CENTER` as the peak). One of them is 2x wrong. MEASURED viscosity impact at rf = 0.99:
    3.494 vs 3.710 mPa.s, **5.8 %**. Compounding this, `local_gamma` uses `BOT_R = 1.5 um` while
    `GAMMA_0` uses `R_EFF = 1.8 um` (MEASURED ratio 1.200), so the bot has three different
    hydrodynamic radii depending on which axis you ask about.

11. **`bot.py:124` vs `constants.py:241`.** `check_immune_capture` hardcodes `1e-5` and multiplies
    by `DT`, treating it as a per-second rate; `constants.IMMUNE_HALT_PROB = 1e-5` is documented as
    a per-**timestep** probability. Factor-500 semantic disagreement. MEASURED under the code's
    reading, total capture probability over the 20-minute window is **0.0012**, i.e. immune capture
    is effectively switched off. Currently masked because production uses
    `immune.process_macrophage_interaction` instead, but the constant's documented meaning is
    contradicted by the only code that reads it.

12. **`bot.py:101` and `immune.py:298`.** Both claim coating at "~99.97%" after 20 minutes.
    MEASURED: **99.76 %**, a factor of 10 error in the decrement, duplicated verbatim in two files.
    Small in effect, but it is a stated number in a safety-relevant model, present twice.

### Uncited numbers (the paper's weakest points in this file)

Every literal below is a bare magic number at the cited line with no derivation and no source. 22
distinct values.

| # | Value | Site | What it controls |
|---|---|---|---|
| 1 | `8.875` (T/m) | `bot.py:163` | magnetic pinning force. Cited reference (Navion, 1 T/m) supports 8.9x less |
| 2 | `0.5` (`correlation`) | `bot.py:357` | the entire tumor/healthy sensing contrast |
| 3 | `2000.0` (`E_wall_base`, Pa) | `bot.py:353` | baseline sensor signal (comment names Sack 2013, NOT VERIFIED) |
| 4 | `12000.0` (Pa normaliser) | `bot.py:362` | sensor full-scale; duplicates `TUMOR_STIFFNESS` as a literal |
| 5 | `5000.0` (`E_healthy_base`, Pa) | `bot.py:354` | sensor zero point; duplicates `HEALTHY_STIFFNESS` as a literal |
| 6 | `0.65` (Faxen floor) | `bot.py:200` | the ONLY value this function ever returns in production |
| 7 | `0.95` (lam cap) | `bot.py:198` | unreachable, but uncited |
| 8 | `0.1 * a_particle` (gap regulariser) | `bot.py:195` | unreachable, but uncited |
| 9 | `0.05` (flow noise sigma) | `bot.py:368` | sensor SNR |
| 10 | `0.03` (RBC collision noise sigma) | `bot.py:370` | sensor SNR |
| 11 | `0.001` (thermal noise sigma) | `bot.py:372` | sensor SNR |
| 12 | `0.5` (`tau_avg`, s) | `bot.py:379` | sensor response time, sets false-positive rate |
| 13 | `0.3` (free-swim propulsion factor) | `bot.py:284` | contradicts the file's own RFT chain, which gives 0.400 |
| 14 | `0.5` (gradient normaliser) | `bot.py:259` | maps PPO action to force |
| 15 | `25.0` (frequency normaliser) | `bot.py:278,283` | maps PPO action to propulsion; duplicates `constants.FREQ` |
| 16 | `0.30` (`mu_wall` default) | `bot.py:218` | duplicates the imported-but-unused `MU_WALL` |
| 17 | `0.95` (capillary fit factor) | `bot.py:416` | branch admission geometry |
| 18 | `50e-6` (fallback entry window, m) | `bot.py:411` | unreachable (line 416 crashes first) |
| 19 | `1e-5` (immune encounter rate) | `bot.py:124` | duplicates `IMMUNE_HALT_PROB` with opposite units |
| 20 | `3000` (tumor state trigger, Pa) | `bot.py:491` | duplicated at `sim_engine.py:373` |
| 21 | `0.5 * UM` (pin threshold, m) | `bot.py:488` | 10x smaller than `sim_engine.py:370`'s `5.0 * UM` |
| 22 | `1e-9` (gap floor, m) | `bot.py:166,168` | sets the vdW singularity cutoff, which caps `F_vdw` at 25 nN |

Two more that are cited upstream in `constants.py` but whose `constants.py` entries carry **no
reference line** and are therefore uncited in substance, and which this file depends on directly:
`PULSE_AMP = 0.30` (`constants.py:256`) and `WOMERSLEY_PHASE_COEFF = 0.35` (`constants.py:257`).
`PULSE_AMP = 0.30` additionally contradicts `SYSTOLIC_RATIO = 1.6` (amplitude 0.60) used by
`forces.womersley_velocity`.

### What I did not check
- I did not open any cited paper (no network access). Formula-vs-standard-form was checked from my
  own knowledge of each named model; bibliographic entries were not verified and are marked
  CITED-BUT-UNVERIFIED where that matters.
- I did not run a full `run_hero` trial. The 506.5 um/s figure is a direct evaluation of
  `compute_axial_velocity` at the pinning rule `sim_engine.py:371` enforces, across all 394 real
  centerline radii. I did read `sim_engine.py:365-371` and confirm the bot is clamped into a 5 um
  wall band every step, so it is pinned by construction, but a full-trial average could still
  differ if `run_hero` terminates early or spends time in `STATE_CAP`.
- I did not audit `forces.py`, `blood.py`, `immune.py`, `interstitial.py` or `sim_engine.py`
  themselves. Where I state their behaviour, it is from reading the specific lines cited.
- I made no changes to any file other than this report.
