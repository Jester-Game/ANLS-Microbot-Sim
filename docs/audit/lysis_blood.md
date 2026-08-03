# Audit: `lysis.py` and `blood.py`

Auditor: automated fidelity pass. Date of audit: 2026-08-02.
Scope: `/Users/sid/Downloads/ANLS_Rebuild/lysis.py` (187 lines) and
`/Users/sid/Downloads/ANLS_Rebuild/blood.py` (178 lines), in full.

Method. Every symbol was read, every constant traced to its definition in `constants.py`,
every named model compared against its standard textbook form, every caller located by
`grep` across the repo (excluding `archive/`), and every numerical claim in a docstring
recomputed by running the actual code. Where I could not verify something I say so
explicitly. Nothing was modified; this report is the only file written.

Verification scripts used (kept, not deleted):
`/private/tmp/claude-501/-Users-sid-Downloads-ANLS-Rebuild/11169965-5368-43be-8318-4c7ce468e197/scratchpad/chk1.py`
through `chk5.py`.

---

# Part 1 — `lysis.py`

Module docstring claims: "Kill mechanism: stress x time accumulates across contacts,
decays by 0.97 per step between contacts."

Both halves of that sentence are wrong as implemented. Fatigue does **not** accumulate
across contacts (see `FatigueField.get_or_create`), and 0.97 per step is the value
`constants.py` explicitly documents as a per-**second** figure that must be raised to the
power `dt` (see `FATIGUE_DECAY` below). This is flagged in detail per entry.

Second global note: `constants.py:184-192` labels the entire threshold family
(`LYSIS_CANCER_PA`, `LYSIS_CANCER_TIME`, `LYSIS_HEALTHY_PA`, `LYSIS_HEALTHY_TIME`) as
**DEPRECATED**, stating that "the live kill model is the sigma-membrane rupture model in
`interstitial.py`". So most of `lysis.py` is a parallel, superseded kill model. It is still
imported by `sim_engine.py:84-87`, so it is not inert dead code from the interpreter's
point of view, and one live consumer (`k_safe`) reports a result derived from it.

---

### module import block (lines 7-18)

- **Purpose**: pull in the deprecated stress-time thresholds, the K+ safety constants and
  the two Hertz/DLC helpers from `forces.py`.
- **Signature**: N-A.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: four imports are unused and were confirmed dead by count
  (`grep -c` returns 1, i.e. the import line only):
  - `math` (line 7) — no `math.` reference anywhere in the file.
  - `List`, `Optional` (line 9) — never used; the only annotation is `events: list`,
    the builtin.
  - `DT` (line 12) — imported from `constants` and never referenced. This is the specific
    thing that would have made the `FATIGUE_DECAY` unit bug visible.
  No divide-by-zero or unit risk.
- **Called by**: N-A.
- **VERDICT**: FIX — mark the four unused imports as unused (comment), or remove `DT` only
  after `FATIGUE_DECAY` is corrected to use it. Nothing to delete otherwise.

---

### `FATIGUE_THRESH_CANCER` (line 20)

- **Purpose**: energy-per-area dose at which a cancer cell membrane is declared lysed under
  the old stress-time fatigue model.
- **Signature**: derived scalar. `LYSIS_CANCER_PA [Pa] * LYSIS_CANCER_TIME [s]` -> **Pa·s**.
  Measured value: **4725.0 Pa·s** (35 000 Pa x 0.135 s).
- **Math / physics**: a linear damage-accumulation (Palmgren-Miner style) rule,
  `D = integral(sigma dt)`, failure at `D >= sigma_c * t_c`. This is *not* a named
  biophysical membrane model. The real cell-lysis literature (Qiang 2019 PNAS 116:19828,
  cited in `constants.py:283` for the decay only) works in strain-cycle counts, not
  stress-time products, and the project's own live model works in membrane tension
  (mN/m), not Pa·s. So the quantity being accumulated has no stated physical
  interpretation.
- **Citation status**: **UNCITED**. `constants.py:189-190` gives `35000` and `0.135` with
  the bare comment "DEPRECATED fatigue threshold" and no source, no derivation, no
  Wolfram check. The 0.135 s in particular has the flavour of a fitted number.
- **Correctness**: no arithmetic bug. The unit is Pa·s and it is compared in
  `sim_engine.py:983-986` against `stress * contact_dt`, which is also Pa·s, so that
  comparison is at least dimensionally consistent.
- **Called by**: `sim_engine.py:984` (inside `run_swarm`) — **and that reference is a
  latent `NameError`**, see the top defect list. Also `FATIGUE_THRESHOLDS` (line 27).
- **VERDICT**: CITE — needs a source for 35 kPa and 0.135 s, or an explicit
  "phenomenological, no source" marker so a reader cannot mistake it for a measured value.

---

### `FATIGUE_THRESH_HEALTHY` (line 21)

- **Purpose**: same, for healthy tissue cells.
- **Signature**: `55 000 Pa * 0.5 s` -> **27 500 Pa·s** (verified by running the module).
- **Math / physics**: same linear damage rule. Ratio healthy/cancer = 27500/4725 = **5.82x**.
  The project's live physics claims a cancer/healthy softness contrast of
  `3.83 / 1.5 = 2.55x` in membrane rupture tension (`CLAUDE.md` physics rules). So the
  deprecated model bakes in a selectivity contrast **2.3x larger** than the live model.
  Anything that still reads these thresholds is therefore biased toward optimistic
  selectivity relative to the production model.
- **Citation status**: **UNCITED** (`constants.py:191-192`).
- **Correctness**: no arithmetic bug.
- **Called by**: `sim_engine.py:984` (same latent `NameError`), `FATIGUE_THRESHOLDS` (line 28),
  `FatigueField.get_or_create` fallback (line 63).
- **VERDICT**: CITE.

---

### `FATIGUE_THRESH_BLOOD` (line 22)

- **Purpose**: lysis threshold for RBC / WBC / platelet, to represent hemolysis risk.
- **Signature**: `FATIGUE_THRESH_HEALTHY * 2` -> **55 000 Pa·s**.
- **Math / physics**: a bare factor of 2 on a tissue-cell threshold. There *is* a standard
  model for shear-induced hemolysis, the Giersiepen/Heuser power law
  `dHb/Hb = C * tau^a * t^b` with `a ~ 2.4`, `b ~ 0.8` — i.e. hemolysis damage is
  **strongly non-linear in stress and sub-linear in time**, not a linear `sigma*t` product.
  The implementation therefore does not match any hemolysis model I can name; it is an
  arbitrary scaling of a different cell type's number.
- **Citation status**: **UNCITED**. The "2" appears nowhere else and has no comment.
- **Correctness**: no arithmetic bug. Note that RBCs are the *most* fragile blood component
  in reality, so making them 2x *harder* to lyse than a tissue cell is directionally
  suspicious and would understate off-target hemolysis if this path were live.
- **Called by**: `FATIGUE_THRESHOLDS` (lines 29-31) only. `FATIGUE_THRESHOLDS` is itself
  only read by `FatigueField.get_or_create`, which nothing calls. Effectively unreachable.
- **VERDICT**: CITE (and QUARANTINE-adjacent — it is only reachable through dead code).

---

### `FATIGUE_THRESH_NEOENDO` (line 23)

- **Purpose**: lysis threshold for tumour neo-endothelium.
- **Signature**: `30e3 * 0.2` -> **6000 Pa·s**.
- **Math / physics**: same linear damage rule. Two magic factors written inline with no
  names: a 30 kPa stress and a 0.2 s time.
- **Citation status**: **UNCITED**. Worse than the others — the numbers are not even
  promoted to named constants in `constants.py`, so they are invisible to anyone auditing
  the constants file.
- **Correctness**: no arithmetic bug.
- **Called by**: `FATIGUE_THRESHOLDS` (line 32) only; unreachable in practice (see above).
- **VERDICT**: CITE.

---

### `FATIGUE_DECAY` (line 24)  — **TOP DEFECT**

- **Purpose**: per-timestep retention fraction for accumulated fatigue between contacts,
  representing membrane elastic rebound / repair.
- **Signature**: dimensionless fraction. Value in `lysis.py`: **0.97**.
- **Math / physics**: exponential decay `D <- D * f` applied once per timestep. For the
  physical rate to be timestep-independent, `f` must be `f_per_sec ** dt`.
- **Citation status**: the *rate* is CITED-BUT-UNVERIFIED at its source
  (`constants.py:281-288` cites Qiang 2019 PNAS 116:19828 for "membrane damage measurable
  after 15-60 cycles" and asserts repair is on an hours timescale). The cited fact
  (damage after 15-60 cycles, repair over hours) does **not** support a 3%-per-second
  rebound; 3%/s corresponds to a ~33 s repair timescale, which contradicts the "hours"
  claim written directly above it. So even the corrected constant is not supported by the
  paper it cites.
- **Correctness**: **BUG, confirmed by execution.** `constants.py:287-288` defines
  ```
  FATIGUE_DECAY_PER_SEC = 0.97
  FATIGUE_DECAY = FATIGUE_DECAY_PER_SEC ** DT   # 0.9999390834405195
  ```
  and the comment above it says in as many words: "FATIGUE_DECAY: fraction of fatigue
  retained per SECOND (not per step)". `lysis.py:24` **shadows** that with its own
  module-level `FATIGUE_DECAY = 0.97`, applied **per step**. Measured:
  - `lysis.FATIGUE_DECAY = 0.97`, `constants.FATIGUE_DECAY = 0.99993908...`
  - retention after 1 simulated second at `dt = 2e-3`:
    **lysis: 2.43e-07**, constants: 0.97 (correct).
  The `lysis.py` version wipes accumulated fatigue by a factor of 4 million per second.
  Any fatigue not delivered inside a single 2 ms step is erased. This makes the module's
  own headline claim ("stress x time accumulates across contacts") false by roughly seven
  orders of magnitude, and it makes the model timestep-dependent: halving `dt` doubles the
  number of decay applications and squares the loss.
- **Called by**: `FatigueField.decay_all` (line 83), which is called live at
  `sim_engine.py:633` on every capillary step of the hero trial. The decay is therefore
  executed in production, it just currently has nothing to decay (see `FatigueField`).
- **VERDICT**: **FIX** — delete the local definition and import `FATIGUE_DECAY` from
  `constants`, i.e. use `0.97 ** dt`, and pass `dt` into `decay_all` so the rate is
  timestep-independent. Separately, CITE: the Qiang 2019 reference does not support 3%/s.

---

### `FATIGUE_THRESHOLDS` (lines 26-33)

- **Purpose**: cell-type -> threshold lookup for `FatigueField`.
- **Signature**: `Dict[str, float]`, values in Pa·s. Keys: cancer, healthy, rbc, wbc,
  platelet, neoendo.
- **Math / physics**: N-A (lookup table).
- **Citation status**: N-A (inherits the four entries' status; all UNCITED).
- **Correctness**: no bug. Note the key set does not match the cell-type vocabulary used
  by `tumor.cell_at_position` (`rbc`, `wbc`, `platelet`, `cancer`, `healthy`) plus the
  interstitial types; `neoendo` is not produced by any generator I could find, and the
  interstitial types `immune` / `fibroblast` (`tumor.py:137`) are **absent**, so they
  would silently fall through to the healthy default at line 63.
- **Called by**: `FatigueField.get_or_create` (line 63) only.
- **VERDICT**: FIX — add the missing `immune` / `fibroblast` keys or make the fallback
  loud, so an unrecognised cell type cannot be silently treated as healthy tissue.

---

### `class LysisEvent` (line 37)

- **Purpose**: one recorded kill, for post-hoc analysis and provenance.
- **Signature**: dataclass. `time [s]`, `position_s [m arc-length]`, `cell_type [str]`,
  `stress_pa [Pa]`, `cumulative_fatigue [Pa·s]`, `bot_id [int]`.
- **Math / physics**: N-A (data record).
- **Citation status**: N-A.
- **Correctness**: the class itself is fine. **The way it is populated is not.**
  `sim_engine.py:606-613` constructs every event with hardcoded literals:
  ```
  stress_pa=10397, cumulative_fatigue=4725   # cancer
  stress_pa=1250,  cumulative_fatigue=27500  # healthy
  ```
  `4725` and `27500` are exactly `FATIGUE_THRESH_CANCER` and `FATIGUE_THRESH_HEALTHY`, and
  `10397` / `1250` are unexplained. The kills these events describe are produced by
  `interstitial.py`'s membrane-tension model, which never computes these numbers. So every
  `LysisEvent.stress_pa` in the record is **fabricated data**, not a measurement of the
  event it labels. Mitigating fact: `LysisTracker.events` is never read anywhere in the
  live tree (`grep -rn "\.events\b" --exclude-dir=archive` returns only the append at
  `lysis.py:165`), so nothing currently consumes it. It is a trap for the next person who
  does. `bot_id` is never set by any caller and stays 0 for every event, so events cannot
  be attributed to bots.
- **Called by**: `sim_engine.py:84-87` (import), `sim_engine.py:606-613` (construction),
  `LysisTracker.record_kill` (line 164).
- **VERDICT**: FIX — either plumb the real per-event stress/tension through from
  `interstitial.py`, or mark the fields `stress_pa` / `cumulative_fatigue` as
  NOT-MEASURED placeholders so they can never be reported as data.

---

### `class CellFatigue` (line 47)

- **Purpose**: per-cell damage accumulator state.
- **Signature**: dataclass. `cell_type [str]`, `threshold [Pa·s]`, `cumulative [Pa·s]`,
  `lysed [bool]`, `n_contacts [int]`.
- **Math / physics**: N-A (state container).
- **Citation status**: N-A.
- **Correctness**: no bug. `n_contacts` is written by `accumulate` but never read by
  `stats()` or anything else — dead field.
- **Called by**: `FatigueField.get_or_create` (line 64) only, which nothing calls.
- **VERDICT**: QUARANTINE — reachable only via dead code; mark it.

---

### `class FatigueField` (line 55)

- **Purpose**: registry of every cell the swarm has damaged, so damage persists across
  repeat contacts.
- **Signature**: holds `cells: Dict[int, CellFatigue]` and `next_id: int`.
- **Math / physics**: linear damage accumulation with exponential recovery.
- **Citation status**: N-A (container).
- **Correctness**: the class as a whole does not deliver its stated purpose, because
  `get_or_create` cannot re-identify a cell (next entry).
- **Called by**: instantiated as a default field of `LysisTracker` (line 162). Only
  `decay_all()` is ever called on it (`sim_engine.py:633`). `get_or_create`, `accumulate`
  and `stats` have **zero call sites** in the live tree.
- **VERDICT**: QUARANTINE — mark the whole class as inert. Do not delete; it is the
  scaffolding a correct per-cell damage model would need.

---

### `FatigueField.get_or_create` (line 60) — **TOP DEFECT (design)**

- **Purpose**: name promises "return the existing damage record for this cell, or start a
  new one".
- **Signature**: `cell_type [str] -> cell_id [int]`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **the function never gets; it only creates.** There is no lookup of any
  kind — `next_id` increments unconditionally and a fresh zeroed `CellFatigue` is stored
  every call. Verified: five consecutive `get_or_create('cancer')` calls returned ids
  `[0, 1, 2, 3, 4]`. Consequences:
  1. The module docstring's "accumulates across contacts" is impossible, because a
     re-contacted cell is a brand new cell with `cumulative = 0`.
  2. `stats()['total_cells_contacted']` counts *contacts*, not cells, so it over-reports
     the number of distinct cells touched by exactly the re-contact multiplicity. This is
     the same class of re-entry inflation that `CLAUDE.md` already records for the live
     kill pipeline (1.9x-5.9x).
  There is no cell identity anywhere (no position, no voxel index) that would let this
  function do what its name says.
- **Called by**: nothing in the live tree.
- **VERDICT**: FIX — the signature must take a cell identity (voxel index or 3D position),
  not just a type string. Until then, QUARANTINE and rename in a comment so the misleading
  name cannot be trusted.

---

### `FatigueField.accumulate` (line 67)

- **Purpose**: add one timestep of damage to a tracked cell and report whether it lysed.
- **Signature**: `cell_id [int], stress_dlc [Pa], dt [s] -> lysed_this_call [bool]`.
- **Math / physics**: `D += sigma * dt`; lysis when `D >= threshold`. Linear
  (Palmgren-Miner) damage rule. Consistent in units: Pa x s = Pa·s vs a Pa·s threshold.
- **Citation status**: UNCITED as a membrane-failure model (see `FATIGUE_THRESH_CANCER`).
- **Correctness**: two silent-failure paths.
  1. `if cell_id not in self.cells: return False` (line 68-69) — an unknown id is
     indistinguishable from "did not lyse". Verified: `accumulate(9999, 1e9, 1.0)`
     returns `False` with no error. A caller bug would be invisible.
  2. `if cell.lysed: return False` (line 71-72) — correct behaviour (already-dead cells
     do not re-die), but it shares the same return value as "no damage yet", so a caller
     cannot distinguish the three states.
  `n_contacts` is incremented per *timestep*, not per contact event, so its name is wrong.
  No divide-by-zero.
- **Called by**: nothing.
- **VERDICT**: QUARANTINE (unused) + FIX the silent `False` on unknown id if it is ever
  revived.

---

### `FatigueField.decay_all` (line 80)

- **Purpose**: apply elastic rebound to every non-lysed tracked cell.
- **Signature**: `() -> None`. Mutates `cell.cumulative [Pa·s]`.
- **Math / physics**: `D <- D * FATIGUE_DECAY`, exponential recovery.
- **Citation status**: see `FATIGUE_DECAY` — CITED-BUT-UNVERIFIED, and the cited paper
  does not support the rate.
- **Correctness**: inherits the per-step/per-second bug in full (4e6x too fast). Also has
  no `dt` argument at all, so it is structurally incapable of being timestep-independent.
  Currently harmless only because `self.cells` is always empty.
- **Called by**: `sim_engine.py:633` (live, hero capillary loop).
- **VERDICT**: FIX — take `dt` and use `constants.FATIGUE_DECAY_PER_SEC ** dt`.

---

### `FatigueField.stats` (line 85)

- **Purpose**: summarise the fatigue field for reporting.
- **Signature**: `() -> dict` with `total_cells_contacted`, `cancer_kills`,
  `healthy_kills`, `blood_kills`, `total_kills` (all counts).
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: two reporting defects.
  1. `total_cells_contacted = len(self.cells)` counts records, and records are created
     per contact (see `get_or_create`), so this is a **contact count mislabelled as a cell
     count**.
  2. The buckets do not partition. `neoendo` kills land in `total_kills` but in none of
     `cancer_kills` / `healthy_kills` / `blood_kills`. Verified: one lysed `neoendo`
     produces `{'cancer_kills': 0, 'healthy_kills': 0, 'blood_kills': 0, 'total_kills': 1}`.
     A reader summing the three named buckets gets 0 while total says 1.
- **Called by**: `LysisTracker.summary` (line 186) only, which is itself never called
  (`TrialResult.summary` at `sim_engine.py:159` builds its own dict and does not use it).
- **VERDICT**: QUARANTINE (unreachable) + FIX the bucket partition before reviving.

---

### `check_lysis` (line 97)

- **Purpose**: the original instantaneous lysis test, superseded by the fatigue model.
- **Signature**: `stress [Pa], contact_time [s], cell_type [str] -> bool`.
- **Math / physics**: `stress >= sigma_c AND contact_time >= t_c`. This is a
  **rectangular** failure criterion in the (sigma, t) plane, which is *not* the same model
  as the Pa·s product used everywhere else in this file. The two disagree: 70 kPa for
  0.07 s passes the fatigue rule (4900 > 4725 Pa·s) but fails `check_lysis` (0.07 < 0.135).
  Two mutually inconsistent kill criteria coexist in one module.
- **Citation status**: **UNCITED** (same deprecated constants).
- **Correctness**: `return False` for any cell type other than cancer/healthy — silent
  fallback: RBC, WBC, platelet and neoendo can never lyse through this path, with no
  warning.
- **Called by**: **nothing**. It is imported at `sim_engine.py:85` but `grep` for
  `check_lysis` in `sim_engine.py` returns only that import line. The in-file comment at
  line 96 already says "DEPRECATED ... not called from sim_engine" and that is accurate.
- **VERDICT**: QUARANTINE — already marked; keep the marker, and remove the dead import at
  `sim_engine.py:85` so the dependency graph stops implying it is used.

---

### `class KPotassiumTracker` (line 106) — **TOP DEFECT**

- **Purpose**: track serum K+ released by tumour lysis against the Cairo-Bishop tumour
  lysis syndrome threshold, i.e. the project's patient-safety claim.
- **Signature**: `total_released_mol [mol]`, `total_cleared_mol [mol]`,
  `blood_volume_L [L] = 5.0`.
- **Math / physics**: a zeroth-order (constant-rate) clearance model,
  `dC/dt = release_rate/V - k`. Real renal potassium handling is **flow-and-
  concentration-dependent** (excretion ~ GFR x plasma [K+] x fractional excretion), i.e.
  first order, `dC/dt = release/V - k*C`. A constant `mol/min` sink cannot represent that
  and, critically, keeps subtracting when there is nothing to subtract.
- **Citation status**: `blood_volume_L = 5.0` is **UNCITED** in code (5 L is the standard
  adult value, but it is written as a bare default). `K_DANGER_MMOL_L = 6.0` is named
  "Cairo-Bishop" in `constants.py:198`, which is a real and appropriate criterion —
  CITED-BUT-UNVERIFIED (no paper, volume or page given, and Cairo-Bishop's laboratory TLS
  K+ criterion is usually stated as >=6.0 mmol/L *or* a 25% rise from baseline; the 25%
  arm is absent). `K_PER_CELL = 3.86e-13` and `RENAL_CLEARANCE = 5.8e-5` are
  **UNCITED** (`constants.py:197,199`).
- **Correctness**: **the K+ safety metric is vacuous.** Measured end to end:
  - `RENAL_CLEARANCE = 5.8e-5 mol/min` over a 300 s run removes **2.90e-4 mol**.
  - the reference 1000-bot benchmark's 8825 cancer kills release
    `8825 x 3.86e-13 = 3.41e-9 mol`.
  - clearance exceeds release by a factor of **~85 000**.
  - kills needed in 300 s merely to break even with clearance: **7.5e8**.
  - kills needed to reach 6 mmol/L with clearance switched off entirely: **7.8e10**.
  Therefore `concentration_mmol_L()` returns exactly 0.0 and `is_safe()` returns `True`
  for every physically reachable kill count. `is_safe()` is live: it is reported as
  `'k_safe'` in `TrialResult.summary()` (`sim_engine.py:164`) and printed in the hero JSON
  (`sim_engine.py:1597`). **A reported "k_safe: True" is not evidence of safety; it is a
  constant.** This is the single most paper-relevant defect in my scope.
  Sanity check on `K_PER_CELL` itself: 3.86e-13 mol at a physiological intracellular
  [K+] of 140 mM implies a cell volume of 2.76 pL, i.e. radius 8.70 um / diameter 17.4 um.
  That is a plausible tumour-cell size, but `tumor.py:128` uses a cancer cell radius of
  8.0 um (1.19 pL -> 1.67e-13 mol). So `K_PER_CELL` is internally inconsistent with the
  project's own cancer cell geometry by a factor of **2.3x**, and neither number is cited.
- **Called by**: `LysisTracker` default field (line 161); `.clear()` at `sim_engine.py:674`
  (live, every timestep); `.is_safe()` at `sim_engine.py:164` (live).
- **VERDICT**: **FIX** — make clearance first-order in concentration and bounded by what
  has actually been released (a constant sink that runs with an empty pool is a bug, not a
  model), and CITE `K_PER_CELL`, `RENAL_CLEARANCE`, `blood_volume_L`. Until then the
  `k_safe` output must not appear in the paper.

---

### `KPotassiumTracker.release` (line 111)

- **Purpose**: add the K+ payload of `n_cells` lysed cells to the released pool.
- **Signature**: `n_cells [count] -> None`. Adds `n_cells * K_PER_CELL [mol]`.
- **Math / physics**: linear; every cell type contributes the same K+.
- **Citation status**: **UNCITED** (`K_PER_CELL`, `constants.py:197`).
- **Correctness**: no arithmetic bug. Modelling gap: RBCs, platelets and healthy cells all
  release the same 3.86e-13 mol as a cancer cell despite differing in volume by more than
  an order of magnitude (`tumor.py:125-129`: platelet R = 1.5 um vs cancer R = 8.0 um, a
  150x volume ratio). `record_kill` calls `release(1)` regardless of type.
- **Called by**: `LysisTracker.record_kill` (line 170).
- **VERDICT**: FIX (scale by cell volume) + CITE.

---

### `KPotassiumTracker.clear` (line 114)

- **Purpose**: renal removal of K+ over one timestep.
- **Signature**: `dt [s] -> None`. Adds `RENAL_CLEARANCE [mol/min] * (dt/60) [min]` to
  `total_cleared_mol [mol]`.
- **Math / physics**: constant-rate sink. Unit conversion `dt/60.0` is **correct** —
  verified: 500 steps of `dt = 2e-3` accumulate `9.6667e-7 mol`, matching `5.8e-5/60`
  exactly.
- **Citation status**: **UNCITED** (`RENAL_CLEARANCE`, `constants.py:199`). No source, and
  no statement of what physiological quantity 5.8e-5 mol/min is meant to be. For
  orientation, normal renal K+ excretion is roughly 40-120 mmol/day = 2.8e-5 to 8.3e-5
  mol/min, so the magnitude is at least in the right band — but that is my arithmetic, not
  the code's citation.
- **Correctness**: **BUG** — clearance accrues unconditionally, with no reference to how
  much K+ is actually in the pool. `total_cleared_mol` grows monotonically forever and can
  (and does) exceed `total_released_mol` by five orders of magnitude. The `max(0, ...)` in
  `concentration_mmol_L` hides the negative result but creates a "clearance credit": a
  large late burst of kills would be invisible because the credit already swallows it.
  This is what makes the whole safety metric vacuous.
- **Called by**: `sim_engine.py:674` (live, once per timestep of the hero trial).
- **VERDICT**: **FIX** — clear `min(rate*dt, current_pool)` at minimum, first-order
  `k * C * V * dt` properly. And CITE.

---

### `KPotassiumTracker.concentration_mmol_L` (line 117)

- **Purpose**: net serum K+ concentration above baseline.
- **Signature**: `() -> [mmol/L]`.
- **Math / physics**: `C = max(0, released - cleared) [mol] / V [L] * 1000 [mmol/mol]`.
  The `*1000` mol->mmol conversion is **correct** (verified: 10 000 cells -> 7.72e-7
  mmol/L, matching `1e4 * 3.86e-13 / 5.0 * 1000` by hand).
- **Citation status**: N-A (arithmetic) — inherits UNCITED inputs.
- **Correctness**: the `max(0, ...)` is a **silent clamp** that masks the clearance-credit
  bug above; without it the sign error would have been obvious. No divide-by-zero risk in
  practice (`blood_volume_L` defaults to 5.0) but there is no guard if a caller sets it
  to 0. Note also this is a **delta** above baseline, while `K_DANGER_MMOL_L = 6.0` is an
  **absolute** serum level; comparing a delta to an absolute threshold ignores the ~4.0
  mmol/L physiological baseline and is therefore optimistic by that whole amount.
- **Called by**: `safety_ratio` (line 122), `is_safe` (line 128), `LysisTracker.summary`
  (line 183, itself unused).
- **VERDICT**: FIX — add the physiological baseline before comparing to an absolute
  threshold, and replace the `max(0,...)` clamp with a correct pool model.

---

### `KPotassiumTracker.safety_ratio` (line 121)

- **Purpose**: headroom factor between the danger threshold and the current level.
- **Signature**: `() -> dimensionless`, `K_DANGER / C`.
- **Math / physics**: simple ratio.
- **Citation status**: N-A.
- **Correctness**: returns `float("inf")` when `C <= 1e-20`. Verified: an empty tracker
  returns `inf`, and so does the tracker after the full reference benchmark's 8825 kills.
  An `inf` safety ratio is not a result; it is the signature of a metric with no signal.
  The `1e-20` epsilon is an arbitrary magic number.
- **Called by**: `LysisTracker.summary` (line 184) only — dead.
- **VERDICT**: QUARANTINE (unreachable) + FIX if revived.

---

### `KPotassiumTracker.is_safe` (line 127)

- **Purpose**: boolean patient-safety verdict on hyperkalaemia.
- **Signature**: `() -> bool`, `C < 6.0 mmol/L`.
- **Math / physics**: threshold test.
- **Citation status**: CITED-BUT-UNVERIFIED (Cairo-Bishop named, no reference given, and
  the 25%-rise arm of the criterion is not implemented).
- **Correctness**: **always returns `True`** for every reachable kill count, per the
  measurement under `KPotassiumTracker`. This is the live one: it is surfaced as
  `'k_safe'` in `TrialResult.summary()`.
- **Called by**: `sim_engine.py:164` (live, in the reported hero summary).
- **VERDICT**: **FIX** — it is a constant dressed as a measurement. Either fix the
  clearance model so it can vary, or mark it clearly as NOT-A-RESULT so it cannot be
  quoted.

---

### `compute_contact_stress` (line 131)

- **Purpose**: Hertzian bot-cell contact stress with the DLC nano-asperity concentration
  factor applied.
- **Signature**: `E_cell [Pa], R_cell [m], overlap [m] -> stress [Pa]`.
- **Math / physics**: delegates to `forces.hertzian_contact_stress` then multiplies by
  `DLC_AMPLIFICATION = 7.5`. The delegate implements the **full Hertz sphere-sphere**
  result: `E* = 1/((1-nu1^2)/E1 + (1-nu2^2)/E2)`, `R* = 1/(1/R1 + 1/R2)`,
  `F = (4/3) E* sqrt(R*) delta^1.5`, `sigma_max = (6 F E*^2 / (pi^3 R*^2))^(1/3)`.
  I checked that chain algebraically: substituting `F` gives
  `sigma_max = (8/pi^3)^(1/3) E* sqrt(delta/R*)`, i.e. the standard
  `sigma_max = (2/pi) E* sqrt(delta/R*)` up to the numeric prefactor
  `(8/pi^3)^(1/3) = 0.6366 = 2/pi`. **MATCHES the standard Hertz form exactly.**
  Measured: E_cell = 500 Pa, delta = 1 um -> 2.847 kPa; E_cell = 5000 Pa -> 28.47 kPa.
- **Citation status**: CITED (Johnson 1985 *Contact Mechanics*; Kim 2007 J. Biomech.
  40:S364) for Hertz — the formula matches the standard form, so this one is genuinely
  verified. `DLC_AMPLIFICATION = 7.5` is CITED-BUT-UNVERIFIED (Persson 2023 Tribology
  Letters 71:99 named in `forces.py:154`; the code's own note admits "the 100 nm DLC
  asperity geometry is speculative", and 7.5 is a midpoint of a claimed 5-10x range, i.e.
  a +/-33% swing straight into every stress number).
- **Correctness**: no arithmetic bug. Three issues worth naming:
  1. Hertz assumes `delta << R*`. With `R* = 1.25 um` (bot 1.5 um, cell 7.5 um) and the
     `capillary_squeeze_contact` cap of `delta = 3 um`, `delta/R* = 2.4`. **Hertz is being
     evaluated far outside its small-strain validity domain**, where it over-predicts
     stress badly.
  2. The parameter is named `R_cell` and forwarded as the delegate's `R_cell`; fine, but
     `BOT_R` is captured from module scope rather than passed, so a caller cannot model a
     different bot.
  3. `from constants import E_DLC` is a function-local import (line 132) — works, but it
     hides the dependency from the module header.
- **Called by**: imported at `sim_engine.py:85`; `grep` shows **no call site**. Note
  `interstitial.py:270` defines its **own, different** `compute_contact_stress(bot_r_um,
  cell_r_um, cell_stiffness_pa, f_grad, bot_speed)` — different signature, different
  units (um vs m), same name. That name collision is a live footgun.
- **VERDICT**: QUARANTINE (unused; the live path uses `interstitial.py`'s same-named
  function) + FIX the name collision by comment, and flag the Hertz validity breach.

---

### `capillary_squeeze_contact` (line 137)

- **Purpose**: geometric overlap forced between bot and cell when both are squeezed into a
  capillary narrower than their combined size.
- **Signature**: `bot_radius [m], cap_radius [m], max_overlap [m] = 3e-6 -> overlap [m]`.
- **Math / physics**: `overlap = min(R_bot + R_cell - R_cap, 3 um)`, zero if
  `R_bot + R_cell <= R_cap`. A pure geometric interference calculation, not a named model.
  Measured: cap radius 2-5 um all saturate at the 3 um cap; 8 um -> 1.0 um; 10 um -> 0.
- **Citation status**: **UNCITED** on both magic numbers.
  - `cell_r = 7.5e-6` (line 138) is hardcoded and matches **none** of the project's own
    cell radii in `tumor.py:125-129` (rbc 4.0, wbc 6.0, platelet 1.5, cancer 8.0,
    healthy 5.6 um). It is an orphan value.
  - `max_overlap = 3e-6` is justified in the trailing comment as "monolith line 2559",
    which is a **self-reference to the project's own old code, not a citation**. Under the
    standing rule that a comment claiming a source is not a source, this fails.
- **Correctness**: no divide-by-zero, no sign error. But the cap is doing enormous work:
  for every capillary at or below 5 um radius (i.e. every real capillary) the function
  returns the *same* 3 um regardless of geometry, so the kill physics downstream becomes
  independent of capillary size. And 3 um overlap on a 7.5 um cell is 40% deformation,
  which is outside Hertz validity (see above) — the two functions compound.
- **Called by**: imported at `sim_engine.py:85`; **no call site**. Unused.
- **VERDICT**: QUARANTINE (unused) + CITE the 3 um cap and reconcile `cell_r` with
  `tumor.py`.

---

### `contact_probability` (line 145)

- **Purpose**: probability that a squeeze of a given severity actually produces bot-cell
  contact.
- **Signature**: `squeeze_ratio [dimensionless] -> probability [0-1]`.
- **Math / physics**: a hand-drawn piecewise-linear ramp:
  `>0.5 -> 0.95`; `0.3-0.5 -> 0.60 + 0.35*(x-0.3)/0.2`; `0.15-0.3 -> 0.30 + 0.30*(x-0.15)/0.15`;
  `<=0.15 -> 0.0`. Not a named model of anything.
- **Citation status**: **UNCITED**. Nine magic numbers (0.5, 0.95, 0.3, 0.60, 0.35, 0.2,
  0.15, 0.30, 0.30) with no source, no derivation and no comment.
- **Correctness**: **discontinuity at x = 0.15.** Measured: `p(0.15) = 0.0000`,
  `p(0.1501) = 0.3002`. The function jumps by 0.30 across an infinitesimal change in
  input. The other two joins are continuous (`p(0.2999) = 0.5998`, `p(0.3) = 0.6000`;
  `p(0.4999) = 0.9498`, `p(0.5) = 0.9500`), so the 0.15 step is clearly unintended — the
  `<=0.15` branch should ramp from 0, not clip to 0. There is also no clamp for
  `squeeze_ratio < 0` (returns 0.0, fine) and the plateau at 0.95 means contact is never
  certain no matter how severe the squeeze, which is unexplained.
- **Called by**: imported at `sim_engine.py:86`; **no call site**. Unused.
- **VERDICT**: QUARANTINE (unused) + CITE + FIX the 0.15 discontinuity if revived.

---

### `class LysisTracker` (line 157)

- **Purpose**: the per-trial kill ledger reported as the simulation's headline result.
- **Signature**: `cancer_kills [count]`, `healthy_kills [count]`, `events [list]`,
  `k_tracker [KPotassiumTracker]`, `fatigue_field [FatigueField]`.
- **Math / physics**: N-A (accounting).
- **Citation status**: N-A.
- **Correctness**: see the three methods.
- **Called by**: `sim_engine.py:153` (field of `TrialResult`), `sim_engine.py:265`
  (instantiated in `run_hero_trial`), read at `sim_engine.py:161-163, 188-190, 793-794`
  and `training/train_ppo.py:17`. **This is live and load-bearing.**
- **VERDICT**: KEEP (with the fixes below).

---

### `LysisTracker.record_kill` (line 164) — **TOP DEFECT**

- **Purpose**: register one kill and its K+ release.
- **Signature**: `event [LysisEvent] -> None`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **every cell type that is not the exact string `"cancer"` is counted as
  a healthy kill.**
  ```
  if event.cell_type == "cancer": self.cancer_kills += 1
  else:                           self.healthy_kills += 1
  ```
  Verified: recording one kill each of `cancer, healthy, rbc, wbc, platelet, neoendo,
  typo_cancer` yields `1 cancer / 6 healthy` and a reported selectivity of 14.3%.
  Consequences:
  - RBC / WBC / platelet / neo-endothelial kills would be silently reported as healthy
    **tissue** kills, which is a different clinical claim entirely (hemolysis is not the
    same harm as parenchymal damage).
  - Any typo or new cell-type string is silently absorbed into `healthy_kills`, i.e. into
    the denominator of the headline selectivity figure, with no error.
  Currently latent only because `sim_engine.py:606-613` happens to pass only `'cancer'`
  and `'healthy'`. That is a one-string-away failure on the project's headline metric.
  Second issue: `k_tracker.release(1)` is called with a fixed count of 1 and no cell type,
  so K+ release ignores cell size entirely (see `release`).
- **Called by**: `sim_engine.py:607, 611` (live).
- **VERDICT**: **FIX** — dispatch on an explicit allowed set and raise (or count into a
  separate `other_kills` bucket) on anything unrecognised. Never let an unknown string
  land in `healthy_kills`.

---

### `LysisTracker.selectivity` (line 172)

- **Purpose**: the headline therapeutic-selectivity percentage.
- **Signature**: `() -> [percent]`, `100 * cancer / (cancer + healthy)`.
- **Math / physics**: a plain ratio. Correct as arithmetic.
- **Citation status**: N-A.
- **Correctness**: **returns `0.0` when there are zero kills.** Verified. A run that killed
  nothing reports "selectivity 0.0%", which reads as maximally *bad* selectivity when the
  truth is *undefined*. If any aggregation ever averages per-seed selectivities, zero-kill
  seeds would drag the mean down as if they were catastrophic off-target runs. `None` or
  `float('nan')` is the honest return. Note that the live benchmark path
  (`run_swarm_fast`) computes selectivity separately, so this specific function feeds the
  hero JSON, not the 3-seed benchmark.
- **Called by**: `sim_engine.py:163` (live, in `TrialResult.summary`), `lysis.py:182`.
- **VERDICT**: FIX — return `None`/NaN for the zero-kill case.

---

### `LysisTracker.summary` (line 178)

- **Purpose**: full dict of the trial's kill and safety outcome.
- **Signature**: `() -> dict`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: no bug in itself, but it exposes three values I have shown to be
  non-informative: `k_concentration_mmol_L` (always 0.0), `k_safety_ratio` (always `inf`),
  `k_safe` (always `True`), plus `fatigue_stats` from an always-empty field.
- **Called by**: **nothing.** `TrialResult.summary` (`sim_engine.py:159`) builds its own
  dict and only borrows `k_tracker.is_safe()`.
- **VERDICT**: QUARANTINE — mark unused. Do not delete; it is the natural place to report
  these once they are fixed.

---

# Part 2 — `blood.py`

Module docstring claims: "The blood is modeled as a non-Newtonian Casson fluid with
Womersley pulsatile flow and Fahraeus-Lindqvist correction for small vessels."

Verified against the code: the **velocity profile is an exactly parabolic Poiseuille
profile multiplied by a scalar sinusoid**. It contains no Bessel functions (so it is not
the Womersley solution), and it never references `TAU_Y`, `ETA_INF` or `RHO_BLOOD` (so the
Casson rheology has **no effect on the flow field at all**). A Casson fluid in a tube
produces a blunted plug-core profile; the code produces a parabola. The Casson and
Fahraeus-Lindqvist machinery lives entirely in `local_viscosity`, which is imported by
`sim_engine.py:78` and **never called**. The module docstring therefore overstates what the
module does, and it is the kind of claim that would go straight into a methods section.

### `blood_velocity` (line 21)

- **Purpose**: axial blood speed seen by the bot at its radial station and the current
  cardiac phase.
- **Signature**: `r_pos [m], R_vessel [m], t [s], v_mean [m/s] = V_CENTER, cardiac_phase
  [rad] = 0.0 -> [m/s]`.
- **Math / physics**: delegates to `forces.womersley_velocity`:
  `v = v_mean * (1 - (r/R)^2) * (1 + (systolic_ratio - 1) * sin(2 pi f t))`.
  The spatial factor is the standard **Poiseuille** parabola. The temporal factor is an ad
  hoc scalar sinusoid. This **DEVIATES** from the Womersley 1957 solution, which has a
  radius- and frequency-dependent phase lag and amplitude given by Bessel functions
  `J_0(alpha i^{3/2} r/R)`; at the module's own alpha ~ 2.0-2.4 the profile is measurably
  flattened relative to a parabola and the near-wall flow leads the core in phase. None of
  that is present. `forces.py:190-192` is honest about this in a note ("Full Womersley
  solution involves Bessel functions"), but `blood.py`'s own docstring at lines 24-27 and
  the module docstring at lines 6-9 both assert Womersley without qualification.
  There is also a naming/unit ambiguity: the argument is called `v_mean`, but the default
  is `V_CENTER = 0.25 m/s`, described in `constants.py:160` as "25 cm/s mean centerline
  velocity". Centerline (peak) and cross-section-mean differ by exactly 2x in Poiseuille
  flow. Because the parabola is written `v_mean * (1 - (r/R)^2)`, the value is being used
  as the **centerline** velocity, so `V_CENTER` is consistent with the formula — but the
  parameter name `v_mean` is wrong and invites a 2x error in any new caller.
- **Citation status**: **CITED-BUT-UNVERIFIED**. Womersley 1957 J. Physiol. 127:553-563 is
  named in `forces.py:173`; the implemented formula is **not** Womersley's.
- **Correctness**: three findings.
  1. **`cardiac_phase` is a dead parameter.** It is accepted, documented as "phase offset
     (rad)", and then never passed to `womersley_velocity`. Verified:
     `blood_velocity(0, R, 0.1, cardiac_phase=0)` and `... cardiac_phase=pi` return the
     **identical** value 0.35268206588930334. Any caller that thinks it is de-phasing the
     cardiac cycle is silently ignored.
  2. **Negative (upstream) velocity for `r_pos > R_vessel`**, unguarded. Measured:
     `r/R = 1.05 -> -0.0256 m/s`, `r/R = 1.5 -> -0.3125 m/s`. `CLAUDE.md` states the rule
     "Bot moves WITH flow. Never upstream." The mechanism that can breach `r/R > 1` is
     real: `artery.clamp_radial_position` (`artery.py:162,173`) clamps the bot using
     **compliance = 0.03**, while `blood.pulsatile_radius` computes the flow radius using
     **COMPLIANCE_AMP = 0.04**. During diastole the clamp's allowed radius exceeds the
     flow model's radius, so `r/R > 1` is arithmetically reachable.
     **Honest limit of my check**: I instrumented `sim_engine.blood_velocity` and ran a
     10 s hero trial (5000 calls, seed 42). I observed **0 negative samples** and a max
     `r/R` of **0.99973**. So the hazard is real and unguarded but I did **not** trigger it
     in that run, and I am not claiming it fires in production.
  3. `R_vessel = 0` raises `ZeroDivisionError` (confirmed). Callers guard it
     (`sim_engine.py:286` uses `if R_pulse > 0`), so this is a latent risk only.
- **Called by**: `sim_engine.py:78` (import), `sim_engine.py:287` (live, every hero step).
- **VERDICT**: FIX — wire `cardiac_phase` through or mark it dead; clamp `r/R <= 1`;
  reconcile the 0.03/0.04 compliance split with `artery.py`; rename `v_mean` to
  `v_centerline`. CITE — the Womersley attribution does not match the implementation and
  should be restated as "pulsatile Poiseuille approximation".

---

### `local_viscosity` (line 42)

- **Purpose**: effective blood viscosity accounting for shear thinning and vessel calibre.
- **Signature**: `shear_rate [1/s], vessel_diameter_um [um] = None -> eta [Pa·s]`.
- **Math / physics**: two composed models.
  - **Casson** (`forces.casson_viscosity`): `eta = (sqrt(tau_y) + sqrt(eta_inf * gamma))^2
    / gamma`. This **MATCHES** the standard Casson constitutive relation
    `sqrt(tau) = sqrt(tau_y) + sqrt(eta_inf * gamma)` with `eta = tau/gamma`. Correct.
  - **Fahraeus-Lindqvist** (`forces.fahraeus_lindqvist_ratio`): the Pries empirical fit
    `eta_0.45(D) = 220 exp(-1.3 D) + 3.2 - 2.44 exp(-0.06 D^0.645)`, renormalised as
    `eta_0.45(D)/3.2` so it is a ratio-to-bulk rather than ratio-to-plasma. That
    renormalisation is a defensible choice and the formula is the well-known Pries
    in-vitro fit, so the **form MATCHES**. Behaviour verified: minimum ratio ~0.396 at
    D = 8 um, rising to 0.720 at D = 4 um and 1.0 above 300 um — the correct
    Fahraeus-Lindqvist dip and its reversal below ~7 um.
- **Citation status**: **CITED-BUT-UNVERIFIED**, with a bibliographic problem.
  `constants.py:128` and `forces.py:196` both give "Pries et al. 1992, Circ. Res.
  75:904-915". That year/volume pair is internally inconsistent with Circulation
  Research's volume numbering — volume 75 is 1994, not 1992 — so the reference as written
  cannot be looked up. I could not verify the correct citation from here; it needs a
  bibliographic check before publication. The *formula* is right; the *pointer* is not.
  `TAU_Y = 14e-3 Pa` is CITED-BUT-UNVERIFIED (Kim 2009 J. Mech. Sci. Tech.; Kim 2011
  Korea-Aus Rheol J, named without volume/page). `ETA_INF = 3.0e-3 Pa·s` is **UNCITED**.
- **Correctness**: no arithmetic bug found. Three notes.
  1. `HEMATOCRIT` is imported at `blood.py:13` and **never used**. The FL fit is hardwired
     to Hct = 0.45 inside `forces.py`, so the model structurally cannot respond to a
     different haematocrit even though the constant exists and is imported here. Dead
     coupling.
  2. The `< 300` guard at line 57 is redundant — `fahraeus_lindqvist_ratio` already
     returns 1.0 above 300 um. Harmless, but it duplicates a threshold in two files.
  3. Composition concern: the Casson `eta` is evaluated with **whole-blood large-vessel**
     parameters and then multiplied by an FL ratio that is itself a whole-blood-at-Hct-0.45
     result. Both encode the same haematocrit effect, so there is a risk of partial double
     counting. I did not find a clean way to verify this either way; flagging it as an
     open question rather than asserting a bug.
  4. `casson_viscosity` regularises `gamma < 1e-6` by returning `eta_inf * 100`
     (`forces.py:102`) — a magic 100x cap with no source. That value propagates here.
- **Called by**: imported at `sim_engine.py:78` but **never called there** (`grep` returns
  only the import line). The only live caller is `capillary_flow_velocity` (line 107) in
  this same file, which is itself uncalled. **So the entire Casson + Fahraeus-Lindqvist
  rheology is unreachable in the production run.** That directly contradicts the module
  docstring.
- **VERDICT**: QUARANTINE (unreachable in production) + CITE the Pries reference properly
  and `ETA_INF`. Mark clearly that the advertised non-Newtonian rheology is not in the
  live path.

---

### `shear_rate_at_wall` (line 64) — **factor-of-2 defect**

- **Purpose**: wall shear rate, for wall-stress and margination reasoning.
- **Signature**: `v_center [m/s], R_vessel [m] -> gamma_dot [1/s]`.
- **Math / physics**: implements `gamma_dot = 4 * v_center / R`. The standard Poiseuille
  result is
  `gamma_dot_wall = 4 * v_MEAN / R = 8 * v_mean / D = 2 * v_MAX / R`.
  The formula `4 v / R` is correct **only if `v` is the cross-sectional mean**. The
  parameter is named `v_center`, and the module's own default flow speed `V_CENTER` is
  used as the *centerline* (peak) velocity in `blood_velocity`. Used consistently with the
  rest of the module, this function is therefore **2x too high**.
  Measured at R = 1.332 mm, v = 0.25 m/s: code returns **750.75 1/s**; the correct value
  for a centerline velocity of 0.25 m/s is **375.38 1/s**.
- **Citation status**: **UNCITED** — no reference for the Poiseuille wall-shear relation,
  and no statement of which velocity convention is intended. The docstring simply restates
  the code.
- **Correctness**: guarded against `R_vessel <= 0` (returns 0.0), so no divide-by-zero.
  The defect is the velocity convention, and it is exactly the "unit slip" class the audit
  brief warns about. Mitigation: nothing calls it, so nothing is currently wrong downstream.
- **Called by**: imported at `sim_engine.py:78`, **never called**. No other caller.
- **VERDICT**: FIX (rename the parameter to `v_mean` and document the convention, or
  change the coefficient to 2 and keep the name) + CITE + QUARANTINE until used.

---

### `pulsatile_radius` (line 77)

- **Purpose**: instantaneous lumen radius over the cardiac cycle.
- **Signature**: `R_static [m], t [s], cardiac_phase [rad] = 0.0 -> R(t) [m]`.
- **Math / physics**: `R(t) = R_0 (1 + A sin(2 pi f t + phi))` with
  `A = COMPLIANCE_AMP = 0.04`, `f = 1.2 Hz`. A first-order linear compliance model. Not a
  named model but a standard linearisation.
- **Citation status**: CITED-BUT-UNVERIFIED. `constants.py:145-146` cites "muscular
  arteries 3-5% compliance (Nichols & O'Rourke 2005)" with no page. The comparison is not
  safe as written, because arterial distensibility is normally quoted as **peak-to-peak
  diameter change**, whereas `A` here is the **amplitude** (half the peak-to-peak swing).
  Measured over one cycle: R ranges 1.2787 to 1.3853 mm about a 1.332 mm mean, i.e.
  **8.0% peak-to-peak**. If the cited 3-5% is peak-to-peak, `COMPLIANCE_AMP` is **2x too
  large** and should be 0.015-0.025. I cannot resolve which convention Nichols &
  O'Rourke use without the source, so I am flagging this as needing verification rather
  than asserting an error.
- **Correctness**: two concrete defects.
  1. **Docstring/code mismatch.** Line 86 states "Compliance amplitude is 3% (typical for
     muscular arteries)". The code uses `COMPLIANCE_AMP = 0.04`, i.e. **4%**. Confirmed by
     running: `constants.COMPLIANCE_AMP = 0.04`.
  2. **Cross-file inconsistency.** `artery.py:146` and `artery.py:162` both default
     `compliance = 0.03`, and `artery.clamp_radial_position` (the live anti-phasing clamp,
     called from `bot.py:485`) uses that 3% while this function's 4% sets the flow radius.
     Two different vessel radii are in play at the same instant. This is the mechanism
     behind the `r/R > 1` hazard noted under `blood_velocity`.
  No divide-by-zero. `cardiac_phase` **is** correctly used here (unlike in
  `blood_velocity`), which is itself an inconsistency: radius is phase-aware, velocity is
  not, so the two can never be given a relative phase even though physiologically the
  pressure/diameter wave and the flow wave are not in phase.
- **Called by**: `sim_engine.py:79` (import), `sim_engine.py:282` and `363` (live, every
  hero step).
- **VERDICT**: FIX — pick one compliance value, put it in `constants.py`, and have
  `artery.py` and `blood.py` both read it; correct the 3%/4% docstring; resolve the
  amplitude-vs-peak-to-peak convention against the source.

---

### `capillary_flow_velocity` (line 93) — **TOP DEFECT (magnitude)**

- **Purpose**: mean flow speed in a capillary, for bot transit-time reasoning.
- **Signature**: `cap_radius [m], pressure_drop_per_length [Pa/m] = 50.0 -> v_mean [m/s]`.
- **Math / physics**: `v_mean = R^2 (dP/dL) / (8 eta)`. This is the **Hagen-Poiseuille**
  mean velocity and it **MATCHES** the standard form exactly (`Q = pi R^4 dP / (8 eta L)`,
  `v_mean = Q / (pi R^2)`). The unit conversion `cap_radius * 2e6` (m -> um diameter) at
  line 107 is **correct** (4e-6 m -> 8 um).
- **Citation status**: **UNCITED** on both magic numbers, and the physics claim in the
  docstring is unsupported.
  - `pressure_drop_per_length = 50.0 Pa/m`, described as "typical ~50 for terminal
    capillaries" with no source.
  - the hardcoded `100.0 1/s` shear rate at line 107, labelled only "approx".
  - the docstring's "the Womersley number alpha < 0.01 at this scale" is checkable and is
    **wrong by a factor of ~1.7**: `womersley_number(4e-6)` returns **0.00604**, not
    < 0.01... that one actually holds. But `womersley_number(1e-5)` = 0.0151 > 0.01, so
    the claim is calibre-dependent and stated without qualification. The *conclusion*
    (Poiseuille is fine in capillaries) is correct; the stated bound is sloppy.
- **Correctness**: **the default produces a velocity ~4 orders of magnitude below
  physiology.** Measured with the default 50 Pa/m:
  | cap radius | v returned | |
  |---|---|---|
  | 2 um | 0.0078 um/s | |
  | 3 um | 0.0319 um/s | |
  | 4 um | 0.0569 um/s | |
  | 5 um | 0.0848 um/s | |
  Against the project's own literature constant `CAP_FLOW_TERMINAL = 0.8e-3 m/s =
  800 um/s` (`constants.py:276`, cited to Ivanov 1981 Microvascular Res, published range
  0.8-2.5 mm/s), the function under-predicts by **~14 000x** at R = 4 um.
  Back-solving: reaching 800 um/s at R = 4 um with the code's own eta (1.756e-3 Pa·s)
  requires **dP/dL = 7.0e5 Pa/m**. An independent physiological estimate (25 mmHg across a
  0.7 mm capillary) gives **4.8e6 Pa/m**. Either way the default of 50 Pa/m is wrong by
  four to five orders of magnitude.
  `eta <= 0` is guarded (returns 0.0) so no divide-by-zero.
- **Called by**: **nothing** in the live tree (`tools/AUDIT_INVENTORY.md:1454` records
  only `archive/test_blood.py`). This is why the error has survived: it is never exercised.
- **VERDICT**: **FIX** the default `pressure_drop_per_length` (and CITE it), CITE the
  100 1/s shear rate, and QUARANTINE until a caller exists. As written this function must
  never be used to produce a number for the paper.

---

### `reynolds_number` (line 113)

- **Purpose**: justify the laminar / Stokes-regime assumptions the rest of the physics
  rests on.
- **Signature**: `velocity [m/s], diameter [m], viscosity [Pa·s] = VISC_0 -> Re
  [dimensionless]`.
- **Math / physics**: `Re = rho v D / eta`. **MATCHES** the standard diameter-based
  Reynolds number exactly.
- **Citation status**: N-A for the formula (universal). The **quoted values in the
  docstring are UNCITED and two of them are wrong**, which matters because these are the
  numbers that justify "laminar" and "Stokes regime".
- **Correctness**: the code is right; the docstring is not. Recomputed with the function
  itself:
  | docstring claim (lines 120-122) | actual |
  |---|---|
  | ulnar artery Re ~ 239 | **201.7** at v = 0.25 m/s, D = 2 x 1.332 mm |
  | | 238.8 only with the **stale** R = 1.577 mm that `constants.py:151-154` explicitly retired on 2026-06-14 |
  | bot Re ~ 1e-5 | **8.67e-5** at v = 95.4 um/s, D = 3 um — an order of magnitude off |
  | capillaries Re ~ 1e-4 | **1.94e-3** at v = 0.8 mm/s, D = 8 um — 20x off |
  The scientific conclusions (laminar; Stokes valid) survive all three corrections
  comfortably, so nothing downstream breaks. But three stale/wrong numbers sitting in a
  docstring are exactly the numbers that get copied into a methods section.
  No divide-by-zero guard on `viscosity = 0`, but the default is non-zero.
- **Called by**: `dean_number` (line 175) in this file. No external caller in the live
  tree (`tools/AUDIT_INVENTORY.md` records only `archive/test_blood.py`).
- **VERDICT**: FIX the three docstring values (recompute against the current
  `ARTERY_RADIUS = 1.332e-3`) + QUARANTINE the function as unused outside `dean_number`.

---

### `womersley_number` (line 131)

- **Purpose**: justify the choice of pulsatile flow model.
- **Signature**: `R_vessel [m], viscosity [Pa·s] = VISC_0 -> alpha [dimensionless]`.
- **Math / physics**: `alpha = R sqrt(omega rho / eta)` with `omega = 2 pi f`.
  **MATCHES** the standard Womersley number definition exactly.
- **Citation status**: formula N-A (standard). Docstring claims **UNCITED and
  self-contradictory**.
- **Correctness**: the code is correct; the docstring contains a **direct
  self-contradiction and a non sequitur**.
  1. Line 137 says "For ulnar artery (R = 1.58 mm): alpha ~ 2.4". Line 143 says "Our use
     of Womersley is justified for alpha ~ **3.4** in the main artery." Two different
     values for the same vessel in the same docstring.
  2. Recomputed: `womersley_number(1.58e-3) = 2.388` (so 2.4 is right, but for the
     **retired** 1.577 mm radius); `womersley_number(1.332e-3) = 2.013` for the current
     mean radius; `womersley_number(1.252e-3) = 1.892` for the flow-effective radius.
     **3.4 is not reproducible from any radius in the project.**
  3. Lines 141-143 argue: "When alpha < 1, the Womersley pulsatile solution reduces to
     quasi-steady Poiseuille flow. Our use of Womersley is justified for alpha ~ 3.4."
     That is a **non sequitur that argues against the code**: alpha ~ 2.0 is *greater*
     than 1, so the quasi-steady reduction is **not** justified — which is precisely the
     approximation `womersley_velocity` actually makes (a parabola times a sinusoid).
     The docstring's own criterion condemns the implementation it is defending.
  4. `womersley_number(4e-6) = 0.00604` for a capillary, so the "Poiseuille is exact"
     claim at line 139 does hold.
- **Called by**: **nothing** in the live tree.
- **VERDICT**: FIX the docstring (single correct alpha, recomputed at
  `ARTERY_RADIUS = 1.332 mm`, and an honest statement that alpha ~ 2 means the
  quasi-steady parabolic profile is an approximation with known error) + QUARANTINE.

---

### `DEAN_FACTOR` (line 156)

- **Purpose**: prefactor scaling the secondary-flow velocity in curved vessel sections.
- **Signature**: dimensionless scalar, **0.01**.
- **Math / physics**: an empirical multiplier on the Dean secondary-flow expression.
- **Citation status**: **UNCITED**. The only justification is the trailing comment
  "monolith line 212" — a pointer to the project's own superseded code, which under the
  standing rule is not a citation.
- **Correctness**: no arithmetic issue. But it is doing all the quantitative work in
  `dean_secondary_velocity` (see next entry), and it is a pure fit parameter with no
  stated provenance.
- **Called by**: `dean_secondary_velocity` default argument (line 158).
- **VERDICT**: CITE (or state explicitly that it is a tuned parameter with no source).

---

### `dean_secondary_velocity` (line 158)

- **Purpose**: tangential (swirl) velocity imposed on the bot in curved artery sections,
  which drives `bot.theta` and therefore where around the circumference the bot ends up.
- **Signature**: `v_center [m/s], curvature [1/m], rf [dimensionless r/R],
  R_vessel [m], dean_factor [dimensionless] -> v_dean [m/s]`.
- **Math / physics**: `v_dean = k * V_c * (kappa * R_vessel) * (1 - rf^2)`.
  Dimensions check out: `[m/s] * [dimensionless] * [dimensionless] = [m/s]`. The
  2026-06-17 fix noted in the docstring (multiplying by `R_vessel` to turn a 1/s into a
  m/s) is **correct and verified** — without it the expression would indeed have units
  1/s.
  **But the model DEVIATES from Dean 1927.** Every standard curved-pipe result scales the
  secondary flow with the Dean number `De = Re sqrt(a/Rc)`, i.e. the secondary flow
  depends on **Reynolds number** — that is the entire content of Dean's analysis. The
  implemented expression contains **no Re, no rho, and no eta**. Verified: changing the
  fluid cannot change the answer, because neither `RHO_BLOOD` nor `VISC_0` appears. The
  whole Re dependence has been collapsed into the uncited constant 0.01. So the citation
  "Dean 1927, Phil. Mag. 4:208-223" does not support the formula as written.
  The `(1 - rf^2)` shape is also not Dean's: Dean's secondary flow is a **counter-rotating
  vortex pair** with flow outward along the mid-plane and inward along the walls, changing
  sign within the cross-section. `(1 - rf^2)` is a single-signed parabolic profile that
  never reverses. It is a plausible *magnitude* envelope; it is not the vortex structure.
- **Citation status**: **CITED-BUT-UNVERIFIED** — Dean 1927 named, formula does not match.
  `DEAN_FACTOR = 0.01` is **UNCITED**.
- **Correctness**: measured magnitudes on the real centerline
  (`centerline_blender_FULL.csv`, 394 points, curvature 0 to 568.5 1/m):
  at the sharpest bend (kappa = 568.5 1/m, R = 1.115 mm) `v_dean = 1.58e-3 m/s`, i.e.
  **0.63% of V_CENTER**. So the effect is small either way; a wrong prefactor here is not
  going to move kill counts much. For `rf > 1` the sign flips (`rf = 1.5 -> -4.06e-4 m/s`),
  unguarded, which is the same `r/R > 1` hazard as in `blood_velocity`.
  Caller-side issue worth recording: `sim_engine.py:336` calls this with the **global
  constant** `V_CENTER`, not the local `v_flow` that was computed 50 lines earlier, so the
  secondary flow does not respond to local velocity at all. And `sim_engine.py:337` does
  `bot.theta += (v_dean / max(bot.r, 1e-9)) * dt`, which for a bot near the centerline
  divides by up to 1e-9 and yields ~3e5 rad/s of angular velocity. The `max(..., 1e-9)`
  guard prevents the crash but not the non-physical spin.
- **Called by**: `sim_engine.py:79` (import), `sim_engine.py:336` (live, hero path, gated
  on `config.use_dean and cp.curvature > 0`).
- **VERDICT**: FIX — either restore an Re dependence so the Dean citation is honest, or
  relabel it plainly as "empirical swirl term, prefactor tuned, not Dean 1927". Also pass
  the local `v_flow` instead of the global `V_CENTER`. CITE `DEAN_FACTOR`.

---

### `dean_number` (line 170)

- **Purpose**: report the Dean number to justify the first-order curved-flow treatment.
- **Signature**: `velocity [m/s], diameter [m], radius_curvature [m],
  viscosity [Pa·s] = VISC_0 -> De [dimensionless]`.
- **Math / physics**: `De = Re_D * sqrt(d / (2 Rc))`. Since `d/(2 Rc) = a/Rc` with `a` the
  pipe radius, this is exactly the standard `De = Re sqrt(a/Rc)`. **MATCHES the standard
  form.**
- **Citation status**: formula N-A (standard). The docstring's two numerical claims are
  **UNCITED and both are wrong**.
- **Correctness**: the code is correct; the docstring is falsified by the project's own
  geometry. Computed over all 392 centerline points with non-zero curvature, at
  v = V_CENTER = 0.25 m/s:
  - **De min = 6.69, median = 69.0, max = 202.2**
  - docstring line 174 claims "Our artery: De ~ 0.1-5" — off by one to two orders of
    magnitude, and the claimed range does not overlap the actual range at all.
  - docstring line 173 states "For De < 40, first-order correction valid". By the code's
    own stated criterion, the first-order Dean treatment is **invalid over more than half
    the artery** (median De = 69, peak 202). Nothing in the code checks this or warns.
  `radius_curvature <= 0` returns 0.0 before the division, so **no divide-by-zero**
  (verified for Rc = 0 and Rc = -1). That guard is correct.
  The "De < 40" threshold itself is stated without a source; I could not verify it, and
  quoted validity limits for Dean's series in the literature vary, so it needs a citation
  either way.
- **Called by**: **nothing** in the live tree (only `archive/test_blood.py`).
- **VERDICT**: FIX the docstring range (recompute from the real centerline: 6.7-202) +
  CITE the De < 40 validity claim + QUARANTINE as unused. This matters because
  `dean_secondary_velocity` **is** live and its validity rests on a Dean number this
  function shows to be 10-40x larger than documented.

---

# Summary

## Counts

| | |
|---|---|
| Entries audited | **37** (27 in `lysis.py`, 10 in `blood.py`) |
| KEEP | **2** |
| FIX | **17** |
| QUARANTINE (unused, mark it) | **13** |
| CITE (needs a source) | **5** as the primary verdict; **14** entries carry a CITE component |

Breakdown of the FIX verdicts by severity: 4 are science-invalidating (K+ safety metric,
`record_kill` type dispatch, `FATIGUE_DECAY` unit error, `capillary_flow_velocity`
magnitude), 7 are model-fidelity or unit issues, 6 are documentation values that are
falsified by the code itself.

Live-path reality check: of the 7 names `sim_engine.py:84-87` imports from `lysis.py`,
**4 are never called** (`check_lysis`, `compute_contact_stress`,
`capillary_squeeze_contact`, `contact_probability`). Of the 5 names imported from
`blood.py` at `sim_engine.py:77-79`, **2 are never called** (`local_viscosity`,
`shear_rate_at_wall`). The entire `FatigueField` accounting is inert
(`get_or_create`/`accumulate`/`stats` have zero call sites), and the entire Casson +
Fahraeus-Lindqvist rheology advertised in the `blood.py` module docstring is unreachable
in production.

## Top defects, most serious first

1. **`lysis.py:106-128` — the K+ patient-safety metric is a constant, not a measurement.**
   `RENAL_CLEARANCE` removes 2.90e-4 mol over a 300 s run while the reference benchmark's
   8825 kills release 3.41e-9 mol: clearance exceeds release by **~85 000x**. Reaching the
   6 mmol/L Cairo-Bishop threshold would need **7.8e10 kills**. Measured:
   `concentration_mmol_L()` is always 0.0, `safety_ratio()` is always `inf`, `is_safe()` is
   always `True`. `is_safe()` is **live** and reported as `k_safe` at `sim_engine.py:164`
   and printed at `sim_engine.py:1597`. Root cause at `lysis.py:114-115`: clearance accrues
   unconditionally with no reference to the pool, so it builds an unbounded "credit", and
   the `max(0, ...)` at line 118 hides it. Compounding: `K_PER_CELL = 3.86e-13` implies a
   17.4 um cell while `tumor.py:128` uses 16 um (2.3x volume mismatch), and the delta
   concentration is compared against an **absolute** threshold, ignoring the ~4 mmol/L
   baseline. **Why it matters**: a hyperkalaemia-safety claim in the paper would be
   supported by a boolean that cannot ever be `False`.

2. **`lysis.py:166-169` — `record_kill` counts every non-`"cancer"` string as a healthy
   tissue kill.** Verified: recording one kill each of `cancer, healthy, rbc, wbc,
   platelet, neoendo, typo_cancer` gives `1 cancer / 6 healthy`, selectivity 14.3%. Blood
   cell lysis (hemolysis) and neo-endothelial damage would be reported as parenchymal
   healthy-tissue kills, and any typo lands silently in the denominator of the project's
   **headline selectivity metric**. Latent today only because `sim_engine.py:606-613`
   happens to pass exactly two strings. **Why it matters**: selectivity is the paper's
   central claim and it is one string away from being silently wrong.

3. **`lysis.py:24` — `FATIGUE_DECAY = 0.97` shadows `constants.py:288` and applies a
   per-second rate per timestep.** `constants.py:282` says in as many words "fraction of
   fatigue retained per SECOND (not per step)" and computes `0.97 ** DT = 0.99994`.
   `lysis.py` ignores it. Measured retention after 1 simulated second at dt = 2e-3:
   **2.43e-07** (lysis) vs 0.97 (constants) — a factor of **4 million**. `decay_all()` is
   called live at `sim_engine.py:633`. It also makes the model timestep-dependent, so a
   convergence study on `dt` would change the physics. **Why it matters**: it falsifies the
   module's own headline claim of cumulative damage, and it is a textbook
   per-step/per-second unit slip in a file that mixes s, Pa and Pa·s.

4. **`blood.py:93-110` — `capillary_flow_velocity` default is wrong by ~14 000x.** With
   the default `pressure_drop_per_length = 50.0 Pa/m` (uncited, "typical ~50"), a 4 um
   capillary returns **0.057 um/s** against the project's own cited literature constant
   `CAP_FLOW_TERMINAL = 800 um/s` (`constants.py:276`, Ivanov 1981). Back-solving requires
   dP/dL ~ 7.0e5 Pa/m from the code's own viscosity, or ~4.8e6 Pa/m from physiology. The
   Hagen-Poiseuille formula itself is correct; the input is not. Currently uncalled, which
   is the only reason it has survived. **Why it matters**: capillary transit time sets
   contact count, which sets kill count. Any future use of this function silently destroys
   the kill model.

5. **`blood.py:170-178` + `blood.py:158-167` — the Dean treatment is used outside its own
   stated validity, and the secondary-flow formula does not match the cited paper.**
   Computed over all 392 curved centerline points: **De = 6.7 to 202, median 69**, against
   a docstring claiming "Our artery: De ~ 0.1-5" and "For De < 40, first-order correction
   valid". So the live `dean_secondary_velocity` (called at `sim_engine.py:336`) operates
   at Dean numbers 1.7x to 5x beyond the code's own validity limit, and the two ranges do
   not even overlap. Separately, `dean_secondary_velocity` contains **no Reynolds
   dependence at all** (no rho, no eta) despite citing Dean 1927, whose entire result is
   parameterised by Re; the dependence has been collapsed into the uncited
   `DEAN_FACTOR = 0.01`. Mitigating: the resulting swirl is only 0.63% of `V_CENTER` at the
   sharpest bend, so the numerical impact is small. **Why it matters**: a named-model
   citation that the implementation does not satisfy is exactly the defect class this
   audit exists to catch.

Runner-up defects, recorded but below the top five:
`blood.py:21-39` `cardiac_phase` is accepted and silently ignored (verified: phase 0 and
phase pi return the identical value);
`blood.py:64-74` `shear_rate_at_wall` is 2x too high under the module's own centerline-velocity
convention (750.75 vs 375.38 1/s);
`blood.py:86` docstring says 3% compliance while the code uses 4%, and `artery.py:162` uses
3% for the wall clamp against `blood.py`'s 4% for the flow radius, which makes `r/R > 1`
and hence upstream flow arithmetically reachable (I did **not** observe it in a 10 s hero
run; max `r/R` seen was 0.99973);
`lysis.py:60-65` `get_or_create` never gets, so `total_cells_contacted` counts contacts not
cells and cross-contact accumulation is impossible;
`blood.py:120-122` three stale Reynolds numbers in a docstring (239 vs 201.7 using the
retired 1.577 mm radius; 1e-5 vs 8.67e-5; 1e-4 vs 1.94e-3);
`blood.py:137,143` two contradictory Womersley numbers in one docstring (2.4 and 3.4), with
3.4 not reproducible from any radius in the project, and a justification paragraph that
argues against the approximation it defends;
`sim_engine.py:606-613` populates every `LysisEvent` with fabricated `stress_pa` literals
(10397 / 1250) and `cumulative_fatigue` values that are just the threshold constants;
`lysis.py:145-153` `contact_probability` jumps discontinuously from 0.0 to 0.30 at
squeeze_ratio 0.15 (verified);
`lysis.py:172-176` `selectivity()` returns 0.0% for a zero-kill run instead of undefined.

## Uncited numbers

Every value below is a magic number whose only justification in the tree is a comment, a
self-reference to the old monolith, or nothing at all. These are the paper's weakest points.

**`lysis.py` (and the `constants.py` entries it depends on):**

| # | value | location | note |
|---|---|---|---|
| 1 | `35000` Pa | `constants.py:189` via `lysis.py:20` | cancer lysis stress, "DEPRECATED", no source |
| 2 | `0.135` s | `constants.py:190` via `lysis.py:20` | cancer lysis time, no source, looks fitted |
| 3 | `55000` Pa | `constants.py:191` via `lysis.py:21` | healthy lysis stress, no source |
| 4 | `0.5` s | `constants.py:192` via `lysis.py:21` | healthy lysis time, no source |
| 5 | `x 2` | `lysis.py:22` | blood-cell threshold factor; contradicts the Giersiepen power-law form of hemolysis |
| 6 | `30e3` Pa | `lysis.py:23` | neo-endothelium stress, inline, not even a named constant |
| 7 | `0.2` s | `lysis.py:23` | neo-endothelium time, inline |
| 8 | `0.97` | `lysis.py:24` | fatigue decay; wrong unit **and** the Qiang 2019 reference in `constants.py:283` ("repair over hours") contradicts a 33 s recovery timescale |
| 9 | `5.0` L | `lysis.py:109` | blood volume, bare default |
| 10 | `3.86e-13` mol | `constants.py:197` via `lysis.py:112` | K+ per cell; implies a 17.4 um cell vs `tumor.py:128`'s 16 um |
| 11 | `5.8e-5` mol/min | `constants.py:199` via `lysis.py:115` | renal K+ clearance; magnitude is in the right band by my arithmetic but the code cites nothing |
| 12 | `6.0` mmol/L | `constants.py:198` via `lysis.py:125,128` | "Cairo-Bishop" named but no reference; the 25%-rise arm of the criterion is not implemented |
| 13 | `1e-20` | `lysis.py:123` | epsilon guarding the safety ratio |
| 14 | `7.5e-6` m | `lysis.py:138` | hardcoded cell radius matching **none** of `tumor.py:125-129` |
| 15 | `3e-6` m | `lysis.py:137` | max overlap; justified only as "monolith line 2559" (self-reference); also 2.4x `R*`, breaching Hertz validity |
| 16-24 | `0.5, 0.95, 0.3, 0.60, 0.35, 0.2, 0.15, 0.30, 0.30` | `lysis.py:146-152` | nine breakpoints and slopes of `contact_probability`, no source, one discontinuity |
| 25 | `7.5x` | `constants.py:50` via `lysis.py:134` | DLC amplification; Persson 2023 named but the code itself calls the asperity geometry "speculative", and it is a midpoint of a 5-10x range (+/-33% straight into every stress) |
| 26 | `10397`, `1250` Pa | `sim_engine.py:608,612` | fabricated per-event stresses written into `LysisEvent` |

**`blood.py` (and the `constants.py` / `forces.py` entries it depends on):**

| # | value | location | note |
|---|---|---|---|
| 27 | `0.01` | `blood.py:156` `DEAN_FACTOR` | justified only as "monolith line 212"; absorbs the entire missing Reynolds dependence |
| 28 | `50.0` Pa/m | `blood.py:94` | capillary pressure gradient; wrong by 4-5 orders of magnitude |
| 29 | `100.0` 1/s | `blood.py:107` | hardcoded "approx" capillary shear rate; real capillary shear is ~1000-2000 1/s |
| 30 | `40` | `blood.py:173` | "For De < 40, first-order correction valid" — stated validity limit with no source, and violated by the real geometry |
| 31 | `0.1-5` | `blood.py:174` | claimed Dean range; actual is 6.7-202 |
| 32 | `239`, `1e-5`, `1e-4` | `blood.py:120-122` | quoted Reynolds numbers; actual 201.7, 8.67e-5, 1.94e-3 |
| 33 | `2.4` and `3.4` | `blood.py:137,143` | two contradictory Womersley numbers; 3.4 not reproducible from any project radius |
| 34 | `3%` vs `0.04` | `blood.py:86` vs `constants.py:145` | docstring/code mismatch; and `artery.py:162` uses a third value, 0.03 |
| 35 | `0.04` | `constants.py:145` `COMPLIANCE_AMP` | cites "Nichols & O'Rourke 2005, 3-5%" with no page; unresolved whether 3-5% is amplitude or peak-to-peak (measured peak-to-peak here is 8.0%, so possibly 2x too large) |
| 36 | `300` um | `blood.py:57` | Fahraeus-Lindqvist cutoff, duplicated in `forces.py:209` |
| 37 | `1.6` | `constants.py:144` `SYSTOLIC_RATIO` | peak/mean velocity ratio, no source |
| 38 | `3.0e-3` Pa·s | `constants.py:135` `ETA_INF` | high-shear viscosity, no source |
| 39 | `x 100` | `forces.py:102` | Casson low-shear regularisation cap, no source, propagates into `local_viscosity` |
| 40 | "Pries et al. 1992, Circ. Res. 75:904-915" | `constants.py:128`, `forces.py:196` | the **formula** matches the known Pries fit, but the year/volume pair is internally inconsistent (Circ Res vol 75 is 1994) and cannot be looked up as written. Needs a bibliographic check — I could not resolve the correct reference from here. |

Total distinct uncited or unverifiable numerical values: **40**, of which 26 sit in
`lysis.py`'s dependency chain and 14 in `blood.py`'s.

Nothing in either file was modified. All items marked QUARANTINE are unused code that
should be labelled in place, not removed.
