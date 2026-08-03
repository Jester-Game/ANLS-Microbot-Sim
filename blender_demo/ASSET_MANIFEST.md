<!-- Verified 2026-06-30 (autopilot). Poly counts = Blender face counts after import/join.
     Headless ops RAM-monitored (safe_blender.py). ALL assets are Sid's real downloads;
     LODs are derived from his geometry (voxel-remesh/join), NOT fabricated. -->

# ANLS Blender demo — ASSET MANIFEST (verified, corrected)

Every asset is **Sid's real download**. "Make good" methods: SINGLE = ready; JOIN = assemble
his split `model_*.obj` parts (his geometry, reassembled); LOD = reduce his geometry while
keeping its shape. Curated symlinks + created/joined OBJs live in `blender_demo/assets/`.

## Core demo assets (scene roles)

| Role | File in `assets/` | Source (Sid's) | Faces | State / make-good |
|---|---|---|---|---|
| **Artery (clean)** | `artery_clean.blend` | Z-Anatomy `Ulnar.blend` | — | ready; scale to real ø |
| Artery (full) | `artery_full.glb` | `Ulnar_Artery_current.glb` | 15.4 M | **too heavy live** → decimate / rebuild tube from `centerline.csv` |
| **RBC** | `rbc_biconcave.obj` | `ANLS_Models/07_RBC` | 16 028 | real **biconcave** disc ✓; needs LOD for mass instancing |
| RBC textures | `rbc_textures_dir/` | `04_BloodClot_Fibrin` | — | `RBC_Base/Normal/Metallic/AO/Roughness` present |
| **Platelet** | `platelet.obj` | `exported_models/Platelet` | 736 | assign a material (empty .mtl) |
| **WBC** | `wbc.obj` / `wbc_lymphocyte.obj` | `WBlood_cells_001` (22.5k) / `05_Lymphocyte` (14.9k) | — | LOD for instancing |
| **Bot (swarm LOD)** ✅ | `bot_lod_real.obj` | **derived from his `Microbot_Asy`** via voxel-remesh | **4 260** | keeps real shape; 4.2k×20k = 85 M tris (ok). *(fabricated helix proxy retired.)* |
| Bot (hero) | `bot_full_128k.obj` | `exported_models/Microbot_Asy` | 128 076 | full detail (multi-island; use for close-ups) |
| **Cancer cell** | `cancer_cell_light.obj` | `exported_models/CancerCell_Template` | 1 280 | ready; detailed `01_CancerCell` (94 687 f) for hero |
| **Healthy cell** | `healthy_cell_light.obj` | `exported_models/HealthyCell_Template` | 1 280 | ready |
| **Macrophage** | `macrophage.obj` | `exported_models/Macrophage…` | 3 512 | **2 textures missing** — BUT a clean pre-assembled `~/Downloads/macrophage/source/Macrophage.fbx` exists → prefer that |
| **Ultrasound probe** | `ultrasound_probe.obj` | `12_UltrasoundProbe` | 14 079 | ready (Sonoque C3) — perception scene |
| **Helmholtz coil** ✅ | `helmholtz_coil_joined.obj` | `13_HelmholtzCoil` (6 parts) | 21 388 | **joined this session** |
| **PLASMA** ❌ | — | none | — | **author** (only true content gap) |

## Multi-part models — assembled this session (his split downloads → single objects)

Analysis via centroid-spread (spread/size >0.15 ⇒ true spatial assembly). All joined with
`join_parts.py`, RAM-monitored (peak ≤1.0 GB).

| Asset | Parts | Joined faces | File | Note |
|---|---|---|---|---|
| Helmholtz coil | 6 | 21 388 | `helmholtz_coil_joined.obj` | ✅ core hardware |
| Pericyte | 2 | 60 464 | `pericyte_joined.obj` | ✅ |
| NK cell | 11 | 1 269 760 | `nkcell_joined.obj` (85 M) | ✅ heavy → hero/LOD only |
| CAR-T cell | 8 | 764 928 | `cart_cell_joined.obj` (79 M) | ✅ heavy |
| Blood clot (fibrin) | 22 | 1 859 446 | `bloodclot_joined.obj` (166 M) | ✅ heaviest; tangential to core demo |

**Deferred (ambiguous — parts overlap, component-vs-variant unclear):** `06_DendriticCell` (3),
`08_Fibroblast` (5), `09_SmoothMuscle` (2). **Don't auto-join** — inspect in Blender with Sid,
then `join_parts.py <folder> <out.obj>` if they're components.

## Still-open (with-Sid Blender session)
1. **Author the plasma volume** (only true content gap).
2. Macrophage: use the `source/Macrophage.fbx` (clean) instead of the broken-texture export.
3. LODs for RBC / WBC / the heavy joined cells if instancing many; decimate/rebuild the artery.
4. Real-scale + material pass on the joined cells.

## Methods (`scripts/`, all via `safe_blender.py` = headless + RAM auto-kill)
- `join_parts.py <folder> <out.obj>` — assemble split `model_*.obj` into one object.
- `make_bot_lod_from_real.py` — voxel-remesh his `Microbot_Asy` into a swarm LOD (keeps shape).
- `render_sample.py` — EEVEE "cast" render of the real assets → `output/asset_sample.png`.
- *(`make_bot_proxy.py` = the retired fabricated-helix attempt; kept only as history.)*

## Unverified (no interactive Blender in autopilot)
- Whether the ambiguous multi-part sets are components or variants (needs a look).
- The joined cells' UVs / whether their PBR textures map correctly.
- Interior node graphs of the `.blend` scenes.

---

# SALVAGED KNOWLEDGE (2026-08-03)

Extracted from files that were about to be quarantined, so the knowledge outlives the file.
Every claim below was verified by an agent reading the source; the file it came from is named.

## Margination recipes — two formulations, and a real bug in the one we ship

`cell_flow.py` (quarantined) models the cell-free layer as a **depletion, not a vacuum**: it thins
~80% of near-wall RBCs inward and leaves ~20% at the wall. That is the physically correct statement
and it is why a wall-pinned bot still meets cells. Its species split:

    rf[wbc] = rng.beta(7.0, 1.6)      # WBC margination
    rf[plt] = rng.beta(9.0, 1.6)      # platelets marginate hardest
    rbc     = uniform-areal, ~80% of cells above rf=0.88 thinned inward

Refs it carried: Aarts 1988; Eckstein 1988; Firrell & Lipowsky 1989; Fedosov & Gompper 2014.
Its own honesty line, worth keeping verbatim: *"representative arteriole-scale margination;
direction is exact, magnitude is a labeled demo choice."*

`scripts/blood_particles.py` (quarantined) is the OLDER formulation and is worse on every axis:
no citations, marginates WBC only (`beta(3.0, 1.2)`) and leaves **platelets uniform** — backwards,
since platelets marginate hardest and are the main thing a wall-stuck bot meets — and treats the
CFL as a hard vacuum (`r_abs *= 0.85`). Nothing to salvage from it: every number in its `PROPS`
table already lives in `constants.py` WITH sources (E_RBC Dao 2003, E_WBC Tsai 1993, E_PLT Lam 2011,
`CFL_THICKNESS = 4e-6` at line 381). Do not promote its uncited 4000 Pa neoendo stiffness; it
conflicts with `interstitial.py:231` (1000).

**OPEN BUG, not yet fixed — the fractional CFL threshold is vessel-size-dependent.** Every visual
script (`cell_flow.py`, `build_margination_view.py`, `build_scene_baked.py`, `live_demo_full.py`)
expresses the cell-free layer as a *fraction* of radius, `rf > 0.88`. The real CFL is an ABSOLUTE
thickness, `CFL_THICKNESS = 4e-6` m. The fraction is only right at one vessel radius:
  - 45 um arteriole slab: 0.12 * 45 um = 5.4 um   -> about right
  - 665 um ulnar lumen:   0.12 * 665 um = 80 um   -> **20x too thick**
The ulnar lumen is the vessel the sim actually runs in, so the shipped wide shots draw a cell-free
layer twenty times thicker than physiology. Fix is to derive rf from `1 - CFL_THICKNESS/R_vessel`
per vessel rather than hardcoding 0.88. This is a VISUAL fidelity bug; it does not touch kills.

## Asset-honesty decisions (from `build_closeup_v2.py`, quarantined)

- **Neutrophil**, the dominant circulating WBC, has NO real model in the local library. It was NOT
  fabricated. A lymphocyte stands in until a real neutrophil is sourced. Say this on any figure.
- **Split rule:** the ARTERY flow shows CIRCULATING cells only (RBC, WBC, platelet). Tissue immune
  cells (NK, macrophage, dendritic, T-CAR) are reserved for the TUMOR scene.

## Capillary radius provenance (from `scripts/generate_report.py`, quarantined)

All 523 vessel curves in `/Users/sid/Downloads/ANLS_no_trace.blend` carry `bevel_depth = 60 um`,
confirmed in `vessel_endpoints_mapped_523.csv` (`radius = 5.999999848427251e-05` on all 523 rows).
The sim has NO 60 um capillary constant and instead falls back to `75e-6` / `5e-6` literals at
`sim_engine.py:427,522,547`. Those literals are unsourced; 60 um is measured from the real geometry.

Do NOT salvage that file's headline numbers ("30,586 kills", "2,446,884 swarm kills"). They are a
naive `382/44` linear rescale of an obsolete 3,523-kill benchmark — exactly the inflated-yield error
the 2026-07-26 kill-pipeline correction repudiated.

## The 8 tumor gates are DERIVED, and here is the derivation

`scripts/map_endpoints.py` (KEPT, not quarantined) produces `vessel_endpoints_mapped_523.csv`.
Its distinct branch positions in the 40-90 mm window are, character for character, the "8 tumor
gates" listed under CLAUDE.md *Physics Rules (NEVER VIOLATE)*:

| gate (mm) | 47.84 | 50.97 | 53.08 | 53.69 | 66.07 | 69.63 | 72.52 | 76.83 |
|---|---|---|---|---|---|---|---|---|
| capillaries fed | 80 | 9 | 111 | 35 | 48 | 70 | 28 | 1 |

**382 tumor-feeding vessels total.** This is also the ground truth the known capillary bug is
measured against: `sim_engine.py` builds a 44-entry `cap_s` with only 13 distinct arc-lengths, and
the 3-seed benchmark reaches **5 of 44**. Quarantining that script would make the CSV unreproducible,
which is why it stays.
