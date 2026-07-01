<!-- Verified 2026-06-30 (autopilot). Poly counts from grep '^v '/'^f '; shapes from bbox.
     No Blender GUI opened; headless ops were RAM-monitored (safe_blender.py). -->

# ANLS Blender demo — ASSET MANIFEST (verified)

Every demo-relevant asset, its chosen source, verified state, and remaining fix.
Curated symlinks live in `blender_demo/assets/` (0 B — no copies; disk was tight).

## Scene roles → chosen asset

| Role | Symlink in `assets/` | Real source | Verified state | Fix needed |
|---|---|---|---|---|
| **Artery (clean)** | `artery_clean.blend` | Z-Anatomy `Ulnar.blend` (172 K) | single `Ulnar artery.l`, `Artery` mat, no broken tex | scale to real lumen ø |
| Artery (full mesh) | `artery_full.glb` | `Ulnar_Artery_current.glb` (369 M) | 15.4 M tris — **too heavy, DON'T load in autopilot** | decimate or rebuild tube from `centerline.csv` |
| **RBC** ✅ | `rbc_biconcave.obj` | `ANLS_Models/07_RBC/model_0.obj` | **7 902 v / 16 028 f, genuinely BICONCAVE (3.0:1)** | needs low-poly LOD for mass instancing |
| RBC textures | `rbc_textures_dir/` | `ANLS_Models/04_BloodClot_Fibrin` | `RBC_Base_Color/Normal/Metallic/AO/Roughness` present | — |
| **Platelet** | `platelet.obj` | `exported_models/Platelet.obj` | 400 v / 736 f (light) | **empty .mtl** — assign PLT material |
| **WBC** | `wbc.obj` / `wbc_lymphocyte.obj` | `exported_models/WBlood_cells_001` (22.5k f) or `05_Lymphocyte` (14.9k f) | medium poly | LOD for instancing |
| **Bot (swarm LOD)** ✅ | `bot_proxy.obj` | **created this session** | **336 v / 324 f, low-poly helix** (6.5 M tris @ 20k) | ready |
| Bot (hero) | `bot_full_128k.obj` | `exported_models/Microbot_Asy.obj` | 71 176 v / **128 076 f, multi-island assembly** — *cannot COLLAPSE-decimate* (that's why we made the proxy) | hero close-ups only |
| **Cancer cell** | `cancer_cell_light.obj` | `exported_models/CancerCell_Template_1` | 642 v / 1 280 f (light) | detailed `01_CancerCell` = 94 687 f for hero |
| **Healthy cell** | `healthy_cell_light.obj` | `exported_models/HealthyCell_Template_1` | 642 v / 1 280 f | — |
| **Macrophage** | `macrophage.obj` | `exported_models/Macrophage_2_Bake…` | 1 853 v / 3 512 f | **2 textures MISSING** (color+normal PNG) |
| **Ultrasound probe** ✅ | `ultrasound_probe.obj` | `ANLS_Models/12_UltrasoundProbe` | 5 890 v / 14 079 f (Sonoque C3) | for the UNet/perception scene |
| **Helmholtz coil** ✅ | `helmholtz_coil_dir/` | `ANLS_Models/13_HelmholtzCoil` | 6 parts, part0 = 1 553 v / 1 812 f | — |
| **PLASMA volume** ❌ | — | **DOES NOT EXIST** | verified absent in all blends | **author** (translucent yellow Principled Volume in lumen) |
| Master scene (donor) | `master_scene.blend` | `ANLS FINAL…ART.blend` (73 M) | holds `RBC_Template`, `Platelet_Template`, `Bot_Hero`, 8 HealthyZones | **heavy — open with care (RAM)** |
| Centerline | `centerline.csv` | `centerline_blender_FULL.csv` | 395 rows, s/x/y/z/r/frame/curvature | the artery + stream projection source |

## Resolved this session (were unknowns)
- **RBC gap CLOSED** — `07_RBC` is a real biconcave disc (3.0:1), not a spheroid. We do not need to model one.
- **Ultrasound probe + Helmholtz coil** confirmed present + usable.
- **Bot swarm LOD created** — `bot_proxy.obj` (324 f). The detailed `Microbot_Asy` is a multi-island assembly that won't decimate; proxy is the swarm answer, detailed stays for hero.

## Still-open asset fixes (for the with-Sid Blender session)
1. **Author the plasma volume** (only true content gap).
2. Relink Macrophage's 2 missing textures; assign a Platelet material.
3. Low-poly LODs for RBC / WBC if instancing thousands.
4. Decimate/rebuild the artery (the 369 M GLB is unusable live) — a clean tube from `centerline.csv` is likely best.
5. Per-asset real-scale (models are in arbitrary units; RBC bbox ~67 u = ~8 µm).

## Unverified (not opened — no Blender GUI in autopilot)
- Interior node graphs / modifiers of the `.blend` files; exact material setups.
- Whether `ANLS_Models` cell OBJs carry usable UVs for their PBR textures.
