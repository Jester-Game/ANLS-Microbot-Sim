# ANLS Hero-Asset Library

Clean, single-asset `.blend` files harvested from the real ANLS scenes (read-only on the
sources). Each keeps its own materials + packed textures. Thumbnails in
`../output/thumbs/`, combined view in `../output/hero_contact_sheet.png`.

Two tiers matter for the live demo:
- **HERO** = full detail, for close-ups and the few on-camera cells.
- **SWARM** = deliberately low-poly, for thousands of instanced/particle copies.

| asset (`.blend`) | faces | tier | source object → source file | material | notes |
|---|---|---|---|---|---|
| `ulnar_artery_colored` | 1,919,677 | HERO | `Ulnar_Artery` → `ANLS_video.blend` | `Artery_Wall_FINAL` | red, branching, ~23 cm long. THE vessel. |
| `bot_hero` | 128,076 | HERO | `Bot_Hero` → `ANLS_no_trace.blend` | `DLC_Asymmetric` | helical microswimmer. **identical mesh to `microbot_full`.** |
| `microbot_full` | 128,076 | HERO | `Microbot_Asy` → `ANLS_no_trace.blend` | `DLC_Asymmetric` | duplicate of `bot_hero`; keep one. |
| `macrophage` | 3,512 | HERO | `Macrophage 2 Bake w modifiers.001` → `ANLS_no_trace.blend` | `Macrophage body bake` (+color/normal 1k) | **only asset with real PBR textures.** renders dark → needs relight or brighter base. |
| `antibody` | 78,657 | HERO | `antibody` → `source/antikoerper.blend` | `surface` | clean Y-shape molecular surface. |
| `cancer_cell` | 1,280 | HERO/SWARM | `CancerCell_Template_1` → `ANLS_no_trace.blend` | `Cancer_Cell_v4` | irregular blebbed cell. |
| `healthy_cell` | 1,280 | HERO/SWARM | `HealthyCell_Template_1` → `ANLS_no_trace.blend` | `Material` | smooth sphere. |
| `rbc` | 128 | SWARM | `RBC_Template` → `ANLS_no_trace.blend` | `RBC_Mat` | biconcave disc. was `hide_render=True` (fixed). low-poly. |
| `wbc` | 96 | SWARM | `WBC_Template` → `ANLS_no_trace.blend` | `WBC_Mat` | sphere. was hidden (fixed). low-poly. |
| `platelet` | 48 | SWARM | `Platelet_Template` → `ANLS_no_trace.blend` | `PLT_Mat` | low-poly, faceted. was hidden (fixed). |
| `coil` | 21,388 | HERO | `ANLS_Models/13_HelmholtzCoil` (joined) | `Coil` (metallic) | REAL coil. the scenes' `Portable Coil` was a 6-face stub, discarded. |

## Higher-res fallbacks (if a SWARM cell is ever needed as a close-up HERO)
- RBC full biconcave: `ANLS_Models/07_RBC` (15,600 faces) — already used in the demo scene.
- CAR-T / NK / dendritic / lymphocyte / clot: `ANLS_Models/02..06` (joined variants in `../assets/`).

## Known follow-ups
1. Macrophage material renders too dark — rebuild/adjust the baked material or add fill light.
2. Decide `bot_hero` vs `microbot_full` (identical) — keep one name.
3. Swarm cells are low-poly by design; fine for instancing, swap to `07_RBC` etc. for close-ups.
4. Real PBR textures for the rest are NOT wired yet (per Sid: later).
