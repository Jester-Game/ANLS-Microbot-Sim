# Audit: `tumor.py`

Scope: `/Users/sid/Downloads/ANLS_Rebuild/tumor.py`, all 356 lines, every module-level
constant, dataclass, function, class and method.

Method: read the source, grep every call site, and run the code to measure what it actually
does. Every number quoted below was produced by executing the real module in
`chrono_env` with `OMP_NUM_THREADS=1`, not inferred from comments. Where I could not verify
something (two paywalled papers) I say so explicitly rather than assert.

Environment: `env -u PYTHONPATH OMP_NUM_THREADS=1 /Users/sid/miniforge3/envs/chrono_env/bin/python`

---

## `module docstring + imports` (lines 1 to 30)

- **Purpose**: Declare the tumour model's physical premise (a 1.2 cm forearm sarcoma, soft
  cancer cells in stiff crosslinked ECM) and the kill mechanism (DLC nano-asperities
  transmitting stress through endothelial fenestrations).
- **Signature**: N-A. Imports `TUMOR_RADIUS` (m), `TUMOR_STIFFNESS` (Pa), `HEALTHY_STIFFNESS`
  (Pa), `ECM_RATIO` (dimensionless).
- **Math / physics**: No equations. Two quantitative claims: cancer cells `~500 Pa`,
  healthy tissue `~500 Pa`, tumour tissue `~12 kPa`.
- **Citation status**: CITED-BUT-UNVERIFIED, and internally contradictory.
  - Paszek et al. 2005, Cancer Cell 8:241-254 is named for the stiffness picture. I did not
    obtain the paper, so I cannot confirm the 12 kPa attribution. `constants.py:170-176`
    already admits Paszek measured 4 kPa for breast and that 12 kPa is an unsourced
    extrapolation to sarcoma, with the explicit note "LIMITATION: No published
    sarcoma-specific stiffness measurement". That admission belongs here too.
  - The docstring says cancer cells are `~500 Pa`. The code uses **1500 Pa**
    (`TumorConfig.cancer_cell_stiffness`, `CELLS['cancer']`). The docstring contradicts the
    module it documents by 3x.
  - Fenestration sizes (200 nm to 1.2 um, J. Pers. Med. 2021;11:124) and the 100 nm asperity
    and 3 um bot diameter are cited but **nothing in `tumor.py` uses any of them**. This is
    narrative, not model.
- **Correctness**: `ECM_RATIO` is imported on line 29 and never referenced anywhere in the
  file (verified by grep: single hit, line 29). Dead import. No `try/except` anywhere in the
  file, which complies with the project rule.
- **Called by**: `sim_engine.py`, `emf_environment.py`, and six scripts under `training/`.
- **VERDICT**: FIX. Correct the `~500 Pa` cancer-cell figure to 1500 Pa so the docstring stops
  contradicting the code, carry over the `constants.py` sarcoma-stiffness limitation note, and
  MARK `ECM_RATIO` as unused rather than deleting it.

---

## `TumorConfig` (line 33)

- **Purpose**: Hold the tumour's location on the artery and its bulk stiffness contrast, so
  the stiffness field and the in-tumour test can be evaluated from one object.
- **Signature**: dataclass. `center_s` (m, arc-length), `center_r_offset` (m),
  `center_theta` (rad), `radius` (m), `stiffness_core` (Pa), `stiffness_healthy` (Pa),
  `n_cancer_cells` / `n_healthy_cells` (counts), `cancer_cell_radius` /
  `healthy_cell_radius` (m), `cancer_cell_stiffness` / `healthy_cell_stiffness` (Pa).
- **Math / physics**: None, it is a parameter bag.
- **Citation status**: Mixed.
  - `stiffness_core = 12000 Pa`: CITED-BUT-UNVERIFIED (Paszek 2005 via `constants.py`; see above).
  - `stiffness_healthy = 5000 Pa`: **citation-target mismatch**. Attributed to "Discher 2005,
    forearm muscle ECM". I fetched the record: Discher, Janmey and Wang 2005, Science
    310(5751):1139, "Tissue cells feel and respond to the stiffness of their substrate", is a
    **review of substrate elasticity sensing**. It does not report a forearm muscle ECM
    modulus measurement. Citing a review for a specific number needs a page or figure
    pointer, or the primary source it reviews.
  - `cancer_cell_stiffness = 1500 Pa` (Cross 2007) and `healthy_cell_stiffness = 8000 Pa`
    (Discher 2005): see `cell_at_position` below. Same mismatch, plus **the same Discher 2005
    review is cited for two different numbers of two different physical quantities**: 5000 Pa
    bulk tissue ECM in `constants.py` and 8000 Pa single-cell modulus here.
  - `center_r_offset = 2.0e-3` m: **UNCITED**. Pure magic number.
  - `n_cancer_cells = 80000`, `n_healthy_cells = 30000`: **UNCITED**, and unused (grep: no
    reader anywhere in the repo).
  - `cancer_cell_radius = 7.5e-6`, `healthy_cell_radius = 5.0e-6`: **UNCITED**, unused, and
    they contradict the values actually used in `CELLS` (8.0e-6 and 5.6e-6).
- **Correctness**:
  - Lines 44 to 46 already warn that the cell-property fields are not used in the production
    kill path. Verified true by grep. Good honesty, but the fields still sit there looking
    authoritative.
  - **Type annotation lies.** `stiffness_core: float = TUMOR_STIFFNESS` but
    `TUMOR_STIFFNESS = 12000` is a Python `int`. Measured: `type(TumorConfig(...).stiffness_core)`
    is `<class 'int'>`. Same for the default `stiffness_healthy` (`HEALTHY_STIFFNESS = 5000`,
    int). This is not cosmetic: `sim_engine.py:1073` does
    `np.full(10000, tumor.stiffness_healthy)`, and an int fill value produces an **int64**
    array that silently truncates the sigmoid on assignment. I reproduced it: with the
    dataclass default, 718 of 10000 table entries differ from `tissue_stiffness()` by more
    than 0.01 Pa, worst case 1.00 Pa at s = 53.705 mm.
    **This does NOT affect the current benchmark**: `run_swarm_fast` passes
    `config.healthy_stiffness = 5000.0` (a float), so the production table is float64 and
    exact. It is a latent trap for every other caller (`sim_engine.py:705`, `:825`,
    `emf_environment.py:91`, all `training/` scripts) that constructs `TumorConfig` with the
    default.
- **Called by**: `sim_engine.py:243,705,825,1053`, `emf_environment.py:91`,
  `training/train_ppo_v3_real.py:100`, `train_ppo_real.py:13`, `train_ppo_v3.py:82`,
  `train_ppo_v2.py:50`, `train_ppo_3d.py:61`, `train_ppo_real_coil.py:102`,
  `retrain_coil_final.py:107`.
- **VERDICT**: FIX. (1) Make `TUMOR_STIFFNESS` and `HEALTHY_STIFFNESS` floats
  (`12000.0`, `5000.0`) in `constants.py` so the annotations stop lying and no downstream
  `np.full` can go integer. (2) Replace the Discher 2005 attribution with a primary source
  that actually measures the quantity, or state it as an assumption. (3) MARK the six unused
  fields (`n_cancer_cells`, `n_healthy_cells`, `cancer_cell_radius`, `healthy_cell_radius`,
  `cancer_cell_stiffness`, `healthy_cell_stiffness`) as `UNUSED / REFERENCE ONLY` in their
  names or a header comment, and note that two of them disagree with `CELLS`. Do not delete.

---

## `tissue_stiffness(s, tumor, r=None, theta=None)` (line 53)

- **Purpose**: Give the local ECM stiffness the bot's wall sensor sees, which is the single
  input that drives the evidence gate and therefore the whole targeting decision.
- **Signature**: `s` (m, arc-length), `tumor` (TumorConfig), `r` (m, radial distance from
  centerline), `theta` (rad) -> stiffness (Pa).
- **Math / physics**: A logistic (sigmoid) blend, not a named continuum model.

  ```
  d    = |s - s_c|                                  (1D branch)
  d    = sqrt((bx-tx)^2 + (s-s_c)^2 + (bz-tz)^2)    (3D branch)
  if d > 1.5 R:  E = E_healthy
  else:          x = (d - R) / 1e-3
                 f = 1 / (1 + exp(5x))
                 E = E_healthy + f (E_core - E_healthy)
  ```

  Verified numerically: `f(d=R) = 0.5`; 10 to 90 percent transition width
  `2 ln(9) / 5 = 0.879 mm`, which matches the "~1mm transition" comment; at the hard cutoff
  `d = 1.5R` the sigmoid is already `3.06e-7`, so the branch discontinuity is 0.002 Pa and the
  field is effectively continuous. The sigmoid form itself is a modelling choice with no
  physical derivation, not a standard tissue-mechanics model.
- **Citation status**: UNCITED for the functional form. The sigmoid, the `1.5` shell factor,
  the `1e-3` transition width and the gain `5` are all magic numbers. `E_core` and
  `E_healthy` are CITED-BUT-UNVERIFIED per `TumorConfig`.
- **Correctness**: **The 3D branch models a different tumour than the rest of the codebase.**
  - Line 82 hardcodes `artery_r = 1.25e-3` with the comment "from constants". It is not
    imported from constants; it is a literal. If `ARTERY_RADIUS` ever changes, this silently
    does not.
  - Lines 80 to 86 place the tumour centre at `artery_r + center_r_offset = 3.25 mm` from the
    vessel axis. The actual tumour centre used by `run_swarm_fast`
    (`sim_engine.py:1042`, `[0.007982, -0.059003, 0.009018]`, taken from the Blender
    `TumorCell_0000` mesh) is **10.014 mm** from the nearest centerline point (measured, at
    s = 53.688 mm). The 3D branch therefore understates the tumour standoff by 3.1x.
  - Consequence, measured: at s = 53.7 mm the 3D branch returns 11986 to 12000 Pa for a bot
    anywhere on the wall, at every theta, because the fictitious 3.25 mm centre is only ~2 mm
    away. With the real 10 mm standoff a wall bot is 8.7 to 14.1 mm from the centre, mostly
    outside the 9 mm shell, so the honest answer is mostly `E_healthy`. The hero path
    (`sim_engine.py:281`) feeds this into `bot.py:491`, whose gate is
    `tissue_stiffness > 3000`. A model that always returns 12000 Pa at the tumour arc-length
    makes that gate trivially true and destroys its discriminative value.
  - The 3D branch treats arc-length `s` as a Cartesian y axis (`by = s`, `ty = center_s`)
    while `r, theta` become x and z. On a curved centerline that is not a valid coordinate
    system, and the error grows with curvature. It is only defensible over a locally straight
    span.
  - `getattr(tumor, 'center_r_offset', tumor.radius * 0.6)` and
    `getattr(tumor, 'center_theta', 0.0)` are defensive fallbacks for attributes that are
    always present on the dataclass. The fallbacks are unreachable, and the fallback value
    `radius * 0.6 = 3.6 mm` disagrees with the real default `2.0 mm`, so if they ever did
    fire they would silently change the geometry.
  - No divide-by-zero risk: the only division is by the literals `1e-3` and by
    `effective_radius` elsewhere. `math.exp(5x)` for deep-interior points gives `x` around
    -3000, `exp` underflows to 0.0 cleanly, no overflow (overflow would need `x` around +142,
    i.e. `d - R > 142 mm`, unreachable because the `1.5 R` guard returns first).
  - `sim_engine.py:1071-1077` re-implements the 1D branch inline as a numpy table instead of
    calling this function. Verified the two agree to 1 Pa (the residual is the int64
    truncation described under `TumorConfig`). A copy-pasted physics formula in two files is
    a maintenance hazard: fixing one will not fix the other.
- **Called by**: `sim_engine.py:281` (3D branch, hero path), `sim_engine.py:441,901,907`
  (1D branch), `emf_environment.py:123,167`, `training/train_ppo_v3_real.py:159,280`,
  `train_ppo_real.py:98`, `train_ppo_v3.py:141`, `train_ppo_v2.py:134`,
  `train_ppo_3d.py:108`, `train_ppo_real_coil.py:153`.
- **VERDICT**: FIX. Feed the real 3D tumour centre into the 3D branch instead of
  reconstructing a fake one from `artery_r + offset`; either pass the world-space centre in,
  or delete the 3D branch and use the 1D one everywhere so there is one tumour geometry in
  the codebase, not two. Import `ARTERY_RADIUS` rather than hardcoding 1.25e-3. Replace the
  two unreachable `getattr` fallbacks with direct attribute access. Have
  `sim_engine.py:1071` call this function instead of duplicating the formula. CITE the
  sigmoid form, the 1.5 factor, the 1 mm width and the gain 5, or label them as fitted
  modelling choices.

---

## `is_in_tumor(s, tumor)` (line 104)

- **Purpose**: Boolean gate answering "is this arc-length inside the peri-tumoral zone",
  used to switch the cell-composition model and the immune model.
- **Signature**: `s` (m), `tumor` (TumorConfig) -> `bool`.
- **Math / physics**: `|s - s_c| < 1.5 R`, i.e. a 9.0 mm half-width window on arc-length.
  Not a named model. Consistent with the `1.5 R` cutoff in `tissue_stiffness`, which is good.
- **Citation status**: UNCITED. The `1.5` factor has no source. `sim_engine.py:1094`
  justifies its own **12 mm** buffer as "tumor radius (6mm) + 6mm peri-tumoral angiogenic
  zone (Jain 1994)". If Jain 1994 is the basis for a 6 mm peri-tumoral zone then the factor
  here should be `2.0`, not `1.5`. The two files disagree on the same physical quantity.
- **Correctness**: No bug in isolation. It is a pure 1D arc-length test, so it cannot
  represent a tumour that sits 10 mm off the vessel axis. `sim_engine.py:1447-1449` and
  `training/retrain_coil_final.py:36` both explicitly warn against using it in place of the
  3D check, which is the right call, but it is still live on `sim_engine.py:313,965`.
- **Called by**: `tumor.py:132` (own module), `sim_engine.py:313,527,561,965`,
  `training/train_ppo_real_coil.py:99`.
- **VERDICT**: CITE. Reconcile the `1.5 R = 9 mm` half-width with the `12 mm` buffer in
  `sim_engine.py:1102` and give both a single shared, sourced constant.

---

## `cell_at_position(s, tumor, rng, force_healthy=False)` (line 114)

- **Purpose**: Draw the cell type, modulus and radius a bot contacts, which sets the Hertzian
  contact stress and therefore whether a lysis event is scored.
- **Signature**: `s` (m), `tumor`, `rng` (`random.Random`), `force_healthy` (bool) ->
  `(cell_type: str, stiffness: Pa, radius: m)`.
- **Math / physics**: A categorical draw from a hardcoded composition, then a multiplicative
  uniform perturbation on the modulus. No named model.

  ```
  outside tumour: return ('healthy', 2000 Pa, 6.0 um)
  inside:  roll ~ U(0,1)
           roll < 0.72 -> cancer   (8.0 um, 1500 Pa)
           < 0.92      -> healthy  (5.6 um, 8000 Pa)
           < 0.97      -> wbc      (6.0 um, 30000 Pa)
           else        -> healthy  (fibroblast mapped onto healthy)
  E_cancer  *= U(0.7, 1.3)     mean 1.00
  E_healthy *= U(0.5, 1.1)     mean 0.80
  ```
- **Citation status**: Mostly UNCITED, one verified mismatch.
  - `rbc (4.0 um, 26 kPa)`, `wbc (6.0 um, 30 kPa)`, `platelet (1.5 um, 5 kPa)`:
    **UNCITED**. The comment "from monolith lines 215-219" is a provenance note, not a
    citation. 30 kPa for a leukocyte is worth defending explicitly: the AFM literature I am
    aware of puts neutrophils and lymphocytes in the sub-kPa to low-kPa range, well below
    RBCs, whereas this table makes the WBC the stiffest cell in the body. I could not verify
    a source either way, so I flag it as needing one rather than asserting it is wrong.
  - `cancer 1500 Pa (Cross 2007)`: CITED-BUT-UNVERIFIED. I confirmed the paper exists
    (Cross, Jin, Rao, Gimzewski, Nature Nanotechnology 2:780-783, 2007, "Nanomechanical
    analysis of cells from cancer patients") and that its abstract states metastatic cancer
    cells are "more than 70% softer" than the benign cells lining the body cavity. The
    full text is paywalled and I could **not** confirm the 1500 Pa figure. What I can check
    is the ratio the code implements: 1500 vs 8000 Pa makes cancer 81 percent softer, which
    is directionally and roughly consistent with the abstract's ">70% softer". The absolute
    values are not established. Note also that Cross's benign reference was mesothelial cells
    from pleural fluid, not sarcoma stroma, so transferring the number to this tissue is an
    assumption that should be stated.
  - `healthy 8000 Pa (Discher 2005)`: **CITATION-TARGET MISMATCH, verified**. Discher, Janmey
    and Wang 2005, Science 310(5751):1139, is a review of how cells respond to substrate
    stiffness. It does not report a healthy single-cell Young's modulus of 8 kPa. This is the
    single most load-bearing number in the whole selectivity story (the cancer/healthy
    modulus contrast) and its citation does not support it.
  - `('healthy', 2000.0, 6.0e-6)` fallback on line 133: **UNCITED and inconsistent**.
    2000 Pa appears nowhere else (the `CELLS` table says healthy is 8000 Pa) and 6.0 um is
    the WBC radius, not the healthy radius of 5.6 um. Every bot outside the tumour therefore
    contacts a cell that exists in no table.
  - `0.72 / 0.20 / 0.05 / 0.03` composition (Hanahan and Weinberg 2011): CITED-BUT-UNVERIFIED.
    Hanahan and Weinberg 2011 ("Hallmarks of Cancer: The Next Generation", Cell 144:646) is a
    conceptual review. I am not aware of it publishing a numeric tumour cell-composition
    breakdown, and I did not verify it does. A histology-derived source is needed.
  - `U(0.7,1.3)` and `U(0.5,1.1)`: **UNCITED**. Note the asymmetry: cancer modulus is
    perturbed with mean 1.00 but healthy with mean **0.80**, so healthy cells are on average
    20 percent softer than their nominal 8000 Pa. Softer means easier to rupture, so this
    biases against the device and is conservative rather than flattering, but it is
    undocumented and looks like an accident.
- **Correctness**:
  - Fibroblasts are drawn (3 percent) then silently relabelled `'healthy'`, so the returned
    `cell_type` string undercounts fibroblasts and overcounts healthy cells at 23 percent
    versus the 20 percent the comment claims. Any downstream tally by type is wrong by
    3 points.
  - The `CELLS` dict defines `'rbc'` and `'platelet'` entries that this function can never
    return (the interstitial branch never rolls them and the docstring's own comment says
    "NO RBCs or platelets"). Two of five table rows are unreachable.
  - The docstring (lines 118-119) advertises the intravascular mix "25% cancer, 10% healthy,
    0.5% WBC, 2% platelet, 62.5% RBC". No code path implements it. The docstring describes a
    model that is not there.
  - No divide-by-zero, no sign error, no unit slip. Radii are metres, moduli are Pa, both
    consistent with the `forces.py` Hertz call signature.
- **Called by**: `sim_engine.py:975`, `training/train_ppo_3d.py:92`. Note it is **not** on the
  `run_swarm_fast` interstitial kill path, which uses `interstitial.py` instead.
- **VERDICT**: FIX and CITE. Replace the Discher 2005 attribution for 8000 Pa with a source
  that measures single-cell modulus. Source or flag the RBC/WBC/platelet moduli, especially
  the 30 kPa WBC. Make the line 133 fallback consistent with `CELLS` (8000 Pa, 5.6 um) or
  document why it differs. Return `'fibroblast'` as its own label. MARK the unreachable
  `'rbc'` and `'platelet'` rows and the stale intravascular-mix docstring.

---

## `VoxelTumorGrid` (class, line 159)

- **Purpose**: Stand in for a whole sarcoma's cell population as a depletable density field,
  so that repeat bot visits cannot re-kill the same cells.
- **Signature**: See methods below.
- **Math / physics**: Density discretisation, `N_voxel = rho * h^3`. No named model.
- **Citation status**: Freitas 1999 Nanomedicine and Thomlinson and Gray 1955 are named in the
  class docstring. I did not obtain either. Thomlinson and Gray's ~150 to 200 um oxygen
  diffusion distance is real and well known, but **no code in this class uses 200 um**, so
  the citation supports nothing that is implemented.
- **Correctness**: **The class docstring's headline number is wrong.**
  - It claims "Represents ~2.2 billion cells in a 1.2cm tumor" and "~48 MB RAM".
  - Measured, for the production call `VoxelTumorGrid(center_3d=..., radius=0.006, seed=42)`:
    **26,293,788,136 total cells**, of which 1,303,569,385 cancer and 20,461,988,451 healthy.
    RAM is correct at 48.4 MB.
  - The 2.2e9 figure is the tumour **sphere** only (`4/3 pi (6mm)^3 * 2.5e15 = 2.26e9`).
    `_populate` fills the entire 22 mm cube (`0.022^3 * 2.5e15 = 2.66e10`), so the object is
    12x larger than advertised, and 78 percent of `total_cells` is healthy tissue outside the
    tumour. Any paper sentence of the form "N percent of the tumour was cleared" computed
    against `total_cells` would be wrong by an order of magnitude.
- **Called by**: `sim_engine.py:772,829,1059`, `training/train_ppo_real.py:17`,
  `training/retrain_coil_final.py:69`.
- **VERDICT**: FIX the docstring to state the measured 26.3e9 total and 1.30e9 cancer, and to
  say plainly that the grid covers tumour plus margin, not tumour alone.

### `GRID_N = 120` (line 176)
- **Purpose**: Fix the voxel count so RAM stays constant as the tumour radius changes.
- **Signature**: dimensionless integer.
- **Math / physics**: `120^3 * 7 * 4 bytes = 48.4 MB`, verified.
- **Citation status**: **UNCITED**. Chosen for a RAM budget, not for a resolution
  requirement. That is a legitimate engineering choice but it must be stated as one, because
  it sets `VOXEL_SIZE = 183.3 um`, which is what breaks the 20 um angiotropic feature below.
- **Correctness**: No bug.
- **Called by**: `__init__`, `_populate`, `_pos_to_voxel`, `activate_cells`, `stats`.
- **VERDICT**: CITE, in the sense of documenting the resolution consequence: state that
  183.3 um is the smallest representable feature and that anything finer is aliased away.

### `HEALTHY_MARGIN = 10e-3` (line 177)
- **Purpose**: Extend the grid beyond the tumour so bots outside it still find tissue.
- **Signature**: metres.
- **Math / physics**: `total_diameter = 2R + HEALTHY_MARGIN`, so the half-extent is
  `R + HEALTHY_MARGIN/2 = 6 + 5 = 11.0 mm`, measured.
- **Citation status**: **UNCITED**.
- **Correctness**: **Off by a factor of 2 against its own comment.** The comment says
  "10mm of healthy tissue around tumor". Because the margin is added to the *diameter*, the
  actual margin *around* the tumour is `HEALTHY_MARGIN / 2 = 5 mm` on each side. This is the
  direct cause of the grid stopping at 11.0 mm, which is less than the 12 mm tumour buffer
  `sim_engine.py:1102` uses, so the two subsystems cannot be made consistent without changing
  this constant.
- **Called by**: `__init__` (line 189).
- **VERDICT**: FIX. Either rename to `HEALTHY_MARGIN_DIAMETRIC` or change the formula to
  `2R + 2*HEALTHY_MARGIN`. To cover the measured worst-case bot-to-tumour distance of
  14.07 mm you need a half-extent of at least ~15 mm, i.e. `HEALTHY_MARGIN = 18e-3` under the
  current formula.

### `ACTIVATION_RADIUS = 150e-6` (line 178)
- **Purpose**: Bound how much tissue is materialised around a bot per interstitial visit.
- **Signature**: metres.
- **Math / physics**: `r_vox = max(1, int(ACTIVATION_RADIUS / VOXEL_SIZE))`.
- **Citation status**: **UNCITED**. 150 um is close to the Thomlinson and Gray perivascular
  diffusion distance, which may be the intent, but the code does not say so and does not use
  the value.
- **Correctness**: **The constant has no effect.** Measured: `VOXEL_SIZE = 183.33 um`, so
  `int(150 / 183.33) = 0` and `max(1, 0) = 1`. The scan is always a 3x3x3 block, i.e. a
  +/-183.3 um box, 22 percent larger than the declared radius and cubic rather than
  spherical. Any value of `ACTIVATION_RADIUS` from 0 to 366 um produces byte-identical
  results. It reads like a tunable physical parameter and is not one.
- **Called by**: `activate_cells` (line 305).
- **VERDICT**: FIX. Either implement a true spherical radius test in `activate_cells`, or
  MARK the constant as "quantised to 1 voxel = 183.3 um at GRID_N=120; changing this value
  has no effect" so nobody sweeps it and reports a null result as physics.

### `CELLS_PER_M3 = 2.5e15` (line 179)
- **Purpose**: Set the tissue cell density that converts voxel volume to cell counts, which
  scales every absolute kill number in the paper.
- **Signature**: cells per cubic metre.
- **Math / physics**: `CELLS_PER_VOXEL = int(2.5e15 * (183.33e-6)^3) = 15405`, verified.
- **Citation status**: **CITED BUT SELF-REFUTED.** The inline comment is
  `CELLS_PER_M3 = 2.5e15  # increased for ~1B cancer target  # Freitas 1999`. The first half
  of that comment says the value was raised until the output hit a preselected target. That
  is fitting to a desired answer, and the Freitas citation cannot support a number that was
  chosen by its result. This is the most serious citation defect in the file because the
  constant multiplies straight into every reported cell count.
  For context on plausibility: a 10 um diameter cell occupies about `5.2e-16 m^3`, so
  `2.5e15 /m^3` implies about 130 percent of the volume is cell interior, which is above
  dense packing. A defensible density needs a source and a packing sanity check.
- **Correctness**: No coding bug. The number itself is the problem.
- **Called by**: `__init__` lines 191, 200.
- **VERDICT**: CITE, and re-derive. Replace with a sourced tissue cell density, state the
  packing-fraction check, and re-run the benchmark reporting the honest new counts. Per the
  project rule, report the number that falls out, do not tune it back.

### `CELLS_PER_VOXEL = 150` (line 180)
- **Purpose**: Nominally a default cell count per voxel.
- **Signature**: dimensionless integer.
- **Math / physics**: N-A.
- **Citation status**: **UNCITED**, and irrelevant.
- **Correctness**: Dead. `__init__` line 191 unconditionally overwrites it with the computed
  15405 before anything reads it. The class attribute value 150 is never used.
- **Called by**: Nothing reads the class-level value.
- **VERDICT**: QUARANTINE. MARK as "placeholder, always overwritten in `__init__`; the live
  value is 15405 at GRID_N=120".

### `__init__(center_3d, radius, capillary_positions=None, seed=42, cell_density=None, zone_fractions=None, blob_noise_range=(0.70,1.30))` (line 182)

- **Purpose**: Build the density grid and cache its totals.
- **Signature**: `center_3d` (list of 3 floats, m, world space), `radius` (m),
  `capillary_positions` (list of 3-vectors, m, world space), `seed` (int),
  `cell_density` (cells per m^3), `zone_fractions` (dict), `blob_noise_range` (tuple,
  dimensionless) -> None. Sets `grid` (int32, shape 120,120,120,7), `total_cancer`,
  `total_healthy`, `total_cells`, `lysed_cancer`, `lysed_healthy`.
- **Math / physics**: `VOXEL_SIZE = (2R + margin) / 120`; `CELLS_PER_VOXEL = rho h^3`.
- **Citation status**: N-A for the mechanics. `blob_noise_range = (0.70, 1.30)` is
  **UNCITED**, a plus or minus 30 percent boundary irregularity with no histology behind it.
- **Correctness**:
  - **`zone_fractions` is a silent no-op.** It is stored as `self.custom_zone_fracs` on line
    201 and never read anywhere; `_populate` uses its own hardcoded `zone_fracs` dict. I
    proved it: two grids built with the same seed, one with the default and one with
    `zone_fractions` forcing 100 percent cancer in every zone, are `np.array_equal` **True**.
    Anyone running a composition sensitivity study through this argument would get identical
    outputs and conclude, falsely, that composition does not matter.
  - `self.CELLS_PER_M3 = cell_density` shadows the class attribute with an instance
    attribute. Works, but means `VoxelTumorGrid.CELLS_PER_M3` and `instance.CELLS_PER_M3` can
    differ, which is a debugging trap.
  - `total_cells = grid[:,:,:,:5].sum()` includes TAM and fibroblasts, which
    `activate_cells` never returns (see below), so `total_cells` counts cells the simulation
    can never interact with. Measured: TAM 790,655,359 and fibroblast 3,562,392,928, i.e.
    4.35e9 of the 26.3e9 total, 17 percent, are inert by construction.
  - No integer overflow: `grid` is int32 with max per-cell value about 15405 * 4 * 0.85, far
    inside range, and numpy promotes int32 sums to int64 (verified: `sum().dtype` is int64).
  - Deterministic given `seed`. Good.
  - Prints unconditionally to stdout on construction. In `run_swarm_fast` this fires once, so
    it is tolerable, but it makes the class unusable inside a tight sweep loop without
    output noise.
- **Called by**: `sim_engine.py:772,829,1059`, `training/train_ppo_real.py:17`,
  `training/retrain_coil_final.py:69`.
- **VERDICT**: FIX. Wire `custom_zone_fracs` into `_populate` or raise on the argument;
  a silently ignored scientific parameter is worse than no parameter. CITE
  `blob_noise_range`.

### `_populate(self)` (line 215)

- **Purpose**: Lay down the cell counts per voxel per type, giving the tumour its zoned,
  lobulated, vessel-clustered structure.
- **Signature**: `self` -> None, writes `self.grid` (counts, int32).
- **Math / physics**:

  ```
  d           = |p - centre|                                (m)
  R_eff(p)    = max(R * noise(p), h)                        noise ~ U(0.70,1.30), smoothed
  u           = d / R_eff                                   (dimensionless)
  inside      = u <= 1.3
  N(p)        = CELLS_PER_VOXEL * U(0.7,1.3)                (counts)
  N(p)       *= 0.6  where u <= 0.4                         (necrotic core)
  grid[...,i] = N(p) * frac[zone][i] * (cap_boost if i==0)
  ```
  Zone boundaries `u = 0.4 / 0.7 / 1.0 / 1.3`. This is a hand-built phenomenological layout,
  not a named growth model (not Gompertz, not reaction-diffusion). Fraction sums verified:
  core 0.70, viable 1.00, periph 0.90, margin 0.97, healthy 1.00. The shortfalls are
  deliberate and commented as void or necrosis fraction, which is fine.
- **Citation status**: Nearly all **UNCITED**.
  - Zone radii 0.4, 0.7, 1.0, 1.3: UNCITED.
  - All 25 zone fraction values: UNCITED. The comment "Realistic: ~2-3:1 healthy:cancer
    overall (sarcoma histology)" names no paper. Measured actual whole-grid ratio is
    15.7:1 healthy:cancer (20.46e9 / 1.30e9), because the healthy margin dominates the cube,
    so even the informal claim in the comment does not describe the object that gets built.
  - Necrotic core factor 0.6: UNCITED.
  - `U(0.7,1.3)` per-voxel count noise: UNCITED.
  - Angiotropism 4x boost within 20 um: cited to "Lugassy et al. (Pericytic mimicry)" with no
    year, journal or page. I did not verify it. Even taken at face value it supports nothing,
    because the feature does not work (below).
- **Correctness**: Three real defects.
  1. **The angiotropic capillary boost has exactly zero effect.** I built two grids with
     identical seed, one with the 44 production `cap_positions_3d` and one with `None`. The
     cancer totals are **identical: 1,303,569,385 both ways, difference 0**. Two independent
     reasons:
     - Placement. All 44 capillary positions are artery-wall points
       (`sim_engine.py:1057`, `to_3d(cs, 1.5e-3, 0.0, centerline)`). Measured minimum distance
       to the tumour centre is **8.89 mm**; **0 of 44** fall inside the tumour blob
       (`u <= 1.3`, about 7.8 mm), 2 of 44 inside the 9 mm shell, 6 of 44 inside the 11 mm
       grid. Every capillary therefore lands in `healthy_zone`, whose cancer fraction is
       exactly **0.00**, and `base_count = N * 0.00 * cap_boost` is 0 regardless of boost.
     - Resolution. Even if a capillary were inside the tumour, the 20 um boost sphere has
       `0.00544` the volume of a 183.3 um voxel. Monte Carlo over 20000 random placements:
       probability that a capillary contains **any** voxel centre is **0.0055**. The feature
       is sub-voxel and structurally unrepresentable on this grid.
     The loop still costs a 13.8 MB float64 array and 44 full 120^3 distance-field
     evaluations, about 76 million operations, to produce nothing. And it prints
     "Angiotropism: 4x boost within 20um from 44 vessel termini", which is a log line
     asserting a physical effect that did not happen.
  2. **`inside` (line 235) is assigned and never used.** Dead variable with a misleading
     comment "ALL voxels get cells".
  3. **The blob-noise smoothing is anisotropic and near-inert.**
     `blob_noise = 0.5*blob_noise + 0.5*np.roll(blob_noise, 1, axis=0)` three times smooths
     **only along axis 0**. Measured per-element std after smoothing is 0.0952 along axis 0
     versus 0.0963 and 0.0963 along axes 1 and 2, so the field is essentially white noise at
     voxel scale in y and z with a 4-tap `[1,3,3,1]/8` kernel in x only, correlation length
     about 2 voxels or 367 um. The result is a directional corrugation, not the isotropic
     lobulation the comment claims ("real sarcomas are lobulated"). Also, `np.roll` wraps, so
     the noise is periodic across the grid boundary.
  - No divide-by-zero: `effective_radius` is floored at `VOXEL_SIZE` on line 231, which
    correctly protects `dist / effective_radius`. Good defensive choice.
  - `base_count.astype(np.int32)` truncates toward zero rather than rounding, so every voxel
    loses up to 1 cell per type. Across 1.73e6 voxels and 5 types that is a systematic
    undercount of order 4e6 cells, which is 0.02 percent of the total. Negligible, but it is
    a one-sided bias, not noise.
- **Called by**: `__init__` line 202 only.
- **VERDICT**: FIX. Either feed real arteriole-mouth coordinates from
  `arteriole_mouths_blender.csv` (which `sim_engine.py:1104-1119` already parses) and widen
  the boost radius to at least one voxel so angiotropism can actually do something, or MARK
  the whole `cap_boost` block as inert and stop printing the misleading log line. Make the
  blob smoothing isotropic (roll on all three axes) or drop the lobulation claim. MARK the
  dead `inside` variable. CITE the zone radii, the 25 zone fractions, the 0.6 necrotic factor
  and the noise ranges.

### `_pos_to_voxel(self, world_pos)` (line 292)

- **Purpose**: Map a world-space 3D point to grid indices.
- **Signature**: `world_pos` (3-vector, m, world space) -> `np.ndarray` of 3 ints in [0,119].
- **Math / physics**: `idx = clip(int((p - centre + D/2) / h), 0, 119)`. Standard uniform
  binning, correct in form.
- **Citation status**: N-A.
- **Correctness**: **Silent out-of-range clipping.** Any point outside the 22 mm cube is
  clamped to a boundary voxel with no error and no flag. Demonstrated: a bot 50 mm from the
  tumour centre returns index `[119, 59, 59]` rather than signalling "out of grid". For
  `activate_cells` this is masked by the distance guard, but `record_lysis` has no guard, so
  the clipping is load-bearing there (see next entry).
  `.astype(int)` truncates toward zero rather than flooring. For negative `local` this
  differs from `floor` by one, but since the result is then clipped to a minimum of 0 and
  negative `local` only arises below the grid, both paths give 0. Benign here, but `np.floor`
  is the correct operation and would be robust if the clip were ever removed.
- **Called by**: `activate_cells` line 304, `record_lysis` line 331.
- **VERDICT**: FIX. Return an explicit out-of-range signal (or raise) instead of clipping, so
  callers cannot silently write to the wrong voxel.

### `activate_cells(self, bot_pos_3d, n_max=500)` (line 298)

- **Purpose**: Materialise the live cells near the bot so the interstitial kill model has a
  real, depletable population to act on. **This is the function whose failure makes the kill
  numbers untrustworthy.**
- **Signature**: `bot_pos_3d` (3-vector, m, world) , `n_max` (int) ->
  `list[(type: str, count: int, jx, jy, jz)]`.
- **Math / physics**: Spherical gate `|p - centre| <= 1.5 R`, then a 3x3x3 voxel scan with
  `alive = populated - lysed`. No named model.
- **Citation status**: **UNCITED** for the `1.5 R` gate and for `n_max = 500`.
- **Correctness**: This is the reported defect, and it is worse than stated.
  - **The 9 mm shell versus the 12 mm buffer, quantified.** The gate is
    `dist > self.radius * 1.5`, measured at **9.000 mm**. `sim_engine.py:1102` classifies a
    capillary as tumour-feeding out to `_TUMOR_BUFFER = 12 mm`. Every cap between 9 and
    12 mm is routed into the tumour path and then finds nothing.
  - **The sample point makes it worse.** `sim_engine.py:1478` samples at
    `to_3d(s, 1.5e-3, theta)`, the artery wall, not the arteriole mouth. Measured minimum
    distance from the centerline to the tumour centre is **10.014 mm**, so the wall is
    already outside the 9 mm shell almost everywhere. Per-cap, sweeping theta uniformly over
    64 angles at r = 1.5 mm:

    | cap arc-length | wall distance to tumour centre | fraction inside the 9 mm shell |
    |---|---|---|
    | 47.0 mm | 11.88 to 14.07 mm | **0.000** |
    | 51.7 mm | 8.96 to 11.77 mm | 0.062 |
    | 55.7 mm | 8.72 to 11.69 mm | 0.188 |

    Mean over the three tumour caps is 0.083, predicting about **92 percent empty**. The
    instrumented production figure in `CLAUDE.md` and `sim_engine.py:1533` is **83.4 percent
    empty**. The prediction from geometry alone reproduces the measurement, so the root cause
    is confirmed, not merely plausible. The cap at s = 47.0 mm can **never** return cells at
    any angle.
  - **Consequence.** On those calls `InterstitialSpace.from_voxel_grid` falls through to
    `interstitial.py:216-224`, a hardcoded 120-cell field at a fixed 72 percent cancer
    fraction, with no depletion and no spatial structure. So the majority of reported cancer
    kills come from a synthetic constant, not from this tumour model, and they are not
    subject to the shared-tumour depletion fix that commit 5765747 was supposed to deliver.
  - **Fixing the shell alone is not enough.** The grid half-extent is only 11.0 mm, so raising
    the gate to 12 mm would push queries into `_pos_to_voxel`'s clip region and return
    boundary voxels whose zone is `healthy_zone` with a cancer fraction of 0.00. A correct
    fix needs `HEALTHY_MARGIN` raised (to about 18e-3 for a 15 mm half-extent), the gate tied
    to the same sourced buffer `sim_engine` uses, and the sample point moved from the artery
    wall to the arteriole mouth.
  - **TAM (index 2) and fibroblast (index 4) are never returned.** Only indices 0, 1 and 3 are
    emitted. Measured populations that the simulation can never touch: TAM 790,655,359 and
    fibroblast 3,562,392,928. They cost RAM, inflate `total_cells`, and give the `_populate`
    zone fractions an air of completeness they do not have.
  - **Neoendothelial cells are never depleted.** Line 322 emits `counts[3]` raw, with no
    `- lysed` term, because the grid has no lysed-neoendo channel. Cancer and healthy deplete
    correctly (lines 316-317). So neoendo is infinitely re-killable, the exact bug that the
    shared-tumour fix removed for cancer.
  - **The `n_max` truncation branch is unreachable.** With `r_vox = 1` the scan covers 27
    voxels and at most 3 types, so at most 81 entries. Measured at the tumour centre:
    exactly **81**. Neither the default `n_max=500` nor the production `n_max=400`
    (`sim_engine.py:1482`, `interstitial.py:188`) can ever trigger, so lines 325-326 are dead
    and the "sort by count descending" bias they would introduce never happens.
  - **The returned voxel indices are dead.** The only consumer,
    `interstitial.py:190-214`, unpacks `(cell_type, count, ix, iy, iz)` and then discards
    `ix, iy, iz`, placing every cell at `rng.uniform(-20, 20)` micrometres. All spatial
    structure this grid computes is thrown away at the interface; only the type-and-count
    mix survives. That also means `record_lysis` credits kills to the bot's voxel rather than
    to the voxels the cells actually came from.
  - No divide-by-zero. Bounds checking on lines 312-313 is correct.
- **Called by**: `interstitial.py:188` (`from_voxel_grid`), `sim_engine.py:1482` (the
  instrumentation probe).
- **VERDICT**: FIX, highest priority in this file. Replace `self.radius * 1.5` with the same
  sourced buffer `sim_engine.py:1102` uses; raise `HEALTHY_MARGIN` so the grid actually
  contains that buffer; sample at the arteriole mouth instead of the artery wall; add a
  lysed-neoendo channel or stop emitting neoendo; emit TAM and fibroblast or MARK them as
  intentionally inert; MARK the unreachable `n_max` branch.

### `record_lysis(self, bot_pos_3d, cell_type='cancer', count=1)` (line 329)

- **Purpose**: Deplete the shared tumour so the same cells cannot be killed twice.
- **Signature**: `bot_pos_3d` (3-vector, m, world), `cell_type` (`'cancer'` or `'healthy'`),
  `count` (int) -> None.
- **Math / physics**: `lysed[v] = min(lysed[v] + count, populated[v])`. The clamp is correct
  in principle: you cannot kill more cells than exist in a voxel.
- **Citation status**: N-A.
- **Correctness**: Two real bugs.
  1. **No distance gate, unlike `activate_cells`.** `activate_cells` refuses to act beyond
     9 mm; `record_lysis` will happily write anywhere. Demonstrated: calling it for a bot
     50 mm from the tumour centre silently writes into edge voxel `[119, 59, 59]` via
     `_pos_to_voxel`'s clip. `sim_engine.py:1499-1501` calls it unconditionally for every
     tumour-branch visit, including the 83.4 percent where `activate_cells` returned nothing.
     So kills generated by the **hardcoded fallback field** get charged against **real
     voxels of the real grid**, usually a clipped boundary voxel the bot never visited. The
     depletion bookkeeping is therefore corrupted in exactly the cases where it matters.
  2. **The counter and the grid disagree.** The grid write is clamped by `min(...)` but
     `self.lysed_cancer += count` on line 336 is **not**. Demonstrated: at the tumour centre
     (2680 cancer cells in that voxel), `record_lysis(pos, 'cancer', 1e9)` leaves
     `grid[...,5] = 2680` but sets `self.lysed_cancer = 1000000000`, a divergence of
     999,997,320. Any percentage computed from the counter, which is exactly what `stats()`
     does, can be arbitrarily inflated relative to the tissue that was actually depleted.
     Note the reported benchmark kills come from `c_kills` in `sim_engine`, not from this
     counter, so **the published sanity number is not currently inflated by this path**. But
     it makes this object's own accounting unusable as a check.
  - `cell_type` values other than `'cancer'` or `'healthy'` fall through both branches and are
    silently ignored. `activate_cells` can return `'neoendo'`, so a neoendo kill would vanish
    with no error. Silent fallback.
  - No divide-by-zero.
- **Called by**: `sim_engine.py:599,601,1500,1501`.
- **VERDICT**: FIX. Add the same distance gate `activate_cells` uses and return a
  "not recorded" signal when out of range; increment the counters by the amount actually
  written (`new_lysed - old_lysed`), not by the requested `count`; raise or log on an
  unrecognised `cell_type`.

### `stats(self)` (line 342)

- **Purpose**: Report tumour depletion for logging and for any "percent of tumour cleared"
  claim.
- **Signature**: `self` -> `dict` with counts, a percentage, voxel count and MB.
- **Math / physics**: `pct_cancer_lysed = lysed_cancer / max(total_cancer, 1) * 100`.
- **Citation status**: N-A.
- **Correctness**: The `max(..., 1)` guards divide-by-zero correctly. But the numerator is the
  unclamped counter from `record_lysis`, so `pct_cancer_lysed` can exceed the depletion that
  actually occurred and can exceed 100 percent. Demonstrated above: after a single absurd
  call it reported 76.778 percent while only 2680 cells were actually removed. Separately,
  `total_cancer` counts the whole 22 mm cube, so the denominator is not "the tumour" in any
  clinical sense.
- **Called by**: **Nothing.** Grep across the repo finds no call site (`traffic.stats()` and
  `blood_particles.stats()` are different objects).
- **VERDICT**: QUARANTINE and FIX. MARK as currently unused. If it is ever used for a paper
  figure, the counter bug must be fixed first and `total_cancer` must be restricted to the
  tumour blob, not the whole grid.

### `VoxelGrid = VoxelTumorGrid` (line 356)

- **Purpose**: Backward-compatible alias for the pre-rename class name.
- **Signature**: N-A.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: No bug.
- **Called by**: **Nothing.** Grep finds no import or use of the bare name `VoxelGrid`
  anywhere in the repo. Every call site uses `VoxelTumorGrid`.
- **VERDICT**: QUARANTINE. MARK as "unused alias retained for older saved state and scripts".

---

## Summary

### Counts

| | |
|---|---|
| Entries audited | 18 (1 module header, 2 dataclasses/classes, 3 module functions, 6 methods, 5 class constants, 1 alias) |
| KEEP | 0 |
| FIX | 12 |
| QUARANTINE | 3 (`CELLS_PER_VOXEL` class default, `stats`, `VoxelGrid` alias) |
| CITE | 3 (`is_in_tumor` shell factor, `GRID_N` resolution consequence, `CELLS_PER_M3`) |

Nothing in this file is clean enough to mark KEEP without at least a citation. That is a
statement about missing sourcing, not about the code being unusable.

### Top defects, most serious first

1. **`tumor.py:302` (`activate_cells`) plus `tumor.py:177` (`HEALTHY_MARGIN`) plus
   `sim_engine.py:1478`: the tumour grid is unreachable for most bots, so most reported kills
   come from a hardcoded synthetic field.** The gate is 9.000 mm, the tumour buffer is 12 mm,
   the grid only extends to 11.0 mm, and the sample point is the artery wall, which is a
   measured minimum of 10.014 mm from the tumour centre. Predicted empty rate from geometry
   alone is 92 percent; measured in production is 83.4 percent. The cap at s = 47.0 mm can
   never return a cell at any angle. **Why it matters:** the shared-tumour depletion fix
   (commit 5765747), which is the reason the honest kill count dropped from 2178 to 1389, is
   bypassed on 83 percent of visits. The absolute cancer-kill number is not a measurement of
   this tumour model. `CLAUDE.md` is already right to say the counts are not a therapeutic
   yield; this is the mechanism, quantified.
2. **`tumor.py:329-340` (`record_lysis`): no distance gate, and the kill counter is not
   clamped while the grid write is.** Kills produced by the fallback field are charged
   against real voxels, usually a clipped boundary voxel the bot never occupied
   (demonstrated at 50 mm). And `lysed_cancer` diverged from the grid by 999,997,320 in a
   direct test. **Why it matters:** it corrupts the one mechanism that is supposed to stop
   double-counting, and it makes any "percent of tumour destroyed" figure unfounded.
3. **`tumor.py:53-101` (`tissue_stiffness`, 3D branch): a second, incompatible tumour
   geometry.** It reconstructs the tumour centre at `artery_r + offset = 3.25 mm` from the
   axis; the real centre used everywhere else is **10.014 mm** away. Measured, the 3D branch
   returns 11986 to 12000 Pa for a wall bot at every theta where the honest answer is mostly
   `E_healthy`. **Why it matters:** this is the hero path's sensor input and it feeds the
   `> 3000 Pa` evidence gate in `bot.py:491`. A gate whose input is pinned near the ceiling
   cannot discriminate, and the discrimination is the scientific claim.
4. **`tumor.py:179` (`CELLS_PER_M3 = 2.5e15`): a constant explicitly tuned to hit a target,
   with a citation attached to it.** The comment reads "increased for ~1B cancer target
   # Freitas 1999". **Why it matters:** it multiplies directly into every absolute cell count
   in the paper, and 2.5e15 per cubic metre implies above-close-packing density for 10 um
   cells. A number chosen by its output cannot be cited to a source.
5. **`tumor.py:240-252` (`_populate`, angiotropism): a cited biological feature that does
   nothing.** Cancer totals are bit-identical with and without the 44 capillary positions
   (1,303,569,385 both ways, difference 0). All 44 positions are at least 8.89 mm out, in the
   zero-cancer healthy zone, and the 20 um boost sphere is 0.5 percent of a voxel so a random
   capillary has a 0.0055 probability of touching even one voxel centre. It still prints a log
   line claiming the boost was applied. **Why it matters:** perivascular cancer clustering is
   the reason a lumen-based device could reach cancer cells at all. Claiming it in a paper on
   the strength of this code would be unsupported.

Runners-up worth fixing: `zone_fractions` is a silent no-op (proved by `np.array_equal`
returning True for wildly different fractions), so composition sensitivity studies through
that argument are meaningless; the class docstring's "2.2 billion cells" is really
26,293,788,136; `ACTIVATION_RADIUS = 150e-6` quantises to 1 voxel and changing it has no
effect; TAM and fibroblast populations (4.35e9 cells) are populated but never returned;
neoendothelial cells are never depleted; `HEALTHY_MARGIN` delivers half the margin its
comment claims; `TUMOR_STIFFNESS`/`HEALTHY_STIFFNESS` are ints behind `float` annotations,
which truncated 718 of 10000 stiffness-table entries in a reproduction (not active in
`run_swarm_fast`, which passes a float).

### Uncited numbers

Every one of these is a value the paper would have to defend. 30 items.

**Verified citation problems (a source is named but does not support the number):**
1. `tumor.py:50, 129` `healthy_cell_stiffness = 8000.0 Pa` attributed to "Discher 2005
   Science". Verified: Discher, Janmey and Wang 2005, Science 310:1139 is a **review** of
   substrate stiffness sensing and reports no such single-cell modulus.
2. `constants.py:169` `HEALTHY_STIFFNESS = 5000 Pa` attributed to the **same** Discher 2005
   review, for a **different** physical quantity (bulk tissue ECM). One review, two numbers,
   two quantities.
3. `tumor.py:179` `CELLS_PER_M3 = 2.5e15` cited to Freitas 1999 but the adjacent comment says
   it was "increased for ~1B cancer target".
4. `tumor.py:49, 128` `cancer_cell_stiffness = 1500 Pa` cited to Cross 2007. Paper confirmed
   to exist and its abstract confirms ">70% softer"; the 1500 Pa figure itself is behind a
   paywall and **I could not verify it**. The implemented 1500/8000 ratio is 81 percent
   softer, consistent in direction.
5. `tumor.py:138` composition `72/20/5/3` cited to Hanahan and Weinberg 2011, a conceptual
   review that I do not believe publishes numeric composition fractions. Not verified.
6. `tumor.py:242-252` 4x boost within 20 um cited to "Lugassy et al. (Pericytic mimicry)"
   with no year, journal or page, and the feature is inert.
7. `tumor.py:12` module docstring says cancer cells are `~500 Pa` (Paszek 2005) while the code
   uses 1500 Pa.

**Pure magic numbers, no source at all:**
8. `tumor.py:37` `center_r_offset = 2.0e-3` m
9. `tumor.py:42-43` `n_cancer_cells = 80000`, `n_healthy_cells = 30000` (also unused)
10. `tumor.py:47-48` `cancer_cell_radius = 7.5e-6`, `healthy_cell_radius = 5.0e-6` (also
    unused, and contradict `CELLS`)
11. `tumor.py:80` fallback offset `tumor.radius * 0.6`
12. `tumor.py:82` `artery_r = 1.25e-3` hardcoded, comment claims "from constants" but it is
    not imported
13. `tumor.py:93, 111, 302` the `1.5` shell factor (9 mm), versus 12 mm in `sim_engine.py:1102`
14. `tumor.py:98` transition width `1e-3` m
15. `tumor.py:99` sigmoid gain `5`
16. `tumor.py:125` `rbc (4.0 um, 26000 Pa)`
17. `tumor.py:126` `wbc (6.0 um, 30000 Pa)` (makes the leukocyte the stiffest cell in the model)
18. `tumor.py:127` `platelet (1.5 um, 5000 Pa)`
19. `tumor.py:133` non-tumour fallback `('healthy', 2000.0 Pa, 6.0e-6 m)`, inconsistent with
    `CELLS` on both fields
20. `tumor.py:140-146` roll thresholds `0.72 / 0.92 / 0.97`
21. `tumor.py:152` cancer modulus noise `U(0.7, 1.3)`
22. `tumor.py:154` healthy modulus noise `U(0.5, 1.1)`, mean 0.80, an undocumented 20 percent
    systematic softening of healthy cells
23. `tumor.py:176` `GRID_N = 120` (chosen for a 48 MB RAM budget, sets the 183.3 um resolution
    floor)
24. `tumor.py:177` `HEALTHY_MARGIN = 10e-3` (delivers 5 mm, not 10 mm)
25. `tumor.py:178` `ACTIVATION_RADIUS = 150e-6` (has no effect)
26. `tumor.py:180` `CELLS_PER_VOXEL = 150` (dead)
27. `tumor.py:183` `blob_noise_range = (0.70, 1.30)`
28. `tumor.py:229` the `3` smoothing iterations, and the choice of axis 0 only
29. `tumor.py:234` infiltrating margin `dist_norm <= 1.3`
30. `tumor.py:259-262, 266, 273-278, 284` zone radii `0.4 / 0.7 / 1.0`, necrotic factor `0.6`,
    and all 25 zone fraction values

### What I could not verify

- The numeric contents of Cross et al. 2007, Nature Nanotechnology 2:780-783 (paywalled; only
  the abstract's ">70% softer" claim was checkable).
- Paszek et al. 2005, Cancer Cell 8:241-254.
- Freitas 1999 Nanomedicine, Thomlinson and Gray 1955, Hanahan and Weinberg 2011, and the
  unspecified Lugassy reference.
- Whether the RBC 26 kPa and WBC 30 kPa moduli have a defensible source. I flag the WBC value
  as suspicious relative to my understanding of the AFM literature but did not confirm it.

I verified Discher, Janmey and Wang 2005 directly and it does not support the numbers
attributed to it.
