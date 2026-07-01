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
