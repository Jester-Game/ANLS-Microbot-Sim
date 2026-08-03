# Audit: `sim_engine.py` lines 1 to 1000 (the FULL-PHYSICS single-bot path)

Scope: module header, imports, `SimConfig`, `TrialResult`, `SwarmResult`, `build_centerline`,
`run_hero_trial` in full, `run_trial`, and the deprecated `run_swarm`.

Auditor rules applied: nothing asserted that was not read or executed. Every claim marked
VERIFIED was produced by running code in the project environment
(`env -u PYTHONPATH OMP_NUM_THREADS=1 /Users/sid/miniforge3/envs/chrono_env/bin/python`).
Claims I could not check are marked UNVERIFIED and named as such. Nothing is proposed for
deletion; everything useless is marked QUARANTINE.

---

## Evidence runs performed for this audit

All of the following were executed, not inferred.

| Check | Command result |
|---|---|
| `round(cp,4) in tumor_cap_positions` for all 30 cap positions | `[False]*30` (VERIFIED) |
| `compute_axial_velocity` with `v_flow=0` vs `v_flow=999` | identical `6.0332e-4 m/s`, the argument is ignored (VERIFIED) |
| Hero wall axial speed at `r_frac=0.9988`, `gap=0.1um` | `603 um/s` (docstring in `bot.py:231` claims "~167 um/s") (VERIFIED) |
| `rbc_train_blocking(0.39e-3, ...)` sampled 20000x | `{1.0}`, a constant no-op at hero branch radii (VERIFIED) |
| `fahraeus_lindqvist_ratio(780.0)` (hero branch diameter) | `1.0`, no-op (VERIFIED) |
| IFP velocity term `ifp_grad * A_bot / GAMMA_0` at 0.1 to 3 mm from tumor centre | `0.66` to `19.8` in units the code treats as m/s, vs a base cap speed of `4.54e-5 m/s`; the `max(...)` floor therefore always wins (VERIFIED) |
| 60 s hero run, `guidance='evidence'` | final state = TUMOR at `s=23.2 mm`, i.e. 30 mm away from the tumour centre; evidence plateau `0.169` (VERIFIED) |
| 400 s hero run, `guidance='evidence'`, real `VoxelTumorGrid` | 3 cancer / 0 healthy kills, 3 cap entries (caps 1,2,3), trajectory samples `15965` vs `16666` expected (VERIFIED) |
| 400 s hero run, `guidance='none'` | 0 cap entries, trajectory samples `288` vs `16666` expected (VERIFIED) |

---

## 1. Module header docstring (lines 1 to 22)

- **Purpose**: tell a reader which of the three run paths the paper's numbers come from, and
  warn about the known kill-pipeline defect.
- **Signature**: N-A.
- **Math / physics**: N-A.
- **Citation status**: N-A. It does point at `vault 08-Codebase/CRITICAL-2026-07-26-kill-pipeline.md`,
  which I did not open (outside the repo tree given to me). UNVERIFIED.
- **Correctness**: two claims in it are wrong for the hero path as written.
  1. Line 9 to 11 says `run_hero_trial` uses "Womersley and Dean flow". The Womersley result
     **is computed and thrown away**: `blood_velocity()` at line 287 produces `v_flow`, which is
     passed to `compute_axial_velocity` at line 330, and that function never reads its `v_flow`
     parameter (VERIFIED empirically, see table above). The bot is driven by a quasi-steady
     parabolic profile with an ad-hoc phase lag (`bot.py:242-244`), not by Womersley.
  2. Line 9 says "every force in forces.py/bot.py". Three of those forces are numerically inert
     in this path: Fahraeus-Lindqvist (ratio = 1.0), RBC train blocking (multiplier = 1.0), and
     the IFP term (always saturates the 10 % floor). All VERIFIED.
- **Called by**: nothing (documentation).
- **VERDICT**: FIX. Change "Womersley and Dean flow" to state that Womersley is computed but
  unused by the axial update, and list the three inert forces, until the code is fixed.

## 2. `import os` (line 24) and the orphan string literal (lines 25 to 48)

- **Purpose**: `os` is used by `run_trial` (`os.listdir`, `os.path`). The string at 25 to 48 was
  once the module docstring; it now sits after an import statement so Python evaluates it as a
  bare expression and discards it. It is not reachable as `__doc__`.
- **Signature**: N-A.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: the orphan literal contains stale usage advice:
  `from sim_engine import SimConfig, run_trial, run_swarm` and `results = run_trial(config)`.
  `run_swarm` raises `NotImplementedError` on the first line of its body (line 811), so the
  advertised import is a trap. Also it lists a module `traffic.py` and `ai_models.py` as part of
  the architecture of this path; neither is used by `run_hero_trial`.
- **Called by**: `os` is used at lines 712, 729, 730, 734. The string is used by nothing.
- **VERDICT**: QUARANTINE the string literal (mark it dead, do not delete). KEEP `import os`.

## 3. Module import block (lines 49 to 93)

- **Purpose**: pull in constants, geometry, bot state machine, flow, tumour, lysis, PPO, immune.
- **Signature**: N-A.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: the following names are imported and never used anywhere in the file
  (checked by grep over the whole 1597-line file, so this includes `run_swarm_fast`):
  `K_PER_CELL`, `FREQ`, `B_FIELD`, `HEART_RATE_HZ`, `COMPLIANCE_AMP`, `ARTERY_LENGTH`,
  `BOT_MASS`, `compute_contact_stress`, `check_lysis`, `capillary_squeeze_contact`,
  `contact_probability`, `KPotassiumTracker`, `clamp_radial_position`, `wall_distance`,
  `load_ppo`, `build_ppo_state`, `corona_drag_multiplier`, `step as bot_step`,
  `local_viscosity`, `shear_rate_at_wall`.
  `bot_step` is the single most important one: `bot.step()` is the documented "core simulation
  loop for one bot" (`bot.py:430-504`) and `run_hero_trial` **does not call it**. It reimplements
  the same physics inline with different constants (pinning threshold `5*UM` here vs `0.5*UM` in
  `bot.py:488`). Two divergent copies of the same state machine is a correctness hazard.
- **Called by**: N-A.
- **VERDICT**: FIX (mark the 20 dead imports as unused; reconcile `bot.step` vs the inline copy,
  or mark `bot.step` QUARANTINE so nobody believes it is the live path).

---

## 4. `class SimConfig` (line 100)

- **Purpose**: one struct holding every knob for a run: bot counts, timing, seed, tumour
  placement, data paths, output control, and physics switches.
- **Signature**: dataclass. Units by field:
  `n_heroes`, `n_swarm` (count); `dt`, `max_time` (s); `seed` (int);
  `tumor_s_absolute` (m, arc-length, NOT a fraction despite the "fraction along artery, 0-1"
  comment on line 114); `centerline_csv`, `project_dir` (path); `save_trajectory` (bool),
  `trajectory_sample_rate` (steps), `output_dir`, `tag`; `use_ai`, `guidance`, `use_immune`,
  `use_dean` (switches); `healthy_stiffness` (Pa); `interstitial_dwell_time` (s);
  `sigma_rupture_cancer`, `sigma_rupture_healthy` (mN/m); `stream_port` (int), `stream_every` (steps).
- **Math / physics**: N-A (container).
- **Citation status**: mixed, see per-field notes below.
- **Correctness**: the container itself is fine. The defect is that **six fields silently do
  nothing in the hero path**, which is exactly the kind of thing that turns a sensitivity sweep
  into a null result that looks like a real one:

  | Field | Line | Status in the hero path |
  |---|---|---|
  | `tumor_s_absolute` | 115 | IGNORED. `run_trial:705` overrides it with the 3D-derived `53.688 mm`. The comment admits this. Only the dead `run_swarm:825` reads it. |
  | `healthy_stiffness` | 132 | IGNORED. `run_trial:705` builds `TumorConfig(center_s=...)` with no `stiffness_healthy`, so the sweep knob never reaches the tumour model. Only `run_swarm_fast:1054` uses it. |
  | `interstitial_dwell_time` | 133 | IGNORED. Line 594 passes the module constant `INTERSTITIAL_DWELL_TIME_S` instead. Only `run_swarm_fast:1491` uses the config field. |
  | `sigma_rupture_cancer` | 137 | IGNORED. Line 592 calls `simulate_interstitial` without it, so the function's own default is used. Only `run_swarm_fast:1493`. |
  | `sigma_rupture_healthy` | 138 | IGNORED, same as above. Only `run_swarm_fast:1494`. |
  | `output_dir`, `tag` | 124, 125 | Never read anywhere in the file. Dead. |

  The comment block at lines 134 to 136 explicitly frames `sigma_rupture_*` as "the MECHANICAL
  SELECTIVITY contrast" knob. Anyone sweeping it against the hero engine gets a flat line and
  would conclude the contrast does not matter. That is a scientific hazard, not a style nit.
- **Called by**: `run_trial`, `run_hero_trial`, `run_swarm_fast`, `training/train_ppo.py:6`.
- **VERDICT**: FIX. Either pass `config.interstitial_dwell_time`, `config.sigma_rupture_cancer`,
  `config.sigma_rupture_healthy` and `config.healthy_stiffness` through the hero path, or mark
  each field "fast-path only" in its comment. Mark `output_dir` and `tag` QUARANTINE.

### `SimConfig.sigma_rupture_cancer = 1.5` (line 137) and `sigma_rupture_healthy = 3.83` (line 138)

- **Purpose**: membrane rupture tensions that set the mechanical selectivity contrast.
- **Signature**: mN/m.
- **Math / physics**: not used here; they are thresholds compared against a computed membrane
  tension inside `interstitial.py`.
- **Citation status**: **CITED-BUT-UNVERIFIED for healthy, UNCITED for cancer.** The honest
  statement is already in `interstitial.py:357-367`: 3.83 mN/m is attributed to Tan 2011 with the
  note "Citation needs direct page/figure verification", and 1.5 mN/m is labelled ESTIMATED, with
  the source paper (PMC8152666) measuring resting tension 0.15 to 0.19 mN/m, not lysis tension.
  `sim_engine.py` restates the two numbers with no citation and no caveat at all. A reader of
  `SimConfig` alone would think they are measured.
- **Correctness**: no arithmetic error. The defect is provenance.
- **Called by**: `run_swarm_fast` only.
- **VERDICT**: CITE. Copy the `interstitial.py:357-367` caveat verbatim into `SimConfig`, or the
  paper will cite a number whose own source file calls it an estimate.

---

## 5. `class TrialResult` (line 149) and `TrialResult.summary` (line 159)

- **Purpose**: carry one hero bot's outcome (bot state, lysis tracker, immune state, trajectory,
  wall-clock, step count) and flatten it into a dict for printing.
- **Signature**: `summary() -> Dict` with `cancer_kills`, `healthy_kills` (counts),
  `selectivity_pct` (%), `k_safe` (bool), `final_state` (str), `evidence` (dimensionless 0 to ~1),
  `cap_entries` (count), `immune_encounters`, `immune_evasions` (counts),
  `coating_integrity` (0 to 1), `n_steps`, `wall_clock_s` (s).
- **Math / physics**: `selectivity()` = `cancer / (cancer + healthy) * 100` (`lysis.py:172-176`),
  returns 0.0 when there are no kills at all. That 0.0 is indistinguishable from "0 % selective";
  in my 400 s `guidance='none'` run it reported `selectivity_pct: 0.0` with zero kills of either
  kind (VERIFIED). A reader would read that as catastrophic off-target killing.
- **Citation status**: N-A.
- **Correctness**: `summary` reads `self.bot.evidence` and `self.bot.cap_entries`; both exist on
  `BotState`. No divide by zero (`lysis.selectivity` guards `total == 0`). The one real problem is
  the ambiguous 0.0 above.
- **Called by**: `run_trial:776`.
- **VERDICT**: FIX (return `None` or `float('nan')` for selectivity when there are zero kills, so
  "no kills" cannot be misread as "0 % selective").

## 6. `class SwarmResult` (line 176) and `SwarmResult.summary` (line 186)

- **Purpose**: intended to combine hero results with swarm totals.
- **Signature**: dataclass; `summary() -> Dict`.
- **Math / physics**: `selectivity_pct = total_cancer / max(total, 1) * 100`. The `max(total, 1)`
  guard is dimensionally wrong in spirit (it divides a count by a count-or-one) but numerically
  safe, and yields 0.0 when there are no kills, the same ambiguity as above.
- **Citation status**: N-A.
- **Correctness**: `config: SimConfig = None` is a mutable-default-style annotation violation
  (`None` is not a `SimConfig`); `summary` guards it with `if self.config else 0`.
- **Called by**: **nothing.** Grep over the repo (excluding `_QUARANTINE/` and `archive/`) finds
  only the definition at 177 and the type annotation at 179. `run_swarm_fast` returns an ad-hoc
  `class _R` object built at line 1560, not a `SwarmResult`.
- **VERDICT**: QUARANTINE. Mark it dead, or make `run_swarm_fast` return it so the production
  path has a typed result instead of an anonymous namespace.

---

## 7. `build_centerline(config)` (line 206)

- **Purpose**: obtain the artery centreline, preferring the real Blender-derived mesh.
- **Signature**: `SimConfig -> List[CenterlinePoint]`. Points carry `s, x, y, z` (m), `r` (m),
  `T` (unit tangent, dimensionless), `curvature` (1/m).
- **Math / physics**: none of its own. The synthetic fallback builds 200 points evenly spaced over
  `length = 0.242 m` with constant `r = ARTERY_RADIUS = 1.332e-3 m`, `T = [0,0,1]`, zero curvature.
- **Citation status**: `0.242 m` duplicates `ARTERY_LENGTH` from `constants.py:159` (which is
  itself annotated "242 mm arc-length along the curved centerline"). Here it is a bare literal
  even though `ARTERY_LENGTH` is imported at line 64 and otherwise unused. UNCITED as written.
- **Correctness**:
  - The `default_csv` branch (lines 218 to 220) is **unreachable** in practice: `centerline_csv`
    defaults to `'centerline_blender_FULL.csv'`, a truthy string, so line 215 always returns first.
    It is reachable only if a caller explicitly passes `centerline_csv=''` or `None`.
  - Same for the synthetic fallback at 223 to 235. It does print a loud warning, which is correct
    practice.
  - No try/except, so a missing CSV hard-fails. Correct per the project rule.
- **Called by**: `run_trial:697`, and `sim_engine.py:1039` region (`run_swarm_fast`) uses
  `load_centerline_from_csv` directly rather than this helper, so the two entry points do not
  share the loader. UNVERIFIED whether that matters; they resolve to the same file by default.
- **VERDICT**: FIX (use `ARTERY_LENGTH` instead of the literal `0.242`; mark lines 218 to 220 as
  effectively unreachable).

---

## 8. `run_hero_trial(config, centerline, tumor, seed, cap_positions, cap_radii, voxel_grid, dijkstra_3d, cap_branch_ids)` (line 242)

- **Purpose**: the reference "full physics" simulation of ONE bot, used to sanity-check the
  vectorised fast path and to produce visualisation trajectories.
- **Signature**:
  - in: `config` (SimConfig), `centerline` (list of CenterlinePoint, m), `tumor` (TumorConfig,
    `center_s` in m, `radius` in m, stiffnesses in Pa), `seed` (int),
    `cap_positions` (list of arc-lengths, m), `cap_radii` (list of branch radii, m),
    `voxel_grid` (VoxelTumorGrid or None), `dijkstra_3d` (dict branch-id -> list of 3D paths, m),
    `cap_branch_ids` (list of str).
  - out: `TrialResult`.
- **Math / physics**: a per-timestep explicit Euler integration of an overdamped (Stokes) bot:
  - radial: `dr = F_net / gamma_eff * dt` with `F_net = F_grad + |F_vdW| - |F_EDL|` from
    `bot.compute_wall_forces` (magnetic gradient + van der Waals + DLVO). Standard overdamped form,
    correct in structure.
  - axial: `bot.s += v_ax*dt + brown_ds`, with `v_ax` from `bot.compute_axial_velocity`.
  - Brownian: `F_brown = sqrt(2 k_B T gamma / dt)` (Einstein / Langevin, `forces.py:321-338`),
    applied as `dx = F_brown * N(0,1) / gamma * dt` on each of s, r, theta. This is the correct
    discrete Langevin displacement: substituting `F = sqrt(2 k_B T gamma/dt)` gives
    `dx = sqrt(2 k_B T dt / gamma) * N(0,1) = sqrt(2 D dt) * N(0,1)` with `D = k_B T / gamma`
    (Einstein relation). MATCHES the standard form.
  - Dean secondary flow: `v_dean = 0.01 * V_CENTER * (kappa * R) * (1 - rf^2)`, then
    `theta += v_dean / r * dt`. `blood.py:158-167` names Dean 1927. The `d/Rc` scaling is the
    correct leading-order form; the prefactor 0.01 is an uncited fitting constant
    (`DEAN_FACTOR`, `blood.py:156`, sourced to "monolith line 212", which is not a citation).
  - Womersley: computed at line 287 and DISCARDED (see defect D1).
  - Hertzian contact / membrane rupture: not done here; delegated to `interstitial.simulate_interstitial`.
- **Citation status**: mixed. Named-and-plausible: Murray 1926 (line 419), Pries 2005 (419),
  Nelson 2010 (435), Pries 1992/Fahraeus-Lindqvist (520), Jain 2005 for IFP (532), Secomb 1987 for
  RBC trains (545), Leverett 1972 for collision kicks (344), Goldman-Cox-Brenner 1967 for Faxen
  (via `bot.py:193`). Every one of those is CITED-BUT-UNVERIFIED as used here, and three of them
  (Fahraeus-Lindqvist, Secomb, Jain) reduce to no-ops or to a constant, see below.
- **Correctness**: multiple defects, listed as D1..D12 below.
- **Called by**: `run_trial:775` only. `training/train_ppo.py` reaches it indirectly through
  `run_trial`.
- **VERDICT**: FIX. Specific fixes are itemised per defect.

### Sub-block audit of `run_hero_trial`

#### 8.1 Initialisation (lines 251 to 270)

- **Purpose**: seed the RNG, place the bot 1 mm into the artery pinned to the wall, create the
  immune / lysis / DAMP trackers.
- **Math**: `bot.r = cp_start.r - BOT_R - 0.1e-6`, i.e. a 0.1 um standoff.
- **Citation status**: UNCITED. `s_start = centerline[0].s + 0.001` (1 mm) and the `0.1e-6` gap
  are bare literals. The production fast path spawns at a catheter position `s = 5 mm`
  (per `CLAUDE.md`), so the two engines do not even start the bot in the same place. That alone
  breaks the "hero checks the abstraction" claim in the module header.
- **Correctness**: `tumor_cap_positions` (line 253) and `tumor_branch_ids` (line 254) are
  duplicated verbatim at lines 750 to 751 and 835 to 836. Three copies of a physical fact.
- **VERDICT**: FIX (single source of truth for the tumour cap set; align the spawn position with
  the fast path or document why they differ).

#### 8.2 `tumor_cap_positions` membership test (lines 253, 487, 752, 837) - HARD BUG

- **Purpose**: decide whether the branch the bot just entered is tumour-feeding.
- **Math**: `round(cap_positions[cap_idx], 4) in tumor_cap_positions`.
- **Correctness**: **this is always False.** The set holds 5-decimal values
  (`0.04784, 0.05097, ...`); `round(0.04784, 4)` is `0.0478`, which is not in the set.
  VERIFIED: `[round(c,4) in tumor_cap_positions for c in cap_positions]` returns `[False]*30`.
  The tumour flag survives only because the parallel branch-id test
  (`str(bid) in tumor_branch_ids`) happens to work for cap indices 0 to 4.
  Consequence: caps at `0.06963, 0.07252, 0.07683` are listed in `tumor_cap_positions` as
  tumour-feeding but are flagged **healthy** at runtime, because their branch ids
  (`'27', '29', '30'`) are not in `tumor_branch_ids`. If the bot entered one it would be scored
  with the healthy cap speed and, when `voxel_grid` is None, with a healthy interstitial field.
- **Citation status**: the 8 gate positions are the ones `CLAUDE.md` pins as physics
  ("8 tumor gates: 47.84, 50.97, 53.08, 53.69, 66.07, 69.63, 72.52, 76.83 mm"). So the code
  disagrees with the project's own physics rule for 3 of the 8.
- **VERDICT**: FIX. Use `round(cp, 5)` or a tolerance test (`min(abs(cp - g)) < 1e-5`), and
  reconcile the 8-position set against the 5-element `tumor_branch_ids`.

#### 8.3 Immune block (lines 295 to 306)

- **Purpose**: stochastic macrophage capture.
- **Math**: `process_macrophage_interaction` uses
  `rate = rho_mac * pi*(R_bot + R_mac)^2 * (v_bot + v_mac)`, `p = rate*dt*ramp`, gated by
  `IMMUNE_ONSET_S = 300 s` with a 600 s linear ramp (`immune.py:99-130`). Standard kinetic-theory
  collision rate; the form MATCHES.
- **Citation status**: CITED-BUT-UNVERIFIED (Pixley 2012 for macrophage density and speed,
  Cabanach 2020 for zwitterion evasion). I did not check either source.
- **Correctness**: two problems.
  1. `damp_mult` is computed on line 297 and **never used**. Dead variable; the DAMP field
     therefore has zero effect on immune recruitment despite the comment claiming it does.
  2. The second positional argument of `process_macrophage_interaction` is `bot_velocity`, and
     line 299 passes `abs(v_flow)`, which is the **blood** velocity at the bot's radius, not the
     bot's velocity. At the wall these differ by roughly a factor of 1 to 2 in my runs, so the
     encounter rate is wrong by that factor. Wrong quantity, right units.
- **VERDICT**: FIX (pass the bot's own axial velocity; either apply `damp_mult` or mark it dead).

#### 8.4 Radial force integration and the wall clamp (lines 308 to 372) - SEVERE

- **Purpose**: move the bot radially under the force balance, then keep it inside the vessel.
- **Math**: `dr = F_net/gamma_eff*dt`, then `bot.r += brown_dr + collision_dr`, then
  ```
  bot.r = min(bot.r, R_new - BOT_R)
  bot.r = max(bot.r, R_new - BOT_R - 5*UM)
  pinned = gap < 5.0*UM
  if pinned: bot.r = R_new - BOT_R - 0.1e-6
  ```
- **Correctness**: the clamp confines `bot.r` to a 5 um band at the wall, so `gap <= 5 um` always,
  so `pinned` is true on every step except the measure-zero case `gap == 5 um` exactly, so
  **`bot.r` is overwritten with a deterministic constant every single timestep.** The radial force
  balance, the DLVO and van der Waals terms, the radial Brownian displacement and the blood-cell
  collision kick are all computed and then discarded. That is the whole radial half of the
  "full 23-force physics" promised in the docstring at line 246.
  This also means the `gradient`-driven pinning in `compute_axial_velocity` never has to compete
  with anything: pinning is imposed, not derived.
- **Citation status**: the `5*UM` band width and the `0.1e-6` standoff are UNCITED literals. Note
  `bot.py:488` uses a different pinning threshold (`0.5*UM`) for the same physical criterion.
- **VERDICT**: FIX. Either remove the unconditional re-pin on line 372 and let the force balance
  set `r` (with the clamp only as a hard boundary), or state plainly in the docstring that the
  hero path imposes wall pinning and that its radial forces are diagnostic only.

#### 8.5 Axial velocity call (lines 328 to 332) - SEVERE

- **Purpose**: advance the bot along the artery.
- **Math as implemented** (`bot.py:214-289`, since the call just forwards):
  `v_local = V_CENTER * (1 + PULSE_AMP*sin(omega t + phi)) * max(0, 1 - rf^2)` with
  `phi = -WOMERSLEY_PHASE_COEFF*(1 - rf^2)`; `gamma` from Casson viscosity at
  `shear = 4 V_CENTER pulse / R * rf`; drag multiplied by lubrication and glycocalyx factors;
  when pinned, `f_fric = mu*F_GRAD`, `v_eff = max(0, gamma*v_faxen - f_fric)/gamma`, then
  `+ v_prop + v_grav`.
- **Named models**: parabolic Poiseuille profile with a sinusoidal amplitude and a linear phase
  lag. This is **not** the Womersley solution (which is a Bessel-function profile with a
  radius-dependent amplitude AND phase set by the Womersley number alpha). It is a phenomenological
  stand-in. DEVIATES from the standard form.
- **Correctness**: the `v_flow` argument (the actual `blood.blood_velocity` Womersley result) is
  **never read** inside the function. VERIFIED: passing `v_flow=0` and `v_flow=999` returns the
  identical `6.0332e-4 m/s`. So `blood_velocity` at line 287 is pure dead compute in the axial
  direction (it is still used for the immune rate and for the collision-kick relative velocity).
  Separately, the resulting wall speed is `603 um/s`, while `bot.py:231` claims this function
  "produces avg_v ~ 167 um/s matching the verified 20K trial". The docstring's calibration claim
  is false at the operating point the hero path actually uses (VERIFIED).
- **Citation status**: `PULSE_AMP = 0.30` and `WOMERSLEY_PHASE_COEFF = 0.35`
  (`constants.py:256-257`) are UNCITED. `mu_wall=0.30` is passed as a literal on line 332 even
  though `MU_WALL = 0.30` exists in `constants.py:204`.
- **VERDICT**: FIX. Either feed `v_flow` into `compute_axial_velocity` and delete the internal
  re-derivation, or stop calling `blood_velocity` for the axial update and stop calling the model
  "Womersley" in the header. Also correct the `~167 um/s` claim.

#### 8.6 `stiffness > 3000` state transition (line 373) - SEVERE

- **Purpose**: switch the bot from TRAVEL to TUMOR so it starts accumulating evidence.
- **Math**: `if bot.state == STATE_TRAVEL and stiffness > 3000: bot.state = STATE_TUMOR`.
- **Correctness**: `tissue_stiffness` returns `tumor.stiffness_healthy` far from the tumour, and
  `HEALTHY_STIFFNESS = 5000 Pa` (`constants.py`, Discher 2005). `5000 > 3000`, so **the condition
  is true everywhere in the vessel** and the bot enters STATE_TUMOR on the first step.
  VERIFIED: a 60 s run ends in state TUMOR at `s = 23.2 mm`, 30 mm away from the tumour centre at
  `53.7 mm`. The TRAVEL/TUMOR distinction is therefore vestigial: it has no gating effect at all.
  The identical bug exists in `bot.py:491`.
  The saving grace is that `update_evidence` still discriminates (`E_wall = 2000 + 0.5*max(0,
  stiff - 5000)` gives signal `0.167` at healthy vs `0.458` at the 12 kPa core, against a
  threshold of 0.35), so entry selectivity is preserved. But it is preserved by the evidence
  gate alone, not by the state machine.
- **Citation status**: `3000 Pa` is UNCITED and appears to be a leftover from when
  `HEALTHY_STIFFNESS` was 500 Pa (see the stale comment at `bot.py:359-361` that still says
  "At healthy (500Pa)").
- **VERDICT**: FIX. Raise the threshold above `HEALTHY_STIFFNESS` (a value near 9400 Pa is what
  the evidence gate effectively uses) or drive the transition off `is_in_tumor`.

#### 8.7 Continuous coil control (lines 379 to 388)

- **Purpose**: 2 Hz PPO adjustment of the coil.
- **Math**: `ppo_continuous_control` returns a steer bias in {0, 1}; here
  `bot.r += steer * F_GRAD_0 * DT / GAMMA_0`, clipped to `[0, ARTERY_RADIUS - BOT_R]`.
- **Correctness**:
  - The steering is applied only `if config.guidance == 'ppo'`, but `SimConfig` documents the
    legal values as `'none' | 'evidence' | 'ai'` (line 129). So with the documented settings the
    branch is **unreachable** and the PPO output is discarded. Only the side effects
    (`bot.gradient`, `bot.frequency` ratcheting up inside `ppo_continuous_control`) survive.
  - Even if reached, the update writes `bot.r` and is then overwritten by the wall clamp at
    lines 364 to 372 on the same step. Double-dead.
  - Uses the module-level `DT` and `GAMMA_0` rather than `config.dt`, so a run with a non-default
    `dt` silently uses the wrong step here.
  - `step_i % int(0.5/config.dt)`: `ZeroDivisionError` if `config.dt > 0.5`. Low risk, real.
  - `bot.gradient` and `bot.frequency` only ever increase inside `ppo_continuous_control`
    (`ppo_integration.py:266-270`), never decay. A one-way ratchet is not a controller.
- **Citation status**: `0.5/dt` (2 Hz cadence) and the `0.01` steer deadband are UNCITED.
- **VERDICT**: FIX (use `config.dt` and `config.guidance` consistently, or mark the block
  QUARANTINE as unreachable under documented settings).

#### 8.8 `bot.emf_signal` / `bot.phase_lag` (lines 399 to 400)

- **Purpose**: appear to stage sensor readings for the AI guidance mode.
- **Math**: `emf_signal = stiffness * 1e-9`; `phase_lag = 7.4 if stiffness < 3000 else 30.0`.
- **Correctness**: both attributes are written and **never read** by anything (grep over the repo:
  the only other `phase_lag` uses are `emf_environment.EMFSensor.phase_lag`, a different
  function computed from `E_wall`, used by `ppo_integration` and `run_swarm_fast`). Also,
  `stiffness < 3000` is never true (see 8.6), so `phase_lag` is always 30.0.
- **Citation status**: `1e-9`, `7.4` and `30.0` are UNCITED magic numbers with no stated units
  (degrees? radians? Volts?).
- **VERDICT**: QUARANTINE (dead writes) or FIX to call `EMFSensor.phase_lag`, which is the real model.

#### 8.9 The `continue` statements at 423, 449 and 472 - SEVERE CONTROL-FLOW BUG

- **Purpose**: skip the branch-entry attempt when the bot is too far from a mouth / has already
  visited it / declined to enter.
- **Correctness**: these `continue`s are inside the `for step_i in range(n_steps)` loop, so they
  skip the **rest of the timestep**, not just the entry logic. Specifically they skip:
  - line 504, "check if overshot artery" (so the bot is never marked DONE and the run never
    terminates early),
  - lines 654 to 668, trajectory recording,
  - line 671, `damp_field.update(t)`,
  - line 674, `lysis_tracker.k_tracker.clear(config.dt)`, which is the **renal potassium
    clearance**. Skipping it inflates the modelled serum K+ and biases the `k_safe` flag toward
    unsafe.
  VERIFIED empirically: 400 s run, `guidance='none'`, recorded `288` trajectory samples where
  `16666` were expected, i.e. 98.3 % of timesteps skipped their end-of-step work. With
  `guidance='evidence'` it was `15965` vs `16666`.
- **Citation status**: N-A.
- **VERDICT**: FIX. Replace the three `continue`s with a structured skip (a flag or a nested
  function) so the end-of-step bookkeeping always runs.

#### 8.10 Murray's law entry probability (lines 408 to 472)

- **Purpose**: decide whether the bot enters the nearest arteriole mouth.
- **Math as implemented**:
  ```
  flow_frac = (cap_opening_r / parent_r)**3          # parent_r = 1.25e-3 m
  x         = (evidence - EVIDENCE_THRESHOLD) / 0.1
  p_steer   = 0.5 / (1 + exp(-x))          if x > -10 else 0
  entry_prob= min(0.85, flow_frac + p_steer * (1 + N(0, 0.3)))
  ```
- **Named model**: Murray's law (Murray 1926). `Q_branch/Q_parent = (d_b/d_p)^3` is the correct
  consequence of Murray's law **only if** the tree satisfies `d_p^3 = sum_i d_i^3`. The radii here
  are measured from a real mesh and are not guaranteed to satisfy that, so the normalisation is an
  assumption layered on measured data. That should be stated. Structure MATCHES the standard form,
  applicability is UNVERIFIED.
- **Correctness**:
  - The inline comment at lines 430 to 431 says `flow_frac = (75/1250)^3 = 2.16e-4`. With the real
    radii now used (`cap_radii[0] = 0.39 mm`), `flow_frac = (0.39/1.25)^3 = 3.04e-2`, two orders
    of magnitude larger. The comment is stale by 140x.
  - Either way `flow_frac` is dominated by `p_steer` (up to 0.5). So the entry decision in
    `evidence` mode is driven by an uncited logistic heuristic, not by Murray's law, despite the
    22-line comment block that says otherwise.
  - `steer_factor` (line 457) is computed and **never used**. Dead variable carrying the uncited
    constants `3.0` and `6.0`.
  - `parent_r = 1.25e-3` is hardcoded while `ARTERY_RADIUS = 1.332e-3` and
    `ARTERY_RADIUS_EFF = 1.252e-3` exist in `constants.py`. Neither matches exactly.
  - `brownian_var = 1 + N(0, 0.3)` can be negative (about 0.04 % of draws), which would push
    `entry_prob` below `flow_frac`. Harmless but non-physical: a "Brownian variability" factor
    should be positive.
  - `bot.evidence *= 0.9` on refusal (line 471) is an uncited penalty that has no physical
    counterpart: a lock-in amplifier's output does not drop because a steering decision failed.
- **Citation status**: Murray 1926 and Pries 2005 named (CITED-BUT-UNVERIFIED, and, as shown,
  the cited term is numerically irrelevant). The logistic scale `0.1`, amplitude `0.5`, caps
  `0.5`/`0.85`, noise sigma `0.3`, decay `0.9`, proximity gate `0.002 m`, and the `75e-6` fallback
  radius are all UNCITED.
- **VERDICT**: FIX (correct the stale comment, use a constant for `parent_r`, mark `steer_factor`
  dead) and CITE (the logistic gate is the actual entry model and needs to be presented as the
  heuristic it is).

#### 8.11 `guidance='none'` is structurally incapable of entering a branch - SEVERE

- **Purpose**: `guidance='none'` is documented (line 129, and lines 391 to 396) as "pure Murray's
  law at every branch (no guidance)". It is the control arm against which steering is judged.
- **Correctness**: line 408 sets `evidence_ok = True`, and line 462 computes a Murray-only
  `entry_prob`. But the accepted decision then calls `try_capillary_entry`, whose **first line**
  is `if bot.evidence < EVIDENCE_THRESHOLD: return None` (`bot.py:397-398`). In `none` mode the
  bot never accumulates evidence above 0.35 outside the tumour core, so entry always returns None.
  VERIFIED: a 400 s hero run with `guidance='none'` produced **0 cap entries and 0 kills**, while
  the same run with `guidance='evidence'` produced 3 entries and 3 kills.
  So the "no guidance" control condition does not measure "physics without steering"; it measures
  a hard-coded refusal. Any claim of the form "guidance improves yield over Murray-only" that
  leans on this arm is comparing against a null.
- **VERDICT**: FIX. `try_capillary_entry` needs an explicit bypass for `guidance='none'`, or the
  hero path must stop advertising a Murray-only control.

#### 8.12 Capillary block: Fahraeus-Lindqvist, IFP and RBC blocking (lines 508 to 550) - SEVERE

- **Purpose**: set the bot's speed inside the branch, with three named corrections.
- **Math as implemented**:
  ```
  fl_ratio   = fahraeus_lindqvist_ratio(cap_r_local * 2e6)      # diameter in um
  base       = 45.4e-6 (tumor) or 58.3e-6 (healthy)             # m/s
  cap_speed  = base / max(fl_ratio, 0.5)
  ifp        = interstitial_fluid_pressure(d, R_t)              # ASSIGNED, NEVER USED
  A_bot      = pi * (1.5e-6)**2                                 # m^2
  ifp_grad   = 2 * 2000 * d / R_t**2                            # Pa/m
  v_ifp      = ifp_grad * A_bot / GAMMA_0
  cap_speed  = max(cap_speed*0.1, cap_speed - v_ifp)
  rbc_mult   = rbc_train_blocking(cap_r, progress, cap_speed, dt, rng)
  ```
- **Correctness**: three separate defects, all VERIFIED numerically.
  1. **UNIT ERROR in the IFP term.** `ifp_grad * A_bot` has units `Pa/m * m^2 = N/m`, a force per
     length, not a force. Dividing by `GAMMA_0` (`N s/m`) gives `1/s`, not `m/s`. The comment two
     lines above states the correct physics, `F_ifp = -grad(P) x V_bot` (pressure gradient times
     **volume**), so the code uses area where the comment uses volume. Numerically:
     `v_ifp` ranges from `0.66` to `19.8` against a base cap speed of `4.54e-5 m/s`, so
     `cap_speed - v_ifp` is hugely negative for any distance beyond about 7 um from the tumour
     centre and **`max()` always selects the `0.1 x cap_speed` floor**. The "Jain 2005 IFP model"
     is therefore, in practice, a hardcoded 10x slowdown in tumour branches. With the correct
     volume factor (`V_bot ~ 1.4e-17 m^3`) the term would be about `3.9e-5 m/s`, genuinely
     comparable to the cap speed, i.e. the physics would actually do something.
  2. `ifp` on line 537 is computed and discarded. Dead call to the cited function.
  3. **Both other corrections are no-ops at the radii this path uses.** The hero
     `cap_radii` are 0.22 mm to 0.87 mm, so `fahraeus_lindqvist_ratio(780 um) = 1.0` (VERIFIED)
     and `rbc_train_blocking` returns `1.0` for all 20000 sampled draws (VERIFIED, because
     `confinement = 8e-6/(2*0.39e-3) = 0.010 < 0.5`). Pries 1992 and Secomb 1987 are cited for
     terms that contribute exactly nothing.
  4. Naming: these are called "capillaries" throughout, but a 0.39 mm radius vessel is an
     arteriole, roughly 100x a true capillary radius. The `5e-6` fallback radius on lines 522 and
     547 (a genuine capillary value) sits in the same expression as the 0.39 mm real values. That
     inconsistency is what makes the FL and Secomb corrections silently inert.
- **Citation status**: `45.4e-6` and `58.3e-6 m/s` are described as "Force-balanced capillary
  speed (derived, not hardcoded)" and "see constants.py derivation", but they appear here as bare
  literals, not imports. I checked `constants.py` and found no `CAP_SPEED_TUMOR`/`_HEALTHY`
  symbol to import, so the claim "not hardcoded" is false as written. The `2000 Pa` central IFP is
  hardcoded rather than taken from `interstitial_fluid_pressure`'s `P_center` default, and the
  `0.1` floor and `0.5` fl floor are UNCITED.
- **VERDICT**: FIX (use bot volume not area; use the `ifp` value you already computed; import the
  cap speeds from `constants.py` or state they are hardcoded; mark FL and Secomb as inert at these
  radii, or apply them at true capillary radii).

#### 8.13 Interstitial kill episode (lines 553 to 620)

- **Purpose**: hand off to `interstitial.py` for the actual membrane-rupture kill model once the
  bot has spent `INTERSTITIAL_ENTRY_TIME = 5 s` in the branch.
- **Math**: places a virtual bot at `_bot_3d = artery_pos + unit(tumor_c - artery_pos) *
  min(3.0e-3, dist*0.5)`, builds an `InterstitialSpace` from the voxel grid, runs
  `simulate_interstitial` for `INTERSTITIAL_DWELL_TIME_S = 25 s`.
- **Correctness**:
  - The placement rule is a deliberate choice to land in the "viable zone (dist_norm 0.4 to 0.5)"
    with "70 % cancer density" (comment lines 574 to 578). That is targeting the model's own
    highest-yield shell by construction. It is defensible as a modelling choice but it is a
    **choice**, not a derivation, and the paper must say so: the kill count is conditioned on the
    bot being placed halfway to the tumour centre.
  - `InterstitialSpace.from_voxel_grid(..., max_time=20.0)` but `simulate_interstitial(...,
    dwell_time=INTERSTITIAL_DWELL_TIME_S=25.0)`. Two different dwell times for the same episode.
    I did not trace which one governs the loop; UNVERIFIED which wins.
  - The non-voxel fallback uses `n_cells=40` while `from_voxel_grid`'s own fallback uses 120.
    Two different tissue densities for the same tissue.
  - `voxel_grid.record_lysis(bot.pos_3d, ...)` is guarded by `hasattr(bot, "pos_3d")`, which is
    **always true** (`BotState.pos_3d` is a dataclass field defaulting to `zeros(3)`). But
    `pos_3d` is only ever updated inside the `if config.save_trajectory` block at line 654. With
    `save_trajectory=False` the kills are recorded at the world origin, far outside the tumour
    grid. Silent, seed-dependent corruption of the depletion bookkeeping.
  - **Fabricated telemetry**: lines 607 to 613 record every kill with
    `stress_pa=10397, cumulative_fatigue=4725` for cancer and `stress_pa=1250,
    cumulative_fatigue=27500` for healthy. These are constants, not the stresses
    `simulate_interstitial` actually computed. Any downstream analysis of the `LysisEvent` log
    (stress histograms, fatigue distributions) would be plotting four constants and calling them
    measurements. This is the single most publication-dangerous item in the file.
  - Kill counts do go through the real voxel field in this path. VERIFIED: a 400 s run reported
    `VoxelGrid->Interstitial: 120 cells (40 cancer)` three times. 120 is the cell cap, and 40/120
    is not the 72 % of the hardcoded fallback, so the hero path is reading real zoned composition
    here. That is a genuine difference from the documented 83.4 % fallback rate in the fast path.
    I did not measure the hero fallback rate over many seeds; UNVERIFIED in general.
- **Citation status**: `5.0 s` entry time, `3.0e-3 m` cap depth, `0.5` depth fraction, `20.0 s`
  vs `25.0 s` dwell, `40` cells, `999` sentinel, and the four fabricated stress/fatigue constants
  are all UNCITED.
- **VERDICT**: FIX (record the real per-kill stress from `_ir`, or leave the fields at 0.0 rather
  than filling them with plausible-looking constants; reconcile the two dwell times; set
  `bot.pos_3d` unconditionally).

#### 8.14 Capillary exit (lines 635 to 651)

- **Purpose**: leave the branch after 30 s, mark the fenestration as visited so it cannot be
  re-entered.
- **Math**: none; a timer and a set insert.
- **Correctness**: correct and important. `bot.visited_caps.add(bot.cap_idx)` is the one-visit
  rule that `CLAUDE.md` records as MISSING from `run_swarm_fast` (the source of the documented
  1.9x to 5.9x re-entry inflation). The hero path gets this right.
  Note the 30 s timer is never actually the exit trigger in practice: line 620 sets
  `cap_dwell = 999` right after the interstitial episode, so every visit lasts exactly 5.0 s.
  The `30.0` is dead as written.
  `bot.in_tissue = True` is set here and read by nothing (grep: only written at 263 and 642), so
  the comment "cannot re-enter artery" is not enforced by any code.
- **Citation status**: `30.0 s` UNCITED and unreachable.
- **VERDICT**: FIX (mark `30.0` unreachable; either enforce or mark `in_tissue` dead).

#### 8.15 Trajectory recording (lines 653 to 668)

- **Purpose**: sample the bot's 3D position for visualisation.
- **Math**: in-branch, interpolate along the Dijkstra path by
  `frac = cap_progress / path_length`. In-artery, `to_3d(bot.s, 0.0, 0.0, ...)`.
- **Correctness**: passing `r=0, theta=0` discards the bot's real radial position, so the recorded
  trajectory is the **centreline**, not the wall-pinned bot. The comment calls this a fix ("strip
  helical rotation"), and it is reasonable for a smooth camera path, but the recorded file is then
  not the bot's trajectory and must not be used as position data for any physics claim.
  `max(path_len, 1e-12)` guards the divide. `idx` is clamped with `len(path)-2`, which underflows
  to `-1` if a path has exactly 1 point; the loader at `run_trial:719` filters `len(pts) < 2`, so
  this cannot trigger from that source. Safe as fed.
- **Citation status**: N-A.
- **VERDICT**: KEEP, with the caveat documented in the CSV header.

---

## 9. `run_trial(config)` (line 691)

- **Purpose**: build the world (centreline, tumour, branch table, Dijkstra paths, voxel grid) and
  run `config.n_heroes` hero trials, writing one trajectory CSV per hero.
- **Signature**: `SimConfig -> List[TrialResult]`. Side effects: prints a banner, writes
  `hero_trajectory_seed{N}.csv` into the current working directory.
- **Math / physics**: only the tumour arc-length projection:
  `tumor_s = s[argmin ||centerline_xyz - tumor_center_3d||]`, i.e. nearest-neighbour projection of
  the Blender tumour centroid onto the centreline. Correct method, no interpolation (accuracy is
  limited by centreline point spacing, which I did not measure; UNVERIFIED).
- **Citation status**:
  - `_tc = [0.007982, -0.059003, 0.009018]` is attributed to "Blender mesh TumorCell_0000". No
    file or extraction script is named. This same triple is hardcoded in **five** places
    (lines 569, 703, 769, 828, 1042). CITED-BUT-UNVERIFIED, and duplicated.
  - `cap_positions` (30 values) and `cap_radii` (30 values) are attributed to "mesh measurement
    (capillaries_real.csv)" in the `run_hero_trial` comments but appear here as literal lists with
    no provenance line. UNCITED as written.
  - `cap_branch_ids` is a hand-written 44-element list, given twice (lines 724 and 740), while
    `cap_positions` has 30 elements. The index-to-branch mapping is asserted, not derived from any
    file. This is the mapping that decides which branch is tumour-feeding (see 8.2), so an
    off-by-one here silently changes the selectivity result. UNCITED.
  - `PARENT_R = 1.25e-3` (line 746) is defined and never used.
  - `VoxelTumorGrid(..., radius=0.006, seed=0)`: the 6 mm radius matches `TUMOR_RADIUS`; the
    `seed=0` ignores `config.seed`, so the tumour realisation is identical across seeds. That may
    be intentional (same patient, different bot RNG) but it is not stated.
- **Correctness**:
  - **The Dijkstra loading loop is written twice** (lines 710 to 721, then 727 to 739) and the
    second overwrites the first. The first copy is not just redundant, it is buggy: it lists
    `os.path.dirname(config.centerline_csv) or '.'` but then calls `open(fname)` on the bare
    filename relative to the current working directory. With an absolute `centerline_csv` it would
    raise `FileNotFoundError`. It only survives today because the default CSV is a bare filename.
  - `cap_is_tumor` (line 752) is computed and never used, and is all-False anyway (see 8.2).
  - Line 749 prints "5 tumor-feeding" while `tumor_cap_positions` lists 8. Line 745 lists yet
    another set of "confirmed tumor-feeding mouths": 47.0, 51.7, 55.7, 66.1, 79.7 mm, which
    matches neither the 8-position set nor the 5-branch-id set. Three mutually inconsistent
    statements of the same physical fact in 10 lines.
  - `run_trial._voxel_grid` is cached as a function attribute, so the tumour grid persists across
    calls **within a process** and is progressively depleted by `record_lysis`. A second
    `run_trial(...)` in the same process therefore starts against a partially killed tumour. For a
    benchmark harness that loops over seeds in one process, that is a silent cross-contamination
    of results.
  - `voxel_grid = run_trial._voxel_grid` is written twice (lines 773, 774).
  - The final summary print (lines 795 to 797) puts the conditional expression around the whole
    f-string, which works, but the `total_c/(total_c+total_h)` inside is only safe because of that
    guard. Fragile but correct.
- **Called by**: `sim_engine.py:1594` (the `__main__` block) and `training/train_ppo.py:16`.
- **VERDICT**: FIX (delete-by-marking the first Dijkstra loop, single-source the tumour centroid
  and the branch table, make the voxel grid per-call or document the caching, reconcile the three
  conflicting tumour-branch statements).

---

## 10. `run_swarm(config)` (line 807) - DEPRECATED

- **Purpose**: the original vectorised swarm loop with a traffic manager. Superseded by
  `run_swarm_fast`.
- **Signature**: `SimConfig -> _R` (anonymous namespace). Never reached.
- **Math / physics**: (unreachable code, read for completeness) Murray entry with a fixed
  `cap_opening = 75e-6` placeholder; an aggregate lock-in evidence model
  `mean_e_wall = 2000 + 0.5*max(0, mean_stiff - 5000)`, `signal = min(e_wall/12000, 1)`, EMA with
  `tau = 0.5 s`; per-cell Hertzian contact with
  `overlap = (3 F / (4 E* sqrt(R_eff)))^(2/3)` and `R_eff = R_bot R_cell/(R_bot + R_cell)`.
  The overlap expression is the standard Hertz sphere-on-sphere inversion
  (`F = (4/3) E* sqrt(R) d^(3/2)`), so it MATCHES the standard form; the reduced radius is also
  standard.
- **Citation status**: N-A (dead). Its constants (`0.10` area obstruction, `0.05` speed spread,
  `75e-6` opening, `1.25e-3` parent, `0.001` immune rate, `600.0` ramp, `345600 s` half-life,
  `15e-3` exit distance, `0.5e-6` Brownian sigma) are UNCITED but harmless because unreachable.
- **Correctness**: the deprecation is correct and the `raise` is on the first line, which is the
  right way to kill a function without deleting it. Latent defects behind the raise, for the
  record:
  1. `FATIGUE_THRESH_CANCER` and `FATIGUE_THRESH_HEALTHY` are used at line 984 but are **never
     imported** into `sim_engine.py` (they live in `lysis.py:20-21`). Guaranteed `NameError` if
     the raise were removed.
  2. Indentation bug at lines 984 to 989: `thresh` is assigned inside `if E_cell > 0 and R_eff > 0:`
     but `effective_thresh = thresh / ...` and `if fatigue > effective_thresh:` are dedented out of
     that block, while the kill increments are over-indented. So `thresh` and `fatigue` can be
     unbound.
  3. `cap_positions` here (33 entries starting `0.047, 0.0517, ...`) does not match the 30-entry
     list in `run_trial`. Two different vessel trees in one file.
  4. The `round(cp, 4)` membership bug of 8.2 is present here too (line 837).
- **Called by**: nothing.
- **VERDICT**: QUARANTINE. Keep the raise, and add a one-line banner in the body noting the
  `NameError` and the indentation bug so nobody "revives" it thinking it merely needs a
  deprecation removed.

---

## Summary

### Counts

- **Units audited: 25** (3 module-level blocks, 4 classes/dataclasses including 2 `summary`
  methods, 4 functions, 14 sub-blocks of `run_hero_trial` and `run_trial`).
- **KEEP: 2** (`import os`; trajectory recording block 8.15, with a caveat).
- **FIX: 15** (module header; import block; `SimConfig` pass-through; `TrialResult.summary`;
  `build_centerline`; `run_hero_trial` overall; 8.1 init; 8.2 rounding bug; 8.3 immune;
  8.4 wall clamp; 8.5 axial velocity; 8.6 state transition; 8.9 `continue`; 8.10 Murray;
  8.11 `guidance='none'`; 8.12 IFP/FL/RBC; 8.13 interstitial; 8.14 exit; `run_trial`).
  (Counted as 15 distinct fixes after merging the ones that share a root cause.)
- **QUARANTINE: 5** (orphan string literal 25 to 48; `SwarmResult`; `bot.emf_signal`/`phase_lag`
  writes; `SimConfig.output_dir`/`tag`; `run_swarm`.)
- **CITE: 3** (`sigma_rupture_cancer` / `sigma_rupture_healthy`; the branch table
  `cap_positions`/`cap_radii`/`cap_branch_ids`; the logistic entry gate presented as Murray's law.)

### Top defects, most serious first

1. **`sim_engine.py:542-544` unit error in the IFP term makes "Jain 2005 IFP" a hardcoded 10x
   slowdown.** `ifp_grad * A_bot / GAMMA_0` uses cross-sectional **area** where the comment on the
   line above correctly says **volume**, giving units of `1/s` instead of `m/s`. VERIFIED: the term
   evaluates to 0.66 to 19.8 against a 4.54e-5 m/s cap speed, so the `max(cap_speed*0.1, ...)`
   floor always wins. A cited literature model is, in practice, a magic 0.1 multiplier. Science
   impact: the paper cannot claim IFP opposition is modelled.
2. **`sim_engine.py:487` (and 752, 837) `round(cp, 4)` membership test is always False.** VERIFIED
   `[False]*30`. Tumour-cap identification survives only via the parallel branch-id test, which
   covers 5 of the 8 gates that `CLAUDE.md` pins as physics. Branches at 69.63, 72.52 and
   76.83 mm are scored as healthy. Science impact: the selectivity denominator is built on a
   half-broken classifier.
3. **`sim_engine.py:330` plus `bot.py:214-289`: the Womersley solution is computed and discarded.**
   VERIFIED that `compute_axial_velocity` returns an identical value for `v_flow=0` and
   `v_flow=999`. The module header (line 9) advertises Womersley flow in the hero path; the bot is
   actually driven by a parabolic profile with an uncited sinusoidal amplitude (`PULSE_AMP=0.30`)
   and phase coefficient (`WOMERSLEY_PHASE_COEFF=0.35`). Science impact: a named model in the
   methods section is not the model that runs.
4. **`sim_engine.py:423, 449, 472`: three `continue` statements skip the rest of the timestep.**
   VERIFIED: 288 of 16666 expected trajectory samples in a `guidance='none'` run. They also skip
   renal K+ clearance (line 674) and the artery-exit termination check (line 504). Science impact:
   the potassium safety number is biased unsafe by an amount that depends on how often the bot
   passes near a branch.
5. **`sim_engine.py:408 + bot.py:397`: `guidance='none'` can never enter a branch.** VERIFIED: 0
   cap entries and 0 kills in 400 s, versus 3 and 3 for `guidance='evidence'`. The documented
   "pure Murray's law, no guidance" control arm is a null, so any "steering beats no steering"
   comparison built on it is vacuous.
6. **`sim_engine.py:607-613`: fabricated per-kill telemetry.** Every `LysisEvent` is written with
   `stress_pa=10397, cumulative_fatigue=4725` (cancer) or `1250 / 27500` (healthy). These are
   constants, not the stresses `interstitial.simulate_interstitial` computed. Any stress or
   fatigue figure derived from the event log is a plot of four numbers.
7. **`sim_engine.py:364-372`: the wall clamp overwrites the entire radial force balance.** `bot.r`
   is reset to `R - BOT_R - 0.1e-6` on essentially every step, so DLVO, van der Waals, radial
   Brownian and blood-cell collision kicks are computed and thrown away. The "full 23-force
   physics" claim is true only for the axial direction.
8. **`sim_engine.py:373`: `stiffness > 3000` is always true** because `HEALTHY_STIFFNESS = 5000 Pa`.
   VERIFIED: state = TUMOR at 23.2 mm, 30 mm from the tumour. The TRAVEL/TUMOR state machine does
   no gating. Same bug at `bot.py:491`.
9. **`sim_engine.py:520-548`: Fahraeus-Lindqvist (Pries 1992) and RBC train blocking (Secomb 1987)
   are numerically inert** at the 0.22 to 0.87 mm branch radii this path uses. VERIFIED: ratio
   `1.0` and multiplier `1.0` in 20000 draws. Two citations for two no-ops.
10. **`sim_engine.py:133, 137, 138, 132, 115`: five `SimConfig` sweep knobs are ignored by the hero
    path.** A sensitivity sweep over `sigma_rupture_healthy` against this engine returns a flat
    line that looks like a physical result.
11. **`sim_engine.py:710-721`: the Dijkstra loader is duplicated, and the first copy opens files
    relative to the wrong directory.** Latent `FileNotFoundError` the moment anyone passes an
    absolute `centerline_csv`.
12. **`sim_engine.py:770-773`: `run_trial._voxel_grid` is a process-level cache.** Two `run_trial`
    calls in one process share a progressively depleted tumour. Silent cross-run contamination.
13. **`sim_engine.py:597-601`: `bot.pos_3d` is only updated when `save_trajectory=True`**, so with
    trajectories off, `voxel_grid.record_lysis` writes every kill at the world origin.
14. **`sim_engine.py:299`: blood velocity is passed where bot velocity is expected** in
    `process_macrophage_interaction`. Wrong physical quantity, correct units, so it fails silently.
15. **`sim_engine.py:984-989` (dead): `FATIGUE_THRESH_*` is never imported, and the indentation
    unbinds `thresh`/`fatigue`.** Harmless only because line 811 raises first.

### Uncited numbers (the paper's weakest points)

Every one of these is a literal in lines 1 to 1000 with no derivation, no Wolfram check recorded,
and no citation. Grouped by where they bite.

**Geometry and placement**
1. `0.001` m spawn offset (L258) - and it disagrees with the fast path's 5 mm catheter spawn.
2. `0.1e-6` m wall standoff (L261, L372).
3. `5 * UM` wall band half-width (L365) and `5.0 * UM` pinning threshold (L368) - and `bot.py:488`
   uses `0.5 * UM` for the same criterion.
4. `0.002` m branch proximity gate (L402, L422).
5. `parent_r = 1.25e-3` m (L428, L871) - matches neither `ARTERY_RADIUS` (1.332e-3) nor
   `ARTERY_RADIUS_EFF` (1.252e-3).
6. `75e-6` m branch-opening fallback (L427, L870).
7. `5e-6` m capillary-radius fallback (L522, L547) - a true capillary value used alongside
   0.39 mm arteriole values.
8. `0.242` m artery length literal (L226) duplicating the imported `ARTERY_LENGTH`.
9. `[0.007982, -0.059003, 0.009018]` tumour centroid, repeated at L569, 703, 769, 828, 1042, with
   no extraction provenance.
10. `cap_positions` (30 values, L747) and `cap_radii` (30 values, L748) with no source file line.
11. `cap_branch_ids` (44 values, L724 and L740) - an asserted index mapping that decides tumour
    classification.
12. `PARENT_R = 1.25e-3` (L746), defined and unused.
13. The three mutually inconsistent tumour-mouth statements: 8 positions (L253/750), 5 branch ids
    (L254/751), and "47.0, 51.7, 55.7, 66.1, 79.7 mm" (L745).

**Sensing and decision**
14. `3000` Pa TRAVEL to TUMOR threshold (L373) - always satisfied.
15. `1e-9` emf_signal scale (L399), units unstated.
16. `7.4` and `30.0` phase-lag values (L400), units unstated, and the 7.4 branch is unreachable.
17. `0.5 / config.dt` (2 Hz) control cadence (L380).
18. `0.01` steering deadband (L385).
19. `6.0` and `3.0` in the unused `steer_factor` (L457).
20. `0.3` sigma of `brownian_var` (L458), which can go negative.
21. `0.1` logistic scale, `0.5` logistic amplitude, `-10` exp guard (L465-466).
22. `0.5` and `0.85` entry-probability caps (L462, L467).
23. `0.9` evidence penalty on refused entry (L471).

**Capillary and kill**
24. `45.4e-6` and `58.3e-6` m/s cap speeds (L528) - labelled "derived, not hardcoded" while being
    hardcoded, with no matching symbol in `constants.py`.
25. `0.5` floor on the FL ratio (L530).
26. `1.5e-6` m bot radius literal (L541) duplicating `BOT_R`.
27. `2000` Pa central IFP (L542), hardcoded instead of the function's `P_center`.
28. `0.1` IFP speed floor (L544) - the value that actually governs tumour cap speed.
29. `3e-6` m cell spacing (L551, L626) duplicating `CELL_SPACING`.
30. `INTERSTITIAL_ENTRY_TIME = 5.0` s (L557).
31. `3.0e-3` m and `0.5` cap-depth placement (L578) - the choice that puts the bot in the
    highest-yield shell.
32. `max_time = 20.0` s (L582) versus `dwell_time = 25.0` s (L594).
33. `n_cells = 40` (L587) versus 120 in the `from_voxel_grid` fallback.
34. `seed*10000 + cap_entries*100` interstitial RNG recipe (L591).
35. `10397`, `4725`, `1250`, `27500` fabricated LysisEvent stress and fatigue (L609, L613).
36. `999` exit sentinel (L620) and the unreachable `30.0` s exit timer (L636).
37. `0.30` `mu_wall` literal (L332) duplicating `MU_WALL`.
38. `radius = 0.006` and `seed = 0` for the `VoxelTumorGrid` (L772).

**Dead but present (in `run_swarm`, unreachable)**
39. `0.10` area-obstruction capacity factor (L842), `0.05` per-bot speed spread (L861),
    `0.001` immune capture rate and `600.0` ramp (L951-952), `345600` s coating half-life (L956),
    `15e-3` m capillary exit distance (L992), `0.5e-6` m Brownian sigma (L897),
    `12000.0 / 2000.0 / 0.5 / 0.05` aggregate-EMF constants (L908-912), and a second, different
    33-entry `cap_positions` / `cap_radii_33` table (L834, L841).

Total distinct uncited numeric literals in scope: **39 groups, 60+ individual values**, of which
the ones that change a published result are items 24, 27, 28, 31, 35 (kill magnitude), 14, 21, 22,
23 (entry selectivity), and 10, 11, 13 (which branch counts as tumour).
