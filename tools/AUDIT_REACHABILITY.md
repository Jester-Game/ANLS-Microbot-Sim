# AUDIT PASS 2 — REACHABILITY: what every file is FOR, and what nothing reaches

Built by `tools/audit_reachability.py`: real import graph, walked from DECLARED entry points (listed in the script). No files were modified.


## Summary

| class | files | lines |
|---|---:|---:|
| PRODUCTION | 15 | 5,958 |
| DEMO | 8 | 2,271 |
| TOOLING | 6 | 669 |
| TRAINING | 11 | 2,813 |
| ARCHIVE | 49 | 17,106 |
| ORPHAN | 60 | 5,845 |
| **TOTAL** | **149** | **34,662** |

## ORPHANS — nothing imports these and they are not an entry point

These are the prune candidates. Each still needs a human decision: a file can be a legitimate standalone script that is run by hand and imported by nothing.

| file | lines | dead symbols | declared purpose |
|---|---:|---:|---|
| `blender_demo/scripts/anls_ui.py` | 481 | 3 | ANLS PHASE-1 IN-BLENDER CONTROL PANEL. |
| `blender/blender_anls_visualization.py` | 390 | 0 | ANLS Blender Visualization v2 — correct scale + real arteriole tubes. |
| `scripts/blood_particles.py` | 260 | 0 | Blood cell particle system — numpy-vectorized. |
| `blender/blender_visualize_grid.py` | 246 | 0 | v5: Fix ALL issues. Clean ALL curves. 1.2cm SMOOTH blob. Healthy zones. Missing paths. |
| `blender/blender_particles_camera.py` | 238 | 0 | Blender script: particle systems + camera path + bot animation |
| `blender_demo/scripts/build_closeup_live.py` | 208 | 0 | CLOSE-UP LIVE scene (GUI-navigable): real blood at TRUE density, artery wall visible, |
| `scripts/ecm_stepout_derivation.py` | 208 | 0 | Standalone ECM step-out derivation for ANLS. |
| `blender/blender_trace_all_vessels.py` | 207 | 0 | Trace paths through EVERY vessel segment in the mesh. |
| `blender_demo/scripts/build_closeup_v2.py` | 194 | 0 | CLOSE-UP v2 — the microbot SWIMS + CORKSCREWS (real physics), circulating cells drift past. |
| `blender_demo/scripts/build_margination_view.py` | 160 | 0 | MARGINATION VIEW — the physically-correct blood layering, visible in one shot. |
| `blender_demo/scripts/build_base_scene.py` | 155 | 0 | Foundational ANLS base scene, LIGHT + sim-exact. |
| `blender_demo/scripts/build_closeup_anim.py` | 152 | 0 | CLOSE-UP crowding: RBC/WBC/platelet at ACCURATE size advecting past a real microbot |
| `blender/blender_particles.py` | 127 | 0 | Blender script: Add RBC, WBC, platelet particle systems to vessels. |
| `scripts/generate_report.py` | 115 | 0 | **none — no module docstring** |
| `blender_demo/scripts/render_sample.py` | 108 | 0 | Blender-headless EEVEE render of the real ANLS assets — a quick 'cast of characters' |
| `blender_demo/scripts/build_overview_anim.py` | 107 | 0 | OVERVIEW animation: the real captured microbot swarm trajectory streaming through the |
| `blender_demo/scripts/build_scene_real.py` | 96 | 0 | CORRECTED base scene: the REAL full-detail artery (523-curve tree, no tube, no decimation) |
| `blender_demo/scripts/build_swarm_asy.py` | 92 | 0 | Fresh view scene with the REAL Microbot_Asy (128k faces) instanced at ACCURATE physical |
| `scripts/ecm_speed_derivation.py` | 90 | 0 | Derivation of ECM traversal speed using Brinkman hydrodynamics and Ogston steric hindrance. |
| `blender_demo/scripts/blender_live_subscriber.py` | 88 | 0 | Blender LIVE subscriber — drives a live microbot swarm from run_swarm_fast's stream. |
| `blender_demo/scripts/render_verify.py` | 88 | 0 | Blender-headless EEVEE verification sheet of the ASSEMBLED / processed assets, so we can |
| `blender_demo/scripts/stress_density.py` | 84 | 0 | STRESS TEST: how big a chunk of TRUE-density blood (5.85um spacing) can we render before |
| `blender_demo/scripts/extract_library.py` | 82 | 0 | Harvest the best version of each hero asset into its own clean, named .blend |
| `blender_demo/scripts/build_swarm_view.py` | 81 | 0 | Build a VIEWABLE swarm scene for Sid to navigate: his real base scene (artery + coil + |
| `blender/blender_load_particles.py` | 78 | 0 | ANLS Blender Particle System Loader |
| `blender/blender_add_trajectory.py` | 76 | 0 | Add hero trajectory + trace paths through ALL vessel objects in scene. |
| `blender_demo/scripts/build_all_library.py` | 76 | 0 | Bring the remaining assets into the ONE consolidated ASSET_LIBRARY as clean .blends |
| `blender_demo/scripts/cell_flow.py` | 75 | 0 | Cell advection (real physics): seed RBC/WBC/platelet in a vessel segment at accurate |
| `blender_demo/scripts/bots_visible_render.py` | 73 | 0 | Proof shot: 40K microbots instanced inside a TRANSLUCENT real artery, so the swarm |
| `blender_demo/scripts/test_live_demo_stack.py` | 73 | 0 | Test the ACTUAL live-demo stack cost: the real scene (1.9M artery + coil + probe) |
| `blender_demo/scripts/capture_and_verify.py` | 72 | 0 | Subscribe to the LIVE bot stream, capture every frame, then verify each bot |
| `scripts/map_endpoints.py` | 72 | 0 | **none — no module docstring** |
| `blender_demo/scripts/catalogue_scene.py` | 68 | 0 | Phase-1 catalogue: ONE of each main element (microbot, RBC, WBC, platelet) placed inside |
| `blender_demo/scripts/make_bot_lod_from_real.py` | 66 | 0 | Blender-headless: build the swarm LOD from SID'S REAL Microbot_Asy (not a fabricated |
| `blender_demo/scripts/safe_blender.py` | 66 | 0 | safe_blender.py — run Blender HEADLESS with continuous RAM monitoring + auto-kill. |
| `blender_demo/scripts/catalog_blends.py` | 65 | 0 | Catalogue EVERY .blend: list objects/meshes/materials/images/collections WITHOUT |
| `blender_demo/scripts/blender_validate_stream.py` | 62 | 0 | Blender-headless VALIDATION of the sim->Blender live data path (no viewport). |
| `blender_demo/scripts/diagnose_reshoot.py` | 61 | 0 | Diagnose the blank/dark assets: print real dims (detect flat discs) and re-shoot |
| `blender_demo/scripts/extract_and_shoot.py` | 60 | 0 | Extract ONE object (with its materials/textures) from a source .blend into a clean |
| `blender_demo/scripts/open_assets_scene.py` | 56 | 0 | Open the real ANLS assets in the Blender GUI so Sid can inspect them live. |
| `blender_demo/scripts/build_assets_blend.py` | 54 | 0 | Headless: import the real ANLS assets, arrange, save to a .blend so it can be |
| `blender_demo/scripts/render_bot_check.py` | 54 | 0 | Compare the bot LOD (voxel-remesh) against the full-detail original, 3/4 view, |
| `blender/blender_export_objs.py` | 52 | 0 | Export all cell models as OBJ with modifiers applied for physics computation. |
| `blender_demo/scripts/make_coil_hero.py` | 50 | 0 | Replace the 6-face 'Portable Coil' stub with the REAL joined Helmholtz coil. |
| `blender_demo/scripts/reshoot_cells.py` | 49 | 0 | Re-shoot the micron-scale cell templates by scaling MESH DATA (vertices) to unit |
| `blender_demo/scripts/make_bot_proxy.py` | 43 | 0 | Blender-headless: build a clean LOW-POLY helical microbot proxy for the 20k swarm. |
| `blender_demo/scripts/join_parts.py` | 41 | 0 | Blender-headless: join a multi-part downloaded model (model_0.obj..model_N.obj in a |
| `blender_demo/scripts/make_master_sheet.py` | 41 | 0 | One master contact sheet of the ENTIRE consolidated ASSET_LIBRARY. |
| `blender_demo/scripts/make_bot_lod.py` | 40 | 0 | Blender-headless: build a low-poly Microbot LOD for 20k-instance swarm rendering. |
| `blender_demo/scripts/capture_anim.py` | 39 | 0 | Capture the live swarm stream to raw binary per-frame animation data (no pickle): |
| `blender_demo/scripts/make_contact_sheet.py` | 38 | 0 | Tile the hero-asset thumbnails into one labeled contact sheet. |
| `scripts/find_tumor_vessels.py` | 32 | 0 | **none — no module docstring** |
| `blender_demo/scripts/dump_scene.py` | 29 | 0 | Open each .blend passed after -- and report what's actually inside it |
| `blender/blender_find_gray.py` | 23 | 0 | **none — no module docstring** |
| `blender_demo/scripts/debug_rbc.py` | 20 | 0 | **none — no module docstring** |
| `blender_demo/scripts/dump_transforms.py` | 19 | 0 | Read-only: open each .blend after -- and print transforms of the key objects |
| `blender_demo/scripts/render_real_scene.py` | 18 | 0 | Read-only beauty render of Sid's edited base scene (opaque real artery, so no |
| `blender/blender_get_tumor_pos.py` | 17 | 0 | **none — no module docstring** |
| `blender_demo/scripts/decimate_artery.py` | 15 | 0 | One-time: bake a decimated LOD artery (~150k) from the full-res master (1.9M). |
| `blender_demo/scripts/render_base_light.py` | 15 | 0 | Light proof render of the already-saved base scene (small framebuffer keeps GPU |

## PRODUCTION set — the files every benchmark number depends on

| file | lines | dead symbols | declared purpose |
|---|---:|---:|---|
| `ai_models.py` | 285 | 4 | ANLS AI Models |
| `artery.py` | 177 | 0 | ANLS Artery Model |
| `blood.py` | 178 | 0 | ANLS Blood Flow Model |
| `bot.py` | 504 | 0 | ANLS Bot Model |
| `constants.py` | 385 | 0 | ANLS Physical Constants |
| `emf_environment.py` | 242 | 1 | Back-EMF Magnetic Field Environment for PPO Training |
| `forces.py` | 703 | 2 | ANLS Force Library |
| `immune.py` | 304 | 0 | ANLS Immune System Model |
| `interstitial.py` | 561 | 2 | **none — no module docstring** |
| `lysis.py` | 187 | 0 | ANLS Lysis Model — Cumulative Fatigue |
| `ppo_integration.py` | 314 | 1 | **none — no module docstring** |
| `sim_engine.py` | 1574 | 3 | **none — no module docstring** |
| `stream.py` | 116 | 0 | ANLS live position stream — vectorized 3D projection + ZeroMQ publisher. |
| `traffic.py` | 72 | 0 | **none — no module docstring** |
| `tumor.py` | 356 | 0 | ANLS Tumor Model |

## Full classification

| file | class | lines | purpose |
|---|---|---:|---|
| `archive/anls_full_test.py` | ARCHIVE | 710 | ANLS COMPREHENSIVE SIMULATION TEST |
| `archive/anls_major_update.py` | ARCHIVE | 716 | ANLS Major Update: Fenestration, Endothelial Gaps, Particle Systems |
| `archive/apply_all_fixes.py` | ARCHIVE | 728 | ANLS COMPREHENSIVE FIX — applies EVERYTHING at once. |
| `archive/compare_monolith.py` | ARCHIVE | 684 | ANLS MONOLITH vs MODULAR — COMPLETE COMPARISON |
| `archive/comprehensive_path_test.py` | ARCHIVE | 645 | ANLS Comprehensive Path & Physics Test |
| `archive/diagnose.py` | ARCHIVE | 246 | ANLS Quick Diagnostic — traces one bot through the artery WITHOUT running the sim. |
| `archive/diagnose_full.py` | ARCHIVE | 416 | ANLS COMPREHENSIVE DIAGNOSTIC — checks EVERYTHING |
| `archive/diagnose_interstitial.py` | ARCHIVE | 176 | COMPREHENSIVE DIAGNOSTIC: Why does standalone interstitial give 6.2 kills |
| `archive/fenestration_patch.py` | ARCHIVE | 16 | — |
| `archive/fix_all_5.py` | ARCHIVE | 189 | Fix all 5 issues in one shot. |
| `archive/fix_all_audit.py` | ARCHIVE | 377 | ANLS AUDIT FIX SCRIPT — ALL 51 FINDINGS |
| `archive/fix_all_simplifications.py` | ARCHIVE | 124 | Fix all code-level simplifications in one shot. |
| `archive/fix_branches.py` | ARCHIVE | 42 | — |
| `archive/fix_cap_speed.py` | ARCHIVE | 48 | Derive capillary speed from force balance instead of hardcoding. |
| `archive/fix_remaining_23.py` | ARCHIVE | 181 | Fix all 23 remaining audit items in one shot. |
| `archive/fix_tissue_grid.py` | ARCHIVE | 103 | Fix VoxelTumorGrid: adaptive size, healthy margin, correct ratios. |
| `archive/fix_tumor_3d.py` | ARCHIVE | 107 | Fix tumor.py: 1D sleeve → 3D sphere with radial stiffness. |
| `archive/full_diagnostic.py` | ARCHIVE | 259 | ANLS FULL SYSTEM DIAGNOSTIC — April 1, 2026 |
| `archive/ifp_dwell_corrected.py` | ARCHIVE | 29 | — |
| `archive/ifp_dwell_derivation.py` | ARCHIVE | 40 | — |
| `archive/live_trial.py` | ARCHIVE | 191 | LIVE TRIAL MODE — real-time simulation with full physics. |
| `archive/lockIn_physics.py` | ARCHIVE | 67 | ANLS Lock-In EMF Physics Derivation |
| `archive/master_fix.py` | ARCHIVE | 684 | ANLS MASTER FIX SCRIPT — All Remaining Issues |
| `archive/mega_audit.py` | ARCHIVE | 686 | ANLS MEGA AUDIT — COMPREHENSIVE FACT CHECK |
| `archive/mega_diagnostic.py` | ARCHIVE | 503 | REAL DIAGNOSTIC — validates physics from FIRST PRINCIPLES. |
| `archive/mega_diagnostic_v2.py` | ARCHIVE | 819 | ANLS MEGA DIAGNOSTIC v2 — Comprehensive Code Audit |
| `archive/new_forces_reference.py` | ARCHIVE | 328 | NEW PHYSICS FORCES |
| `archive/phase2_all_fixes.py` | ARCHIVE | 143 | Phase 2: All fixes simultaneously. |
| `archive/reference_monolith.py` | ARCHIVE | 4060 | ANLS v35.0 — Crash fixes + Rotational Drag + vdW + DLVO + Section Trials |
| `archive/remap_all_capillaries.py` | ARCHIVE | 166 | Find and trace ALL untraced capillary paths on the artery mesh. |
| `archive/retrace_gaps.py` | ARCHIVE | 74 | — |
| `archive/sensitivity_analysis.py` | ARCHIVE | 156 | ANLS Sensitivity Analysis |
| `archive/state_dump.py` | ARCHIVE | 191 | ANLS State Dump — Run this, paste output to audit chat. |
| `archive/surgical_fix.py` | ARCHIVE | 453 | ANLS SURGICAL FIX — Repairs + Wires All Forces |
| `archive/test_ai_models.py` | ARCHIVE | 117 | Tests for AI model architectures and loading. |
| `archive/test_artery.py` | ARCHIVE | 89 | Tests for artery module. |
| `archive/test_blood.py` | ARCHIVE | 120 | Tests for blood flow module. |
| `archive/test_bot.py` | ARCHIVE | 132 | Tests for bot module. |
| `archive/test_empirical.py` | ARCHIVE | 16 | — |
| `archive/test_forces.py` | ARCHIVE | 347 | Unit tests for ANLS force library. |
| `archive/test_hero.py` | ARCHIVE | 5 | — |
| `archive/test_interstitial.py` | ARCHIVE | 7 | — |
| `archive/test_sim_engine.py` | ARCHIVE | 144 | Integration tests for the simulation engine. |
| `archive/test_tumor_lysis_immune.py` | ARCHIVE | 233 | Tests for tumor, lysis, and immune modules. |
| `archive/trace_all_centerlines.py` | ARCHIVE | 382 | ANLS Vessel Centerline Tracer — Blender Headless Script |
| `archive/train_bc_then_ppo.py` | ARCHIVE | 164 | — |
| `archive/wire_everything.py` | ARCHIVE | 691 | WIRE EVERYTHING — connects all subsystems into sim_engine. |
| `archive/wire_grid_into_sim.py` | ARCHIVE | 76 | Wire VoxelTumorGrid into sim_engine.py and interstitial.py |
| `archive/wire_voxel_grid.py` | ARCHIVE | 226 | Port VoxelTumorGrid from monolith into tumor.py |
| `blender_demo/scripts/bot_geometry.py` | DEMO | 47 | Derive the microbot's TRUE geometric properties from its ACTUAL mesh points. |
| `blender_demo/scripts/build_scene_baked.py` | DEMO | 616 | BUILD THE FULL PHASE-1 SCENE, HEADLESS, AND SAVE IT AS A .blend THE USER JUST OPENS. |
| `blender_demo/scripts/build_tumor_scene.py` | DEMO | 298 | TUMOR CONTACT SCENE — the microbot at the cancer cell surface, with real assets and real textures. |
| `blender_demo/scripts/live_demo.py` | DEMO | 278 | ANLS LIVE DEMO — the real sim streamed into Blender, per-bot. |
| `blender_demo/scripts/live_demo_full.py` | DEMO | 716 | ANLS LIVE DEMO (FULL) — sim streamed into Blender with corkscrew spin, real blood, 4 cameras. |
| `blender_demo/scripts/live_demo_simple.py` | DEMO | 245 | ANLS LIVE DEMO (SIMPLE) — camera INSIDE the artery, following the bolus, bots at TRUE scale. |
| `blender_demo/scripts/open_phase1.py` | DEMO | 42 | Open the baked Phase-1 scene on a chosen camera. |
| `blender_demo/scripts/render_scene.py` | DEMO | 29 | Render an animation from the baked Phase-1 scene, with the correct visibility per camera. |
| `blender/blender_add_trajectory.py` | ORPHAN | 76 | Add hero trajectory + trace paths through ALL vessel objects in scene. |
| `blender/blender_anls_visualization.py` | ORPHAN | 390 | ANLS Blender Visualization v2 — correct scale + real arteriole tubes. |
| `blender/blender_export_objs.py` | ORPHAN | 52 | Export all cell models as OBJ with modifiers applied for physics computation. |
| `blender/blender_find_gray.py` | ORPHAN | 23 | — |
| `blender/blender_get_tumor_pos.py` | ORPHAN | 17 | — |
| `blender/blender_load_particles.py` | ORPHAN | 78 | ANLS Blender Particle System Loader |
| `blender/blender_particles.py` | ORPHAN | 127 | Blender script: Add RBC, WBC, platelet particle systems to vessels. |
| `blender/blender_particles_camera.py` | ORPHAN | 238 | Blender script: particle systems + camera path + bot animation |
| `blender/blender_trace_all_vessels.py` | ORPHAN | 207 | Trace paths through EVERY vessel segment in the mesh. |
| `blender/blender_visualize_grid.py` | ORPHAN | 246 | v5: Fix ALL issues. Clean ALL curves. 1.2cm SMOOTH blob. Healthy zones. Missing paths. |
| `blender_demo/scripts/anls_ui.py` | ORPHAN | 481 | ANLS PHASE-1 IN-BLENDER CONTROL PANEL. |
| `blender_demo/scripts/blender_live_subscriber.py` | ORPHAN | 88 | Blender LIVE subscriber — drives a live microbot swarm from run_swarm_fast's stream. |
| `blender_demo/scripts/blender_validate_stream.py` | ORPHAN | 62 | Blender-headless VALIDATION of the sim->Blender live data path (no viewport). |
| `blender_demo/scripts/bots_visible_render.py` | ORPHAN | 73 | Proof shot: 40K microbots instanced inside a TRANSLUCENT real artery, so the swarm |
| `blender_demo/scripts/build_all_library.py` | ORPHAN | 76 | Bring the remaining assets into the ONE consolidated ASSET_LIBRARY as clean .blends |
| `blender_demo/scripts/build_assets_blend.py` | ORPHAN | 54 | Headless: import the real ANLS assets, arrange, save to a .blend so it can be |
| `blender_demo/scripts/build_base_scene.py` | ORPHAN | 155 | Foundational ANLS base scene, LIGHT + sim-exact. |
| `blender_demo/scripts/build_closeup_anim.py` | ORPHAN | 152 | CLOSE-UP crowding: RBC/WBC/platelet at ACCURATE size advecting past a real microbot |
| `blender_demo/scripts/build_closeup_live.py` | ORPHAN | 208 | CLOSE-UP LIVE scene (GUI-navigable): real blood at TRUE density, artery wall visible, |
| `blender_demo/scripts/build_closeup_v2.py` | ORPHAN | 194 | CLOSE-UP v2 — the microbot SWIMS + CORKSCREWS (real physics), circulating cells drift past. |
| `blender_demo/scripts/build_margination_view.py` | ORPHAN | 160 | MARGINATION VIEW — the physically-correct blood layering, visible in one shot. |
| `blender_demo/scripts/build_overview_anim.py` | ORPHAN | 107 | OVERVIEW animation: the real captured microbot swarm trajectory streaming through the |
| `blender_demo/scripts/build_scene_real.py` | ORPHAN | 96 | CORRECTED base scene: the REAL full-detail artery (523-curve tree, no tube, no decimation) |
| `blender_demo/scripts/build_swarm_asy.py` | ORPHAN | 92 | Fresh view scene with the REAL Microbot_Asy (128k faces) instanced at ACCURATE physical |
| `blender_demo/scripts/build_swarm_view.py` | ORPHAN | 81 | Build a VIEWABLE swarm scene for Sid to navigate: his real base scene (artery + coil + |
| `blender_demo/scripts/capture_and_verify.py` | ORPHAN | 72 | Subscribe to the LIVE bot stream, capture every frame, then verify each bot |
| `blender_demo/scripts/capture_anim.py` | ORPHAN | 39 | Capture the live swarm stream to raw binary per-frame animation data (no pickle): |
| `blender_demo/scripts/catalog_blends.py` | ORPHAN | 65 | Catalogue EVERY .blend: list objects/meshes/materials/images/collections WITHOUT |
| `blender_demo/scripts/catalogue_scene.py` | ORPHAN | 68 | Phase-1 catalogue: ONE of each main element (microbot, RBC, WBC, platelet) placed inside |
| `blender_demo/scripts/cell_flow.py` | ORPHAN | 75 | Cell advection (real physics): seed RBC/WBC/platelet in a vessel segment at accurate |
| `blender_demo/scripts/debug_rbc.py` | ORPHAN | 20 | — |
| `blender_demo/scripts/decimate_artery.py` | ORPHAN | 15 | One-time: bake a decimated LOD artery (~150k) from the full-res master (1.9M). |
| `blender_demo/scripts/diagnose_reshoot.py` | ORPHAN | 61 | Diagnose the blank/dark assets: print real dims (detect flat discs) and re-shoot |
| `blender_demo/scripts/dump_scene.py` | ORPHAN | 29 | Open each .blend passed after -- and report what's actually inside it |
| `blender_demo/scripts/dump_transforms.py` | ORPHAN | 19 | Read-only: open each .blend after -- and print transforms of the key objects |
| `blender_demo/scripts/extract_and_shoot.py` | ORPHAN | 60 | Extract ONE object (with its materials/textures) from a source .blend into a clean |
| `blender_demo/scripts/extract_library.py` | ORPHAN | 82 | Harvest the best version of each hero asset into its own clean, named .blend |
| `blender_demo/scripts/join_parts.py` | ORPHAN | 41 | Blender-headless: join a multi-part downloaded model (model_0.obj..model_N.obj in a |
| `blender_demo/scripts/make_bot_lod.py` | ORPHAN | 40 | Blender-headless: build a low-poly Microbot LOD for 20k-instance swarm rendering. |
| `blender_demo/scripts/make_bot_lod_from_real.py` | ORPHAN | 66 | Blender-headless: build the swarm LOD from SID'S REAL Microbot_Asy (not a fabricated |
| `blender_demo/scripts/make_bot_proxy.py` | ORPHAN | 43 | Blender-headless: build a clean LOW-POLY helical microbot proxy for the 20k swarm. |
| `blender_demo/scripts/make_coil_hero.py` | ORPHAN | 50 | Replace the 6-face 'Portable Coil' stub with the REAL joined Helmholtz coil. |
| `blender_demo/scripts/make_contact_sheet.py` | ORPHAN | 38 | Tile the hero-asset thumbnails into one labeled contact sheet. |
| `blender_demo/scripts/make_master_sheet.py` | ORPHAN | 41 | One master contact sheet of the ENTIRE consolidated ASSET_LIBRARY. |
| `blender_demo/scripts/open_assets_scene.py` | ORPHAN | 56 | Open the real ANLS assets in the Blender GUI so Sid can inspect them live. |
| `blender_demo/scripts/render_base_light.py` | ORPHAN | 15 | Light proof render of the already-saved base scene (small framebuffer keeps GPU |
| `blender_demo/scripts/render_bot_check.py` | ORPHAN | 54 | Compare the bot LOD (voxel-remesh) against the full-detail original, 3/4 view, |
| `blender_demo/scripts/render_real_scene.py` | ORPHAN | 18 | Read-only beauty render of Sid's edited base scene (opaque real artery, so no |
| `blender_demo/scripts/render_sample.py` | ORPHAN | 108 | Blender-headless EEVEE render of the real ANLS assets — a quick 'cast of characters' |
| `blender_demo/scripts/render_verify.py` | ORPHAN | 88 | Blender-headless EEVEE verification sheet of the ASSEMBLED / processed assets, so we can |
| `blender_demo/scripts/reshoot_cells.py` | ORPHAN | 49 | Re-shoot the micron-scale cell templates by scaling MESH DATA (vertices) to unit |
| `blender_demo/scripts/safe_blender.py` | ORPHAN | 66 | safe_blender.py — run Blender HEADLESS with continuous RAM monitoring + auto-kill. |
| `blender_demo/scripts/stress_density.py` | ORPHAN | 84 | STRESS TEST: how big a chunk of TRUE-density blood (5.85um spacing) can we render before |
| `blender_demo/scripts/test_live_demo_stack.py` | ORPHAN | 73 | Test the ACTUAL live-demo stack cost: the real scene (1.9M artery + coil + probe) |
| `scripts/blood_particles.py` | ORPHAN | 260 | Blood cell particle system — numpy-vectorized. |
| `scripts/ecm_speed_derivation.py` | ORPHAN | 90 | Derivation of ECM traversal speed using Brinkman hydrodynamics and Ogston steric hindrance. |
| `scripts/ecm_stepout_derivation.py` | ORPHAN | 208 | Standalone ECM step-out derivation for ANLS. |
| `scripts/find_tumor_vessels.py` | ORPHAN | 32 | — |
| `scripts/generate_report.py` | ORPHAN | 115 | — |
| `scripts/map_endpoints.py` | ORPHAN | 72 | — |
| `ai_models.py` | PRODUCTION | 285 | ANLS AI Models |
| `artery.py` | PRODUCTION | 177 | ANLS Artery Model |
| `blood.py` | PRODUCTION | 178 | ANLS Blood Flow Model |
| `bot.py` | PRODUCTION | 504 | ANLS Bot Model |
| `constants.py` | PRODUCTION | 385 | ANLS Physical Constants |
| `emf_environment.py` | PRODUCTION | 242 | Back-EMF Magnetic Field Environment for PPO Training |
| `forces.py` | PRODUCTION | 703 | ANLS Force Library |
| `immune.py` | PRODUCTION | 304 | ANLS Immune System Model |
| `interstitial.py` | PRODUCTION | 561 | — |
| `lysis.py` | PRODUCTION | 187 | ANLS Lysis Model — Cumulative Fatigue |
| `ppo_integration.py` | PRODUCTION | 314 | — |
| `sim_engine.py` | PRODUCTION | 1574 | — |
| `stream.py` | PRODUCTION | 116 | ANLS live position stream — vectorized 3D projection + ZeroMQ publisher. |
| `traffic.py` | PRODUCTION | 72 | — |
| `tumor.py` | PRODUCTION | 356 | ANLS Tumor Model |
| `blender_demo/scripts/capture_stream.py` | TOOLING | 66 | Capture the live sim stream to disk, INCLUDING bot_id, so a Blender scene can be baked from a |
| `make_demo_video.py` | TOOLING | 100 | Quick demo video from the live ANLS position stream (no Blender). |
| `sim_dashboard.py` | TOOLING | 82 | ANLS live sim dashboard — barebones foundational interface. |
| `stream_receiver.py` | TOOLING | 74 | Standalone test receiver for the ANLS live bot-position stream (no Blender). |
| `tools/audit_inventory.py` | TOOLING | 176 | CODE INVENTORY AUDIT — every symbol in the repo gets a determined purpose and a usage verdict. |
| `tools/audit_reachability.py` | TOOLING | 171 | AUDIT PASS 2 — REACHABILITY. Give every file an exact purpose, and prove what is orphaned. |
| `training/retrain_coil_final.py` | TRAINING | 307 | FINAL PPO COIL RETRAIN |
| `training/retrain_ppo.py` | TRAINING | 254 | PPO RETRAIN — uses EXACT features from sim_engine branch decision points. |
| `training/train_ppo.py` | TRAINING | 26 | — |
| `training/train_ppo_3d.py` | TRAINING | 194 | — |
| `training/train_ppo_real.py` | TRAINING | 133 | REAL PPO with full physics feedback. |
| `training/train_ppo_real_coil.py` | TRAINING | 432 | REAL PPO — Controls magnetic coil based on raw EMF feedback. |
| `training/train_ppo_v2.py` | TRAINING | 341 | PPO v2 — Trained on correct simulation physics. |
| `training/train_ppo_v2_emf.py` | TRAINING | 131 | PPO v2 — trains on EMF gym environment with 19-dim state, 5 actions. |
| `training/train_ppo_v3.py` | TRAINING | 329 | PPO v3 — Physically accurate training environment. |
| `training/train_ppo_v3_real.py` | TRAINING | 379 | PPO v3-REAL — physically faithful training env where the AI genuinely matters. |
| `training/train_swarm_ppo.py` | TRAINING | 287 | SWARM COIL PPO — Controls ONE magnetic coil for ALL bots simultaneously. |