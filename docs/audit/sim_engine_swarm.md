# Audit: `sim_engine.py` lines 1000 to 1597 (`run_swarm_fast`, the production engine)

Auditor: automated code audit, 2026-08-02.
Scope: `/Users/sid/Downloads/ANLS_Rebuild/sim_engine.py` lines 1000 to EOF. This covers the tail of the
deprecated `run_swarm` (998 to 1023), all of `run_swarm_fast` (1027 to 1570) and the `__main__` block
(1573 to 1597). Nothing was modified. Every claim below that says "measured" was produced by running
the code in this session; every claim that says "not verified" was not.

## What I actually ran (evidence base)

1. The CLAUDE.md sanity command, unmodified: `n_swarm=300, dt=2e-3, max_time=120s, use_ai=True, seed=42`.
   Result reproduced exactly: **1389c / 18h, selectivity 98.72%**, `cap entries=735`, `distinct caps
   used=5/44`, `interstitial visits=567`, `tumor grid EMPTY on 473 = 83.4%`.
2. The same config at `max_time=300s`: 1809c / 28h, sel 98.48%, 735 entries, **still 5/44 distinct caps**,
   82.4% empty, all 300 bots flushed out of the artery by t=225s.
3. A monkeypatched run (patching `tumor.VoxelTumorGrid.activate_cells` and `sim_engine.to_3d` at runtime,
   no file edits) to record the actual 3D sample points: 1134 `activate_cells` calls (two per tumour
   visit), sample distance to tumour centre **min 8.52 mm, median 10.19 mm, max 12.25 mm**, fraction
   outside the 9 mm activation shell **0.834**. Sampled arc-lengths ranged 49.9 mm to 57.7 mm.
4. Geometry checks against `centerline_blender_FULL.csv` and `arteriole_mouths_blender.csv`
   (arc-lengths, radii, flow-effective radius, Q, cap-to-tumour distances).
5. Float accumulation check of the time loop (`t` after 150000 steps of 2e-3 = 300.00000000070435).

---

## Entries

### `run_swarm` result aggregation (lines 998 to 1023)
- **Purpose**: Collect and print the totals of the DEPRECATED per-bot swarm loop.
- **Signature**: reads `cancer_kills`, `healthy_kills`, `cap_entries`, `immune_captured`, `active`
  (all counts, dimensionless) -> an anonymous `_R` object with the same counts.
- **Math / physics**: none, only sums. `sel = tc/(tc+th)*100`.
- **Citation status**: N-A.
- **Correctness**: line 1002 `n_exited = int((~active & ~immune_captured).sum()) - n_immune` is
  **wrong**: `~active & ~immune_captured` has already excluded the immune-captured bots, so subtracting
  `n_immune` again double-subtracts and under-reports exits by exactly `n_immune`. The identical bug is
  repeated at line 1540 in the production engine. `total_ck/n` at line 1012 divides by `n` with no guard.
- **Called by**: nothing. `run_swarm` raises `NotImplementedError` at line 813 before reaching here.
- **VERDICT**: QUARANTINE (unreachable; mark the block as dead and mark the exit-count bug so it is not
  copied again, since it already was copied to line 1540).

### `run_swarm_fast(config)` (line 1027)
- **Purpose**: The production swarm engine. Every benchmark number in CLAUDE.md and in the paper comes
  from this one function.
- **Signature**: `config: SimConfig` -> anonymous `_R` with `swarm_cancer_kills` (count),
  `swarm_healthy_kills` (count), `swarm_offtarget_harm` (healthy-kill-equivalents, dimensionless),
  `swarm_therapeutic_index` (dimensionless), `swarm_cap_entries` (count), `immune_captured` (count),
  `exited` (count), `jams` (count). Internally: `s` metres, `r` dimensionless fraction of the LOCAL
  radius, `theta` radians, `t` seconds, stiffness Pa, velocities m/s.
- **Math / physics**: continuity + Hagen-Poiseuille occluded flow, a parabolic velocity profile with a
  cosine pulsatility, a first-order relaxation model for radial migration, a calibrated back-EMF
  phase-lag sensing model, and one interstitial kill episode per capillary exit. Detailed per block below.
- **Citation status**: mixed, see per-block entries. The function as a whole is a phenomenological
  transport model, correctly described as such in the module docstring at lines 1 to 22.
- **Correctness**: one 540-line function with no unit tests, no early returns, and ~14 dead locals.
  Specific defects listed per block.
- **Called by**: `README.md`, `blender_demo/scripts/run_live_demo.sh`, `blender_demo/README.md`,
  the CLAUDE.md sanity command, `tools/audit_reachability.py`. It is the entry point.
- **VERDICT**: KEEP (it is the product) with the FIXes listed below.

### Function-local imports (lines 1028 to 1037)
- **Purpose**: Pull in the tumour grid, constants, forces and traffic manager.
- **Signature**: N-A.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: `tissue_stiffness`, `is_in_tumor`, `cell_at_position`, `CELL_SPACING`, `BOT_R`,
  `E_DLC`, `F_GRAD_0`, `hertzian_contact_stress`, `dlc_amplified_stress` are imported and **never used**
  inside `run_swarm_fast` (verified by grep over lines 1027 to 1570). Only `VoxelTumorGrid`,
  `TumorConfig`, `EVIDENCE_THRESHOLD`, `V_PROP_WALL_FULL`, `ZWITTER_EVASION`, `load_centerline_from_csv`
  and `SwarmTrafficManager` are used. The dead force imports are actively misleading: a reader sees
  Hertzian contact imported and assumes the production kill path uses Hertzian mechanics. It does not,
  the kill path is `interstitial.py`'s membrane-tension model. Also the docstring at 1030 sits AFTER the
  first import so it is not the function docstring.
- **Called by**: N-A.
- **VERDICT**: FIX (mark the 9 unused imports as dead in a comment, or delete-by-marking per the
  no-deletion rule; move the docstring above the imports).

### `tumor_3d_center = [0.007982, -0.059003, 0.009018]` (line 1042)
- **Purpose**: World-space centre of the tumour, taken from the Blender `TumorCell_0000` object.
- **Signature**: 3 floats, metres, Blender world frame.
- **Math / physics**: N-A, a measured position.
- **Citation status**: CITED-BUT-UNVERIFIED. The comment names the source object but there is no export
  script or checksum in the repo tying these three numbers to that mesh, so I could not verify them.
- **Correctness**: measured min distance from the centerline to this point is 10.014 mm at s = 53.688 mm,
  which matches the comment at line 1067. No error found.
- **Called by**: `_tc`, `voxel_grid`, `_is_tumor_cap_3d`, the interstitial sampling.
- **VERDICT**: CITE (record the provenance as an exported value with the mesh hash).

### `_tumor_s_3d` and `tumor = TumorConfig(...)` (lines 1049 to 1054)
- **Purpose**: Project the 3D tumour centre onto the centerline to get the arc-length at which bots pass
  closest to the tumour, and build the stiffness model around it.
- **Signature**: centerline points -> `_tumor_s_3d` in metres (measured 0.053688 m).
- **Math / physics**: `argmin_i ||p_i - c||`, nearest-point projection. Standard and correct.
- **Citation status**: N-A (geometry).
- **Correctness**: correct as written, but **`config.tumor_s_absolute` is silently ignored**. The CLAUDE.md
  sanity command passes `tumor_s_absolute=0.050` and it has no effect at all. A config knob that looks
  live but is inert is a trap for anyone doing a sensitivity sweep. `TumorConfig.center_r_offset` is not
  set, so `tissue_stiffness`'s 3D branch is never used here (only the 1D `s` model is).
- **Called by**: `stiff_table`, all EMF sensing.
- **VERDICT**: FIX (make `tumor_s_absolute` either authoritative, derived-and-asserted, or explicitly
  marked DEAD in `SimConfig`).

### `cap_s` (line 1056), 44 hardcoded arc-lengths
- **Purpose**: Arc-length positions of the 44 arteriole mouths (fenestrations) that bots can enter.
- **Signature**: 44 floats, metres along the centerline. 13 DISTINCT values, stacked 2 and 4 deep.
- **Math / physics**: N-A, geometry input.
- **Citation status**: **UNCITED**. There is no comment saying where these 44 numbers came from, and no
  script in the repo regenerates them. I checked them against `arteriole_mouths_blender.csv`: each
  `cap_s` value maps to a real mouth within 0.65 mm, so they are plausibly derived from that file, but
  the derivation is not recorded.
- **Correctness**: two problems, both material.
  1. **The two arterioles closest to the tumour are missing.** The mouths file contains mouths at
     s = 50.97 mm (3D distance to tumour centre 4.71 mm) and s = 53.08 mm (distance **1.86 mm**, i.e.
     well inside the 6 mm tumour). Neither has an entry in `cap_s`. The tumour-side entries that DO exist
     are at 47.0 mm (11.68 mm away), 51.7 mm (8.83 mm) and 55.7 mm (9.07 mm). The code therefore routes
     every bot through the arterioles that are furthest from the tumour and omits the two that actually
     penetrate it. This is the single largest cause of the 83.4%-empty defect.
  2. It contradicts the project's own physics rule. CLAUDE.md states "8 tumor gates: 47.84, 50.97, 53.08,
     53.69, 66.07, 69.63, 72.52, 76.83 mm". The code's tumour gates are at 47.0, 51.7 and 55.7 mm, and
     the code classifies 66.07 mm (16.16 mm away) and 72.52 mm (26.40 mm away) as HEALTHY. The count 8
     matches by coincidence (2 + 4 + 2 stacked); the positions do not.
- **Called by**: `cap_positions_3d`, `cap_tumor`, `radii_44`, the entry loop, the PPO `dist_to_cap` state.
- **VERDICT**: FIX (regenerate `cap_s` from `arteriole_mouths_blender.csv` with a committed script,
  include the 50.97 and 53.08 mm mouths, and reconcile CLAUDE.md's gate list with the code).

### `cap_positions_3d` (line 1057)
- **Purpose**: 3D positions of the capillary mouths, used to give `VoxelTumorGrid` its angiotropic
  cancer-clustering boost.
- **Signature**: `to_3d(cs, 1.5e-3, 0.0, centerline)` -> 44 x 3 metres.
- **Math / physics**: cylindrical to Cartesian via parallel transport (`artery.to_3d`).
- **Citation status**: N-A.
- **Correctness**: **wrong positions, and the downstream effect is a no-op.** The real mouth coordinates
  are available in `arteriole_mouths_blender.csv` and are used a few lines later for classification, but
  here the mouths are synthesised as "1.5 mm from the centerline at theta = 0". Measured distances of
  these synthetic points to the tumour centre are 8.89 to 130.5 mm. `VoxelTumorGrid._populate` boosts
  cancer density 4x only within 20 um of a cap position, while the voxel size is 183 um, so essentially
  no voxel centre can fall inside a 20 um ball. The printed line "Angiotropism: 4x boost within 20um from
  44 vessel termini" is therefore very likely reporting a boost that touches zero or near-zero voxels.
  I did not instrument `_populate` to count the boosted voxels, so treat "near-zero" as inference from
  the 183 um vs 20 um scale ratio, not as a measurement.
- **Called by**: `VoxelTumorGrid.__init__`.
- **VERDICT**: FIX (pass the real mouth coordinates from the CSV; also make the 20 um boost radius at
  least one voxel or the boost is meaningless).

### `voxel_grid = VoxelTumorGrid(..., radius=0.006, ...)` (line 1059)
- **Purpose**: The shared, depletable tumour cell population.
- **Signature**: centre (m), radius 0.006 m, cap positions (m), seed -> 120^3 x 7 int32 grid, 48.4 MB.
- **Math / physics**: cell counts per voxel from `CELLS_PER_M3 = 2.5e15` and zone fractions. Measured
  totals this run: 26.29e9 cells, 1.304e9 cancer, 20.46e9 healthy.
- **Citation status**: CITED-BUT-UNVERIFIED for the density (`Freitas 1999` is named in `tumor.py`, but
  the constant carries the comment "increased for ~1B cancer target", which is calibration to a desired
  answer, not a citation). The 6 mm radius matches `constants.TUMOR_RADIUS` (cited as a 1.2 cm sarcoma).
- **Correctness**: `radius=0.006` is hardcoded here instead of using `constants.TUMOR_RADIUS`, so the two
  can drift apart silently. The activation shell inside `activate_cells` is `radius * 1.5 = 9 mm`, which
  is the number that collides with `_TUMOR_BUFFER = 12 mm` below.
- **Called by**: the interstitial block (1482, 1484, 1500, 1501).
- **VERDICT**: FIX (use `TUMOR_RADIUS`; CITE the 2.5e15 cells/m^3 honestly as calibrated, not as Freitas).

### `stiff_table` / `s_table` (lines 1070 to 1075)
- **Purpose**: Lookup table of ECM stiffness against arc-length, the only tumour signal the controller
  can sense.
- **Signature**: `s_table` 10000 points over [0, artery_len] m; `stiff_table` in Pa, 5000 Pa healthy to
  12000 Pa core.
- **Math / physics**: logistic sigmoid, `E(s) = E_h + (E_c - E_h) / (1 + exp(5 * (|s - s_0| - R)/0.001))`,
  applied only where `|s - s_0| <= 1.5R`. This is the same functional form as `tumor.tissue_stiffness`
  (tumor.py lines 93 to 101), so the two engines agree. The 1 mm transition width and the factor 5 in the
  exponent are shape parameters with no source.
- **Citation status**: UNCITED for the sigmoid shape (5 and 0.001). CITED for the endpoints
  (`HEALTHY_STIFFNESS` Discher 2005, `TUMOR_STIFFNESS` 12 kPa mid-range sarcoma, both in constants.py,
  the sarcoma value explicitly flagged there as having no sarcoma-specific measurement).
- **Correctness**: the physical justification in the comment (peri-tumoral ECM fibrosis stiffening the
  artery wall 10 mm away from the tumour, Paszek 2005) is an assertion, not a derivation. Paszek 2005
  measures mammary ECM stiffness, not stiffness transmitted 10 mm through tissue to an arterial wall.
  This matters because this table is the ONLY thing that distinguishes tumour from healthy for the
  controller. If the wall does not actually stiffen at 10 mm standoff, the whole sensing channel is
  fictional.
- **Called by**: the EMF block (1280), the control block (1297).
- **VERDICT**: CITE (a source for stiffness transmitted at 10 mm standoff, or an explicit statement in the
  paper that this is an assumed sensing model).

### `rad_table`, `_R_eff4`, `Q_occ` (lines 1081 to 1089)
- **Purpose**: Local vessel radius against arc-length, and the fixed occluded volumetric flow rate.
- **Signature**: `rad_table` m (measured 0.368 mm to 1.837 mm, mean 1.332 mm); `_R_eff4` m^4;
  `Q_occ` m^3/s.
- **Math / physics**: resistance-weighted effective radius `R_eff^4 = L / integral(ds / r(s)^4)`
  (series Hagen-Poiseuille resistances, correct), then `Q = dP * pi * R_eff^4 / (8 * eta * L)`
  (Hagen-Poiseuille, correct standard form). Verified numerically: `R_eff = 1.2524 mm` (matches
  `constants.ARTERY_RADIUS_EFF = 1.252e-3`), `Q = 1.4694e-8 m^3/s = 14.7 uL/s`, mean velocity at
  `R_eff` = 2.98 mm/s (the comment says 3.07 mm/s; the 3% difference is because the comment used
  `artery_len = 0.242` from constants while the loaded centerline is 0.2505 m long).
- **Citation status**: **UNCITED for dP = 13.33 Pa** (= 0.1 mmHg). This single number sets every velocity,
  every transit time, and therefore how many fenestrations each bot reaches before being flushed. There
  is no source, no derivation, and no statement of what balloon or catheter produces it. `eta = 0.0035`
  is hardcoded rather than using `constants.VISC_0` (same value, but duplicated).
  Hagen-Poiseuille itself assumes steady, fully developed, Newtonian, rigid, straight flow; the vessel
  here is curved, tapering, pulsatile and the fluid is Casson. Using it for a bulk Q is defensible but
  should be stated as an approximation.
- **Correctness**: no arithmetic error found. Note `artery_len` is taken from the CSV (0.2505 m) while
  `constants.ARTERY_LENGTH = 0.242` and the PPO state normaliser also uses 0.242 (line 1306). Three
  different lengths for one artery.
- **Called by**: `v_avg` (1325), `_vmean` (1304).
- **VERDICT**: CITE (dP = 13.33 Pa needs a source or a derivation; unify the artery length).

### `_TUMOR_BUFFER = 0.012` and `_mouth_s_to_d` (lines 1102 to 1116)
- **Purpose**: Classify each capillary as tumour-feeding or healthy from real 3D mouth geometry.
- **Signature**: `_TUMOR_BUFFER` metres; `_mouth_s_to_d` maps centerline arc-length (m) to the 3D distance
  from that mouth to the tumour centre (m). Measured: 20 distinct mouth arc-lengths from 51 CSV rows.
- **Math / physics**: nearest-centerline-point projection plus Euclidean distance. Correct.
- **Citation status**: CITED-BUT-UNVERIFIED. "6 mm tumour radius + 6 mm peri-tumoral angiogenic zone
  (Jain 1994)" is named. Jain 1994 (Scientific American, tumour vascular normalisation) is a plausible
  source for the existence of a peri-tumoral angiogenic rim but I did not verify that it supports a 6 mm
  rim in a 1.2 cm sarcoma. The number is doing real work: it decides which capillaries are "tumour".
- **Correctness**: the fatal issue is the **mismatch between this 12 mm classification buffer and the 9 mm
  activation shell inside `VoxelTumorGrid.activate_cells`** (`dist > radius * 1.5` returns an empty list).
  Caps are labelled tumour-feeding out to 12 mm, but the tumour grid refuses to return any cells beyond
  9 mm. Everything in the 9 to 12 mm band is classified as tumour and then silently served by the
  hardcoded 72% fallback field in `interstitial.py`. The code comment at 1535 already says this; my
  measurement confirms it (83.4% of visits, sample distance median 10.19 mm).
  Second issue: the loop keeps only the mouth distance and **discards the mouth's 3D position**, which is
  exactly the data needed to fix the sampling defect below.
- **Called by**: `_is_tumor_cap_3d`.
- **VERDICT**: FIX (store the mouth 3D position; reconcile 12 mm against the 9 mm shell) and CITE.

### `_is_tumor_cap_3d(cs)` (line 1118)
- **Purpose**: Boolean tumour-feeding test for one capillary arc-length.
- **Signature**: `cs` (m) -> bool.
- **Math / physics**: nearest mouth by |Δs|, then distance threshold.
- **Citation status**: N-A.
- **Correctness**: `if not _mouth_s_to_d: return False` is a **silent fallback**: if
  `arteriole_mouths_blender.csv` is missing or unreadable, every capillary is classified HEALTHY, the
  run produces 0 cancer kills and near-zero selectivity, and nothing is printed to say why. Given the
  project's "no try/except/pass" rule this should be a hard failure. The nearest-by-arc-length match is
  unbounded: if a `cap_s` value had no mouth within, say, 2 mm it would still be matched to the nearest
  one anywhere in the vessel. Measured worst case in this data is 0.65 mm, so it is currently benign.
- **Called by**: line 1124.
- **VERDICT**: FIX (raise on a missing mouths file; bound the arc-length match).

### `cap_tumor` (line 1124)
- **Purpose**: The 44-element tumour/healthy mask used to decide which interstitial field a bot enters.
- **Signature**: 44 bools. Measured: 8 True (indices 0 to 7, at 47.0, 51.7 and 55.7 mm).
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: correct given `cap_s` and the buffer. **Measured behaviour: all 735 capillary entries
  in a 300 s run were into tumour caps, so ZERO healthy-capillary interstitial episodes ever occurred.**
  See the Summary for why this destroys the "selectivity comes from geometric gating" claim.
- **Called by**: line 1449.
- **VERDICT**: KEEP (the mask is right); the defect is upstream in `cap_s` and downstream in what the
  selectivity number is claimed to mean.

### `a_bot`, `cap_radii_33`, `cap_positions_33`, `radii_44`, `capacities_44` (lines 1128 to 1148)
- **Purpose**: Per-capillary occupancy capacity.
- **Signature**: `a_bot` m^2 (7.07e-12); `cap_radii_33` metres (0.20 mm to 0.87 mm);
  `capacities_44` dimensionless bot counts.
- **Math / physics**: `capacity = floor(0.10 * pi * r^2 / a_bot)`, i.e. a 10% areal packing fraction of
  bot cross-sections in the vessel cross-section. Measured range **1777 to 33639 bots per capillary**.
- **Citation status**: **UNCITED** on all three counts: the 33 radii have no source, the 10% packing
  fraction has no source, and there is no explanation of why there are 33 radii for 44 capillaries.
- **Correctness**: three problems.
  1. The mapping from 33 radii to 44 caps (`idx % len(radii_list)`) is arbitrary. When `cap_s` has 4
     entries at 51.7 mm and `cap_positions_33` has 3, the fourth wraps around and reuses the first radius.
     No physical basis.
  2. These are not capillary radii. 0.20 to 0.87 mm is the arteriole/small-artery range; true capillaries
     are 3 to 8 um in radius. `traffic.py`'s own docstring says "capillaries are 6-15um wide". The word
     "capillary" in this engine means "arteriole mouth", and the capacity model inherits the arteriole
     radius, which is why capacities come out in the thousands.
  3. Consequence: **the traffic manager never binds.** Measured `jams=0` at n=300, and with capacities of
     1777 to 33639 it will not bind at n=20000 either for most caps. The only bot-to-bot interaction in
     the production engine is therefore inert at every N used in the benchmarks.
- **Called by**: `SwarmTrafficManager`, the entry loop.
- **VERDICT**: CITE (radii source, packing fraction) and FIX (document that the traffic constraint is
  inactive at benchmark N, or make the capacity reflect the real capillary bore).

### State arrays and `cap_visited` / `_inv` (lines 1152 to 1177)
- **Purpose**: Per-bot state; the one-visit-per-fenestration ledger; the invariant counters.
- **Signature**: `s` m (init uniform 3 to 7 mm), `active/in_cap/immune_caught` bool, `cap_prog` m,
  `c_kills/h_kills/cap_entries` counts, `ot_harm` healthy-kill-equivalents, `coating` fraction,
  `evidence` in [0,1], `cap_visited` n x 44 bool.
- **Math / physics**: N-A.
- **Citation status**: UNCITED for the injection window (3 to 7 mm). The comment says the microcatheter
  tip is at 5 mm; no source for the placement, and it is not a `SimConfig` field.
- **Correctness**: **`_inv["reentries"]` is initialised to 0, printed at line 1526, and tested at line
  1530, but it is NEVER INCREMENTED anywhere in the file** (verified by grep: only lines 1172, 1526, 1530,
  1531). So the run prints "re-entries into a spent fenestration=0" unconditionally, and the
  "INVARIANT VIOLATED" branch at 1531 is unreachable. That is worse than having no invariant: it prints a
  guarantee that is true by construction rather than by measurement, in a report whose stated purpose is
  "the numbers must be checkable, not trusted". Anyone reading the output would reasonably conclude the
  re-entry bug was verified absent. It was not verified, it was asserted.
- **Called by**: throughout.
- **VERDICT**: FIX (either increment `reentries` where a spent cap is rejected at line 1379, or delete the
  counter; do not print an unmeasured invariant).

### `R_ART = 1.25e-3`, `r`, `theta` (lines 1184 to 1186)
- **Purpose**: Radial state. `r` is a fraction of the LOCAL radius, `theta` is the azimuth.
- **Signature**: `R_ART` m; `r` dimensionless in [0,1] (init uniform 0.40 to 0.70); `theta` rad.
- **Math / physics**: N-A here.
- **Citation status**: UNCITED for the 0.40 to 0.70 injection band (a modelling choice: "mid-stream so
  control is required"). This choice directly determines the headline claim that `use_ai=False` gives 0
  kills, so it is load-bearing and needs to be declared as an assumption in the paper.
- **Correctness**: `R_ART` is assigned and **never used** (grep over 1027 to 1570 finds only the
  assignment). `theta` is initialised and **never updated**: bots do not rotate about the axis, so the
  azimuth at which a bot exits into the tissue is a frozen random draw made at injection. Since the
  interstitial sample point is `to_3d(s, 1.5e-3, theta)`, this frozen azimuth is what decides whether a
  given bot finds real tumour cells or the synthetic fallback (measured spread 8.52 to 12.25 mm around
  the ~10.2 mm median, i.e. the theta offset is the whole variance).
- **Called by**: `at_wall` (1359), `to_3d` (1475), the streamer (1515).
- **VERDICT**: QUARANTINE `R_ART` (mark dead); FIX `theta` (either evolve it or state that azimuth is
  frozen and why); CITE the injection band as a stated assumption.

### `mac_s`, `kill_s` (lines 1189 to 1190)
- **Purpose**: 50 macrophage arc-length positions and the list of kill sites for DAMP chemotaxis.
- **Signature**: `mac_s` 50 floats m, uniform over the artery; `kill_s` growing list of m.
- **Math / physics**: N-A here.
- **Citation status**: **UNCITED**: why 50 macrophages, and why uniformly distributed along a 25 cm artery
  (that is one macrophage per 5 mm of lumen). No source, no density derivation.
- **Correctness**: `kill_s` grows without bound (one entry per kill, 1809 entries in the 300 s run) and is
  used in an O(50 x len(kill_s)) matrix every timestep once the immune module is active.
- **Called by**: the immune block.
- **VERDICT**: CITE.

### `speed_var` (line 1193)
- **Purpose**: Intended per-bot 5% speed heterogeneity.
- **Signature**: n floats, dimensionless multiplier.
- **Math / physics**: N-A.
- **Citation status**: UNCITED (the 5% sigma has no source), and moot.
- **Correctness**: **computed and never used** (grep). Consequence: every bot has an identical velocity
  law, identical radial dynamics (same `rf_eq`, same `TAU_R`, no noise term) and identical entry logic.
  The only dispersion in the entire swarm is the 4 mm spread of initial `s` acting through `R_local(s)`.
  This is visible in the measured output: 296 of 300 bots entered a capillary within the SAME reporting
  window, and kills arrive in three discrete batches (721 at t=72 s, 668 more at t=114 s, 420 more at
  t=165 s). The "swarm" is effectively one trajectory replicated 300 times, so error bars over bots are
  meaningless and the statistics of the benchmark are far narrower than a real bolus would give.
- **Called by**: nothing.
- **VERDICT**: FIX (either apply it to `v_prop`/`v_fluid` or mark it dead and state in the paper that the
  swarm is deterministic and mono-disperse).

### `base_speed`, `immune_onset`, `cap_opening`, `parent_r`, `flow_frac_base` (lines 1195 to 1202)
- **Purpose**: Baseline propulsion speed, immune activation time, and a Murray's-law flow split.
- **Signature**: `base_speed` m/s (95.4e-6); `immune_onset` s (300.0); `cap_opening` 75e-6 m;
  `parent_r` 1.25e-3 m; `flow_frac_base` dimensionless.
- **Math / physics**: `flow_frac_base = (r_cap / r_parent)^3` is Murray's law for the flow split between a
  daughter and parent vessel. Correct form.
- **Citation status**: `base_speed` is CITED and derived (`V_PROP_WALL_FULL` from RFT, Lighthill 1976 /
  Rodenborn 2013, with the 2.5x wall enhancement from Lauga and Powers 2009 stated in constants.py).
  `cap_opening = 75e-6` is **UNCITED**. `immune_onset = 300.0` is CITED-BUT-UNVERIFIED ("monolith line
  196" is not a literature citation).
- **Correctness**: `flow_frac_base` is **computed and never used** (it even carries a TODO). So
  `cap_opening` and `parent_r` are dead too. Separately, the comment at 1197 to 1199 claims "For a
  max_time=300s benchmark, immune NEVER activates (t > 300.0 is never true)". **That is false.** I
  measured the accumulation: after 150000 steps of 2e-3, `t = 300.00000000070435`, so `t > immune_onset`
  IS true on the final step and the immune block executes once. The effect on the 300 s reference numbers
  is small (measured 0 captures at n=300) but the claim in the comment is wrong and the branch is
  floating-point-dependent, which is a reproducibility hazard.
- **Called by**: `v_prop` (1343), the immune gate (1406).
- **VERDICT**: QUARANTINE `flow_frac_base` / `cap_opening` / `parent_r` (mark dead); FIX the comment and
  compare with `>=`/tolerance or use a step index.

### Controller constants: `_PHASE_MIN`, `_PHASE_MAX`, `TAU_R`, `TAU_EV`, `EMF_NOISE`, `_ctrl_every` (lines 1208 to 1224)
- **Purpose**: The realistic global-coil control model and its sensing calibration.
- **Signature**: phases rad; `TAU_R` s; `TAU_EV` s; `EMF_NOISE` rad; `_ctrl_every` steps.
- **Math / physics**:
  - `phase_lag(E) = arcsin(E * k / tau_mag)` with `k = 0.5 * tau_mag / 7750`, so `phase = arcsin(E/15500)`.
    `_PHASE_MIN = arcsin(4250/15500) = 0.2778 rad = 15.9 deg`, `_PHASE_MAX = arcsin(7750/15500) = 0.5236
    rad = 30 deg`. Verified.
  - `TAU_EV = 3.08 s` is stated to reproduce the training EMA of 0.85 per 0.5 s. Verified:
    `-0.5 / ln(0.85) = 3.0757 s`. Correct.
  - `_ctrl_every = max(1, int(0.5/dt))` gives 2 Hz control, matching `DT_CTRL = 0.5` in
    `training/train_ppo_v3_real.py`. Correct.
- **Citation status**: **UNCITED, and worse than uncited for the sensing model.** `emf_environment.py`
  says the torque coupling is "Calibrated so phase lag spans 15.9 deg (healthy) to 30 deg (tumor)". The
  coupling constant works out to 3.84e-18 m^3, a fitted volume with no independent measurement. So the
  claim "the bot can tell tumour from healthy by back-EMF phase" is true by construction: the coupling
  was chosen to make the two tissues 14 degrees apart. Fischer and Ghosh 2011 is cited in that module for
  the phase-lag concept but not for this coupling value. Additionally the map
  `E_wall = 2000 + 0.5 * max(E_tissue - 500, 0)` (used at 1218, 1219, 1283, 1297) is an affine fudge with
  no source, repeated four times as a literal.
  `TAU_R = 2.0 s` and `EMF_NOISE = 0.05 rad` are UNCITED (they match the training environment, which is
  self-consistency, not validation).
- **Correctness**: no coding error found. The scientific problem is circularity of the sensing calibration
  and the fact that a 2.9 degree noise floor against a 14 degree signal is an assumption, not a
  measurement of a real coil.
- **Called by**: the EMF block and the control block.
- **VERDICT**: CITE (this is the weakest scientific link in the whole engine: the discrimination signal is
  calibrated to discriminate).

### Streaming hook (lines 1226 to 1235) and trajectory file (lines 1240 to 1244)
- **Purpose**: Optional live ZeroMQ position stream for the Blender demo; optional CSV trajectory dump.
- **Signature**: `config.stream_port` int or None; `stream_every` steps; CSV columns
  `t_s, bot_id, s_m, in_cap, kills`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: correctly gated, inert when `stream_port` is None, so the locked benchmark is
  unaffected. The trajectory writer at 1264 to 1270 is a per-bot Python loop every 100 steps; at
  `n_swarm=20000` and 150000 steps that is 30 million `writerow` calls. `SimConfig.save_trajectory`
  defaults to True, so anyone who forgets to pass `save_trajectory=False` (the CLAUDE.md command does
  pass it) pays that cost and overwrites `swarm_trajectory_final.csv` in the working directory.
- **Called by**: `blender_demo/scripts/*`, `stream_receiver.py`, `sim_dashboard.py`.
- **VERDICT**: KEEP (streaming); FIX (default `save_trajectory` to False, or write into `output_dir`).

### Main loop and diagnostics (lines 1246 to 1270)
- **Purpose**: Time integration and progress reporting.
- **Signature**: `steps = int(max_time/dt)` steps of `dt` seconds.
- **Math / physics**: explicit Euler at fixed `dt = 2e-3 s`.
- **Citation status**: `DT` is CITED-BUT-UNVERIFIED in constants.py ("verified by convergence test"), and
  I did not find the convergence test output in this scope.
- **Correctness**: `t += dt` accumulates float error (measured 7e-10 s over 150000 steps), which is what
  makes the immune branch fire. `int(30.0/dt)` at line 1255 would divide by zero for `dt = 0`; not a
  realistic input. `abs(t - 150.0) < dt/2` at 1260 is a fragile float equality test for a print.
- **Called by**: N-A.
- **VERDICT**: KEEP with the immune-branch FIX noted above.

### Artery block: local lookup and evidence integration (lines 1272 to 1289)
- **Purpose**: Per-bot local stiffness/radius, and the per-bot denoised tumour belief.
- **Signature**: `s_idx` index; `stiffs` Pa; `R_local` m; `phase_norm_bot` in [0,1]; `evidence` in [0,1].
- **Math / physics**: `evidence += (phase_norm - evidence) * dt/TAU_EV`, an exponential leaky integrator
  (first-order low-pass). Correct discretisation for `dt << TAU_EV` (2e-3 vs 3.08 s).
- **Citation status**: see the controller-constant entry.
- **Correctness**: two things.
  1. `s_idx = clip(s/artery_len * 9999)` maps to the stiffness/radius tables. Correct.
  2. **The per-bot evidence uses the NOISELESS phase** (`phase_norm_bot` from the true local stiffness),
     whereas the training environment integrated the NOISY measured phase. The mean of this noiseless
     belief is then fed to the policy as state feature 3. So at deployment the policy receives a cleaner
     signal than it ever saw in training. That is optimistic in the direction that flatters the result.
  3. `evidence` is otherwise unused: it is NOT an entry gate (correctly, per the design note at 1354),
     it only feeds the policy and the diagnostic print at 1257 which compares it to
     `EVIDENCE_THRESHOLD = 0.35`, a threshold that nothing in this engine applies.
- **Called by**: the control block.
- **VERDICT**: FIX (feed the policy the same noisy quantity it trained on, or state the mismatch).

### Control block: 9D state and PPO action (lines 1295 to 1320)
- **Purpose**: 2 Hz global coil command from aggregate back-EMF.
- **Signature**: 9 floats each clipped to [0,1] -> action in {0 MAINTAIN, 1 PUSH_WALL, 2 SPEED_UP} ->
  `(_swarm_gradient, _swarm_frequency)` in {(0.5,25),(1.0,25),(0.2,35)} and
  `base_speed = V_PROP_WALL_FULL * f/25`.
- **Math / physics**: `v_prop ∝ f` is correct for a synchronous helical swimmer below step-out
  (`V = (B/A) * omega`), and constants.py argues 25 Hz is 20% of the 124.8 Hz step-out, so 35 Hz is still
  synchronous. Consistent.
- **Citation status**: the action-to-gradient mapping is UNCITED (it matches the training environment).
- **Correctness**: three train/deploy mismatches, all verified against
  `training/train_ppo_v3_real.py` lines 150 to 235:
  1. **Feature 6 (`v_norm`) is computed differently.** Training used `v_total / 5e-3` where
     `v_total = v_fluid + v_prop` is the bot's ACTUAL velocity. Deployment uses `2 * v_mean / 5e-3`,
     which is the parabolic PEAK velocity, ignoring the bot's radial position entirely. At the typical
     `rf = 0.75` the training value is `0.875 * v_avg` and the deployment value is `2 * v_avg`, a factor
     of 2.3. The policy is being fed an out-of-distribution input on this channel.
  2. **Feature 0 normaliser is 0.242 m hardcoded**, while the loaded centerline is 0.2505 m. Matches
     training, does not match the geometry, and saturates for the last 8 mm of vessel.
  3. Training enforced one visit per SITE (`visited` is a set of arc-lengths, 13 sites) and teleported the
     bot to `s = cs + 0.004` after a visit. Deployment allows one visit per CAP INDEX (44 of them, up to 4
     per site) and does not move the bot at all. So deployment gives each bot up to 4x more interstitial
     episodes per site than the policy was trained under, and the bot lingers at the site.
  Also: the whole block is inside `if n_art > 0`, so while every bot is inside a capillary the controller
  stops updating and `_swarm_gradient` freezes at its last value. Measured, this is a large fraction of
  the run (bots are in a capillary for 44 s at a time).
- **Called by**: `ppo_integration.v3real_action`.
- **VERDICT**: FIX (align feature 6 and the visit rule with training, or retrain against the deployed
  state; the current policy is being evaluated off-distribution).

### Flow block: `v_avg`, pulsatility, `v_fluid`, `eta_local` (lines 1322 to 1336)
- **Purpose**: Local blood velocity at the bot.
- **Signature**: `v_avg` m/s; `pulsatility` dimensionless; `v_fluid` m/s; `eta_local` Pa s.
- **Math / physics**:
  - Continuity: `v_avg(s) = Q / (pi r(s)^2)`. Correct.
  - Poiseuille profile in fractional radius: `v = 2 * v_avg * (1 - rf^2)`, correct standard form,
    no-slip at `rf = 1`.
  - Pulsatility: `1 + 0.3 * cos(2 pi * 1.2 * t)`. Womersley number here is
    `alpha = R sqrt(omega rho / eta) = 1.25e-3 * sqrt(7.54 * 1060 / 0.0035) = 1.9`, so a quasi-steady
    parabolic profile is a defensible approximation and the comment's "low-alpha" claim checks out. But
    the amplitude 0.3 and frequency 1.2 Hz are written as bare literals when `constants.PULSE_AMP = 0.30`
    and `constants.HEART_RATE_HZ = 1.2` exist. Note also `constants.SYSTOLIC_RATIO = 1.6` implies an
    amplitude of 0.6, so the project holds two inconsistent pulsatility amplitudes.
  - Cell-free layer: `eta = 1.2 mPa s if (1-rf)*R_local < 5 um else 3.5 mPa s`.
- **Citation status**: Poiseuille and continuity are standard and correctly used (N-A / CITED by form).
  `PULSE_AMP = 0.30` is UNCITED in constants.py. The 5 um CFL threshold and the 1.2 mPa s plasma
  viscosity are UNCITED here (plasma viscosity 1.2 mPa s is a standard value but no source is given at
  the use site).
- **Correctness**: **the entire cell-free-layer branch is unreachable.** `r` relaxes toward
  `rf_eq = 0.55 + 0.40 * gradient`, whose maximum over the three actions is 0.95, and `r` is initialised
  at most 0.70, so `r <= 0.95` always. Then `dist_to_wall = (1 - r) * R_local >= 0.05 * 0.368 mm =
  18.4 um`, always greater than 5 um. So `eta_local` is 0.0035 for every bot at every step, forever. The
  Fahraeus-Lindqvist / CFL modelling in this engine is decorative.
- **Called by**: `v_prop`, `s` update.
- **VERDICT**: FIX (mark the CFL branch as unreachable and either remove the claim from the paper or make
  `rf_eq` able to reach the wall); CITE the pulsatility amplitude.

### Axial update: `v_prop` and `s +=` (lines 1338 to 1344)
- **Purpose**: Move the bot downstream.
- **Signature**: `v_prop` m/s; `s` m.
- **Math / physics**: `v_prop = base_speed * (eta_ref / eta_local)`, then `s += (v_fluid + v_prop) * dt`.
  Superposition of Stokes-flow advection and self-propulsion is legitimate (Stokes linearity).
- **Citation status**: `base_speed` CITED via RFT. The `1/eta` scaling is UNCITED and **wrong physics**.
- **Correctness**: **the viscosity scaling of propulsion is a physics error.** For a synchronous helical
  swimmer in RFT, `V = (B/A) * omega`, and both `A` and `B` are linear in `eta` (see constants.py lines
  85 to 92, where `_C_T` and `_C_N` both carry the factor 3.5e-3). The ratio `B/A` is therefore
  viscosity-independent, so a helix rotating at a fixed 25 Hz swims at the SAME speed in plasma as in
  whole blood. Only a torque-limited (post-step-out) swimmer speeds up in a thinner fluid, and this
  project explicitly claims to be at 20% of step-out. Scaling `v_prop` by `3.5/1.2` would inflate
  propulsion 2.9x with no justification. It happens to be harmless today ONLY because the CFL branch above
  is unreachable, so the factor is always exactly 1.0. It must not be allowed to become reachable without
  being corrected first.
  Second: `v_prop` is always added in the +s direction regardless of the coil command or the bot's
  orientation, and never opposes flow. That is consistent with the project rule "Bot moves WITH flow,
  never upstream", so it is intentional, but it means the coil's frequency action can only ever help.
- **Called by**: N-A.
- **VERDICT**: FIX (remove the `1/eta` factor and mark why; it is a latent 2.9x error).

### Radial update: `rf_eq` and relaxation (lines 1346 to 1352)
- **Purpose**: The coil's only real lever, migrating bots to the wall.
- **Signature**: `rf_eq` dimensionless; `r` dimensionless, clipped to [0,1].
- **Math / physics**: `rf_eq = 0.55 + 0.40 * gradient`; `dr/dt = (rf_eq - r)/TAU_R`, forward Euler. The
  training file calls this "a reduced-order Segre-Silberberg balance" (outward magnetic gradient force
  against inward shear-induced lift).
- **Citation status**: **UNCITED**. Neither 0.55, nor 0.40, nor `TAU_R = 2.0 s` is derived from a force
  balance anywhere in the repo. A genuine Segre-Silberberg / magnetophoresis balance would produce these
  from `F_GRAD`, the lift coefficient, the Stokes drag `6 pi eta a` and the local shear rate. Segre and
  Silberberg 1962 is not cited even by name in this file. This is the mechanism that makes the AI
  "necessary", so it is a headline claim resting on three unsourced numbers.
- **Correctness**: no coding error. Deterministic and identical for every bot: no Brownian term, no
  shear-gradient dispersion, no margination. The audit note in MEMORY.md ("margination was absent") is
  still true here.
- **Called by**: `at_wall`.
- **VERDICT**: CITE (derive `rf_eq` and `TAU_R` from an explicit force balance with Wolfram, per the
  project's own rule).

### Capillary entry loop (lines 1354 to 1393)
- **Purpose**: Decide which bots enter which fenestration. This is the fenestration re-entry fix.
- **Signature**: reads `r`, `s`, `cap_visited`, `traffic` -> sets `in_cap`, `cap_entries`, `cap_visited`,
  `_inv`.
- **Math / physics**: geometric proximity, `|s - cap_s| <= 2 mm`, and wall proximity `rf > 0.90`.
- **Citation status**: **UNCITED** for the 2 mm capture window and the 0.90 wall threshold. The training
  environment used 3 mm, so deployment and training also disagree here. A 2 mm axial capture radius for a
  75 um fenestration is a very large number that needs justification: it is the axial distance over which
  a wall-hugging bot is assumed to be entrained into a side branch.
- **Correctness**:
  1. **The one-visit-per-fenestration fix is correctly implemented but is NOT the whole re-entry story.**
     `cand = cand[~cap_visited[i, cand]]` is applied before the capacity filter, so a capacity-blocked bot
     does not burn its visit. `cap_visited[i, nearest] = True` is set only on a successful
     `request_entry`. That part is right. What remains: a bot that finishes an interstitial episode is put
     back into the ARTERIAL LUMEN at the same `s` (it never moved, since `s` is only updated for `art`
     bots). Physically a bot that has crossed a fenestration into the perivascular space cannot rejoin the
     arterial blood. So each bot still performs multiple interstitial episodes (measured 735 entries for
     300 bots = 2.45 per bot, in discrete batches at the SAME site: 296, then 271, then 168). The
     inflation is bounded now instead of unbounded, but the model still resurrects bots from tissue back
     into the bloodstream.
  2. **The tie-break fix did not achieve its stated goal.** The comment at 1368 to 1371 says the argmin
     tie-break made "31 of the 44 capillaries structurally unreachable and only 2 of the 8 tumor gates
     ever visited". Measured after the fix: `distinct caps used = 5/44` at 120 s AND at 300 s. 39 of 44
     capillaries are still never entered, because the bots are flushed out of the artery (all 300 gone by
     t=225 s) before reaching the distal sites, and because `free[0]` picks the lowest index among tied
     candidates, which is a deterministic ordering bias with no physical basis.
  3. **`temp_occ` double counts.** `traffic.request_entry` already increments `cap_occupants[nearest]`,
     and the loop then also does `temp_occ[nearest] += 1`. The capacity test is
     `cap_occupants + temp_occ < capacity`, so after k entries into cap c within one step the test reads
     `occ0 + 2k < capacity`. Within a single step only half the free capacity is admitted. It converges to
     the right occupancy over many steps, so it throttles rather than corrupts, and with the measured
     capacities (1777 to 33639) it never binds anyway.
  4. **Jams are double counted**: the loop increments `traffic.total_jams` at 1384 and
     `request_entry` increments it again for the same condition.
  5. Structural limitation: `cand` is restricted to caps at the MINIMUM distance. If all caps at the
     nearest site are spent, the bot skips this step entirely and does not consider the second-nearest
     site even when it is inside the 2 mm window (relevant for the 149.0 / 149.6 mm pair, 0.6 mm apart).
- **Called by**: N-A.
- **VERDICT**: FIX (stop returning tissue-resident bots to the lumen, or justify it explicitly; remove the
  `temp_occ` double count; make the tie-break random or geometric; count the jam once) and CITE the 2 mm
  and 0.90 thresholds.

### Coating decay (line 1396)
- **Purpose**: Zwitterionic stealth coating degradation.
- **Signature**: `coating` fraction -> fraction.
- **Math / physics**: `coating *= exp(-dt / (T_half / ln 2))`, i.e. `exp(-dt * ln2 / T_half)`. Correct
  exponential half-life form. Verified algebraically.
- **Citation status**: CITED (`ZWITTER_HALF_LIFE = 345600 s = 96 h`, Cabanach 2020 in constants.py), but
  the value 345600 is written as a bare literal here instead of importing the constant.
- **Correctness**: correct. Over a 300 s run coating decays by 0.04%, so it is effectively constant and
  the `coating^2` evasion term below is effectively `ZWITTER_EVASION` exactly.
- **Called by**: the immune block.
- **VERDICT**: FIX (import `ZWITTER_HALF_LIFE` instead of the literal); the maths is right.

### Distal exit (lines 1398 to 1401)
- **Purpose**: Remove bots that reach the end of the artery.
- **Signature**: `s >= artery_len` -> `active = False`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: correct. Note the consequence: measured, all 300 bots exit by t=225 s, so the 300 s
  benchmark spends its last 75 s with an empty artery. Anything that would happen later (immune onset at
  300 s, distal capillaries) cannot happen.
- **VERDICT**: KEEP.

### Macrophage DAMP chemotaxis (lines 1405 to 1439)
- **Purpose**: Immune clearance of bots after `immune_onset`.
- **Signature**: `mac_s` m; chemotaxis speed 0.083e-6 m/s; capture radius 10e-6 m; busy time 300 s;
  `evasion_prob` dimensionless.
- **Math / physics**: macrophages move at constant speed toward the nearest kill site
  (`mac_s += sign(Δ) * v * dt`); a bot within 10 um of a ready macrophage is captured with probability
  `1 - ZWITTER_EVASION * coating^2` per timestep.
- **Citation status**: **UNCITED on every number.** The chemotaxis speed 0.083 um/s contradicts the
  project's own `constants.MACROPHAGE_SPEED = 10e-6 m/s` (Pixley 2012, 5 to 20 um/s) by a factor of 120.
  The 10 um capture radius, the 300 s phagocytosis time and the 50-macrophage population have no source.
  `ZWITTER_EVASION = 0.90` is CITED (Cabanach 2020) but the `coating^2` exponent is not.
- **Correctness**: three defects.
  1. **`config.use_immune` is never read in `run_swarm_fast`** (verified by grep over 1027 to 1570). The
     immune block runs regardless of the flag. Any "with and without immune" comparison run through this
     engine is invalid.
  2. **The capture probability is per-timestep, not per-unit-time**, so it is `dt`-dependent. A bot within
     10 um of a macrophage for 0.1 s at `dt = 2e-3` gets 50 independent 10% draws, i.e. 99.5% capture;
     halve `dt` and the answer changes. The correct form is `p = 1 - exp(-lambda * dt)`.
  3. `s_active = s[art_idx]` includes bots that were set inactive by the exit test a few lines earlier, so
     a bot that just left the artery can be marked `immune_caught`, corrupting the exit accounting.
  4. `if 'mac_busy_until' not in locals()` is a fragile way to lazily initialise state.
- **Called by**: N-A.
- **VERDICT**: FIX (honour `use_immune`; make capture a rate; exclude already-inactive bots) and CITE the
  chemotaxis speed against the project's own constant.

### Capillary transit (lines 1445 to 1454)
- **Purpose**: Advance a bot along the capillary before it reaches the interstitium.
- **Signature**: `cap_prog` m; `spd` m/s (45.4e-6 in tumour branches, 58.3e-6 in healthy); exit at
  `cap_prog > 2e-3` m.
- **Math / physics**: constant-speed translation. The comment says "force-balanced" but there is no force
  balance in the code and none referenced.
- **Citation status**: **UNCITED** for all three numbers: 45.4 um/s, 58.3 um/s and the 2 mm capillary
  length. `traffic.py`'s own docstring says capillaries are "200-500 um long", so 2 mm is 4 to 10 times
  the length that the neighbouring module states. Transit time is therefore
  `2e-3 / 45.4e-6 = 44.1 s` (tumour) and `34.3 s` (healthy), which is a large fraction of a 300 s run and
  directly sets how many fenestrations a bot can visit.
- **Correctness**: no coding error. But `is_tumor_branch` selecting the transit SPEED means tumour
  capillaries are slower, which lengthens tumour dwell, which increases tumour kills. That is a
  result-affecting choice resting on two unsourced numbers.
- **Called by**: the interstitial block.
- **VERDICT**: CITE (all three numbers, or derive the speeds from an actual force balance as the comment
  claims).

### Interstitial episode (lines 1456 to 1507)
- **Purpose**: The kill model. Everything the paper reports as a kill happens here.
- **Signature**: at cap exit, build an `InterstitialSpace` (from the shared voxel grid for tumour
  branches, or a fresh 120-cell healthy field otherwise), run `simulate_interstitial` for
  `config.interstitial_dwell_time = 25 s` at `bot_speed_um_s = 0.2117`, and deplete the shared grid.
  Returns kills (counts) and `offtarget_equiv` (healthy-kill-equivalents).
- **Math / physics**: the membrane-tension rupture model lives in `interstitial.py` (out of scope here).
  In scope: the sample point `bot_pos_3d = to_3d(s[i], 1.5e-3, theta[i], centerline)`.
- **Citation status**: `sigma_rupture_cancer = 1.5 mN/m` is honestly labelled ESTIMATED in
  `interstitial.py`; `sigma_rupture_healthy = 3.83 mN/m` is CITED-BUT-UNVERIFIED (Tan 2011, with the
  source file itself saying "Citation needs direct page/figure verification"). `bot_speed_um_s = 0.2117`
  is CITED-BUT-UNVERIFIED and constants.py openly says it is "NOT derivable from Brinkman-Ogston
  viscosity scaling". The hardcoded `12000.0` stiffness argument at line 1484 duplicates
  `constants.TUMOR_STIFFNESS`.
- **Correctness**: this is the block that produces the known live defect, and I measured its mechanism.
  1. **The sample point is on the ARTERY WALL, at a fixed 1.5 mm radial offset, not at the arteriole
     mouth.** Measured distances from that point to the tumour centre: min 8.52 mm, median 10.19 mm, max
     12.25 mm. `VoxelTumorGrid.activate_cells` returns `[]` whenever the distance exceeds
     `radius * 1.5 = 9 mm`. Measured empty fraction: **0.834**, exactly matching the printed 83.4%. The
     real arteriole mouths reach far closer (the mouth at s = 53.08 mm is 1.86 mm from the tumour centre,
     inside it), and their coordinates are already loaded at line 1109 and then thrown away.
  2. **The fixed 1.5 mm offset is also inconsistent with the bot's own state.** The bot's radius is
     `r[i] * R_local` (which is what the live streamer uses at line 1514), and `R_local` ranges 0.368 to
     1.837 mm. So the tumour-sampling position and the visualisation position disagree, and at narrow
     sections the sample point is several times the vessel radius outside the lumen.
  3. **Consequence for the science**: when the grid returns empty, `InterstitialSpace.from_voxel_grid`
     falls through to its hardcoded field (interstitial.py lines 216 to 233): 72% cancer, 13% healthy,
     15% neoendothelial, triggered by the hardcoded `stiffness = 12000 > 3000` test. So 83.4% of all
     reported kills are drawn from a synthetic composition, not from the 1.3e9-cell tumour.
  4. `activate_cells` is called TWICE per tumour visit (once at 1482 for the invariant counter, once
     inside `from_voxel_grid`). It is a pure read, so this is a CPU cost, not a state bug (measured 1134
     calls for 567 visits, confirming exactly 2x).
  5. `record_lysis` is called whenever `bot_pos_3d is not None`, including when the kills came from the
     synthetic fallback. In the fallback case the voxel is usually outside the tumour so
     `min(count, grid[...,0])` clamps the grid to 0, but `voxel_grid.lysed_cancer` still increments, so
     `voxel_grid.stats()` over-reports lysis. Not currently printed, so no number in the paper is
     affected today.
  6. **The 25 s interstitial dwell costs zero simulation time.** The episode is evaluated instantaneously
     inside one 2 ms step. The 44 s capillary transit IS charged to the clock, the 25 s dwell is not. Over
     735 entries that is 5.1 hours of unaccounted bot-time.
  7. `InterstitialSpace.from_voxel_grid` uses `cls.__new__(cls)` and never sets `radius_um`, `depth_um` or
     `is_tumor`, relying on dataclass class-level defaults. It works, by accident, and `is_tumor` is
     therefore always True for voxel-derived spaces.
- **Called by**: N-A.
- **VERDICT**: FIX, highest priority (sample at the real arteriole mouth position; use `r[i] * R_local`
  if sampling from the lumen at all; make the empty-grid case a hard error or an explicitly reported
  separate kill channel instead of a silent 72% fallback).

### Live stream publish (lines 1509 to 1516)
- **Purpose**: Broadcast active-bot 3D positions.
- **Signature**: `(step, s (m), r*R_local (m), theta (rad), kills, in_cap, bot_id)`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: correct, and notably it uses `r * rad_table` (the physically right radial position),
  which is what line 1475 should be doing.
- **VERDICT**: KEEP.

### Invariant report (lines 1521 to 1537)
- **Purpose**: Make the kill pipeline's known weakness impossible to hide.
- **Signature**: prints entries, distinct caps used, re-entries, interstitial visits, empty percentage.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: the empty-percentage half is excellent and I confirmed it is accurate (83.4% measured
  independently). Three problems:
  1. `_inv["reentries"]` is never incremented, so "re-entries into a spent fenestration=0" is a tautology
     and the violation branch at 1530 is dead code. See the state-array entry.
  2. `interstitial_calls` counts only TUMOUR-branch visits, but is printed as "interstitial visits". In
     this run all entries happened to be tumour caps so the number is right by luck; with distal healthy
     caps it would silently undercount and inflate the empty percentage denominator incorrectly.
  3. The warning correctly names the root cause but understates it: it says the sample point is the artery
     wall, and it should also say that `cap_s` omits the two arterioles that actually reach the tumour.
- **VERDICT**: KEEP the design, FIX the three items. This block is the best thing in the file and should
  not be weakened.

### Results aggregation, off-target harm, therapeutic index (lines 1538 to 1570), local class `_R` (1560)
- **Purpose**: Final totals and the reported figures of merit.
- **Signature**: `ck`, `hk` counts; `ot` healthy-kill-equivalents; `healthy_harm = hk + ot`;
  `ti = ck / max(healthy_harm, 1e-9)` dimensionless.
- **Math / physics**: `offtarget_equiv = healthy_stress / sigma_rupture_healthy` accumulated in
  `interstitial.py` line 525, i.e. sub-lethal membrane tension expressed as a fraction of the lethal
  threshold. Summing sub-lethal fractions and calling the total a kill-equivalent is a modelling choice,
  not a mechanism: membrane damage does not add linearly to lysis. This should be stated.
- **Citation status**: UNCITED for the linear-summation assumption behind `offtarget_equiv`.
- **Correctness**: `ne = int((~active & ~immune_caught).sum()) - ic` repeats the exit-count double
  subtraction from line 1002. It is invisible today only because `ic = 0` in every benchmark
  (measured). `ck/n` divides by `n` with no guard. `_R` is a bare namespace class rather than the
  `SwarmResult` dataclass defined at line 177, so the production return type is undocumented and does not
  match the declared result type in the same file.
- **Called by**: the benchmark harness, `README.md`.
- **VERDICT**: FIX (the exit count; return a `SwarmResult` or a dataclass so the output schema is typed)
  and CITE the off-target summation model.

### `__main__` block (lines 1573 to 1597)
- **Purpose**: Command-line entry point.
- **Signature**: argparse `--heroes --seed --dt --time --no-immune --no-dean` -> calls `run_trial`.
- **Math / physics**: N-A.
- **Citation status**: N-A.
- **Correctness**: **the CLI cannot run the production engine.** It calls `run_trial` (the hero path) and
  has no `--swarm` option, no way to reach `run_swarm_fast`, and no way to set `n_swarm`,
  `centerline_csv`, `use_ai` or `stream_port`. Everyone therefore invokes the engine through a
  copy-pasted `python -c` one-liner (CLAUDE.md, README.md, `run_live_demo.sh`, `blender_demo/README.md`),
  and those one-liners have already drifted apart from each other (different `max_time`, different
  `tumor_s_absolute`, some passing `save_trajectory=False` and some not). That is a reproducibility
  problem for a paper: there is no single canonical command.
- **Called by**: `python sim_engine.py`.
- **VERDICT**: FIX (add a `--swarm` path that reproduces the CLAUDE.md benchmark exactly, so the paper can
  cite one command).

---

## Summary

### Counts
- Entries audited: **32** (1 dead function tail, 1 production function, 1 nested function, 1 local class,
  1 `__main__` block, and 27 code blocks / constant groups inside `run_swarm_fast`).
- **KEEP: 5**  (`cap_tumor`, distal exit, live stream publish, invariant-report design, main-loop skeleton)
- **FIX: 17**
- **QUARANTINE: 3**  (`run_swarm` tail 998-1023, `R_ART` 1184, `flow_frac_base`/`cap_opening`/`parent_r`
  1200-1202) plus dead locals `speed_var` (1193) and `cap_chain_size` (1174) and 9 unused imports
- **CITE: 7**  (`tumor_3d_center`, `stiff_table` shape and standoff premise, `Q_occ` dP, `_TUMOR_BUFFER`,
  the EMF coupling calibration, `rf_eq`/`TAU_R`, capillary transit speeds and length)

### Top defects, most serious first

1. **`sim_engine.py:1475` - the tumour is sampled at the artery wall, so 83.4% of kills come from a
   hardcoded 72% cancer field.** `to_3d(s[i], 1.5e-3, theta[i])` puts the sample point on the arterial
   wall, a measured 8.52 to 12.25 mm (median 10.19 mm) from the tumour centre, while
   `VoxelTumorGrid.activate_cells` refuses to return cells beyond 9 mm. Measured empty fraction 0.834.
   The real arteriole mouth coordinates are loaded at line 1109 and discarded. Why it matters: the kill
   counts in CLAUDE.md and in any paper table are, to 83%, a readout of `interstitial.py`'s synthetic
   composition, not of the 1.3e9-cell tumour model. The tumour model is decorative for those visits.

2. **`sim_engine.py:1449` and `1124` - selectivity is not measuring geometric targeting.** Measured over a
   full 300 s run: 735 capillary entries, 735 tumour-branch interstitial episodes, **zero healthy-branch
   episodes**. The reported 98.5 to 98.7% selectivity is therefore produced entirely by the membrane
   rupture threshold contrast (1.5 vs 3.83 mN/m) acting on a field that is 83% synthetic, with no
   contribution from capillary geometry, because no healthy capillary was ever entered. Why it matters:
   CLAUDE.md's surviving claim, that kill counts are untrustworthy but "SELECTIVITY (~98.7%) does
   survive ... cancer-soft + geometry", is not supported by the production run. The geometry half of that
   sentence contributes nothing measurable, and the composition it is measured against is mostly
   hardcoded.

3. **`sim_engine.py:1172, 1526, 1530` - the re-entry invariant is printed but never measured.**
   `_inv["reentries"]` is initialised to 0 and never incremented, so every run prints "re-entries into a
   spent fenestration=0" as a tautology and the violation branch is unreachable. Why it matters: this is
   the exact number a reviewer would look at to confirm the 2026-08-02 fenestration fix works. It is an
   assertion dressed as a measurement, in a block whose stated purpose is that numbers be checkable.

4. **`sim_engine.py:1056` - `cap_s` omits the two arterioles that actually reach the tumour.**
   `arteriole_mouths_blender.csv` contains mouths at s = 53.08 mm (1.86 mm from the tumour centre, inside
   it) and s = 50.97 mm (4.71 mm), and neither is in the hardcoded 44-element `cap_s`. The tumour-side
   caps that do exist sit 8.8 to 11.7 mm away. The array also has no recorded provenance, and it
   contradicts CLAUDE.md's "8 tumor gates: 47.84, 50.97, 53.08, 53.69, 66.07, 69.63, 72.52, 76.83 mm"
   (the code's tumour gates are 47.0, 51.7, 55.7 mm, and it classifies 66.07 and 72.52 mm as healthy).
   Why it matters: this is the upstream cause of defect 1, and it means the documented physics rule and
   the code disagree about where the tumour is fed.

5. **`sim_engine.py:1343` - propulsion is scaled by `1/eta`, which is wrong for a synchronous helix,
   and `sim_engine.py:1336` - the branch that would trigger it is unreachable.** In RFT both drag
   coefficients scale linearly with viscosity, so `V = (B/A) * omega` is viscosity-independent below
   step-out; constants.py itself builds `_C_T` and `_C_N` that way. The code multiplies `base_speed` by
   `3.5/1.2` in the cell-free layer, a latent 2.9x error. It is currently inert only because `r` can never
   exceed `rf_eq = 0.95`, so `dist_to_wall >= 18.4 um > 5 um` always and `eta_local` is always 3.5 mPa s.
   Why it matters: the paper's cell-free-layer / Fahraeus-Lindqvist modelling does nothing in the
   production engine, and the moment anyone lets bots reach the wall the transit times jump by 2.9x for a
   non-physical reason.

6. **`sim_engine.py:1354-1393` - bots are resurrected from tissue back into the bloodstream, and only
   5 of 44 capillaries are ever used.** The one-visit-per-fenestration ledger is implemented correctly,
   but a bot that has crossed into the perivascular space is returned to the arterial lumen at the same
   `s` and enters the next stacked fenestration at the same site (measured: 735 entries for 300 bots in
   three synchronised batches). Measured `distinct caps used = 5/44` at both 120 s and 300 s, so the
   tie-break fix did not deliver the reachability it claims in the comment at line 1368. Also `temp_occ`
   double counts occupancy against `traffic.request_entry`, and jams are counted twice.

7. **`sim_engine.py:1295-1320 vs training/train_ppo_v3_real.py:181-215` - the deployed policy is
   evaluated off-distribution.** State feature 6 is the parabolic PEAK velocity at deployment
   (`2*v_mean/5e-3`) but was the bot's actual velocity in training (`v_total/5e-3`), a factor of ~2.3 at
   typical `rf`. Feature 3 integrates a NOISELESS phase at deployment and a NOISY one in training.
   Training allowed one visit per SITE and teleported the bot 4 mm past the mouth; deployment allows one
   per CAP INDEX (up to 4 per site) and leaves the bot in place. The entry window is 2 mm here and 3 mm
   there. Why it matters: "the AI is necessary" is a headline claim, and the policy is being scored under
   inputs and dynamics it was not trained on.

8. **`sim_engine.py:1406-1439` - `config.use_immune` is ignored, and capture probability is
   `dt`-dependent.** The immune block executes regardless of the flag, so no immune on/off comparison run
   through this engine is valid. Capture is a per-timestep Bernoulli with a `dt`-independent probability,
   so halving `dt` changes the answer. Also the comment at 1197 claiming the immune module never fires at
   `max_time=300` is false: measured `t = 300.00000000070435` on the final step, so it fires once.
   And the chemotaxis speed 0.083 um/s contradicts the project's own `MACROPHAGE_SPEED = 10e-6 m/s`
   (Pixley 2012, 5 to 20 um/s) by 120x.

9. **`sim_engine.py:1128-1149` - the only bot-to-bot interaction in the engine is inert.** Capacities
   computed from 0.20 to 0.87 mm "capillary" radii at a 10% packing fraction give 1777 to 33639 bots per
   capillary; measured `jams = 0`. The radii, the 10% fraction and the 33-to-44 mapping are all uncited,
   and the radii are arteriole-scale while `traffic.py` documents capillaries as 6 to 15 um wide.

10. **`sim_engine.py:1002 and 1540` - exit count double-subtracts immune captures**, and
    **`sim_engine.py:1573-1597` - the CLI cannot run the production engine**, so there is no single
    canonical reproduction command and the four copy-pasted one-liners in the repo have already drifted.

### Uncited numbers (the paper's weakest points)

Every one of these is a live value in the production path with no source and no derivation in the repo.

| Value | Line | What it controls |
|---|---|---|
| `dP = 13.33 Pa` (occluded pressure drop) | 1089 | every velocity, every transit time, how many caps a bot reaches |
| `cap_s`, 44 arc-lengths | 1056 | where bots can leave the artery; no provenance recorded |
| `cap_radii_33`, 33 radii | 1129 | per-capillary capacity |
| `0.10` packing fraction | 1148 | capacity; the only bot-bot interaction |
| `_TUMOR_BUFFER = 12 mm` (Jain 1994 named, not verified) | 1102 | which caps count as tumour-feeding; collides with the 9 mm shell |
| EMF torque coupling `0.5*tau_mag/7750` | emf_environment.py:31, used 1218-1219 | the entire tumour-vs-healthy sensing signal, calibrated to the answer |
| `E_wall = 2000 + 0.5*(E_tissue - 500)` | 1218, 1219, 1283, 1297 | maps ECM stiffness to the sensed wall modulus |
| `rf_eq = 0.55 + 0.40 * gradient` | 1351 | whether the coil can put bots at the wall, i.e. whether AI is needed |
| `TAU_R = 2.0 s` | 1220 | how fast bots reach the wall |
| `EMF_NOISE = 0.05 rad` | 1222 | the sensing SNR |
| injection band `rf` 0.40 to 0.70 | 1185 | the `use_ai=False` gives 0 kills claim |
| injection `s` 3 to 7 mm | 1156 | transit distance to the tumour |
| entry window `2 mm`, wall threshold `rf > 0.90` | 1366, 1359 | entry rate; both differ from the training env |
| capillary speeds `45.4` and `58.3 um/s`, length `2 mm` | 1453, 1456 | dwell time and tumour-vs-healthy dwell asymmetry; 2 mm is 4-10x `traffic.py`'s own stated capillary length |
| pulsatility amplitude `0.3`, `1.2 Hz` | 1329 | flow modulation; duplicates `PULSE_AMP`/`HEART_RATE_HZ` and contradicts `SYSTOLIC_RATIO = 1.6` |
| CFL threshold `5 um`, plasma `1.2 mPa s` | 1336 | dead branch today, latent 2.9x error |
| stiffness sigmoid shape `5` and `0.001 m` | 1073-1075 | width of the sensed tumour zone |
| `50` macrophages, `0.083 um/s`, `10 um` capture radius, `300 s` phagocytosis | 1189, 1416, 1424, 1439 | immune clearance; the speed contradicts the project's own cited constant |
| `12000.0` stiffness literal passed to `from_voxel_grid` | 1484 | selects the 72% fallback composition |
| `coating^2` evasion exponent | 1428 | immune evasion |
| `offtarget_equiv` linear summation of sub-lethal tension | interstitial.py:525, consumed 1504 | the therapeutic index denominator |
| `tumor_3d_center` three coordinates | 1042 | the entire tumour geometry; sourced to a Blender object with no export record |

### One thing that is right and should be protected
The invariant/warning block at lines 1521 to 1537 is the reason this defect was findable at all, and my
independent instrumentation reproduced its 83.4% exactly. Fix its three flaws, do not weaken it, and add
the same treatment to the other numbers above.
