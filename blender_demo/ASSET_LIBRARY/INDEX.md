# ANLS ASSET LIBRARY — everything, one place

All 21 assets as clean `.blend` files. Visual index: `../output/ALL_ASSETS.png`.
Each verified to exist + rendered (thumbnails in `../output/thumbs/`).

| # | asset (`.blend`) | faces | origin |
|---|---|---|---|
| 1 | `ulnar_artery_colored` | 1,919,677 | `Ulnar_Artery` (ANLS_video.blend), material `Artery_Wall_FINAL` |
| 2 | `bot_hero` | 128,076 | `Bot_Hero` (ANLS_no_trace.blend) |
| 3 | `microbot_full` | 128,076 | `Microbot_Asy` — identical mesh to bot_hero |
| 4 | `coil` | 21,388 | ANLS_Models/13_HelmholtzCoil (6 parts joined) |
| 5 | `ultrasound_probe` | 7,476 | ANLS_Models/12_UltrasoundProbe |
| 6 | `cancer_cell` | 1,280 | CancerCell_Template_1 (ANLS_no_trace) |
| 7 | `healthy_cell` | 1,280 | HealthyCell_Template_1 (ANLS_no_trace) |
| 8 | `macrophage` | 3,512 | ANLS_no_trace, real color+normal textures (renders dark) |
| 9 | `antibody` | 78,657 | source/antikoerper.blend |
| 10 | `nkcell` | 1,269,760 | ANLS_Models/02_NKCell (11 parts joined) |
| 11 | `cart_tcell` | 764,928 | ANLS_Models/03_TCell_CAR (8 parts joined) |
| 12 | `lymphocyte` | 8,642 | ANLS_Models/05_Lymphocyte |
| 13 | `dendritic` | 127,808 | ANLS_Models/06_DendriticCell (3 parts joined) |
| 14 | `fibroblast` | 107,200 | ANLS_Models/08_Fibroblast (5 parts joined) |
| 15 | `smooth_muscle` | 4,942 | ANLS_Models/09_SmoothMuscle (2 parts joined) |
| 16 | `pericyte` | 60,464 | ANLS_Models/10_Pericyte (2 parts joined) |
| 17 | `collagen` | 47,386 | ANLS_Models/11_Collagen/source (GLB) |
| 18 | `rbc` | 128 | RBC_Template (swarm tier) |
| 19 | `wbc` | 96 | WBC_Template (swarm tier) |
| 20 | `platelet` | 48 | Platelet_Template (swarm tier) |
| 21 | `bloodclot` | 1,859,446 | ANLS_Models/04_BloodClot_Fibrin (22 parts joined) |

Notes: colors are placeholder (real PBR textures wired later, per Sid). `rbc/wbc/platelet` are
low-poly particle templates (fine for the swarm; use ANLS_Models/07_RBC 15.6k for a close-up).
Masters preserved untouched; these were harvested read-only from the source scenes/models.
