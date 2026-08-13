# _QUARANTINE — nothing here is deleted, everything here is MARKED

Files land here when the reachability audit (`tools/audit_reachability.py`) proves that **nothing in
the repo imports them and they are not a declared entry point**.

That is evidence of being unused, NOT proof of being worthless:
  - a standalone script that Sid runs by hand is imported by nothing, and that is correct
  - a superseded scene builder is genuinely dead
  - a file may hold a recipe we reimplemented elsewhere and still want to read

So every file keeps its full history (moved with `git mv`, never `rm`) and is listed below with the
reason it was quarantined and whether it holds anything worth salvaging.

Restoring is one command: `git mv _QUARANTINE/<path> <original path>`.

---

# MANIFEST — marked 2026-08-03

Method: `tools/audit_reachability.py` produced the orphan list mechanically. Then **three independent
agents read every candidate in full** and were told that "nothing imports it" is NOT sufficient
grounds to move it, because a hand-run script is imported by nothing and that is correct. Each file
got one of three verdicts. Only SAFE-TO-MARK and post-salvage SALVAGE-FIRST files were moved.

Restore any file with: `git mv _QUARANTINE/<path> <path>`

## Moved (13 files, 1,435 lines)

| file (now under `_QUARANTINE/`) | why it is dead | what was salvaged first |
|---|---|---|
| `blender_demo/scripts/build_closeup_live.py` | Superseded by `build_scene_baked.py` Cam3_HeroFollow, which does the same true-density marginated blood at true 26 um on real trajectories, with 4 cameras. | Sole recipe for `scenes/closeup_live.blend` (11 MB, still on disk). Its derivations already live in `constants.py`/`forces.py`/`build_scene_baked.py`. |
| `blender_demo/scripts/build_closeup_v2.py` | Superseded by `build_closeup_live.py` then `build_scene_baked.py`. | **YES** — the neutrophil-not-fabricated decision and the circulating-vs-tissue cell split rule → `ASSET_MANIFEST.md`. |
| `blender_demo/scripts/build_closeup_anim.py` | Earliest close-up: no spin, no margination, no density claim. `build_closeup_v2.py` is this file plus real spin. | Nothing. **Warning:** its line 75 comment "source hide_render hides instances (known trap)" is FALSE — measured 3/3 instances survive in Blender 5.0. Do not let that comment get salvaged. |
| `blender_demo/scripts/build_overview_anim.py` | Consumes only `capture_anim.py` output; both superseded. | Nothing. |
| `blender_demo/scripts/capture_anim.py` | Strictly superseded by `capture_stream.py` (kept, TOOLING), which writes the same data plus `_id.i32` (true backend bot_id) and `_frames.i64` (sim step → true sim time), with a 2M no-conflate buffer instead of 500k. | Nothing. |
| `blender_demo/scripts/cell_flow.py` | Its only consumers (`build_closeup_v2/anim`) are quarantined in this same pass. | **YES** — the full beta-distribution margination recipe, the depletion-not-vacuum CFL model, its 4 citations, and its honesty line → `ASSET_MANIFEST.md`. |
| `blender_demo/scripts/build_base_scene.py` | Superseded, **and keeping it was the hazard**: it hard-overwrites `scenes/anls_base_scene.blend` (65 MB), the file Sid hand-edited and which task #38 says must not be clobbered. | **YES** — the coil/probe staging recipe (tumor anchor s=0.050, coil normalized to 0.055 m rotated by `T.to_track_quat("Z","Y")`, probe at `tumor + Ndir*0.045`) and the sim-exact tube generator (RING=20, `R*1.05`). Assets themselves are still staged by `build_scene_real.py` / `make_coil_hero.py`. |
| `blender/blender_find_gray.py` | 23-line ad-hoc console reconnaissance. No constants, no outputs. | Nothing. |
| `blender/blender_get_tumor_pos.py` | 17-line printer. Plausibly how `TUMOR_CENTER` was first read off, but that provenance is already in production at `sim_engine.py:703` (`# Blender mesh TumorCell_0000`) and the triple appears in 10 files. | Nothing. |
| `blender/blender_load_particles.py` | JSON→vertex-mesh loader; superseded by the Geometry Nodes path in `build_scene_baked.py`. | Nothing. **Note:** it is the ONLY reader of `particle_systems.json` and `cap_classification.json`; both stay at repo root, now orphaned data. Mentioned in prose at `docs/LIVE_DEMO_READINESS_BRIEF.md:98` — that is a mention, not a dependency. |
| `scripts/find_tumor_vessels.py` | Pure print over `vessel_endpoints_mapped_523.csv`, which stays. A one-liner reproduces it. | Nothing. |
| `scripts/blood_particles.py` | The OLDER margination formulation, worse than the shipped one on every axis: no citations, platelets not marginated at all, CFL as a hard vacuum. Every number in its `PROPS` table already lives in `constants.py` **with sources**. | Nothing to salvage, but see the margination section of `ASSET_MANIFEST.md` for why it lost. Two cautions recorded there: it is the one live consumer of the `R_RBC`+`D_RBC` pairing that yields a **134% hematocrit**, and its `V_CENTER = 0.25` m/s bypasses `blood.py`. |
| `scripts/generate_report.py` | Writes a May-2026 markdown into a Gemini scratch dir outside the repo. | **YES** — the 60 um capillary radius provenance and the 8-gate → 382-capillary table → `ASSET_MANIFEST.md`. Its headline "30,586 kills" is a naive `382/44` rescale of an obsolete benchmark; explicitly NOT salvaged. |

## KEPT IN PLACE despite being unimported — and exactly why

These were on the orphan list. Moving them would have broken something. Recorded so the next audit
does not re-propose them.

| file | why it stays |
|---|---|
| `blender_demo/scripts/bot_geometry.py` | **My candidate list was wrong, the audit tool was right.** The tool classes it DEMO, not ORPHAN. It is imported by 7 files (`build_scene_baked.py:33`, `build_tumor_scene.py:30`, `build_margination_view.py:14`, `live_demo.py:29`, `live_demo_full.py:47`, `live_demo_simple.py:27`). Moving it breaks every Phase-1 scene builder. |
| `blender_demo/scripts/anls_ui.py` | A Blender UI registration script is never imported, by design — it is launched with `Blender <scene>.blend --python anls_ui.py`. Its own docstring is the launch instruction. |
| `blender_demo/scripts/render_sample.py` | Referenced by path in `blender_demo/ASSET_MANIFEST.md:56`. Marking it would make the manifest lie. |
| `blender_demo/scripts/build_margination_view.py` | The ONLY recipe for `scenes/marg_view.blend` (3.7 MB, on disk). No other script produces a standalone margination figure; `build_scene_baked.py` only embeds margination inside the hero shot. |
| `blender/blender_export_models.py` | The generator of `exported_models/` (20 files present), listed as a Key path in `docs/LIVE_DEMO_READINESS_BRIEF.md:211`. Must be run INSIDE the master `.blend` that owns those object names, so nothing can import it. |
| `blender/anls_visualization.blend` | Untracked by git, so a move has no safety net, and it is NOT the documented copy (`BLEND_CATALOG.md:63` points at the repo-root file; the two differ by md5). Cannot inspect a binary scene for hand edits. |
| `scripts/ecm_speed_derivation.py` | **It IS the derivation of three live constants.** Running it prints `f_step: 124.8 Hz` and `v_ECM_m_s: 2.117e-07`, exactly `constants.py:104` and `constants.py:106`, plus `interstitial.py:354`. Sole holder of the Jackson-James (1986) permeability law, the Ogston steric term, and the sarcoma ECM inputs with their literature ranges. |
| `scripts/ecm_stepout_derivation.py` | Hand-run; writes `scripts/ECM_STEPOUT_RESULT.txt`, regenerated 2026-08-02. |
| `scripts/map_endpoints.py` | Sole producer of `vessel_endpoints_mapped_523.csv`, and therefore the derivation of the 8 tumor gates listed under CLAUDE.md *NEVER VIOLATE*. Quarantining it makes a protected constant unreproducible. |

## Open items this pass surfaced (NOT fixed here)

1. ~~**`constants.py:100-103` has mixed provenance.**~~ — CLOSED 2026-08-12. Both derivations are
   now named in the comment with the script that produces each (Brinkman 124.8 Hz via
   `ecm_speed_derivation.py`, helical G'' 307.98 Hz via `ecm_stepout_derivation.py`, both re-run
   and verified), and the constant states which one it is. The 2.5x disagreement is recorded as an
   open physics question rather than papered over; neither changes the conclusion at 25 Hz.
2. ~~**`run_sim.sh` and `test_empirical_bg.sh` are already broken**~~ — CLOSED 2026-08-12, both
   marked (see the 2026-08-12 section below). `tools/verify_all.py` replaces them.
3. **The 4 um CFL is expressed as a radius fraction (0.88) in every visual script**, which is 20x
   too thick in the 665 um ulnar lumen the sim actually runs in. Details in `ASSET_MANIFEST.md`.
4. **A stale generated file lives outside the repo** at
   `~/.gemini/antigravity/brain/eda9d009-.../tumor_vessels_audit.md`, containing the repudiated
   "2,446,884 swarm kills" figure. It should be annotated or removed so it is never cited.

## Marked 2026-08-12

| file | why | salvaged |
|---|---|---|
| `scripts/run_sim.sh` | Invokes `test_empirical.py`, which does not exist anywhere in the repo. The script has been broken for as long as the audit has been able to see. Its job — "run the sim and check it" — is now done properly by `tools/verify_all.py`. | Nothing. |
| `scripts/test_empirical_bg.sh` | Same: `python test_empirical.py > empirical_out.txt`. Same missing file, same replacement. | Nothing. |

Both were listed as open item #2 of the 2026-08-03 pass. Closed by marking, not by repair: there is
nothing to repair them *to*, since the file they drive was deleted before this audit began.
