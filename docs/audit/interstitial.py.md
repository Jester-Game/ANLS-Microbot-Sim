# Audit: `interstitial.py`

**Scope**: entire file (580 lines). This module is the production kill model. Every cancer/healthy
kill reported by `run_swarm_fast` and `run_hero_trial` is decided inside `simulate_interstitial`.

**Auditor rules applied**: nothing trusted from comments; every formula re-derived; every number
either traced to a source or listed as uncited; nothing deleted, only marked.

**Verification tooling used**
- Wolfram Language kernel: re-derived the full Hertz to line-tension chain independently of the code.
- Live runs in `chrono_env` (`OMP_NUM_THREADS=1`): dt sweep, speed sweep, guidance sweep, cell-count
  sweep, DLC amplification sweep, rupture-threshold sweep, empty-grid fallback, and the CLAUDE.md
  sanity benchmark.
- Callers found by grep across the repo.

**Headline**: the module computes a defensible Hertz contact, but three of its load-bearing claims are
measurably false, and the number it produces ("cancer kills") has no well-defined biological unit.

---

## Independent Wolfram re-derivation of the contact chain

Inputs: `E_DLC = 170 GPa`, `nu_bot = 0.3`, `nu_cell = 0.5`, `F_grad = 1.054e-10 N`, `R_bot = 1.5 um`,
`DLC_AMPLIFICATION = 7.5`.

| cell | E* (Pa) | R* (m) | delta (nm) | 2 um cap binds? | a (nm) | F_hertz (N) | stress_base (Pa) | stress_dlc (Pa) | delta_sigma (mN/m) | contacts to kill |
|---|---|---|---|---|---|---|---|---|---|---|
| cancer (8.0 um, 1500 Pa) | 2000.0 | 1.263e-6 | 107.3 | no | 368.2 | 1.054e-10 | 247.4 | 1855.8 | **0.34167** | **4.39** |
| healthy (5.6 um, 8000 Pa) | 10666.7 | 1.183e-6 | 35.9 | no | 206.2 | 1.054e-10 | 789.0 | 5917.7 | **0.61013** | **6.28** |
| neoendo (5.0 um, 2000 Pa) | 2666.7 | 1.154e-6 | 91.3 | no | 324.6 | 1.054e-10 | 318.4 | 2388.0 | 0.38758 | n/a (inert) |

Results of the check:
- The docstring's claim "Cancer: 0.342 mN/m, healthy: 0.610 mN/m (Wolfram-verified)" is **CONFIRMED**.
- `F_hertz` recomputed in Step 4 comes back to exactly `f_grad` (1.054e-10 N), so the force balance in
  Step 3 is self-consistent and the 2 um overlap cap at line 310 **never binds** at production loads.
  It is dead defensive code, harmless.
- **The stiffness contrast partly cancels itself.** A softer cancer cell gives a *larger* contact
  radius `a` (368 nm vs 206 nm), so it receives *less* line tension per contact (0.342 vs 0.610 mN/m).
  The rupture-threshold ratio is 3.83/1.50 = 2.55x, but the actual contacts-to-kill ratio is only
  6.28/4.39 = **1.43x**. The selectivity headroom from the softness mechanism is 1.43x, not 2.55x.
  Nothing in the file states this.

---

## Module header (lines 1-18)

- **Purpose**: states what the module is and pre-declares the known fallback defect.
- **Correctness**: honest and accurate about the 72% fallback and about 1.50 mN/m being estimated.
  Two claims in it are **measurably wrong**:
  1. Line 7, "cancer 1.50 mN/m <- SOFTER. This contrast IS the selectivity mechanism." **FALSE.**
     Measured: setting `sigma_rupture_cancer = sigma_rupture_healthy = 3.83` (i.e. deleting the
     contrast entirely) still yields **92.3%** selectivity in the standalone tumor field. At 1.50 the
     figure is 95.2%. The contrast is worth about **3 percentage points**, not the mechanism.
     The real mechanism is `nearest_cancer()` targeting plus the 72% cancer composition.
  2. Line 16, "Measured at ~85% of visits." The live invariant printed by the sanity run is
     **83.4%**, not ~85%. Minor, but the file should quote the number the code prints.
- **VERDICT**: FIX. Correct line 7 to say the contrast contributes roughly 3 points and that
  selectivity is dominated by targeting plus composition. Correct 85% to 83.4%.

---

### `compute_wall_deformation` (line 21)

- **Purpose**: decide whether a bot wider than a capillary can squeeze through, and how big an
  endothelial gap results.
- **Signature**: `(bot_diameter_m: m, cap_diameter_m: m) -> (wall_strain: dimensionless, gap_formed:
  bool, gap_size_m: m)`.
- **Math / physics**: engineering strain `epsilon = (D_bot - D_cap)/D_cap`, thresholded at
  `MAX_WALL_STRAIN = 0.30`. This is not a named contact model; it is a linear-strain heuristic. It
  does **not** match any Hertz, Hooke-shell or Mathur-membrane form. There is no constitutive law
  connecting strain to gap formation.
- **Citation status**: **CITED-BUT-UNVERIFIED**. "Hobbs 1998" and the 380-780 nm gap range are named
  in the docstring but nothing in the formula derives from them, and `TUMOR_GAP_SIZE` (the constant
  that would carry the Hobbs number) does not exist.
- **Correctness**: **BROKEN, two defects.**
  1. `TUMOR_GAP_SIZE` is not defined in `constants.py`. Verified live:
     ```
     compute_wall_deformation(3e-6, 2e-6)
     -> ImportError: cannot import name 'TUMOR_GAP_SIZE' from 'constants'
     ```
     Every call where the capillary is narrower than the bot raises. Only the `cap >= bot` early
     return at line 31 works.
  2. Return semantics are inconsistent between branches. When the bot fits (line 31) it returns
     `gap_formed=True` and `gap_size = cap - bot`, i.e. a *clearance*, in metres. When the bot does
     not fit it would return `TUMOR_GAP_SIZE`, a pre-existing anatomical gap. Two different physical
     quantities behind one name. Also `gap_formed` at line 36 actually means "can squeeze through",
     which is the opposite reading of the name.
- **Called by**: **nothing**. Grep across all `*.py` in the repo finds no caller.
- **VERDICT**: QUARANTINE. Mark it dead and broken in place (do not delete). If it is ever revived,
  it needs `TUMOR_GAP_SIZE` defined with the Hobbs 1998 citation, one consistent return meaning, and
  a real membrane model rather than a linear strain threshold.

---

### `from forces import hertzian_contact_stress, dlc_amplified_stress` (line 41)

- **Purpose**: comment at line 42 claims `compute_contact_stress` "delegates to forces.py".
- **Correctness**: **The comment is false.** Grep confirms neither imported name appears anywhere
  else in `interstitial.py`. `compute_contact_stress` (line 270) re-implements the Hertz chain
  inline and calls neither function. This is a dead import plus a misleading comment.
  Consequence for the science: there are now **two independent Hertz implementations**
  (`forces.hertzian_contact_stress` returns `sigma_max = (6 F E*^2 / (pi^3 R*^2))^(1/3)`,
  the classic Johnson 1985 peak pressure; `interstitial.compute_contact_stress` returns the *mean*
  pressure `F/A`). They differ by the standard factor 1.5 and nobody reconciles them.
- **VERDICT**: FIX. Mark the import as unused and correct the line-42 comment, or actually delegate.
  Whichever is chosen, record explicitly that the production path uses **mean** contact pressure and
  `forces.py` uses **peak**, so the two are not interchangeable.

---

### Orphaned string literal (lines 44-57)

- **Purpose**: reads like a module docstring ("ANLS Interstitial Navigation Model").
- **Correctness**: it appears *after* executable statements, so Python evaluates it as a no-op
  expression, not a docstring. `interstitial.__doc__` is the block at lines 1-18. This one is
  invisible to `help()` and to any doc tooling. It also contains a **false claim**: "NEW: 3D
  navigation, bot can revisit cells, **2 contacts = kill**". Measured: killed cancer cells had
  exactly **5** contacts each (Wolfram predicts 4.39 plus the 0.03 resting offset, so 5 is correct).
- **VERDICT**: FIX. Mark as a stray literal and correct "2 contacts" to the measured 5 (cancer) /
  7 (healthy), or fold the useful text into the real docstring.

---

### `class InterstitialCell` (line 65)

- **Purpose**: one cell in the perivascular volume, carrying the state the kill test reads.
- **Signature (fields, units)**: `x, y, z` (um, local frame); `cell_type` (str);
  `radius` (um); `stiffness` (Pa); `fatigue` (Pa*s); `sigma_membrane` (mN/m); `n_contacts` (int);
  `alive` (bool); `effective_radius_at_overlap`, `contact_area_at_overlap` (optional lists).
- **Math / physics**: none, pure state.
- **Citation status**: N-A.
- **Correctness**:
  - `fatigue` is **never written and never read** anywhere in the file. Vestigial from the retired
    stress-times-time model.
  - `effective_radius_at_overlap` and `contact_area_at_overlap` are **never set to anything but
    None** and never read. The docstring promises "Mesh-derived physics (if available)"; no code path
    supplies mesh data. Dead promise.
  - Unit hazard flagged: `x/y/z/radius` are microns while `stiffness` is Pa and `sigma_membrane` is
    mN/m. The type annotations are all `float`, so nothing catches a slip.
- **Called by**: `populate`, `from_voxel_grid`, `simulate_interstitial`, and the PPO training scripts.
- **VERDICT**: FIX (mark `fatigue`, `effective_radius_at_overlap`, `contact_area_at_overlap` as dead
  in place, per the no-delete rule) plus CITE nothing.

---

### `class InterstitialSpace` (line 84) and its field defaults

- **Purpose**: the perivascular volume a bot navigates after leaving a capillary, plus bot position.
- **Signature (fields, units)**: `cells: List[InterstitialCell]`; `radius_um = 20` (um);
  `depth_um = 20.0` (um); `is_tumor = True`; `bot_x/bot_y/bot_z = 0.0` (um).
- **Math / physics**: geometry only. Declared as a cylinder of lateral radius 20 um and depth 20 um.
- **Citation status**: the class docstring says "Ref: Jain 2005, tumor interstitial space structure",
  but the docstring also states "radius ~50 um, depth ~100 um" while the actual defaults are
  **20 and 20**. The cited reference therefore does not describe the geometry that is used.
  **CITED-BUT-UNVERIFIED, and internally contradicted.**
- **Correctness**:
  - Line 95 is **textually corrupted**: `radius_um: float = 20  # 20um from vessel exit.0     # um,
    lateral extent`. A previous edit inserted a comment in the middle of the literal `20.0`, leaving
    the value as int `20` and the trailing `.0` stranded inside the comment. The numeric value
    survives (20 == 20.0) so behaviour is unaffected, but the line is damaged and the annotation
    `float` is now a lie.
  - `radius_um` and `depth_um` are the **domain size**, and the domain size directly sets the kill
    count (density of cells per unit volume). They are uncited magic numbers.
- **VERDICT**: FIX (repair line 95, reconcile docstring geometry with the actual 20/20) and CITE
  (20 um perivascular zone needs a source).

---

### `InterstitialSpace.populate` (line 104)

- **Purpose**: build the synthetic non-tumour (and standalone-test tumour) cell field.
- **Signature**: `(rng: random.Random, n_cells: int = 80) -> None`, mutates `self.cells`.
  Positions in um, stiffness in Pa.
- **Math / physics**: uniform-in-area sampling in a cylinder, `r = R*sqrt(U)`, which is the correct
  inverse-CDF for uniform areal density. `theta ~ U(0, 2pi)`, `z ~ U(5, depth_um)`. Composition drawn
  from a categorical distribution. No mechanics.
- **Citation status**: **MIXED**.
  - `stiff_ec = 2000 (tumor) / 5000 (normal)` Pa: **CITED-BUT-UNVERIFIED** (Zhu et al. 2012 named at
    line 117, formula-free constant, page/figure not given).
  - cancer `stiff = 1500` Pa: **CITED-BUT-UNVERIFIED** (Suresh 2007 named).
  - healthy in tumour ECM `stiff = 8000` Pa: **UNCITED** (line 149 comment says only "healthy cell in
    tumor ECM").
  - healthy ECM `5000` Pa: **CITED-BUT-UNVERIFIED** (Discher 2005).
  - stromal `4000` Pa: **UNCITED**.
  - cancer radius `8.0` um, healthy radius `5.6` um: comments say "from OBJ" measurement
    (SA = 795 um^2 and 388 um^2 in `from_voxel_grid`). That is an internal measurement, not a
    literature value, and the OBJ files are not referenced by path. **UNCITED** as literature.
  - stromal radius `U(4.0, 6.0)` um: **UNCITED**.
  - composition 72/20/8 (tumour) and 95/5 (healthy): **UNCITED**.
  - the fixed count of **10** endothelial cells (line 118): **UNCITED**.
  - `sigma_membrane = 0.03` mN/m resting tension for every cell: **UNCITED**. The module docstring
    elsewhere cites PMC8152666 for resting tension 0.15-0.19 mN/m, which is 5x to 6x higher than the
    0.03 used here. Unexplained inconsistency.
  - `z ~ U(5, depth_um)`, the 5 um standoff: **UNCITED**.
- **Correctness**:
  - **Cell type bug**: the 10 endothelial cells are labelled `'neoendo'` (tumour neo-endothelium)
    **even when `is_tumor=False`**. Verified live: `InterstitialSpace(is_tumor=False).populate(...)`
    yields `{'healthy': 73, 'neoendo': 10, 'stromal': 7}`. Healthy tissue should not contain tumour
    neo-endothelium. Impact is currently nil because `neoendo` cells are inert in the kill test, but
    the field is wrong and any future neoendo lysis model would inherit the error.
  - `n_cells` is the count of *parenchymal* cells; the 10 endothelial cells are added on top, so the
    space always holds `n_cells + 10`. The name is misleading and the caller cannot control the 10.
  - **Kill count scales with `n_cells`, and callers disagree.** Measured (6 seeds, tumour field):
    n_cells=40 -> 2.50 cancer kills; 80 -> 3.33; 120 -> 3.67; 240 -> 5.00. The hero path passes 40
    (`sim_engine.py:587`), `run_swarm_fast` passes 120 (`sim_engine.py:1487`), the default is 80.
    Three different densities for the same claimed tissue.
- **Called by**: `sim_engine.py:587` (hero, non-voxel path), `sim_engine.py:1487` (swarm, healthy
  branch), the `__main__` block, and `training/train_ppo_v2.py`, `train_ppo_v3.py`,
  `train_ppo_v3_real.py`, `retrain_coil_final.py`.
- **VERDICT**: FIX (neoendo-in-healthy-tissue label; reconcile the three `n_cells` values) and CITE
  (composition fractions, stromal modulus, healthy-in-tumour-ECM modulus, cell radii, the 10 EC
  count, the 0.03 resting tension, the 5 um standoff).

---

### `InterstitialSpace.from_voxel_grid` (line 172)

- **Purpose**: build the cell field from the one shared `VoxelTumorGrid` so that kills deplete a real
  tumour instead of a fresh synthetic one per visit. **This is the classmethod the swarm benchmark
  actually uses for every tumour branch.**
- **Signature**: `(voxel_grid: VoxelTumorGrid|None, bot_pos_3d: (m, m, m), stiffness: Pa,
  rng: random.Random, **kwargs) -> InterstitialSpace`.
- **Math / physics**: none. It is a sampler that converts a voxel histogram into representative point
  cells, plus a hardcoded fallback field.
- **Citation status**: constants inside are the same set as `populate`, same status. The 72/13/15
  fallback composition is **UNCITED**. "Real tumor tissue: ~150 cells per 20um cube" (line 218) is
  **UNCITED** and is also **not what the code does** (it creates 120, not 150).
- **Correctness**: this is the worst function in the file. Seven distinct defects, all verified.

  1. **The silent 72% fallback (lines 216-235).** If `voxel_grid` is None *or* returns nothing, the
     function silently manufactures a 120-cell field that is 72% cancer, and the caller cannot tell.
     Verified live with `voxel_grid=None`: 120 cells, `{'cancer': 88, 'neoendo': 17, 'healthy': 15}`,
     producing 4 cancer kills and 1 healthy kill. The sanity benchmark prints the live rate:
     ```
     INVARIANTS: interstitial visits=567, tumor grid returned EMPTY on 473 = 83.4%
     SANITY: 1389c/18h sel=98.7%
     ```
     **83.4% of all kills in the headline number come from this synthetic field, not the tumour.**
     `sim_engine.py` now instruments and warns about this, which is good, but the fallback itself is
     still silent at the point of construction. It should raise or return an explicitly flagged
     empty space so the caller decides.
  2. **The fallback composition does not match `populate`, despite the comment saying it does.**
     Line 226 comment: "match tumor zone fractions". Actual fallback: 72% cancer, **13%** healthy,
     15% neoendo. `populate` tumour zone: 72% cancer, **20%** healthy, 8% stromal. The fallback has
     35% fewer healthy cells than the field it claims to match, and since this fallback supplies
     83.4% of production visits, it **biases reported selectivity upward**.
  3. **The kill unit is undefined.** Line 192: `n_reps = max(1, count // 50)`, line 193:
     `min(n_reps, 10)`. One `InterstitialCell` therefore stands for a variable number of real cells:
     | voxel population | representatives | real cells per representative |
     |---|---|---|
     | 1 | 1 | 1 |
     | 49 | 1 | 49 |
     | 99 | 1 | 99 |
     | 500 | 10 | 50 |
     | 5000 | 10 | **500** |
     A kill increments the counter by 1 per representative, and `sim_engine.py:1502` then calls
     `voxel_grid.record_lysis(pos, 'cancer', ck_this)` which decrements the grid by 1 real cell per
     representative killed. So the population is built at up to 500 real cells per token and the
     depletion is applied at 1 real cell per token. **The reported "cancer kills" is not a count of
     cells, and its meaning varies by up to 500x across voxels.** This is the single most serious
     defect for the paper: the headline yield has no unit.
  4. **The tumour's spatial structure is discarded.** `activate_cells` returns voxel indices
     `(ix, iy, iz)`, and they are ignored: lines 211-213 place every cell at
     `x, y ~ U(-20, 20) um`, `z ~ U(0, 20) um`. Only the type histogram survives. The docstring's
     framing of this as "the REAL shared tumour" is true for composition and false for geometry.
  5. **A 150 um neighbourhood is compressed into a 20 um box.** `tumor.py:178` sets
     `ACTIVATION_RADIUS = 150e-6`, so `activate_cells` gathers cells from a 150 um ball, and this
     function packs them into a 40x40x20 um box. That is roughly a 400x volume compression, which
     inflates local cell density and therefore the contact rate and the kill count. No compensation
     is applied.
  6. **Geometry mismatch: cells in a cube, bot in a cylinder.** Cells are placed in a box, but
     `simulate_interstitial` clamps the bot to `r_xy <= radius_um = 20` and only targets cells with
     `dist < radius_um`. Measured on the fallback field: **28 of 120 cells sit outside the cylinder**
     the bot can occupy, and **40 of 88 cancer cells (45%) are never targetable** because their
     distance from the origin exceeds 20 um. Nearly half the manufactured tumour is inert padding.
  7. **`is_tumor` is never set and silently defaults to True.** The method uses `cls.__new__(cls)`
     (line 175), bypassing the dataclass `__init__`, so `is_tumor` falls through to the class-level
     default `True`. Verified: `from_voxel_grid(None, (0,0,0), 1000.0, rng).is_tumor` returns `True`
     even though `stiffness = 1000` selected the *healthy* fallback branch and produced 120 healthy
     cells. Consequence: `simulate_interstitial` would apply the tumour ECM anisotropy
     (`mob_z = 2.0`) to a healthy field. Currently unreachable because both call sites gate on
     `is_tumor_branch`, but it is a live trap.

  Additional smaller items:
  - `nav.stiffness`, `nav.time`, `nav.max_time` (lines 180-182) are set but are **not dataclass
    fields and are read by nothing**. `max_time` comes from `kwargs` and is passed by the hero path
    (`max_time=20.0`) where it has no effect at all. The note at lines 183-185 correctly warns that
    `bot_speed` is not read, but the same is true of these three and is not said.
  - The `else` branch at lines 206-209 is **unreachable**: `tumor.activate_cells` only ever emits
    `'cancer'`, `'healthy'`, `'neoendo'`. If it ever emitted `'stromal'`, that branch would silently
    relabel it `'healthy'`, i.e. convert an inert cell into a **killable off-target** one.
  - `import numpy as np` at line 189 is inside the loop scope and **never used**.
  - The `stiffness > 3000` test at line 224 is a proxy for "is this tumour tissue". The swarm path
    hardcodes `12000.0` (`sim_engine.py:1484`) so the test is always true there; the hero path passes
    the local tissue stiffness. Threshold 3000 Pa is **UNCITED** and sits between
    `HEALTHY_STIFFNESS = 5000` and nothing in particular, so a genuinely healthy 5000 Pa region would
    be classified as tumour.
- **Called by**: `sim_engine.py:581` (hero), `sim_engine.py:1484` (swarm benchmark).
- **VERDICT**: FIX. In priority order: (a) make the empty-grid path loud instead of silent;
  (b) define and document the kill unit, and make representative weight and `record_lysis` agree;
  (c) fix the cube-vs-cylinder mismatch so cells are reachable; (d) set `is_tumor` explicitly;
  (e) mark the unreachable `else`, the unused `np` import and the three unread attributes.

---

### `InterstitialSpace.nearest_cancer` (line 239)

- **Purpose**: supply the targeting signal that steers the bot.
- **Signature**: `() -> (index: int|None, distance: um)`.
- **Math / physics**: plain Euclidean minimum over living cells of type `'cancer'`. O(N) per call,
  called once per timestep.
- **Citation status**: N-A.
- **Correctness**: no bug. Returns `(None, inf)` when no living cancer cell exists, and the caller at
  line 427 guards on `target_idx is not None`, so no divide-by-zero or `inf` leak.
  **Scientific caveat, not a code bug**: this is perfect ground-truth knowledge of which cells are
  cancer and exactly where they are. It is not a sensing model. Whatever selectivity the module
  reports rests on an oracle, and nothing in the file says so.
- **Called by**: `simulate_interstitial` line 425.
- **VERDICT**: KEEP, but document that it is an oracle and that the reported selectivity is
  conditional on perfect target identification.

---

### `InterstitialSpace.nearest_cell` (line 254)

- **Purpose**: nearest living cell of any type.
- **Signature**: `() -> (index: int|None, distance: um)`.
- **Math / physics**: Euclidean minimum.
- **Citation status**: N-A.
- **Correctness**: no bug found.
- **Called by**: **nothing**. Grep finds no caller in the repo, including the training scripts.
- **VERDICT**: QUARANTINE. Mark as unused.

---

### `compute_contact_stress` (line 270)

- **Purpose**: convert one bot-cell contact into a membrane line-tension increment, which is the
  quantity the kill test integrates.
- **Signature**: `(bot_r_um: um or m, cell_r_um: um or m, cell_stiffness_pa: Pa, f_grad: N,
  bot_speed: m/s | None) -> (stress_dlc: Pa, delta_sigma: mN/m)`.
- **Math / physics**:
  - Steps 1-4 are **Hertz sphere-on-sphere and they match the standard form**:
    `1/E* = (1-nu1^2)/E1 + (1-nu2^2)/E2`, `R* = R1 R2/(R1+R2)`,
    `F = (4/3) E* sqrt(R*) delta^(3/2)` inverted to `delta = (3F/(4 E* sqrt(R*)))^(2/3)`,
    `a = sqrt(R* delta)`. Verified against Johnson 1985 in Wolfram; agreement exact.
  - Note it returns **mean** contact pressure `F/A`, not the Hertz **peak** pressure
    `p_max = 3F/(2 pi a^2) = 1.5 F/A`. `forces.hertzian_contact_stress` returns the peak. The two
    modules disagree by 1.5x and neither says so.
  - Step 5 is a scalar multiply by `DLC_AMPLIFICATION = 7.5` (Persson 2023, stress concentration).
  - Steps 6-7 are a **standard-linear-solid relaxation average**,
    `avg = 1 - beta (1 - exp(-t_c/tau))`, with `tau = 0.3 s`, `beta = 0.4`. The functional form is a
    legitimate SLS creep-average. It is **dead**: `effective_stress` is computed and never returned.
  - Step 8, the production output:
    `delta_sigma [mN/m] = f_grad * DLC_AMPLIFICATION / (2 pi a) * 1000`.
    This is force divided by contact perimeter. It is the `sin(theta) = 1` limiting case of the
    standard membrane force balance `F = 2 pi a sigma sin(theta)`, i.e. an **upper bound** on line
    tension. That limiting assumption is nowhere stated and nowhere cited.
- **Citation status**:
  - Hertz chain: **CITED** (Johnson 1985 named at line 310; formula verified to match).
  - `nu_bot = 0.3, nu_cell = 0.5`: **CITED-BUT-UNVERIFIED** (Fung 1993 named, no page).
  - `DLC_AMPLIFICATION = 7.5`: **CITED-BUT-UNVERIFIED** (Persson 2023, Tribology Letters 71:99 named
    in `forces.py`; the 5-10x range is stated but the applicability of a rough-surface asperity
    factor to this geometry is asserted, not shown).
  - `delta_sigma = F/(2 pi a)`: **UNCITED**. This is the formula that decides every kill in the
    project and it has no source at all.
  - `sls_tau = 0.3 s`, `sls_beta = 0.4`: **UNCITED** magic numbers (dead code, but still uncited).
  - 2 um overlap cap: **CITED-BUT-UNVERIFIED** (Johnson 1985 named; never binds, verified).
- **Correctness**:
  1. **Internal contradiction in the force used.** Step 3 solves the overlap from `F = f_grad`. Step 8
     then computes the line tension from `F = 7.5 * f_grad`. The same contact is assigned two
     different total loads. An asperity **stress** concentration factor redistributes stress within
     the contact patch; it cannot multiply the **total applied force**, which is fixed by the
     magnetic gradient. Applying 7.5x to a force-per-unit-length inflates `delta_sigma` by exactly
     7.5x with no physical justification. Measured effect on kills (6 seeds, tumour field):
     | DLC_AMPLIFICATION | cancer kills | healthy kills |
     |---|---|---|
     | 1.0 (no amplification) | 1.83 | 0.17 |
     | 5.0 (published low) | 3.33 | 0.17 |
     | 7.5 (as coded) | 3.33 | 0.17 |
     | 10.0 (published high) | 2.67 | 0.00 |
     Removing the amplification cuts cancer kills by 45%. Note also that the response is
     **non-monotonic** (10.0 gives fewer kills than 7.5), which is itself a warning sign about the
     stability of the navigation-plus-depletion dynamics.
  2. **Stale docstring in Step 6.** Lines 330-332 claim `t_contact = 2*368nm / 1.5 um/s = 0.49 s`.
     Production passes `bot_speed = 0.2117e-6 m/s`, giving `t_contact = 3.48 s`, seven times larger.
     The comment describes a speed the code no longer uses. Dead code, but a reader would be misled.
  3. **Fragile unit-guessing** at lines 293-294: `bot_r_um * 1e-6 if bot_r_um > 1e-3 else bot_r_um`.
     The function infers whether its input is metres or microns from magnitude. It happens to be
     correct for both current call patterns (`1.5e-6` stays metres, `8.0` becomes `8e-6`), but any
     radius passed in metres above 1e-3, or in microns below 1e-3, silently becomes wrong by 1e6.
     A radius argument should have one declared unit.
  4. First return value `stress_dlc` is used by no caller (line 486 unpacks it into `stress` and
     never reads it). Steps 5-7 are pure waste per contact.
  5. Guards at 306, 312, 320 correctly prevent divide-by-zero and negative-power cases. No
     divide-by-zero risk found in the live path.
  6. `import math` at line 286 shadows the module-level `math` import at line 58. Harmless, redundant.
- **Called by**: `simulate_interstitial` line 486 only. Note `sim_engine.py:85` imports a *different*
  `compute_contact_stress` from `lysis.py`; the two are unrelated despite the shared name. This is a
  real confusion hazard for anyone reading the call graph.
- **VERDICT**: FIX. Justify or remove the `DLC_AMPLIFICATION` factor in Step 8 (it currently
  contradicts Step 3); CITE the `F/(2 pi a)` line-tension relation and state the `sin(theta)=1`
  assumption; mark Steps 5-7 dead; correct the Step 6 comment; give the radius arguments one unit.

---

### `simulate_interstitial` (line 352)

- **Purpose**: the kill loop. Moves the bot for `dwell_time`, accumulates membrane tension on every
  contacted cell, and declares death when the cumulative tension crosses the rupture threshold.
  **This function produces the paper's numbers.**
- **Signature**: `(space: InterstitialSpace, rng, dwell_time: s = 25.0, bot_speed_um_s: um/s = 0.2117,
  f_grad: N = 1.054e-10, guidance: str = 'evidence', sigma_rupture_cancer: mN/m = 1.5,
  sigma_rupture_healthy: mN/m = 3.83, dt: s = 0.1) -> dict`.
  Returned dict: `cancer_kills`, `healthy_kills` (counts of representative cells, see the unit defect
  above), `healthy_stress` and `cancer_stress` (mN/m, summed), `offtarget_equiv` (dimensionless
  healthy-rupture-equivalents), `total_contacts`, `cells_total/cancer/healthy`, `dwell_time`,
  `trajectory_points`.
- **Math / physics**:
  - Kill law: `sigma_i <- sigma_i + delta_sigma` on every contact; death when
    `sigma_i >= sigma_rupture`. This is a **linear cumulative-damage / Palmgren-Miner** rule applied
    to membrane tension. It is not a named biophysical rupture model. Real membrane failure is a
    rate process (Evans-Ritchie dynamic tension spectroscopy: rupture tension depends on loading
    rate, `sigma_f ~ ln(r)`), so a rate-independent linear sum is a strong and unstated modelling
    choice. **UNCITED.**
  - Motion: direction toward `nearest_cancer()` if within `radius_um`, else isotropic Gaussian.
    Step length `bot_speed_um_s * dt * (1 + N(0, 0.2))`, then an anisotropic mobility multiply.
  - ECM anisotropy: `(mob_x, mob_y, mob_z) = (1, 1, 2)` in tumour. Cited as
    "Stylianopoulos 2008, k_par/k_perp = 2.0 for phi = 0.4". **CITED-BUT-UNVERIFIED**: the code
    applies the ratio as a direct velocity multiplier along z, whereas a permeability ratio enters
    Darcy velocity as `v = -(k/mu) grad p`, so the factor is only a velocity multiplier if the
    driving pressure gradient is isotropic. That assumption is not stated. Also, applying it to a
    magnetically driven bot rather than to fluid is a category jump that is not argued.
  - Boundary: radial clamp to `radius_um`, axial clamp to `[2.0, depth_um]`.
- **Citation status of each embedded number**:
  - `sigma_rupture_cancer = 1.5` mN/m: **UNCITED, self-declared ESTIMATE**. The inline note is
    honest and good: PMC8152666 measures resting tension 0.15-0.19 mN/m, not lysis tension; the
    modulus-ratio scaling would give 2.2 mN/m.
  - `sigma_rupture_healthy = 3.83` mN/m: **CITED-BUT-UNVERIFIED** (Tan 2011 named, the note itself
    says "Citation needs direct page/figure verification", literature range 2-10 mN/m).
  - `dwell_time = 25.0` s: **UNCITED**. `constants.py` derives it from an IFP argument but that
    derivation is itself flagged there as conservative rather than measured.
  - `bot_speed_um_s = 0.2117`: **FALSELY ATTRIBUTED.** Line 354 and lines 383-384 say
    "derived from Brinkman-Ogston". `constants.py:106-110` says the opposite in plain text:
    "ESTIMATED from step-out torque balance in ECM. NOTE: This value is NOT derivable from
    Brinkman-Ogston viscosity scaling against V_PROP_WALL (which would require phi_collagen > 100%
    - physically impossible)." Two files in the same repo make contradictory provenance claims about
    the same number, and `interstitial.py` makes the false one.
  - `f_grad = 1.054e-10` N: **CITED** as `F_GRAD_0` in `constants.py` with a stated 2.85% difference
    from the computed `F_GRAD`; consistent.
  - `dt = 0.1` s: **UNCITED**, and not converged (see below).
  - `BOT_R_UM = 1.5` (line 390): matches `constants.BOT_R = 1.5e-6`. Consistent, though hardcoded
    rather than imported, so the two can drift.
  - `CONTACT_DIST = 1.5 + 2.0 = 3.5` um (line 397): **UNCITED and self-admittedly calibrated.** The
    comment says so honestly: "This is a modeling simplification - kill counts are calibrated around
    this value (2.6 kills/visit)." A calibrated interaction range is a free parameter tuned to
    produce a target output. It should be labelled as such in any paper.
  - Brownian noise amplitude `0.2` (line 449): **UNCITED**. Note also this is a multiplicative
    Gaussian on step length with no diffusion coefficient behind it, so it is not a Brownian model
    in any physical sense; at sigma = 0.2 it makes the step length negative about 0.0000003% of the
    time, which would reverse the motion. Negligible in practice but non-physical.
  - nudge factor `cell.radius * 0.5` (line 508): **UNCITED**.
  - `bot_z` starting value `3.0` um and floor `2.0` um: **UNCITED**.
- **Correctness**: verified defects, all measured.
  1. **`guidance` has no effect among the three real modes, and unknown modes fail silently.**
     Measured (6 seeds, tumour field):
     | guidance | cancer | healthy |
     |---|---|---|
     | `'none'` | 0.00 | 0.00 |
     | `'evidence'` | 3.33 | 0.17 |
     | `'ai'` | 3.33 | 0.17 |
     | `'ppo'` | 3.33 | 0.17 |
     | `'garbage'` (typo) | 0.00 | 0.00 |
     Lines 423-438 treat `'evidence'`, `'ai'` and `'ppo'` identically, and the `else` at 439-442 is
     byte-identical to the `'none'` branch. So (a) **the trained PPO controller has literally zero
     influence on the kill model**, and (b) a misspelled guidance string silently produces zero kills
     instead of raising. Both call sites in `sim_engine.py` pass `'evidence'`, so the AI's entire
     contribution to the reported kill numbers is upstream entry gating, not targeting.
  2. **Kill counts are not dt-converged.** Measured (6 seeds):
     | dt (s) | cancer | healthy | contacts |
     |---|---|---|---|
     | 0.4 | 2.8 | 0.2 | 27.0 |
     | 0.2 | 3.3 | 0.2 | 28.3 |
     | 0.1 (production) | 3.3 | 0.2 | 28.3 |
     | 0.05 | 3.5 | 0.2 | 30.7 |
     | 0.025 | 3.8 | 0.2 | 33.3 |
     A 16x refinement moves cancer kills by +36% and the trend is still rising. The result is a
     function of the integrator step, not only of the physics. This is milder than I expected going
     in (the post-contact nudge prevents unbounded re-contact of the same cell), but it is not
     converged and no convergence study exists.
  3. **A "contact" is a proximity test, not a collision.** Lines 484-496 re-fire on every timestep
     for every cell inside 3.5 um. With `bot_speed * dt = 0.021 um` per step, the bot barely moves,
     so the same cell is contacted repeatedly. Cancer cells die after exactly **5** such events
     (measured; Wolfram predicts 4.39 plus the 0.03 resting offset). Nothing enforces that the bot
     and cell actually separate and re-approach between contacts. This is the mechanism behind
     defect 2.
  4. **The post-contact nudge uses the wrong direction and fires per-cell.** Lines 507-511 push the
     bot along `(dx, dy, dz)/mag`, which is the **navigation** direction (toward the current target),
     not away from the cell just contacted. The comment says "move slightly past the cell". Also,
     the nudge is inside the per-cell loop, so N simultaneous contacts produce N nudges in one
     timestep, and the nudge magnitude (`0.5 * 8 um = 4 um` for a cancer cell) is about **190x** the
     physical step length (0.021 um). The bot's trajectory is therefore dominated by an ad-hoc
     numerical nudge rather than by its modelled speed. In the `'none'` branch `dx, dy, dz` are the
     random draw, so a random-walking bot also gets nudged 4 um in a random direction, which is why
     `'none'` produces zero kills: it teleports away from every cell it touches.
  5. **`bot_speed_um_s` strongly drives the answer, contradicting `constants.py`.**
     `constants.py:109-110` asserts "The exact value has minimal impact on kill counts since contacts
     depend on cell proximity, not traversal distance." Measured, 6 seeds:
     | bot_speed (um/s) | cancer kills | contacts |
     |---|---|---|
     | 0.02117 | 0.83 | 7.7 |
     | 0.2117 (production) | 3.33 | 28.3 |
     | 2.117 | 18.00 | 122.7 |
     | 21.17 | 45.33 | 285.7 |
     A 10x change in speed changes kills by 2.5x to 5.4x. The claim of minimal impact is **false**,
     and it is load-bearing because the speed itself is an estimate.
  6. **The rupture-threshold contrast is not the selectivity mechanism.** Measured, 6 seeds:
     | sigma_rupture_cancer (mN/m) | cancer | healthy | selectivity |
     |---|---|---|---|
     | 1.00 | 5.00 | 0.00 | 100.0% |
     | 1.50 (as coded) | 3.33 | 0.17 | 95.2% |
     | 2.20 (modulus-scaled) | 3.00 | 0.17 | 94.7% |
     | 3.00 | 2.50 | 0.17 | 93.8% |
     | 3.83 (**no contrast at all**) | 2.00 | 0.17 | **92.3%** |
     Deleting the softness contrast entirely still gives 92.3% selectivity. The contrast is worth
     about 3 percentage points. The module docstring's claim that it "IS the selectivity mechanism"
     does not survive the test. The actual mechanism is `nearest_cancer()` oracle targeting into a
     72%-cancer field. **This is good news for robustness** (the weakest number in the project turns
     out not to carry the selectivity claim) but the file says the opposite.
  7. **The headline selectivity ignores the off-target harm this very function computes.**
     From the sanity benchmark:
     ```
     SANITY: 1389c/18h sel=98.7%
     OFFTARGET_HARM (healthy-rupture-equivalents): 310.0
     SEL_INCLUDING_SUBLETHAL: 80.9%
     ```
     `offtarget_equiv` is computed here (line 525), summed in `sim_engine.py:1504` and exposed as
     `swarm_offtarget_harm` (`sim_engine.py:1564`), but the 98.7% figure quoted in `CLAUDE.md` and in
     the sanity gate uses only `healthy_kills`. Counting the sub-lethal damage the model itself
     predicts drops selectivity from **98.7% to 80.9%**. Whichever number is right, the paper cannot
     quote 98.7% while the same simulation reports 310 healthy-rupture-equivalents of sub-lethal
     membrane damage.
  8. **`offtarget_equiv` and `healthy_stress` include resting tension that the bot never delivered.**
     Every cell is created with `sigma_membrane = 0.03` mN/m, and lines 518-519 sum the raw
     `sigma_membrane`. With roughly 16 healthy cells in an 80-cell tumour field that is
     `16 * 0.03 = 0.48` mN/m of the measured 4.75 mN/m, about **10% of the reported off-target harm
     is baseline, not damage**. The same 0.03 offset also means a cancer cell needs 1.47 rather than
     1.50 mN/m of delivered tension, a 2% bias in the kill threshold.
  9. **Dead cells stop accumulating, so off-target harm is truncated.** Once `alive = False` the cell
     is skipped at line 477, so a healthy cell that ruptures stops contributing further stress. Minor
     and conservative, but it makes `healthy_stress` a lower bound.
  10. **`last_target_idx` (lines 412, 433) is assigned and never read.** Dead variable.
  11. **The `'stromal'` and `'neoendo'` types are described as "inert obstacles" (line 490).** They
      are not obstacles: they do not block motion, deflect the bot, or occupy volume. Their only
      effect is to inflate `total_contacts`, which is a reported metric. The comment overstates what
      they do.
  12. **`space.is_tumor` gates the ECM anisotropy but is always `True` on the voxel path** (see
      `from_voxel_grid` defect 7).
  13. No divide-by-zero risk found: `mag > 0` guarded at 446, `r > radius_um` guarded at 465,
      `sigma_rupture_healthy` is a nonzero default at 525. If a caller ever passed
      `sigma_rupture_healthy = 0`, line 525 would raise `ZeroDivisionError`; no caller does.
- **Called by**: `sim_engine.py:592` (hero), `sim_engine.py:1490` (swarm benchmark), and
  `training/train_ppo_v2.py`, `train_ppo_v3.py`, `train_ppo_v3_real.py`, `retrain_coil_final.py`.
- **VERDICT**: FIX. Ranked: (a) correct the false Brinkman-Ogston attribution on `bot_speed_um_s`;
  (b) raise on unrecognised `guidance` instead of silently returning zero kills, and either make
  `'ai'`/`'ppo'` differ from `'evidence'` or state plainly that the controller does not affect kills;
  (c) fix the nudge direction and move it out of the per-cell loop; (d) run and record a dt
  convergence study, or state the +36% dt sensitivity as an uncertainty; (e) subtract the 0.03
  baseline from `healthy_stress`/`cancer_stress`; (f) report selectivity with and without
  `offtarget_equiv`; (g) correct the "inert obstacles" comment; (h) mark `last_target_idx` dead.
  Also CITE: the linear cumulative-damage rupture law, `dwell_time`, `dt`, `CONTACT_DIST`, the
  Brownian amplitude, the nudge factor, and the z-start/floor.

---

### `__main__` standalone test block (line 538)

- **Purpose**: a smoke test across 5 seeds in tumour and healthy fields.
- **Signature**: none, prints to stdout.
- **Math / physics**: none.
- **Citation status**: N-A.
- **Correctness**:
  - Line 567 uses a conditional expression inside `print(...)`, so when `mean_k + mean_h == 0` it
    prints the string `"    Selectivity: N/A"` as the *only* argument. It works, but the construct is
    confusing and easy to break.
  - The rng is **shared** between `populate` and `simulate_interstitial` (same `rng` object passed to
    both), so changing the cell count changes the navigation noise stream. That makes seed-matched
    comparisons across `n_cells` values non-comparable. The same pattern exists in the hero path in
    `sim_engine.py:587-594` but **not** in `run_swarm_fast`, which correctly reuses one `py_rng`.
  - The acceptance criterion printed at lines 579-580 ("cancer kills ~5-10 per arteriole visit") does
    not match what the code actually produces (measured mean 3.3 at the default `n_cells=80`). The
    self-test states a pass condition it fails.
- **Called by**: only when the module is run directly.
- **VERDICT**: FIX (update the stated pass criterion to the measured value, or make it an assertion
  that actually fails).

---

## Constants inventory

`interstitial.py` declares **no named module-level constants**. Every number below is either a
dataclass field default, a default argument, or a literal buried in a function body. That is itself a
finding: the numbers that decide life and death are not in `constants.py` where the project's own
rules put them, so they are not covered by the "every constant needs Wolfram plus citation" process.

| value | line | meaning | units | status |
|---|---|---|---|---|
| `20` | 95 | domain lateral radius | um | UNCITED (line textually corrupted) |
| `20.0` | 96 | domain depth | um | UNCITED |
| `True` | 97 | `is_tumor` default | - | UNCITED, silently relied on by `from_voxel_grid` |
| `10` | 118 | endothelial cells added | count | UNCITED |
| `2000 / 5000` | 125 | TEC stiffness tumour/normal | Pa | CITED-BUT-UNVERIFIED (Zhu 2012) |
| `0.5, 2.5` | 123 | EC layer depth range | um | UNCITED |
| `6.0` | 129 | EC radius | um | UNCITED |
| `0.03` | 130, 168, 214, 235 | initial membrane tension | mN/m | UNCITED, and 5x below the PMC8152666 resting range the module cites elsewhere |
| `5` | 138 | minimum z standoff | um | UNCITED |
| `0.72 / 0.92` | 142, 146 | tumour composition cuts | fraction | UNCITED |
| `8.0` | 144, 201 | cancer radius | um | UNCITED as literature (internal OBJ measurement) |
| `1500` | 145, 202 | cancer modulus | Pa | CITED-BUT-UNVERIFIED (Suresh 2007, Cross 2007) |
| `5.6` | 148, 204 | healthy radius | um | UNCITED as literature (internal OBJ) |
| `8000` | 149, 205 | healthy modulus in tumour ECM | Pa | CITED-BUT-UNVERIFIED (Discher 2005) |
| `4.0-6.0` | 152, 198, 207 | stromal/neoendo radius | um | UNCITED |
| `4000` | 153 | stromal modulus | Pa | UNCITED |
| `0.95` | 157 | healthy-zone composition cut | fraction | UNCITED |
| `5000` | 159, 163 | healthy ECM modulus | Pa | CITED-BUT-UNVERIFIED (Discher 2005) |
| `400` | 188 | `n_max` cells pulled from voxel grid | count | UNCITED |
| `50` | 192 | cells per representative | count | UNCITED, and see the kill-unit defect |
| `10` | 193 | max representatives per voxel | count | UNCITED |
| `120` | 194, 219 | total cell cap / fallback size | count | UNCITED (comment says 150, code says 120) |
| `-20, 20 / 0, 20` | 211-213, 221-223 | cell placement box | um | UNCITED, and geometrically inconsistent with the cylinder |
| `3000` | 224 | tumour-vs-healthy stiffness discriminator | Pa | UNCITED |
| `0.72 / 0.85` | 226, 228 | fallback composition cuts | fraction | UNCITED, and does not match `populate`'s 0.72/0.92 |
| `1000` | 231 | fallback neoendo modulus | Pa | UNCITED |
| `0.3, 0.5` | 297 | Poisson ratios bot/cell | - | CITED-BUT-UNVERIFIED (Fung 1993) |
| `2e-6` | 310 | Hertz overlap cap | m | CITED-BUT-UNVERIFIED (Johnson 1985); never binds |
| `0.3` | 337 | SLS relaxation time | s | UNCITED (dead code) |
| `0.4` | 338 | SLS relaxed fraction | - | UNCITED (dead code) |
| `1000.0` | 348 | N/m to mN/m conversion | - | correct |
| `25.0` | 353 | dwell time | s | UNCITED (IFP argument in `constants.py`, not measured) |
| `0.2117` | 354 | bot speed in ECM | um/s | **FALSELY ATTRIBUTED** to Brinkman-Ogston; `constants.py` says it is not derivable that way |
| `1.054e-10` | 355 | gradient force | N | CITED (`F_GRAD_0`) |
| `1.5` | 357 | cancer rupture tension | mN/m | UNCITED, self-declared ESTIMATE |
| `3.83` | 364 | healthy rupture tension | mN/m | CITED-BUT-UNVERIFIED (Tan 2011, page not verified) |
| `0.1` | 368 | timestep | s | UNCITED, not converged (+36% over 16x refinement) |
| `1.5` | 390 | bot radius | um | consistent with `constants.BOT_R`, hardcoded not imported |
| `2.0` | 397 | asperity reach added to bot radius | um | UNCITED, **explicitly calibrated to hit a target kill rate** |
| `3.0` | 407 | bot start depth | um | UNCITED |
| `0.2` | 449 | step-length noise sigma | - | UNCITED, not a physical diffusion model |
| `1.0, 1.0, 2.0` | 455 | ECM mobility anisotropy | - | CITED-BUT-UNVERIFIED (Stylianopoulos 2008); permeability ratio applied as a velocity multiplier without justification |
| `2.0` | 468 | bot z floor | um | UNCITED |
| `10` | 471 | trajectory sampling stride | steps | N-A (diagnostic only) |
| `0.5` | 508 | post-contact nudge as fraction of cell radius | - | UNCITED, and 190x the physical step |

---

## Summary

### Counts

- **Units audited**: 14 (1 module header, 1 stray literal, 1 dead import line, 2 classes, 4 methods,
  3 module-level functions counting the `__main__` block, plus the constants inventory of 44 values).
- **Functions / methods / classes**: 9 auditable code units.
  - **KEEP**: 1 (`nearest_cancer`, with a documentation caveat)
  - **FIX**: 6 (module header, dead import + false comment, stray literal, `InterstitialCell`,
    `InterstitialSpace` class, `populate`, `from_voxel_grid`, `compute_contact_stress`,
    `simulate_interstitial`, `__main__` -> 9 items carrying FIX verdicts in total across headers and
    code)
  - **QUARANTINE**: 2 (`compute_wall_deformation`, `nearest_cell`)
  - **CITE**: every FIX item above also carries a CITE requirement; 32 of the 44 catalogued values
    are UNCITED.
- Precise per-unit verdicts: KEEP 1, FIX 6 code units (`populate`, `from_voxel_grid`,
  `compute_contact_stress`, `simulate_interstitial`, `InterstitialCell`, `InterstitialSpace`),
  QUARANTINE 2, plus 3 non-code FIX items (module header, stray literal, dead import).

### Top defects, most serious first

1. **`interstitial.py:190-194` - the kill count has no biological unit.** One `InterstitialCell`
   represents between 1 and 500 real cells depending on voxel occupancy (`n_reps = max(1, count//50)`
   capped at 10), but `sim_engine.py:1502` depletes the tumour by 1 real cell per representative
   killed, and the reported `cancer_kills` counts representatives. The headline yield is therefore
   neither cells nor consistent tokens. Any yield claim in the paper is unitless until this is fixed.

2. **`interstitial.py:216-235` - the silent 72% fallback supplies 83.4% of production kills.**
   Verified live in the sanity run: 473 of 567 interstitial visits get nothing from the shared tumour
   grid and fall through to a manufactured 120-cell, 72%-cancer field. The construction site is
   silent; only `sim_engine.py` warns, after the fact. The 1389 cancer kills in the sanity benchmark
   are overwhelmingly kills against a synthetic field.

3. **`interstitial.py:354` and `383-384` - false provenance on `bot_speed_um_s = 0.2117 um/s`.**
   The docstring says "derived from Brinkman-Ogston porous-media modeling". `constants.py:106-110`
   states in plain text that the value is "ESTIMATED from step-out torque balance" and "NOT derivable
   from Brinkman-Ogston viscosity scaling (which would require phi_collagen > 100% - physically
   impossible)". Two files contradict each other and this one carries the false claim. It matters
   because the kill count is strongly sensitive to this number: 10x in speed moves kills 2.5x to
   5.4x, which also falsifies `constants.py`'s own claim of "minimal impact on kill counts".

4. **`interstitial.py:7` - the stated selectivity mechanism is not the mechanism.** Setting
   `sigma_rupture_cancer = sigma_rupture_healthy = 3.83`, which removes the softness contrast
   entirely, still yields 92.3% selectivity versus 95.2% at 1.50. The contrast contributes about
   3 percentage points. Selectivity is produced by `nearest_cancer()` oracle targeting into a
   72%-cancer field. This is favourable for robustness (the project's weakest number does not carry
   the claim), but the module asserts the opposite and the paper would inherit the wrong story.

5. **`interstitial.py:346-348` versus `309` - the same contact is assigned two different loads.**
   Step 3 solves the Hertz overlap from `F = f_grad`. Step 8 then computes line tension from
   `F = 7.5 * f_grad`. An asperity stress-concentration factor redistributes stress inside the
   contact patch; it cannot multiply the total force set by the magnetic gradient. This inflates
   every `delta_sigma` by exactly 7.5x. Measured: removing it drops cancer kills from 3.33 to 1.83
   per visit, a 45% reduction. The `F/(2 pi a)` line-tension relation itself has **no citation at
   all**, and it is the formula that decides every kill in the project.

Also serious, just below the top five:

6. **`interstitial.py:423-442` - the controller does not affect kills, and typos fail silently.**
   `'evidence'`, `'ai'` and `'ppo'` are byte-identical branches; the `else` is identical to `'none'`.
   Measured: all three give 3.33 cancer kills, `'none'` and any unrecognised string give 0.00.
7. **`interstitial.py:518-525` versus the quoted 98.7%.** The same run that reports 98.7% selectivity
   also reports 310.0 healthy-rupture-equivalents of sub-lethal membrane damage. Including it gives
   80.9%.
8. **`interstitial.py:507-511` - the post-contact nudge is 190x the physical step and points the wrong
   way** (along the navigation direction, not away from the contacted cell), and fires once per
   contacting cell per timestep.
9. **`interstitial.py:368` - `dt = 0.1 s` is not converged.** 16x refinement moves cancer kills +36%
   and the trend is still rising.
10. **`interstitial.py:211-213` versus `464-468` - cells in a cube, bot in a cylinder.** 45% of the
    fallback field's cancer cells are farther than 20 um from the origin and can never be targeted.
11. **`interstitial.py:35` - `compute_wall_deformation` raises `ImportError`** because
    `TUMOR_GAP_SIZE` does not exist in `constants.py`. Dead code, but dead *and* broken.
12. **`interstitial.py:226` - the fallback composition does not match `populate`** despite the comment
    saying it does (72/13/15 versus 72/20/8), and it biases selectivity upward on the 83.4% path.

### Uncited numbers

These are the paper's weakest points. **32 of the 44 catalogued values have no source.**

Decide the kill directly:
1. `sigma_rupture_cancer = 1.5` mN/m (line 357) - self-declared estimate, no measurement
2. `delta_sigma = F/(2 pi a)` line-tension relation (line 348) - no citation for the formula itself
3. the linear cumulative-damage rupture rule `sigma += delta_sigma` (lines 494-504) - no citation;
   real membrane rupture is loading-rate dependent (Evans-Ritchie)
4. `CONTACT_DIST = 3.5` um (line 397) - explicitly calibrated to a target kill rate
5. `dwell_time = 25.0` s (line 353)
6. `dt = 0.1` s (line 368)
7. `sigma_membrane = 0.03` mN/m initial tension (lines 130, 168, 214, 235) - and 5x below the
   resting range the module cites elsewhere
8. nudge factor `0.5 * cell.radius` (line 508)

Set the cell field:
9. tumour composition cuts `0.72 / 0.92` (lines 142, 146)
10. fallback composition cuts `0.72 / 0.85` (lines 226, 228)
11. healthy-zone cut `0.95` (line 157)
12. cells per representative `50` (line 192)
13. max representatives per voxel `10` (line 193)
14. total cell cap `120` (lines 194, 219)
15. `n_max = 400` cells drawn from the grid (line 188)
16. tumour/healthy discriminator `stiffness > 3000` Pa (line 224)
17. fallback neoendo modulus `1000` Pa (line 231)
18. stromal modulus `4000` Pa (line 153)
19. healthy-in-tumour-ECM modulus `8000` Pa (line 149)
20. cancer radius `8.0` um and healthy radius `5.6` um (lines 144, 148, 201, 204) - internal OBJ
    measurement, no OBJ path recorded, no literature cross-check
21. stromal / neoendo radius `U(4.0, 6.0)` um (lines 152, 198, 207)
22. endothelial cell count `10` (line 118)
23. EC radius `6.0` um (line 129)
24. EC layer depth `U(0.5, 2.5)` um (line 123)

Set the geometry and motion:
25. domain radius `20` um (line 95)
26. domain depth `20.0` um (line 96)
27. minimum z standoff `5` um (line 138)
28. cell placement box `[-20, 20]^2 x [0, 20]` um (lines 211-213, 221-223)
29. bot start depth `3.0` um (line 407)
30. bot z floor `2.0` um (line 468)
31. step-length noise sigma `0.2` (line 449)
32. SLS parameters `tau = 0.3` s, `beta = 0.4` (lines 337-338) - dead code, still uncited

Named but unverified (source given, formula or page not checked):
`nu = 0.3 / 0.5` (Fung 1993), `2e-6` overlap cap (Johnson 1985), `DLC_AMPLIFICATION = 7.5`
(Persson 2023), `sigma_rupture_healthy = 3.83` mN/m (Tan 2011, the code itself asks for page
verification), cancer modulus `1500` Pa (Suresh 2007, Cross 2007), healthy ECM `5000` Pa
(Discher 2005), TEC modulus `2000 / 5000` Pa (Zhu 2012), ECM anisotropy `(1, 1, 2)`
(Stylianopoulos 2008, applied as a velocity multiplier without stating the isotropic-gradient
assumption), and the class docstring's Jain 2005 reference, which describes a 50 um by 100 um volume
while the code uses 20 um by 20 um.

### What I could not verify

- I did not obtain and read Tan 2011, Suresh 2007, Cross 2007, Discher 2005, Zhu 2012,
  Stylianopoulos 2008, Persson 2023, Hobbs 1998 or Jain 2005. Every "CITED-BUT-UNVERIFIED" verdict
  means exactly that: the source is named in the code and I did not check the source text. I checked
  formulas against standard forms (Hertz, SLS, membrane force balance) where a standard form exists.
- I did not evaluate whether `ACTIVATION_RADIUS = 150e-6` in `tumor.py` is itself justified; I only
  measured the volume-compression consequence for this module.
- `tumor.record_lysis` decrements only the single voxel under the bot while `activate_cells` samples a
  neighbourhood, and it clamps with `min(...)` so kills beyond that one voxel's population are
  silently dropped from the depletion while still being counted in the reported total. That is
  `tumor.py` / `sim_engine.py` scope, flagged here because it interacts directly with defect 1.
