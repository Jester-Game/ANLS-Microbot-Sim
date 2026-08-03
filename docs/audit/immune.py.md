# Audit: `immune.py` (and every other immune implementation in the repo)

Auditor pass, 2026-08-02. Scope: `/Users/sid/Downloads/ANLS_Rebuild/immune.py` in full, plus
identification of every separate immune implementation in the repo and which one the benchmarks
actually run.

Ground rules followed: nothing asserted that was not checked; every number run through the
interpreter where a number was checkable; no file modified except this report.

**How things were checked.** Every numeric claim below that says "measured" was computed with
`env -u PYTHONPATH OMP_NUM_THREADS=1 /Users/sid/miniforge3/envs/chrono_env/bin/python`. Call sites
were found with grep across the repo excluding `archive/` and `_QUARANTINE/`. Two live
`run_swarm_fast` runs were executed to test reachability of the swarm immune model.

---

## Headline finding, stated first

**No immune model is exercised by any benchmark in `CLAUDE.md`.** Three separate immune
implementations exist. One raises `NotImplementedError` on the first line. One is gated behind a
300 s onset in an engine where every bot has flushed out of the artery before 300 s (measured). The
third, `immune.py` itself, is only wired into the hero-bot loop, which the benchmark disables with
`n_heroes=0`. Measured, seed 42, 300 bots: `immune_captured=0` at both `max_time=120` and
`max_time=300`; at `max_time=400` with `use_immune=False`, `exited=300` (all bots gone) and kills are
byte-identical to the 300 s run, i.e. nothing at all happens after t=300 s.

Also: `SimConfig.use_immune` is **read only by the hero loop**. Both `run_swarm` and
`run_swarm_fast` ignore it entirely (grep: `use_immune` appears at sim_engine.py:130, 295, 313, 1590
and nowhere else). Setting `use_immune=False` on a swarm run is silently a no-op.

---

## Module header (lines 1-30)

- **Purpose**: states the three modelled interactions and the citation set for the file.
- **Math / physics**: no equations, but it makes one checkable numeric claim.
- **Citation status**: CITED-BUT-UNVERIFIED. Three sources named: Cabanach et al. 2020 Adv Mater
  32:2003013 (zwitterionic stealth microrobots, real paper), Kroemer et al. 2013 Ann Rev Immunol
  31:51-72 (immunogenic cell death, real paper), Pixley 2012 Int J Cell Biol (macrophage migration).
  None of the three was fetched; I did not verify that any of them contains the numbers attributed
  to it. The 90% evasion figure and the 96 hr coating half-life are both attributed to Cabanach in
  `constants.py:56-58`; that attribution is unverified here.
- **Correctness**: line 13 claims coating is "~99.97%" intact at the 20 min window. **Wrong.**
  Measured with the file's own formula: `exp(-1200 / (345600/ln2)) = 0.997596`, i.e. **99.76%**, not
  99.97%. The stated depletion is off by a factor of 8 (0.24% vs 0.03%). The same wrong number is
  repeated in `coating_degradation`'s docstring (line 298) and in `bot.py:100`. It is small in
  absolute terms but it is a written number that does not match the code.
- **VERDICT**: FIX — change 99.97% to 99.76% in immune.py:13, immune.py:298 and bot.py:100, or state
  the number to one figure ("~99.8%").

---

### `ImmuneState` (line 43)

- **Purpose**: per-bot ledger of immune interactions for the hero bot.
- **Signature**: dataclass. `encounters:int`, `evasions:int`, `captures:int`,
  `coating_integrity:float` (dimensionless 0-1), `damp_events:int`, `tam_drag_accumulated:float`
  (dimensionless drag multiplier sum, units never defined).
- **Math / physics**: none, pure state.
- **Citation status**: N-A.
- **Correctness**: two of the six fields are **never written anywhere in the repo**: `damp_events`
  and `tam_drag_accumulated` (grep across all non-archive .py: only their declarations at lines
  49-50 match). They will always read 0.0 in any report. `captures` is written (line 129) but never
  read by anything. Only `encounters` and `evasions` are read, at sim_engine.py:168-169.
- **Called by**: `sim_engine.py:154` (TrialResult field), `sim_engine.py:264` (hero loop).
- **VERDICT**: FIX — mark `damp_events` and `tam_drag_accumulated` as NOT POPULATED (do not delete),
  so no one reports them as measurements.

---

### `macrophage_encounter_rate` (line 57)

- **Purpose**: how often a circulating phagocyte physically meets the bot, per second.
- **Signature**: `vessel_radius (m), bot_velocity (m/s), macrophage_density (cells/m^3, default 1e8)
  -> rate (events/s)`.
- **Math / physics**: hard-sphere kinetic collision kernel,
  `k = rho * sigma * v_rel` with `sigma = pi*(R_bot + R_mac)^2` and `v_rel = v_bot + v_mac`.
  This is the standard mean-free-path / collision-frequency form (Smoluchowski ballistic limit) and
  the geometric cross-section MATCHES the standard `pi(r1+r2)^2`. Two deviations:
  (a) `v_rel` as a scalar SUM is the head-on upper bound; for randomly oriented velocities the
  correct mean relative speed is `sqrt(v1^2+v2^2)` (or `(8kT/pi mu)^1/2` for a thermal ensemble), so
  the rate is biased high by up to ~8% here.
  (b) `BOT_R = 1.5e-6` is the HELIX radius of a bot that is 20 um long; using it as the collision
  radius of an elongated body understates the swept cross-section. Minor, since `R_mac` dominates.
- **Citation status**: **UNCITED for the number that matters.** `macrophage_density = 1e8 /m^3` has
  no source anywhere in the file or in `constants.py`. `R_mac = 10e-6` is hardcoded inside the
  function body with no source. The docstring cites Pixley 2012 for "macrophage density and
  migration speed" but Pixley is cited in `constants.py:243` for migration speed only.
  Independent sanity check: circulating monocytes (the blood-borne phagocyte; true macrophages are
  tissue-resident and do not patrol arterial lumen) are conventionally ~0.2-0.8 x10^9 cells/L, i.e.
  2e11-8e11 per m^3. The code's 1e8 /m^3 is 3 to 4 orders of magnitude below that. I did not fetch a
  reference to confirm the range, so treat this as "the code's number contradicts the textbook
  order of magnitude and must be sourced", not as a proven error.
- **Correctness**: **`vessel_radius` is accepted and never used.** It appears in the signature, is
  passed by the caller (sim_engine.py:299 passes `cp.r`), and is dead inside the body. Any reader
  will believe the rate depends on vessel calibre. It does not.
  Measured magnitude with the shipped defaults: `sigma = 4.155e-10 m^2`, at `v_bot = 95.4 um/s`,
  `rate = 4.379e-6 /s`. Over the entire 1200 s treatment window that is **0.0053 expected
  encounters per bot**, and 90% of those are evaded. The hero immune model is numerically inert.
- **Called by**: `process_macrophage_interaction` (line 117) only. Nothing else in live code.
- **VERDICT**: FIX + CITE — remove or use `vessel_radius`; source `macrophage_density` and `R_mac`;
  state the `v_rel` convention.

---

### `macrophage_evasion` (line 81)

- **Purpose**: does the zwitterionic coating defeat this particular encounter.
- **Signature**: `coating_integrity (dimensionless 0-1), rng -> bool (True = evaded)`.
- **Math / physics**: `P_evade = ZWITTER_EVASION * integrity^2`, Bernoulli draw. Not a named model.
- **Citation status**: CITED-BUT-UNVERIFIED for `ZWITTER_EVASION = 0.90` (Cabanach 2020, named in
  `constants.py:58`, formula-to-source match not checked). **UNCITED for the exponent 2.** The
  docstring says "evasion drops quadratically" with no justification. A square is a modelling
  choice, not a measurement.
- **Correctness**: no bug. Note that over the treatment window `integrity >= 0.9976`, so the
  exponent is numerically irrelevant here (0.9976^2 = 0.9952). The exponent only matters if someone
  runs multi-day simulations.
- **Called by**: `process_macrophage_interaction` (line 125). Also DUPLICATED, not called, in
  `run_swarm_fast` (sim_engine.py:1428) which re-implements `ZWITTER_EVASION * coating**2` inline
  rather than calling this function.
- **VERDICT**: CITE — source the quadratic, or state it as an assumption.

---

### `IMMUNE_ONSET_S` (line 96)

- **Purpose**: delay before the immune system reacts to the bots at all.
- **Signature**: float, seconds. Value 300.0.
- **Math / physics**: none, a hard gate.
- **Citation status**: **UNCITED.** The comment reads "monolith line 196", which is a pointer to
  another file in this repo, not a literature source. Provenance-by-self-reference is not a
  citation. 5 minutes of immune blindness to a foreign body is a substantive biological claim
  (complement activation and opsonisation onset are measurable in seconds to minutes) and it is the
  single parameter that makes the whole immune model inert in the benchmark.
- **Correctness**: no bug in the constant itself. Its VALUE is what kills the model, see the
  three-implementations section.
- **Called by**: `process_macrophage_interaction` (line 113). `run_swarm` and `run_swarm_fast` each
  hardcode their own private copy `immune_onset = 300.0` (sim_engine.py:868 and 1199) instead of
  importing this one — three copies of the same magic number.
- **VERDICT**: CITE — needs a real source, and the two hardcoded duplicates should import it.

---

### `IMMUNE_MAX_DRAG_MONO` (line 97)

- **Purpose**: records the monolith's maximum immune drag multiplier, 1.15.
- **Signature**: float, dimensionless drag multiplier.
- **Citation status**: UNCITED (again "monolith", a self-reference).
- **Correctness**: no bug. It happens to equal the maximum of `tam_drag_multiplier` at the tumor
  core (measured: `1 + 0.5*0.3*1.0 = 1.15`), so it is a documentation echo of that function's
  ceiling, not an independent parameter.
- **Called by**: **NOTHING.** grep across the whole repo outside `archive/` finds no reader. The
  repo's own `tools/AUDIT_INVENTORY.md:1660` already lists it as used-by "—".
- **VERDICT**: QUARANTINE — mark as UNUSED (keep, per the no-deletion rule).

---

### `process_macrophage_interaction` (line 99)

- **Purpose**: one timestep of macrophage exposure for the hero bot; returns whether it was eaten.
- **Signature**: `immune:ImmuneState, bot_velocity (m/s), vessel_radius (m), dt (s), rng,
  t_elapsed (s) -> bool (True = captured)`.
- **Math / physics**: Poisson first-order capture, `p_step = k(v) * dt * ramp(t)` with
  `ramp = min(1, (t - 300)/600)`. `p = lambda*dt` is the correct linearisation of
  `1 - exp(-lambda dt)` and here `lambda*dt ~ 9e-9`, so the linearisation error is negligible. The
  Bernoulli branch `if rng.random() > encounter_prob: return False` is correct (proceeds with
  probability exactly `p`).
- **Citation status**: UNCITED for the ramp. The 600 s ramp length is a bare literal inside the
  function body, not even promoted to a module constant, and has no source or physical argument.
  The linear ramp shape itself is unjustified (opsonisation kinetics are not linear).
- **Correctness**: several real problems.
  1. **The DAMP feedback is computed and thrown away.** `sim_engine.py:297` computes
     `damp_mult = damp_field.immune_recruitment_multiplier(bot.s)` and then calls this function,
     which has no parameter to receive it. `damp_mult` is never read again (grep: exactly one
     occurrence in the repo). The entire immunogenic-cell-death feedback loop advertised in the
     module docstring is disconnected.
  2. `vessel_radius` is passed straight into a function that ignores it (see above).
  3. Two RNG draws are consumed per encounter but only one per non-encounter, so the RNG stream is
     encounter-history-dependent. Not a bug, but it makes seeds non-comparable across parameter
     changes.
  4. Magnitude: with the ramp and the 4.38e-6/s rate, the expected number of captures over a full
     1200 s hero run is ~5e-4. The function can essentially never return True.
- **Called by**: `sim_engine.py:298`, inside `run_hero_trial`, gated by `config.use_immune`. The
  benchmark uses `n_heroes=0`, so it is never called in benchmark runs.
- **VERDICT**: FIX — either accept and apply `damp_mult`, or delete the dead computation at
  sim_engine.py:297 and remove the DAMP claim from the docstring. Promote 600.0 to a cited constant.

---

### `tam_drag_multiplier` (line 137)

- **Purpose**: extra hydrodynamic/adhesive drag on a bot inside the tumor microenvironment, from
  M2-polarised tumor-associated macrophages.
- **Signature**: `in_tumor:bool, distance_from_center (m), tumor_radius (m),
  tam_density (volume fraction, default 0.3) -> drag multiplier (dimensionless)`.
- **Math / physics**: as implemented,
  `core = clamp(1 - d/R, 0, 1)`; `phi_local = 0.3*(0.5 + 0.5*core)`; `mult = 1 + 0.5*phi_local`.
  Measured range: **1.075 at the tumor edge, 1.15 at the core**. This is NOT a named model. The
  standard forms for suspension drag at volume fraction phi are Einstein
  (`mu_eff = mu(1 + 2.5 phi)`, giving **1.75** at phi=0.3) or Krieger-Dougherty (higher still), or
  Brinkman/Darcy for flow through a fixed cell matrix. The code's coefficient of 0.5 is 5x below
  Einstein and has no derivation. It DEVIATES from every standard form.
- **Citation status**: **UNCITED where it counts.** Mantovani 2017 Nat Rev Clin Oncol 14:399-416 is
  cited, and it is cited only for the statement that TAMs are 30-50% of tumor mass, i.e. for
  `tam_density`. Note the code uses 0.3, the bottom of its own quoted range. The 0.5 drag
  coefficient, the `0.5 + 0.5*core` radial shape, and the linear core profile are all uncited.
- **Correctness**:
  1. Divide-by-zero if `tumor_radius == 0`. Default is `TUMOR_RADIUS = 6e-3` and the caller passes
     `tumor.radius`, so it cannot fire today, but there is no guard.
  2. **Unit/geometry mismatch at the call site.** sim_engine.py:314 passes
     `dist_from_center = abs(bot.s - tumor.center_s)`, an ARC-LENGTH along the artery, against
     `tumor.radius`, a 3D sphere radius, while the tumor centre is offset 2 mm radially OUTSIDE the
     wall (`TumorConfig.center_r_offset = 2.0e-3`). So `d` and `R` are not the same kind of
     distance. The result is a 1D projection that is never stated as such.
  3. Step discontinuity: drag jumps 1.0 -> 1.075 the instant `is_in_tumor` flips. `is_in_tumor` uses
     `|s - center_s| < 1.5*radius`, so bots can be "in tumor" at `d = 1.5R` where
     `core_fraction` has already clamped to 0. The two functions use different tumor extents.
- **Called by**: `sim_engine.py:315`, hero loop only, gated on `config.use_immune`. Never called in
  benchmark runs (`n_heroes=0`). No swarm engine has any TAM drag at all.
- **VERDICT**: CITE + FIX — source or derive the 0.5 coefficient (state explicitly if it is a
  deliberate departure from Einstein), guard `tumor_radius <= 0`, and document that `d` is
  arc-length while `R` is a 3D radius.

---

### `DAMPSignal` (line 172)

- **Purpose**: one lysis event as a decaying point source of danger signal.
- **Signature**: dataclass `time (s), position_s (m arc-length), intensity (dimensionless, 1.0 at
  birth)`.
- **Math / physics**: container only.
- **Citation status**: N-A.
- **Correctness**: no bug. `intensity` is mutated in place by `DAMPField.update`, which is fine
  because it is recomputed from `time` rather than compounded.
- **Called by**: `DAMPField.add_signal` (line 200) only.
- **VERDICT**: KEEP (but see DAMPField: the whole subsystem is inert).

---

### `DAMPField` (line 179) — class

- **Purpose**: aggregate the danger-signal field from all kills and turn it into a local immune
  recruitment multiplier. This is the claimed immunogenic-cell-death (ICD) mechanism.
- **Citation status**: CITED-BUT-UNVERIFIED. Kroemer et al. 2013 Ann Rev Immunol 31:51-72 is a real
  ICD review; nothing in this class's math is traceable to a specific number in it.
- **Correctness**: **the entire class is inert in live code.** `add_signal` is never called anywhere
  outside `archive/`. Confirmed by grep across all non-archive .py files: the only `add_signal`
  occurrence is its own definition. Therefore `self.signals` is always empty, `local_intensity`
  always returns 0.0, and `immune_recruitment_multiplier` always returns exactly 1.0. The hero loop
  instantiates it (sim_engine.py:266), calls `update` every step (sim_engine.py:670) on an empty
  list, and discards the multiplier (see `process_macrophage_interaction` above). Two independent
  reasons the ICD feedback does nothing.
- **Called by**: `sim_engine.py:266, 297, 670`.
- **VERDICT**: FIX — either wire lysis events into `add_signal` (the hero loop already has a
  `LysisTracker` with kill positions) and pass the multiplier into the encounter rate, or mark the
  class NOT WIRED so no one cites ICD feedback as simulated. Do not claim ICD in a paper as things
  stand.

---

### `DAMPField.__init__` (line 194)

- **Signature**: `decay_rate (1/s, default 0.1) -> None`.
- **Math / physics**: sets the exponential decay constant of the signal.
- **Citation status**: **UNCITED.** 0.1 /s gives a 10 s e-folding time and, with the 1% cutoff in
  `update`, a 46 s signal lifetime. DAMPs are chemically heterogeneous: extracellular ATP is
  hydrolysed on a seconds-to-minutes scale, HMGB1 and calreticulin persist for hours. Lumping them
  into one 10 s constant is a modelling decision with no stated basis.
- **Correctness**: no bug.
- **VERDICT**: CITE.

---

### `DAMPField.add_signal` (line 198)

- **Purpose**: record a kill as a new danger source.
- **Signature**: `time (s), position_s (m) -> None`.
- **Correctness**: no bug in the function.
- **Called by**: **NOTHING in live code.** Only `archive/test_tumor_lysis_immune.py` per
  `tools/AUDIT_INVENTORY.md:1666`.
- **VERDICT**: FIX (wire it) or QUARANTINE (mark the DAMP subsystem as unwired).

---

### `DAMPField.update` (line 202)

- **Purpose**: age the signals and drop spent ones.
- **Signature**: `current_time (s) -> None`.
- **Math / physics**: `I(t) = exp(-lambda * (t - t_birth))`, first-order decay. Standard, and
  correctly recomputed from birth time rather than multiplied step by step, so it does not
  accumulate dt-dependent error. Good.
- **Citation status**: N-A (the constant is audited above).
- **Correctness**: the 0.01 pruning threshold is a magic literal but it is a numerical
  housekeeping cutoff, not physics. O(N_signals) per timestep with no cap; at 500 steps/s and a real
  kill stream this list could grow, but the 46 s pruning bounds it. No bug.
- **Called by**: `sim_engine.py:670` (hero loop), on a permanently empty list.
- **VERDICT**: KEEP.

---

### `DAMPField.local_intensity` (line 212)

- **Purpose**: aggregate danger signal felt at one arc-length position.
- **Signature**: `position_s (m), spread (m, default 1e-3) -> intensity (dimensionless)`.
- **Math / physics**: unnormalised Gaussian kernel sum,
  `I(s) = sum_i I_i * exp(-0.5 ((s - s_i)/sigma)^2)`, sigma = 1 mm. Deliberately unnormalised
  (peak 1 per signal), so `I` grows without bound with the number of kills; that is only tolerable
  because the consumer saturates it.
- **Citation status**: **UNCITED.** The 1 mm spread has no derivation. Order-of-magnitude check:
  for a ~25 kDa protein with `D ~ 1e-10 m^2/s`, pure diffusion over the signal's own 46 s lifetime
  gives `sqrt(2Dt) ~ 96 um`, an order of magnitude below 1 mm; and in a vessel with mean flow of
  millimetres per second the true footprint is an advected downstream plume, not a symmetric
  Gaussian. So 1 mm is neither a diffusion length nor an advection length. It needs a derivation.
- **Correctness**: no coding bug. Physically the symmetric-in-s kernel ignores flow direction.
- **Called by**: `immune_recruitment_multiplier` (line 238) only.
- **VERDICT**: CITE (derive the spread, or state it as an assumed lengthscale and show sensitivity).

---

### `DAMPField.immune_recruitment_multiplier` (line 229)

- **Purpose**: convert danger signal into a boost on the local macrophage encounter rate.
- **Signature**: `position_s (m) -> multiplier (dimensionless, range [1, 3))`.
- **Math / physics**: `M = 1 + 2 I/(I+1)`. Michaelis-Menten / Langmuir saturating form. The FORM is
  standard; the half-saturation constant is `K = 1` in the arbitrary units of `local_intensity`,
  which is meaningless as a physical scale because `I` is unnormalised.
- **Citation status**: **UNCITED** for both the 3x ceiling and K = 1.
- **Correctness**: no divide-by-zero (`I >= 0` so `I+1 >= 1`). The output is currently always
  exactly 1.0 because the signal list is always empty, and the caller discards it anyway.
- **Called by**: `sim_engine.py:297`, whose result is dead.
- **VERDICT**: CITE + FIX (see `DAMPField`).

---

### `CORONA_RATE` (line 249)

- **Purpose**: rate of protein-corona-driven drag growth.
- **Signature**: float, 1/s. Value `0.02/60 = 3.333e-4 /s` ("2% per minute").
- **Citation status**: UNCITED here. The comment on line 246 says "monolith lines 186-191", a
  self-reference.
- **Correctness**: **it is a duplicate.** `constants.py:269` defines `CORONA_RATE = 0.02/60.0` with
  the same value. Two independent definitions of the same physical constant in two files is a
  divergence hazard: an edit to one will not propagate. `immune.py` does not import the
  `constants.py` version.
- **Called by**: `corona_drag_multiplier` (line 267) only.
- **VERDICT**: FIX — import from `constants.py` instead of redefining; CITE the 2%/min.

---

### `CORONA_MAX` (line 250)

- **Purpose**: saturation ceiling for corona drag.
- **Signature**: float, dimensionless. Value 1.5.
- **Citation status**: UNCITED. Same duplicate problem as above (`constants.py:270`).
- **Correctness**: duplicate definition, as above.
- **VERDICT**: FIX (deduplicate) + CITE.

---

### `corona_drag_multiplier` (line 252)

- **Purpose**: drag penalty from serum proteins adsorbing on the bot over the treatment window.
- **Signature**: `t_elapsed (s) -> drag multiplier (dimensionless, 1.0 to 1.5)`.
- **Math / physics**: `min(1.5, 1 + 3.333e-4 * t)`. A LINEAR ramp with a hard clip. Protein corona
  formation is standardly modelled as Langmuir adsorption with exponential saturation,
  `theta(t) = theta_inf (1 - exp(-k t))`; a linear-then-clip profile is a deviation from that
  standard form and has a discontinuous derivative at t = 1500 s.
- **Citation status**: **CITED-BUT-UNVERIFIED and the citation is not usable.** "Yang 2019, protein
  corona formation on nanoparticles" has no journal, volume or page. It cannot be looked up as
  written. The docstring's own arithmetic checks out (`1 + 3.333e-4*1200 = 1.4`).
- **Correctness**: **DEAD IN THE LIVE PATH, and it contradicts the model that replaced it.** The
  only call site, sim_engine.py:322, is commented out: `# gamma_eff *= corona_drag_multiplier(t)
  # REMOVED redundancy`, with the claim "NOW HANDLED IN bot.py axial logic". What bot.py:269
  actually calls is `forces.protein_corona_drag`, a DIFFERENT formula:
  `1 + 0.3*(1 - exp(-t/tau))` with `tau = 345600/ln2`. At t = 1200 s that gives **1.0007**, whereas
  this function gives **1.40**. The two "corona" models disagree by a factor of ~570 in the effect
  size at the treatment horizon, and the live path silently uses the one with no effect. That is a
  physics discrepancy, not a refactor. `forces.py:570` even carries a note pointing at this
  function, so the contradiction is known and unresolved.
- **Called by**: imported at `sim_engine.py:92`, called nowhere (only the commented-out line 322).
- **VERDICT**: FIX — pick one corona model, justify it, and mark the loser as SUPERSEDED with the
  reason. Right now the paper cannot say which corona model the numbers used, because neither is
  meaningfully active.

---

### `fibrin_drag_multiplier` (line 273)

- **Purpose**: drag penalty from fibrin binding to coating-degraded surface; the module claims this
  is what sets the 20 minute treatment window.
- **Signature**: `time_in_blood (s), coating_integrity (dimensionless 0-1) -> drag multiplier`.
- **Math / physics**: `mult = 1 + (1 - integrity)^2`. Quadratic in degradation. Not a named model;
  no adsorption or polymerisation kinetics behind it.
- **Citation status**: **CITED, BUT THE CITATION DOES NOT RESOLVE.** "Furie & Furie 2008, Cell
  53:S97-S108". Furie & Furie's Cell paper is 1988, volume 53, "The molecular basis of blood
  coagulation", pages 505-518; their 2008 review is N Engl J Med 359:938-949. The year, volume and
  page range in the code match no single paper I can identify. I did not fetch the reference to
  confirm, so the honest statement is: the citation as written cannot be located and must be
  re-checked against the actual source. Additionally, no version of Furie & Furie provides the
  quadratic law used here; the exponent is uncited regardless.
- **Correctness**: two problems.
  1. **`time_in_blood` is accepted and never used.** The caller passes `t` (sim_engine.py:320) and
     it is discarded. Fibrin accumulation is therefore not a function of time at all, only of
     coating state.
  2. **The docstring's central claim is falsified by the code's own numbers.** It says the model
     "mechanistically explains the 20-minute treatment window". Measured: with the 96 hr coating
     half-life, at t = 1200 s `integrity = 0.997596`, degradation = 2.404e-3, and
     `mult = 1 + 5.78e-6 = 1.0000058`. A 6-parts-per-million drag change cannot explain any
     treatment window. The docstring's own "up to ~2.0 fully degraded" is only reachable at
     integrity = 0, i.e. after many days. **This sentence must not go into a paper.**
- **Called by**: `sim_engine.py:320`, hero loop only. Not used by either swarm engine.
- **VERDICT**: FIX — remove the false 20-minute claim or replace the model with one that has a real
  timescale; use or drop `time_in_blood`; repair the citation.

---

### `coating_degradation` (line 293)

- **Purpose**: exponential decay of zwitterionic stealth coating.
- **Signature**: `current_integrity (dimensionless 0-1), dt (s) -> new integrity`.
- **Math / physics**: `tau = t_half / ln2`, `I <- I * exp(-dt/tau)`. This is the correct first-order
  decay conversion. Verified numerically: at `t = 345600 s` the product of steps gives exactly 0.5.
  MATCHES the standard form.
- **Citation status**: CITED-BUT-UNVERIFIED — `ZWITTER_HALF_LIFE = 345600 s` is attributed to
  Cabanach 2020 in `constants.py:58`; not checked against the paper.
- **Correctness**: the math is right. The docstring's "At 20 min (1200s): integrity ~ 99.97%" is
  **wrong**, measured 99.76% (see module header). Note also this is the third independent
  implementation of the same decay in the repo: `bot.py:96 update_coating` does the same thing on a
  `BotState`, and both swarm engines inline `exp(-dt/(345600/log(2)))` (sim_engine.py:956 and 1396)
  rather than calling either function. Four copies of one formula.
- **Called by**: `sim_engine.py:290` (hero loop).
- **VERDICT**: FIX (docstring number), then KEEP.

---

## The three immune implementations

There are **three** as believed, plus a fourth partial one in `bot.py`. They do not agree with each
other on the encounter rate, on the evasion law, or on the spatial model.

### 1. `immune.py` + hero loop — `run_hero_trial` (sim_engine.py:242-688)

- Mechanism: kinetic-theory collision rate `rho*sigma*v_rel` -> Bernoulli encounter -> Bernoulli
  evasion `0.90*c^2`. Plus TAM drag and fibrin drag on `gamma_eff`. Plus a DAMPField that is never
  fed.
- Gate: `config.use_immune` (the ONLY engine that honours the flag) and `t >= IMMUNE_ONSET_S`.
- Measured strength: encounter rate 4.379e-6 /s, i.e. **0.0053 expected encounters per bot over a
  full 1200 s run**; after evasion, ~5e-4 expected captures. Effectively zero.
- Exercised by benchmarks? **No.** Both the CLAUDE.md sanity run and the 3-seed reference run set
  `n_heroes=0`, so `run_hero_trial` never executes.

### 2. `run_swarm` (sim_engine.py:807-1025)

- **Unreachable: line 810 raises `NotImplementedError` before any of the code runs.** Everything
  after line 812 is dead by construction (deliberately kept, per the no-deletion rule; the
  docstring says the kill model is broken).
- Had it run: `p_step = 0.001 * ramp * (1 - 0.9*coating) * dt` (sim_engine.py:952). That is a
  **0.001 /s base encounter rate**, a bare magic number with no source, which disagrees with
  `immune.py`'s physically-derived 4.379e-6 /s by a factor of **228**. Evasion is LINEAR in coating
  (`0.9*c`), not quadratic. No macrophage positions, no TAM drag, no DAMP.
- Ignores `config.use_immune` entirely.
- Exercised by benchmarks? **No** (raises immediately).

### 3. `run_swarm_fast` (sim_engine.py:1027-1570) — the engine the benchmarks actually use

- Mechanism (sim_engine.py:1405-1439): 50 macrophages seeded uniformly along the artery arc-length,
  each crawling toward the nearest recorded kill at **0.083e-6 m/s**; a bot within **10 um in
  arc-length** of a non-busy macrophage is captured with probability `1 - 0.90*coating^2`; a
  capturing macrophage is busy for 300 s (phagocytosis).
- Gate: `t > immune_onset` (a private 300.0 literal). **`config.use_immune` is not consulted.**
- Defects specific to this implementation:
  - **The capture test is per-timestep, not per-unit-time.** For a bot inside the 10 um window the
    probability is ~0.10 **every step**, i.e. an effective rate of ~50 /s at dt = 2e-3, and halving
    dt halves the capture rate. The model is not dt-convergent. In an engine whose whole selling
    point is a converged timestep, this is a genuine defect.
  - **1D capture geometry.** Distance is arc-length only. A macrophage "at s" can eat a bot on the
    far side of a 1.25 mm-radius lumen, 250x further away than the 10 um capture radius.
  - **Speed inconsistency, probable unit slip.** The chemotaxis speed 0.083e-6 m/s = 4.98 um/min,
    while `constants.MACROPHAGE_SPEED = 10e-6 m/s = 600 um/min` is used by `immune.py`. The two
    differ by **120x** and neither cites a source at the point of use. `constants.py:243` attributes
    "5-20 um/s" to Pixley 2012; 0.083 um/s is exactly 5 um/**min**, which is what published
    macrophage crawling speeds usually look like. This smells strongly like a per-minute value
    recorded as per-second in `constants.py`. Needs the actual Pixley figure checked.
  - Macrophages here are luminal free agents crawling at 5 um/min in a vessel where blood moves at
    millimetres per second. Physically that is not what circulating phagocytes do.
  - Bots that exited the artery in the same timestep can still be captured (`art_idx` is computed
    before the exit update), which would mislabel an exit as a capture.
  - Reporting bug shared with `run_swarm`: `ne = (~active & ~immune_caught).sum() - ic`
    (sim_engine.py:1540, and 1002 in `run_swarm`). Captured bots are already excluded by
    `~immune_caught`, so subtracting `ic` again **undercounts exits by the number of captures**.
- **Reachability, measured.** The artery is 0.2505 m long and bots advance at `v_fluid + v_prop`
  (millimetres per second). Live runs, seed 42, 300 bots:
  - `max_time=120`: `immune_captured=0`, 1389c/18h
  - `max_time=300`: `immune_captured=0`, 1809c/28h
  - `max_time=400`: `immune_captured=0`, 1809c/28h, **`exited=300`** — every bot has left the artery,
    and the kill counts are identical to the 300 s run, i.e. nothing happens after t=300 s.
  So the 300 s onset lands exactly after the simulation is biologically over. **The immune block in
  the production engine is unreachable at any benchmark duration.**

### 4. (partial) `bot.py:110 check_immune_capture`

- Yet another law: fixed `1e-5 * DT` encounter probability with LINEAR evasion `0.90*c`. Called from
  `bot.py:464`. Note it multiplies by the module-level `DT` rather than the caller's dt, so it
  ignores the actual timestep.

### Summary of the disagreement

| | encounter rate | evasion law | space | onset | honours `use_immune` | reachable |
|---|---|---|---|---|---|---|
| `immune.py` (hero) | 4.379e-6 /s, derived | `0.90 c^2` | none (well-mixed) | 300 s const | yes | yes, but `n_heroes=0` in benchmarks |
| `run_swarm` | 0.001 /s, magic | `1 - 0.9 c` | none | 300 s literal | no | no, raises |
| `run_swarm_fast` | ~0.1 per STEP within 10 um | `0.90 c^2` | 1D, 50 crawlers | 300 s literal | no | no, artery empty by 300 s |
| `bot.py` | `1e-5 * DT` | `0.90 c` | none | none | no | via bot.py:464 |

**What the benchmark numbers in CLAUDE.md mean for immunity: nothing.** The 98.7% selectivity and
the kill counts are produced with zero immune attrition. That is defensible as a stated best case,
but it must be stated. Right now `use_immune=True` appears in the benchmark command line and gives
the reader the opposite impression.

---

## Summary

**Counts** — 19 auditable items in `immune.py` (2 classes + 1 dataclass, 11 functions/methods, 4
module-level constants, plus the module header):

- KEEP: 3 (`DAMPSignal`, `DAMPField.update`, `coating_degradation` after its docstring is fixed)
- FIX: 10 (module header, `ImmuneState`, `macrophage_encounter_rate`,
  `process_macrophage_interaction`, `DAMPField`, `DAMPField.add_signal`, `CORONA_RATE`, `CORONA_MAX`,
  `corona_drag_multiplier`, `fibrin_drag_multiplier`)
- QUARANTINE: 1 (`IMMUNE_MAX_DRAG_MONO`, no reader anywhere)
- CITE: 5 (`macrophage_evasion`, `IMMUNE_ONSET_S`, `tam_drag_multiplier`, `DAMPField.__init__`,
  `DAMPField.local_intensity`, `DAMPField.immune_recruitment_multiplier` — several also carry FIX)

Items with more than one verdict are counted under their most serious.

### Top defects, most serious first

1. **No immune model runs in any benchmark** — sim_engine.py:1199 + 1406 (`immune_onset = 300.0`
   in `run_swarm_fast`). Measured: at `max_time=400` all 300 bots have exited by t=300 s and kills
   are identical to the 300 s run, so the onset gate is never crossed with bots present.
   `immune_captured = 0` at 120 s, 300 s and 400 s. The published selectivity and kill numbers are
   immune-free and must be labelled as such.
2. **`config.use_immune` is silently ignored by both swarm engines** — sim_engine.py:130 vs 807-1570.
   The flag is honoured only by the hero loop. A benchmark command that says `use_immune=True` is
   making a claim the code does not implement. This is exactly the kind of thing a reviewer will
   catch.
3. **`fibrin_drag_multiplier` docstring claims to explain the 20 minute treatment window; measured
   effect at 1200 s is 1.0000058** — immune.py:273-290. The paper's mechanistic story for the
   treatment window is contradicted by the code's own arithmetic by five orders of magnitude.
4. **Two contradictory protein-corona models, and the live path uses the inert one** —
   immune.py:252 (`1 + 3.33e-4 t`, 1.40 at 1200 s) vs forces.py:572 called from bot.py:269
   (`1 + 0.3(1-exp(-t/tau))`, 1.0007 at 1200 s), with the immune.py call site commented out at
   sim_engine.py:322. Factor ~570 disagreement in effect size, unresolved.
5. **`run_swarm_fast`'s capture probability is per-timestep, not per-unit-time** —
   sim_engine.py:1429-1430. `caught = rng.random(...) > evasion_prob` is evaluated every 2 ms with
   no `dt` factor, so the capture rate is ~50 /s and scales as 1/dt. Any dt convergence claim does
   not extend to the immune model.
6. **The entire DAMP / immunogenic-cell-death subsystem is disconnected** — immune.py:179-240 plus
   sim_engine.py:297. `add_signal` is never called, so the field is always empty; and the computed
   `damp_mult` is never passed to anything. ICD cannot be claimed as simulated.
7. **Likely unit slip in `MACROPHAGE_SPEED`, and a 120x internal contradiction** — constants.py:242
   (10 um/**s**, cited to Pixley 2012) vs sim_engine.py:1416 (0.083 um/s = 5 um/**min**). Published
   macrophage crawling is usually quoted per minute. The Pixley figure needs to be read directly.
8. **`macrophage_density = 1e8 /m^3` is uncited and 3-4 orders below circulating monocyte counts**
   — immune.py:58. It is the sole reason the hero immune model produces ~0.005 encounters per
   1200 s run.
9. **Dead parameters that mislead readers**: `vessel_radius` in `macrophage_encounter_rate`
   (immune.py:57, passed at sim_engine.py:299 and ignored) and `time_in_blood` in
   `fibrin_drag_multiplier` (immune.py:273, passed at sim_engine.py:320 and ignored). Both make the
   model look richer than it is.
10. **Exit-count arithmetic double-subtracts captures** — sim_engine.py:1540 and 1002:
    `ne = (~active & ~immune_caught).sum() - ic` undercounts exited bots by `ic`.
11. **`tam_drag_multiplier` deviates 5x from Einstein with no derivation** — immune.py:164. Gives
    1.075-1.15 at phi=0.3 where Einstein gives 1.75. Also mixes arc-length distance with a 3D sphere
    radius at the call site (sim_engine.py:314) and has no `tumor_radius == 0` guard.
12. **Coating decay implemented four times** — immune.py:293, bot.py:96, sim_engine.py:956,
    sim_engine.py:1396. Same formula, four places to drift.
13. **`CORONA_RATE` / `CORONA_MAX` defined twice** — immune.py:249-250 and constants.py:269-270,
    same values today, no import linking them.
14. **Docstring number wrong in three files** — coating at 20 min is 99.76%, written as 99.97% at
    immune.py:13, immune.py:298, bot.py:100.

### Uncited numbers, listed explicitly

These are the paper's weakest points in this module. Each is a bare literal with no derivation and
no literature source at the point of use.

| Value | Location | What it controls |
|---|---|---|
| `macrophage_density = 1e8` /m^3 | immune.py:58 | the entire hero encounter rate |
| `R_mac = 10e-6` m | immune.py:75 | collision cross-section |
| exponent 2 in `0.90 * c^2` | immune.py:92 | evasion vs coating loss |
| `IMMUNE_ONSET_S = 300.0` s | immune.py:96 ("monolith line 196") | whether immunity exists at all |
| `IMMUNE_MAX_DRAG_MONO = 1.15` | immune.py:97 ("monolith") | nothing, unused |
| ramp length `600.0` s | immune.py:116 (bare literal) | immune ramp-up shape |
| `tam_density = 0.3` | immune.py:138 | TAM drag magnitude (Mantovani cited for 30-50%, code takes the floor) |
| coefficient `0.5` in `1 + 0.5*phi` | immune.py:164 | TAM drag law, 5x below Einstein |
| radial shape `0.5 + 0.5*core` | immune.py:163 | TAM radial profile |
| `decay_rate = 0.1` /s | immune.py:194 | DAMP signal lifetime (46 s) |
| pruning threshold `0.01` | immune.py:208 | DAMP list housekeeping |
| `spread = 1e-3` m | immune.py:213 | DAMP spatial footprint (diffusion length is ~96 um) |
| ceiling `2.0` and `K = 1` | immune.py:240 | ICD recruitment saturation |
| `CORONA_RATE = 0.02/60` /s | immune.py:249 ("monolith") | corona drag slope |
| `CORONA_MAX = 1.5` | immune.py:250 ("monolith") | corona drag ceiling |
| exponent 2 in `1 + (1-c)^2` | immune.py:290 | fibrin drag law |

Citations present but not usable as written: `Furie & Furie 2008, Cell 53:S97-S108` (immune.py:284,
year/volume/pages do not match a locatable paper) and `Yang 2019, protein corona formation on
nanoparticles` (immune.py:263, no journal, volume or pages).

Citations named but NOT verified against source in this pass (I did not fetch any paper):
Cabanach 2020 (0.90 evasion, 96 hr half-life), Kroemer 2013 (ICD), Pixley 2012 (macrophage speed),
Mantovani 2017 (TAM fraction).

**Numbers in the neighbouring swarm implementations that are also uncited**: `0.001` /s base
encounter rate (sim_engine.py:952), `50` macrophages (sim_engine.py:1189), `0.083e-6` m/s chemotaxis
speed (sim_engine.py:1416), `10e-6` m capture radius (sim_engine.py:1424), `300.0` s phagocytosis
duration (sim_engine.py:1439).
