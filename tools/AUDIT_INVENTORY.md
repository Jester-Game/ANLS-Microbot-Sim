# CODE INVENTORY AUDIT — every symbol, its purpose, and whether anything uses it

Generated mechanically by `tools/audit_inventory.py` (ast parse + repo-wide cross-reference). No files were modified.

- Python files: **150**
- Total lines: **35,072**
- Symbols defined: **1660**
- Functions/classes with NO reference anywhere but their own file: **162**


> `DEAD?` means no reference was found outside the defining file and no in-file call was detected. It is a CANDIDATE for removal or wiring, not proof: dynamic dispatch, getattr, and Blender operator registration are invisible to a static parse. Every one must be confirmed by hand before acting.


## Files by role

| file | lines | module purpose (first docstring line) |
|---|---:|---|
| `archive/reference_monolith.py` | 4060 | ANLS v35.0 — Crash fixes + Rotational Drag + vdW + DLVO + Section Trials |
| `sim_engine.py` | 1693 | ANLS SIMULATION ENGINE — the three run paths, and which one the numbers come from. |
| `archive/mega_diagnostic_v2.py` | 819 | ANLS MEGA DIAGNOSTIC v2 — Comprehensive Code Audit |
| `archive/apply_all_fixes.py` | 728 | ANLS COMPREHENSIVE FIX — applies EVERYTHING at once. |
| `archive/anls_major_update.py` | 716 | ANLS Major Update: Fenestration, Endothelial Gaps, Particle Systems |
| `blender_demo/scripts/live_demo_full.py` | 716 | ANLS LIVE DEMO (FULL) — sim streamed into Blender with corkscrew spin, real blood, 4 cameras. |
| `archive/anls_full_test.py` | 710 | ANLS COMPREHENSIVE SIMULATION TEST |
| `forces.py` | 703 | ANLS Force Library |
| `archive/wire_everything.py` | 691 | WIRE EVERYTHING — connects all subsystems into sim_engine. |
| `archive/mega_audit.py` | 686 | ANLS MEGA AUDIT — COMPREHENSIVE FACT CHECK |
| `archive/compare_monolith.py` | 684 | ANLS MONOLITH vs MODULAR — COMPLETE COMPARISON |
| `archive/master_fix.py` | 684 | ANLS MASTER FIX SCRIPT — All Remaining Issues |
| `archive/comprehensive_path_test.py` | 645 | ANLS Comprehensive Path & Physics Test |
| `blender_demo/scripts/build_scene_baked.py` | 616 | BUILD THE FULL PHASE-1 SCENE, HEADLESS, AND SAVE IT AS A .blend THE USER JUST OPENS. |
| `interstitial.py` | 606 | ANLS INTERSTITIAL KILL MODEL — what actually decides a cell lives or dies. |
| `bot.py` | 504 | ANLS Bot Model |
| `archive/mega_diagnostic.py` | 503 | REAL DIAGNOSTIC — validates physics from FIRST PRINCIPLES. |
| `blender_demo/scripts/anls_ui.py` | 481 | ANLS PHASE-1 IN-BLENDER CONTROL PANEL. |
| `archive/surgical_fix.py` | 453 | ANLS SURGICAL FIX — Repairs + Wires All Forces |
| `training/train_ppo_real_coil.py` | 432 | REAL PPO — Controls magnetic coil based on raw EMF feedback. |
| `archive/diagnose_full.py` | 416 | ANLS COMPREHENSIVE DIAGNOSTIC — checks EVERYTHING |
| `constants.py` | 394 | ANLS Physical Constants |
| `blender/blender_anls_visualization.py` | 390 | ANLS Blender Visualization v2 — correct scale + real arteriole tubes. |
| `archive/trace_all_centerlines.py` | 382 | ANLS Vessel Centerline Tracer — Blender Headless Script |
| `training/train_ppo_v3_real.py` | 379 | PPO v3-REAL — physically faithful training env where the AI genuinely matters. |
| `archive/fix_all_audit.py` | 377 | ANLS AUDIT FIX SCRIPT — ALL 51 FINDINGS |
| `tumor.py` | 356 | ANLS Tumor Model |
| `archive/test_forces.py` | 347 | Unit tests for ANLS force library. |
| `training/train_ppo_v2.py` | 341 | PPO v2 — Trained on correct simulation physics. |
| `training/train_ppo_v3.py` | 333 | PPO v3 — Physically accurate training environment. |
| `ppo_integration.py` | 329 | ANLS PPO CONTROLLER DEPLOYMENT — loading the policy and turning a state into a coil command. |
| `archive/new_forces_reference.py` | 328 | NEW PHYSICS FORCES |
| `training/retrain_coil_final.py` | 307 | FINAL PPO COIL RETRAIN |
| `immune.py` | 304 | ANLS Immune System Model |
| `blender_demo/scripts/build_tumor_scene.py` | 298 | TUMOR CONTACT SCENE — the microbot at the cancer cell surface, with real assets and real textures. |
| `training/train_swarm_ppo.py` | 287 | SWARM COIL PPO — Controls ONE magnetic coil for ALL bots simultaneously. |
| `ai_models.py` | 285 | ANLS AI Models |
| `blender_demo/scripts/live_demo.py` | 278 | ANLS LIVE DEMO — the real sim streamed into Blender, per-bot. |
| `_QUARANTINE/scripts/blood_particles.py` | 260 | Blood cell particle system — numpy-vectorized. |
| `archive/full_diagnostic.py` | 259 | ANLS FULL SYSTEM DIAGNOSTIC — April 1, 2026 |
| `training/retrain_ppo.py` | 254 | PPO RETRAIN — uses EXACT features from sim_engine branch decision points. |
| `archive/diagnose.py` | 246 | ANLS Quick Diagnostic — traces one bot through the artery WITHOUT running the sim. |
| `blender/blender_visualize_grid.py` | 246 | v5: Fix ALL issues. Clean ALL curves. 1.2cm SMOOTH blob. Healthy zones. Missing paths. |
| `blender_demo/scripts/live_demo_simple.py` | 245 | ANLS LIVE DEMO (SIMPLE) — camera INSIDE the artery, following the bolus, bots at TRUE scale. |
| `emf_environment.py` | 242 | Back-EMF Magnetic Field Environment for PPO Training |
| `blender/blender_particles_camera.py` | 238 | Blender script: particle systems + camera path + bot animation |
| `archive/test_tumor_lysis_immune.py` | 233 | Tests for tumor, lysis, and immune modules. |
| `archive/wire_voxel_grid.py` | 226 | Port VoxelTumorGrid from monolith into tumor.py |
| `artery.py` | 213 | ANLS Artery Model |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py` | 208 | CLOSE-UP LIVE scene (GUI-navigable): real blood at TRUE density, artery wall visible, |
| `scripts/ecm_stepout_derivation.py` | 208 | Standalone ECM step-out derivation for ANLS. |
| `blender/blender_trace_all_vessels.py` | 207 | Trace paths through EVERY vessel segment in the mesh. |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` | 194 | CLOSE-UP v2 — the microbot SWIMS + CORKSCREWS (real physics), circulating cells drift past. |
| `training/train_ppo_3d.py` | 194 | **NO MODULE DOCSTRING — purpose undeclared** |
| `archive/live_trial.py` | 191 | LIVE TRIAL MODE — real-time simulation with full physics. |
| `archive/state_dump.py` | 191 | ANLS State Dump — Run this, paste output to audit chat. |
| `archive/fix_all_5.py` | 189 | Fix all 5 issues in one shot. |
| `lysis.py` | 187 | ANLS Lysis Model — Cumulative Fatigue |
| `archive/fix_remaining_23.py` | 181 | Fix all 23 remaining audit items in one shot. |
| `blood.py` | 178 | ANLS Blood Flow Model |
| `archive/diagnose_interstitial.py` | 176 | COMPREHENSIVE DIAGNOSTIC: Why does standalone interstitial give 6.2 kills |
| `tools/audit_inventory.py` | 176 | CODE INVENTORY AUDIT — every symbol in the repo gets a determined purpose and a usage verdict. |
| `tools/audit_reachability.py` | 171 | AUDIT PASS 2 — REACHABILITY. Give every file an exact purpose, and prove what is orphaned. |
| `tools/verify_tumor_geometry.py` | 169 | VERIFY THE TUMOUR GEOMETRY CLAIMS. Every number CLAUDE.md states about gates and capillary |
| `archive/remap_all_capillaries.py` | 166 | Find and trace ALL untraced capillary paths on the artery mesh. |
| `archive/train_bc_then_ppo.py` | 164 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/build_margination_view.py` | 160 | MARGINATION VIEW — the physically-correct blood layering, visible in one shot. |
| `archive/sensitivity_analysis.py` | 156 | ANLS Sensitivity Analysis |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py` | 155 | Foundational ANLS base scene, LIGHT + sim-exact. |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py` | 152 | CLOSE-UP crowding: RBC/WBC/platelet at ACCURATE size advecting past a real microbot |
| `archive/test_sim_engine.py` | 144 | Integration tests for the simulation engine. |
| `archive/phase2_all_fixes.py` | 143 | Phase 2: All fixes simultaneously. |
| `training/train_ppo_real.py` | 133 | REAL PPO with full physics feedback. |
| `archive/test_bot.py` | 132 | Tests for bot module. |
| `training/train_ppo_v2_emf.py` | 131 | PPO v2 — trains on EMF gym environment with 19-dim state, 5 actions. |
| `blender/blender_particles.py` | 127 | Blender script: Add RBC, WBC, platelet particle systems to vessels. |
| `archive/fix_all_simplifications.py` | 124 | Fix all code-level simplifications in one shot. |
| `archive/test_blood.py` | 120 | Tests for blood flow module. |
| `archive/test_ai_models.py` | 117 | Tests for AI model architectures and loading. |
| `stream.py` | 116 | ANLS live position stream — vectorized 3D projection + ZeroMQ publisher. |
| `_QUARANTINE/scripts/generate_report.py` | 115 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/render_sample.py` | 108 | Blender-headless EEVEE render of the real ANLS assets — a quick 'cast of characters' |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` | 107 | OVERVIEW animation: the real captured microbot swarm trajectory streaming through the |
| `archive/fix_tumor_3d.py` | 107 | Fix tumor.py: 1D sleeve → 3D sphere with radial stiffness. |
| `archive/fix_tissue_grid.py` | 103 | Fix VoxelTumorGrid: adaptive size, healthy margin, correct ratios. |
| `make_demo_video.py` | 100 | Quick demo video from the live ANLS position stream (no Blender). |
| `blender_demo/scripts/build_scene_real.py` | 96 | CORRECTED base scene: the REAL full-detail artery (523-curve tree, no tube, no decimation) |
| `blender_demo/scripts/build_swarm_asy.py` | 92 | Fresh view scene with the REAL Microbot_Asy (128k faces) instanced at ACCURATE physical |
| `scripts/ecm_speed_derivation.py` | 90 | Derivation of ECM traversal speed using Brinkman hydrodynamics and Ogston steric hindrance. |
| `archive/test_artery.py` | 89 | Tests for artery module. |
| `blender_demo/scripts/blender_live_subscriber.py` | 88 | Blender LIVE subscriber — drives a live microbot swarm from run_swarm_fast's stream. |
| `blender_demo/scripts/render_verify.py` | 88 | Blender-headless EEVEE verification sheet of the ASSEMBLED / processed assets, so we can |
| `traffic.py` | 85 | ANLS CAPILLARY TRAFFIC MANAGER — how many bots may occupy a capillary at once. |
| `blender_demo/scripts/stress_density.py` | 84 | STRESS TEST: how big a chunk of TRUE-density blood (5.85um spacing) can we render before |
| `blender_demo/scripts/extract_library.py` | 82 | Harvest the best version of each hero asset into its own clean, named .blend |
| `sim_dashboard.py` | 82 | ANLS live sim dashboard — barebones foundational interface. |
| `blender_demo/scripts/build_swarm_view.py` | 81 | Build a VIEWABLE swarm scene for Sid to navigate: his real base scene (artery + coil + |
| `_QUARANTINE/blender/blender_load_particles.py` | 78 | ANLS Blender Particle System Loader |
| `archive/wire_grid_into_sim.py` | 76 | Wire VoxelTumorGrid into sim_engine.py and interstitial.py |
| `blender/blender_add_trajectory.py` | 76 | Add hero trajectory + trace paths through ALL vessel objects in scene. |
| `blender_demo/scripts/build_all_library.py` | 76 | Bring the remaining assets into the ONE consolidated ASSET_LIBRARY as clean .blends |
| `_QUARANTINE/blender_demo/scripts/cell_flow.py` | 75 | Cell advection (real physics): seed RBC/WBC/platelet in a vessel segment at accurate |
| `archive/retrace_gaps.py` | 74 | **NO MODULE DOCSTRING — purpose undeclared** |
| `stream_receiver.py` | 74 | Standalone test receiver for the ANLS live bot-position stream (no Blender). |
| `blender_demo/scripts/bots_visible_render.py` | 73 | Proof shot: 40K microbots instanced inside a TRANSLUCENT real artery, so the swarm |
| `blender_demo/scripts/test_live_demo_stack.py` | 73 | Test the ACTUAL live-demo stack cost: the real scene (1.9M artery + coil + probe) |
| `blender_demo/scripts/capture_and_verify.py` | 72 | Subscribe to the LIVE bot stream, capture every frame, then verify each bot |
| `scripts/map_endpoints.py` | 72 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/catalogue_scene.py` | 68 | Phase-1 catalogue: ONE of each main element (microbot, RBC, WBC, platelet) placed inside |
| `archive/lockIn_physics.py` | 67 | ANLS Lock-In EMF Physics Derivation |
| `blender_demo/scripts/capture_stream.py` | 66 | Capture the live sim stream to disk, INCLUDING bot_id, so a Blender scene can be baked from a |
| `blender_demo/scripts/make_bot_lod_from_real.py` | 66 | Blender-headless: build the swarm LOD from SID'S REAL Microbot_Asy (not a fabricated |
| `blender_demo/scripts/safe_blender.py` | 66 | safe_blender.py — run Blender HEADLESS with continuous RAM monitoring + auto-kill. |
| `blender_demo/scripts/catalog_blends.py` | 65 | Catalogue EVERY .blend: list objects/meshes/materials/images/collections WITHOUT |
| `blender_demo/scripts/blender_validate_stream.py` | 62 | Blender-headless VALIDATION of the sim->Blender live data path (no viewport). |
| `blender_demo/scripts/diagnose_reshoot.py` | 61 | Diagnose the blank/dark assets: print real dims (detect flat discs) and re-shoot |
| `blender_demo/scripts/extract_and_shoot.py` | 60 | Extract ONE object (with its materials/textures) from a source .blend into a clean |
| `blender_demo/scripts/open_assets_scene.py` | 56 | Open the real ANLS assets in the Blender GUI so Sid can inspect them live. |
| `blender_demo/scripts/build_assets_blend.py` | 54 | Headless: import the real ANLS assets, arrange, save to a .blend so it can be |
| `blender_demo/scripts/render_bot_check.py` | 54 | Compare the bot LOD (voxel-remesh) against the full-detail original, 3/4 view, |
| `blender/blender_export_objs.py` | 52 | Export all cell models as OBJ with modifiers applied for physics computation. |
| `blender_demo/scripts/make_coil_hero.py` | 50 | Replace the 6-face 'Portable Coil' stub with the REAL joined Helmholtz coil. |
| `blender_demo/scripts/reshoot_cells.py` | 49 | Re-shoot the micron-scale cell templates by scaling MESH DATA (vertices) to unit |
| `archive/fix_cap_speed.py` | 48 | Derive capillary speed from force balance instead of hardcoding. |
| `blender_demo/scripts/bot_geometry.py` | 47 | Derive the microbot's TRUE geometric properties from its ACTUAL mesh points. |
| `blender_demo/scripts/make_bot_proxy.py` | 43 | Blender-headless: build a clean LOW-POLY helical microbot proxy for the 20k swarm. |
| `archive/fix_branches.py` | 42 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/open_phase1.py` | 42 | Open the baked Phase-1 scene on a chosen camera. |
| `blender_demo/scripts/join_parts.py` | 41 | Blender-headless: join a multi-part downloaded model (model_0.obj..model_N.obj in a |
| `blender_demo/scripts/make_master_sheet.py` | 41 | One master contact sheet of the ENTIRE consolidated ASSET_LIBRARY. |
| `archive/ifp_dwell_derivation.py` | 40 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/make_bot_lod.py` | 40 | Blender-headless: build a low-poly Microbot LOD for 20k-instance swarm rendering. |
| `_QUARANTINE/blender_demo/scripts/capture_anim.py` | 39 | Capture the live swarm stream to raw binary per-frame animation data (no pickle): |
| `blender_demo/scripts/make_contact_sheet.py` | 38 | Tile the hero-asset thumbnails into one labeled contact sheet. |
| `_QUARANTINE/scripts/find_tumor_vessels.py` | 32 | **NO MODULE DOCSTRING — purpose undeclared** |
| `archive/ifp_dwell_corrected.py` | 29 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/dump_scene.py` | 29 | Open each .blend passed after -- and report what's actually inside it |
| `blender_demo/scripts/render_scene.py` | 29 | Render an animation from the baked Phase-1 scene, with the correct visibility per camera. |
| `training/train_ppo.py` | 26 | **NO MODULE DOCSTRING — purpose undeclared** |
| `_QUARANTINE/blender/blender_find_gray.py` | 23 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/debug_rbc.py` | 20 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/dump_transforms.py` | 19 | Read-only: open each .blend after -- and print transforms of the key objects |
| `blender_demo/scripts/render_real_scene.py` | 18 | Read-only beauty render of Sid's edited base scene (opaque real artery, so no |
| `_QUARANTINE/blender/blender_get_tumor_pos.py` | 17 | **NO MODULE DOCSTRING — purpose undeclared** |
| `archive/fenestration_patch.py` | 16 | **NO MODULE DOCSTRING — purpose undeclared** |
| `archive/test_empirical.py` | 16 | **NO MODULE DOCSTRING — purpose undeclared** |
| `blender_demo/scripts/decimate_artery.py` | 15 | One-time: bake a decimated LOD artery (~150k) from the full-res master (1.9M). |
| `blender_demo/scripts/render_base_light.py` | 15 | Light proof render of the already-saved base scene (small framebuffer keeps GPU |
| `archive/test_interstitial.py` | 7 | **NO MODULE DOCSTRING — purpose undeclared** |
| `archive/test_hero.py` | 5 | **NO MODULE DOCSTRING — purpose undeclared** |

## Candidate DEAD functions/classes (need a purpose, or removal)

| file:line | symbol | docstring |
|---|---|---|
| `ai_models.py:224` | `get_cnn` | Load tissue classifier CNN. |
| `ai_models.py:236` | `get_bc` | Load behavioral cloning navigator. |
| `ai_models.py:247` | `get_ppo` | Load PPO reinforcement learning agent. |
| `ai_models.py:257` | `get_unet` | Load U-Net segmentation model. |
| `archive/live_trial.py:35` | `LiveStepData` | All physics data at one timestep. |
| `archive/reference_monolith.py:117` | `__getattr__` | (none) |
| `archive/reference_monolith.py:1017` | `squeeze_drag` | (none) |
| `archive/reference_monolith.py:1057` | `swarm_emf_snr` | (none) |
| `archive/reference_monolith.py:1285` | `compute_ifp_force` | DEPRECATED — kept for backward API compatibility. Returns 0. |
| `archive/reference_monolith.py:1459` | `compute_lubrication_drag` | Lubrication-theory drag for close-fitting sphere moving axially in tube. |
| `archive/test_ai_models.py:18` | `test_torch_available` | PyTorch should be importable in chrono_env |
| `archive/test_ai_models.py:23` | `test_cnn_architecture` | CNN should accept 8 inputs and produce 4 class outputs |
| `archive/test_ai_models.py:32` | `test_cnn_param_count` | CNN should be small (~58KB) |
| `archive/test_ai_models.py:40` | `test_bc_architecture` | BC should accept 8 inputs and produce 4 action outputs |
| `archive/test_ai_models.py:49` | `test_ppo_architecture` | PPO should accept 12-dim state and produce policy + value |
| `archive/test_ai_models.py:59` | `test_ppo_policy_sums_to_one` | PPO policy output should be valid probability distribution |
| `archive/test_ai_models.py:68` | `test_ppo_act` | PPO act should return valid action, policy, and value |
| `archive/test_ai_models.py:79` | `test_unet_architecture` | U-Net should accept 1×256×256 and produce 7×256×256 |
| `archive/test_ai_models.py:88` | `test_unet_param_count` | U-Net should have ~31M parameters |
| `archive/test_ai_models.py:96` | `test_model_loader_status` | Model loader should report which files exist |
| `archive/test_ai_models.py:108` | `test_model_loader_missing_dir` | Loader with nonexistent dir should handle gracefully |
| `archive/test_artery.py:25` | `test_interpolate_midpoint` | Interpolation at midpoint should give middle values |
| `archive/test_artery.py:33` | `test_interpolate_clamp` | Out-of-range s should clamp to endpoints |
| `archive/test_artery.py:42` | `test_to_3d_centerline` | At r=0, position should be on centerline |
| `archive/test_artery.py:51` | `test_to_3d_offset` | At r>0, position should be off centerline |
| `archive/test_artery.py:59` | `test_wall_distance_center` | Bot at center should be ~R - BOT_R from wall |
| `archive/test_artery.py:66` | `test_wall_distance_near_wall` | Bot near wall should have small gap |
| `archive/test_artery.py:73` | `test_clamp_prevents_phasing` | Radial position beyond wall should be clamped back inside |
| `archive/test_artery.py:80` | `test_clamp_preserves_valid` | Valid position should not be changed |
| `archive/test_blood.py:11` | `test_blood_velocity_centerline` | Centerline velocity at t=0 should equal v_mean |
| `archive/test_blood.py:17` | `test_blood_velocity_wall_zero` | Velocity at wall should be zero (no-slip) |
| `archive/test_blood.py:23` | `test_blood_velocity_pulsatile` | Peak systole should exceed diastole |
| `archive/test_blood.py:31` | `test_local_viscosity_high_shear` | High shear rate in large vessel → ~3.5 mPa·s |
| `archive/test_blood.py:37` | `test_local_viscosity_small_vessel` | Small vessel should have lower effective viscosity (FL effect) |
| `archive/test_blood.py:44` | `test_shear_rate_wall` | Wall shear rate should be positive and reasonable |
| `archive/test_blood.py:51` | `test_pulsatile_radius_mean` | Time-averaged radius should be close to static radius |
| `archive/test_blood.py:63` | `test_pulsatile_radius_range` | Pulsatile radius should oscillate ±3% around static |
| `archive/test_blood.py:73` | `test_capillary_flow` | Capillary flow should be very slow |
| `archive/test_blood.py:80` | `test_reynolds_ulnar` | Ulnar artery Re should be < 1 (creeping flow) |
| `archive/test_blood.py:86` | `test_reynolds_capillary` | Capillary Re should be << 1 |
| `archive/test_blood.py:92` | `test_womersley_ulnar` | Ulnar artery Womersley number should be ~3-4 |
| `archive/test_blood.py:98` | `test_womersley_capillary` | Capillary Womersley should be << 1 (quasi-steady) |
| `archive/test_blood.py:109` | `test_dean_zero_curvature` | (none) |
| `archive/test_blood.py:113` | `test_dean_curved` | (none) |
| `archive/test_blood.py:118` | `test_dean_number_low` | (none) |
| `archive/test_bot.py:28` | `test_initial_state` | New bot should start in TRAVEL state |
| `archive/test_bot.py:38` | `test_state_names` | All states should have names |
| `archive/test_bot.py:44` | `test_coating_degrades` | Coating should degrade over time |
| `archive/test_bot.py:53` | `test_coating_halflife` | After 96 hours, coating should be ~50% |
| `archive/test_bot.py:61` | `test_immune_capture_rare` | With fresh coating, capture should be very rare |
| `archive/test_bot.py:74` | `test_evidence_accumulates_in_tumor` | Evidence should increase in tumor zone (high stiffness) |
| `archive/test_bot.py:81` | `test_evidence_decays_outside_tumor` | Evidence should decay outside tumor zone |
| `archive/test_bot.py:88` | `test_axial_velocity_positive` | Bot should move downstream (positive velocity) |
| `archive/test_bot.py:95` | `test_axial_velocity_cap_frozen` | In capillary, axial position should be frozen |
| `archive/test_bot.py:102` | `test_step_advances_time` | A single step should advance time by dt |
| `archive/test_bot.py:111` | `test_step_moves_bot` | Bot should change position after a step |
| `archive/test_bot.py:121` | `test_treatment_timeout` | Bot should deactivate after MAX_T_WALL |
| `archive/test_forces.py:19` | `test_magnetic_torque` | τ = m·B·sin(θ). m=1.19e-11, B=5e-3, θ=π/4 → ~4.2e-14 N·m |
| `archive/test_forces.py:25` | `test_helical_propulsion` | v = pitch × freq × slip. 5μm × 25Hz × 0.09 = 11.25 μm/s |
| `archive/test_forces.py:31` | `test_magnetic_gradient_force` | F = m·∇B. m=1.19e-11, ∇B=8.875 → ~1.056e-10 N |
| `archive/test_forces.py:37` | `test_stokes_drag` | F = 6π·η·r·v. η=3.5e-3, r=1.5e-6, v=100e-6 → ~9.9e-12 N |
| `archive/test_forces.py:43` | `test_casson_viscosity_high_shear` | At γ̇=1000 s⁻¹, Casson gives ~3.5-4.0 mPa·s |
| `archive/test_forces.py:49` | `test_casson_viscosity_low_shear` | At γ̇=10 s⁻¹, Casson gives higher viscosity ~8-15 mPa·s |
| `archive/test_forces.py:55` | `test_hertzian_contact_cancer` | DLC (170GPa) on cancer cell (500Pa), overlap 0.5μm → stress > 0 |
| `archive/test_forces.py:62` | `test_hertzian_no_overlap` | Zero or negative overlap → zero stress |
| `archive/test_forces.py:68` | `test_dlc_amplification` | 1000 Pa base × 7.5 = 7500 Pa |
| `archive/test_forces.py:73` | `test_dlc_amplification_range` | Check that 5-10× range gives expected bounds |
| `archive/test_forces.py:79` | `test_selectivity_mechanism` | THE KEY TEST: Cancer tissue 12kPa stiffness → DLC stress exceeds 35kPa kill threshold. |
| `archive/test_forces.py:119` | `test_womersley_centerline` | At centerline (r=0), velocity = v_mean × pulsatile factor |
| `archive/test_forces.py:125` | `test_womersley_wall` | At wall (r=R), velocity = 0 (no-slip) |
| `archive/test_forces.py:131` | `test_womersley_pulsatile` | Peak systole should exceed mean velocity |
| `archive/test_forces.py:140` | `test_fahraeus_capillary` | In 7μm capillary, viscosity should be ~60-70% of bulk |
| `archive/test_forces.py:146` | `test_fahraeus_large_vessel` | In large vessel (>300μm), no correction |
| `archive/test_forces.py:151` | `test_wall_friction` | F = μ·N. μ=0.30, N=1e-10 → 3e-11 |
| `archive/test_forces.py:157` | `test_vdw_attractive` | vdW force should be negative (attractive) and increase with smaller gap |
| `archive/test_forces.py:165` | `test_dlvo_repulsive` | DLVO should be repulsive and decay with distance |
| `archive/test_forces.py:173` | `test_vdw_dlvo_crossover` | DLVO repulsion should dominate at short range over vdW at ~1-2nm |
| `archive/test_forces.py:184` | `test_glycocalyx_far` | Beyond glycocalyx layer, no drag increase |
| `archive/test_forces.py:189` | `test_glycocalyx_close` | Inside glycocalyx, drag should increase significantly |
| `archive/test_forces.py:195` | `test_brownian_magnitude` | Brownian force should be ~0.08 pN for our bot |
| `archive/test_forces.py:219` | `test_rbc_no_blocking_wide_cap` | Wide capillary (low confinement) → no blocking |
| `archive/test_forces.py:226` | `test_rbc_blocking_tight_cap` | Tight capillary → some blocking events over many calls |
| `archive/test_forces.py:238` | `test_blood_collision_magnitude` | Collision force at typical velocity should be sub-pN |
| `archive/test_forces.py:245` | `test_immune_drag_fresh_coating` | Fresh coating (integrity=1) → no extra drag |
| `archive/test_forces.py:251` | `test_immune_drag_degraded` | Fully degraded coating → 6× drag |
| `archive/test_forces.py:257` | `test_gravity` | F = mg. m=8.2e-14, g=9.81 → ~8.04e-13 N |
| `archive/test_forces.py:263` | `test_gravity_vs_gradient` | Gravity should be <1% of magnetic gradient force |
| `archive/test_forces.py:271` | `test_ifp_center` | At tumor center, IFP = P_center |
| `archive/test_forces.py:277` | `test_ifp_edge` | At tumor edge, IFP → 0 |
| `archive/test_forces.py:283` | `test_ifp_outside` | Outside tumor, IFP = 0 |
| `archive/test_forces.py:288` | `test_viscoelastic_initial` | At t=0, stress = initial stress |
| `archive/test_forces.py:294` | `test_viscoelastic_decay` | After 1 time constant, stress drops to ~37% |
| `archive/test_forces.py:301` | `test_fatigue_fresh` | Zero contacts → full effectiveness |
| `archive/test_forces.py:306` | `test_fatigue_100_contacts` | After 100 contacts at 0.97 decay → ~4.8% effectiveness |
| `archive/test_forces.py:312` | `test_lubrication_far` | Far from wall → K ≈ 1 |
| `archive/test_forces.py:318` | `test_lubrication_close` | Very close to wall → high drag multiplier |
| `archive/test_forces.py:324` | `test_lubrication_cap` | Drag multiplier capped at 50 |
| `archive/test_forces.py:330` | `test_protein_corona_fresh` | At t=0, no corona → no drag increase |
| `archive/test_forces.py:336` | `test_protein_corona_20min` | At 20 min treatment time, corona drag increase should be tiny |
| `archive/test_forces.py:343` | `test_protein_corona_long_term` | After many half-lives, drag increase approaches 30% |
| `archive/test_sim_engine.py:33` | `test_engine_runs` | Engine should run without crashing |
| `archive/test_sim_engine.py:41` | `test_engine_multiple_heroes` | Multiple heroes should each produce a result |
| `archive/test_sim_engine.py:48` | `test_bot_moves_forward` | Bot should advance along artery |
| `archive/test_sim_engine.py:56` | `test_trajectory_recorded` | Trajectory should have entries |
| `archive/test_sim_engine.py:64` | `test_trajectory_3d` | Trajectory points should be 3D vectors |
| `archive/test_sim_engine.py:73` | `test_coating_degrades_over_time` | Coating should be slightly degraded after simulation |
| `archive/test_sim_engine.py:82` | `test_k_safety` | K+ should be safe for any reasonable number of kills |
| `archive/test_sim_engine.py:89` | `test_immune_can_capture` | With immune enabled, some bots should occasionally be captured |
| `archive/test_sim_engine.py:103` | `test_different_seeds_different_results` | Different seeds should produce different outcomes |
| `archive/test_sim_engine.py:113` | `test_summary_format` | Summary should contain expected keys |
| `archive/test_sim_engine.py:124` | `test_dt_convergence_smoke` | Smoke test for convergence: two different dt values should |
| `archive/test_tumor_lysis_immune.py:21` | `test_stiffness_in_tumor` | Tumor core should be ~12 kPa |
| `archive/test_tumor_lysis_immune.py:28` | `test_stiffness_healthy` | Far from tumor should be ~500 Pa |
| `archive/test_tumor_lysis_immune.py:35` | `test_stiffness_transition` | Stiffness should transition smoothly at tumor boundary |
| `archive/test_tumor_lysis_immune.py:43` | `test_is_in_tumor` | (none) |
| `archive/test_tumor_lysis_immune.py:49` | `test_cell_type_in_tumor` | Inside tumor, mostly cancer cells |
| `archive/test_tumor_lysis_immune.py:58` | `test_voxel_grid_creates` | (none) |
| `archive/test_tumor_lysis_immune.py:65` | `test_voxel_selectivity_initial` | (none) |
| `archive/test_tumor_lysis_immune.py:75` | `test_contact_stress_positive` | Contact with overlap should produce positive stress |
| `archive/test_tumor_lysis_immune.py:81` | `test_contact_stress_dlc_amplified` | DLC should amplify stress by 7.5× |
| `archive/test_tumor_lysis_immune.py:90` | `test_lysis_cancer_above_threshold` | Cancer cell with sufficient stress and time should lyse |
| `archive/test_tumor_lysis_immune.py:95` | `test_lysis_cancer_below_threshold` | Cancer cell below stress threshold should survive |
| `archive/test_tumor_lysis_immune.py:100` | `test_lysis_cancer_insufficient_time` | Cancer cell with insufficient contact time should survive |
| `archive/test_tumor_lysis_immune.py:105` | `test_lysis_healthy_safe` | Healthy cell should survive at cancer-killing stress levels |
| `archive/test_tumor_lysis_immune.py:110` | `test_squeeze_contact` | Bot squeezed in tight capillary should have overlap |
| `archive/test_tumor_lysis_immune.py:116` | `test_squeeze_no_contact` | Bot in wide capillary should have no overlap |
| `archive/test_tumor_lysis_immune.py:122` | `test_contact_probability_high_squeeze` | High squeeze ratio → high contact probability |
| `archive/test_tumor_lysis_immune.py:128` | `test_contact_probability_low_squeeze` | Low squeeze ratio → no contact |
| `archive/test_tumor_lysis_immune.py:134` | `test_k_tracker_safe` | 172K kills should be safe (148,000× below threshold) |
| `archive/test_tumor_lysis_immune.py:143` | `test_lysis_tracker` | (none) |
| `archive/test_tumor_lysis_immune.py:156` | `test_encounter_rate_positive` | Should have nonzero encounter rate |
| `archive/test_tumor_lysis_immune.py:162` | `test_evasion_fresh_coating` | Fresh coating should evade most encounters |
| `archive/test_tumor_lysis_immune.py:169` | `test_evasion_degraded_coating` | Degraded coating should fail more often |
| `archive/test_tumor_lysis_immune.py:176` | `test_tam_drag_outside_tumor` | No TAM drag outside tumor |
| `archive/test_tumor_lysis_immune.py:182` | `test_tam_drag_inside_tumor` | TAM drag should increase inside tumor |
| `archive/test_tumor_lysis_immune.py:189` | `test_damp_field` | DAMP signals should increase local immune activity |
| `archive/test_tumor_lysis_immune.py:200` | `test_damp_decay` | DAMP signals should decay over time |
| `archive/test_tumor_lysis_immune.py:208` | `test_fibrin_drag_fresh` | Fresh coating → no fibrin drag |
| `archive/test_tumor_lysis_immune.py:213` | `test_fibrin_drag_degraded` | Fully degraded → up to 2× drag |
| `archive/test_tumor_lysis_immune.py:219` | `test_coating_degrades` | Coating should degrade over time |
| `archive/test_tumor_lysis_immune.py:226` | `test_coating_halflife` | At 96 hours, coating should be ~50% |
| `blender_demo/scripts/anls_ui.py:177` | `execute` | (none) |
| `blender_demo/scripts/anls_ui.py:195` | `execute` | (none) |
| `blender_demo/scripts/anls_ui.py:468` | `unregister` | (none) |
| `blender_demo/scripts/live_demo_full.py:578` | `execute` | (none) |
| `emf_environment.py:54` | `emf_time_series` | Generate EMF time series (for CNN input). |
| `forces.py:652` | `vortex_lateral_force` | Lateral force on a bot from collective vortex. |
| `forces.py:673` | `swarm_spacing_check` | Check if bot density allows safe flow. |
| `interstitial.py:21` | `compute_wall_deformation` | Compute endothelial wall strain when bot enters capillary. |
| `interstitial.py:261` | `nearest_cell` | Find nearest living cell of any type. |
| `ppo_integration.py:67` | `load_real_ppo` | Load the 23-dim RealPPO model. |
| `sim_engine.py:177` | `SwarmResult` | Results from a full swarm simulation. |
| `sim_engine.py:807` | `run_swarm` | DEPRECATED — broken kill model (fatigue 184 Pa·s never reaches 4725 Pa·s threshold). |
| `sim_engine.py:1027` | `run_swarm_fast` | (none) |
| `tools/audit_inventory.py:66` | `visit_ClassDef` | (none) |
| `tools/audit_inventory.py:72` | `visit_Assign` | (none) |
| `tools/audit_inventory.py:80` | `visit_Name` | (none) |
| `tools/audit_inventory.py:83` | `visit_Attribute` | (none) |
| `tools/audit_inventory.py:86` | `visit_Import` | (none) |
| `tools/audit_inventory.py:90` | `visit_ImportFrom` | (none) |
| `training/retrain_coil_final.py:94` | `_cap_proximity` | (none) |
| `training/retrain_coil_final.py:99` | `_n_nearby` | (none) |

## Full symbol table

| file:line | kind | symbol | verdict | referenced by |
|---|---|---|---|---|
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:10` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:11` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:12` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:13` | const | `NPZ` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:14` | const | `OUT_BLEND` | USED | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/extract_and_shoot.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:15` | const | `OUT_PNG` | USED | `blender_demo/scripts/extract_and_shoot.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:16` | const | `RING` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:20` | def | `append_mesh` | USED-CROSSFILE | `blender_demo/scripts/build_scene_real.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:33` | def | `normalize_mesh` | USED-CROSSFILE | `blender_demo/scripts/build_scene_real.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:42` | def | `pbsdf` | USED-CROSSFILE | `blender_demo/scripts/build_scene_real.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:60` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:63` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py`, `training/retrain_coil_final.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:64` | const | `M` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/test_live_demo_stack.py` |
| `_QUARANTINE/blender_demo/scripts/build_base_scene.py:83` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/anls_major_update.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:11` | const | `NF` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:11` | const | `OUTNAME` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:11` | const | `STILL` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:12` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:13` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:14` | const | `RBCOBJ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/stress_density.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:15` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/decimate_artery.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:16` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:17` | const | `SCR` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:18` | const | `CELLPREF` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:22` | def | `unit_mesh_from_obj` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:41` | def | `mesh_from_blend` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:77` | def | `gn_instance` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:94` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_major_update.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:94` | const | `F` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/test_forces.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:113` | def | `setpts` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:116` | def | `upd` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py:144` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py`, `archive/comprehensive_path_test.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:22` | const | `OUTBLEND` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:22` | const | `NF` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:23` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:24` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:25` | const | `LODB` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/live_demo.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:26` | const | `RBCOBJ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/stress_density.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:27` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/decimate_artery.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:28` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:31` | const | `SPACING` | USED | `blender_demo/scripts/render_sample.py`, `blender_demo/scripts/stress_density.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:32` | const | `BOX` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:33` | const | `REVS` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:34` | const | `DT` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:35` | const | `V_PROP` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `training/train_ppo_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:36` | const | `RATIO` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:44` | def | `C` | USED-CROSSFILE | `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:48` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py`, `training/retrain_coil_final.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:68` | def | `load_join` | USED-INFILE | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:113` | const | `LOCAL_LONG` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:116` | def | `bot_state` | USED-CROSSFILE | `archive/live_trial.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_margination_view.py`, `traffic.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:132` | def | `grid_sites` | USED-INFILE | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:145` | const | `L2` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:157` | def | `make_points` | USED-INFILE | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_live.py:206` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py`, `archive/comprehensive_path_test.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:25` | const | `NF` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:25` | const | `OUTNAME` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:25` | const | `STILL` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `blender_demo/scripts/build_margination_view.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:26` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:27` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:28` | const | `RBCOBJ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/stress_density.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:29` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/decimate_artery.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:30` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:31` | const | `SCR` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:32` | const | `CELLPREF` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:35` | const | `REVS` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/build_margination_view.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:36` | const | `DT_BOT` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:37` | const | `FLOW_SLOWDOWN` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:38` | const | `V_PROP` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `training/train_ppo_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:48` | def | `tangent_at` | USED-INFILE | — |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:57` | def | `unit_mesh_from_obj` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:76` | def | `mesh_from_blend` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:117` | const | `LOCAL_LONG` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:120` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_major_update.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:120` | const | `F` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/test_forces.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:127` | const | `T0` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:133` | def | `gn_instance` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:149` | def | `setpts` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:152` | def | `upd` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py:186` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py`, `archive/comprehensive_path_test.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:10` | const | `NANIM` | USED | — |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:10` | const | `OUTNAME` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:10` | const | `CAM` | USED | `blender_demo/scripts/open_phase1.py`, `blender_demo/scripts/render_scene.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:11` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:12` | const | `BASE` | USED | `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/build_swarm_view.py`, `blender_demo/scripts/catalogue_scene.py`, `blender_demo/scripts/make_bot_lod.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:13` | const | `LODB` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/live_demo.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:14` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/decimate_artery.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:15` | const | `SCR` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:16` | const | `PREFIX` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/capture_stream.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:17` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py`, `archive/comprehensive_path_test.py` |
| `_QUARANTINE/blender_demo/scripts/build_overview_anim.py:68` | def | `upd` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `_QUARANTINE/blender_demo/scripts/capture_anim.py:10` | const | `PORT` | USED | `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `_QUARANTINE/blender_demo/scripts/capture_anim.py:10` | const | `PREFIX` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/capture_stream.py` |
| `_QUARANTINE/blender_demo/scripts/capture_anim.py:10` | const | `IDLE` | USED | `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py` |
| `_QUARANTINE/blender_demo/scripts/cell_flow.py:14` | const | `V_CENTER` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py` |
| `_QUARANTINE/blender_demo/scripts/cell_flow.py:15` | const | `HR` | USED | `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py` |
| `_QUARANTINE/blender_demo/scripts/cell_flow.py:23` | def | `col` | USED-CROSSFILE | `_QUARANTINE/blender/blender_get_tumor_pos.py`, `blender_demo/scripts/anls_ui.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/render_verify.py`, `make_demo_video.py` |
| `_QUARANTINE/blender_demo/scripts/cell_flow.py:49` | def | `project` | USED-INFILE | — |
| `_QUARANTINE/scripts/blood_particles.py:16` | class | `BloodParticleSystem` | USED-CROSSFILE | `archive/apply_all_fixes.py`, `archive/live_trial.py` |
| `_QUARANTINE/scripts/blood_particles.py:42` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `_QUARANTINE/scripts/blood_particles.py:60` | def | `generate` | USED-CROSSFILE | `archive/apply_all_fixes.py`, `archive/live_trial.py`, `archive/reference_monolith.py` |
| `_QUARANTINE/scripts/blood_particles.py:147` | def | `advance` | USED-CROSSFILE | `archive/live_trial.py`, `archive/reference_monolith.py` |
| `_QUARANTINE/scripts/blood_particles.py:152` | def | `collide` | USED-INFILE | — |
| `_QUARANTINE/scripts/blood_particles.py:213` | def | `decay_fatigue` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `_QUARANTINE/scripts/blood_particles.py:219` | def | `stats` | USED-CROSSFILE | `archive/reference_monolith.py`, `blender_demo/scripts/live_demo_full.py`, `lysis.py`, `sim_engine.py` |
| `ai_models.py:29` | const | `TORCH_AVAILABLE` | USED | `archive/test_ai_models.py` |
| `ai_models.py:31` | const | `TORCH_AVAILABLE` | USED | `archive/test_ai_models.py` |
| `ai_models.py:42` | class | `TissueCNN` | USED-CROSSFILE | `archive/reference_monolith.py`, `archive/test_ai_models.py`, `training/train_ppo_real_coil.py` |
| `ai_models.py:53` | def | `__init__` | USED-CROSSFILE | `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ai_models.py:62` | def | `forward` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `ai_models.py:66` | class | `BehavioralCloning` | USED-CROSSFILE | `archive/test_ai_models.py` |
| `ai_models.py:76` | def | `__init__` | USED-CROSSFILE | `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ai_models.py:84` | def | `forward` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `ai_models.py:88` | class | `PPOAgent` | USED-CROSSFILE | `archive/test_ai_models.py`, `archive/train_bc_then_ppo.py`, `ppo_integration.py`, `training/train_ppo.py`, `training/train_ppo_3d.py` |
| `ai_models.py:105` | def | `__init__` | USED-CROSSFILE | `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ai_models.py:117` | def | `forward` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `ai_models.py:123` | def | `act` | USED-CROSSFILE | `archive/reference_monolith.py`, `archive/test_ai_models.py` |
| `ai_models.py:131` | class | `ConvBlock` | USED-INFILE | — |
| `ai_models.py:132` | def | `__init__` | USED-CROSSFILE | `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ai_models.py:142` | def | `forward` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `ai_models.py:145` | class | `UNet` | USED-CROSSFILE | `archive/test_ai_models.py` |
| `ai_models.py:146` | def | `__init__` | USED-CROSSFILE | `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ai_models.py:163` | def | `forward` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `ai_models.py:179` | class | `ModelLoader` | USED-CROSSFILE | `archive/test_ai_models.py` |
| `ai_models.py:191` | def | `__init__` | USED-CROSSFILE | `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ai_models.py:198` | def | `_load` | USED-INFILE | — |
| `ai_models.py:224` | def | `get_cnn` | DEAD? | — |
| `ai_models.py:236` | def | `get_bc` | DEAD? | — |
| `ai_models.py:247` | def | `get_ppo` | DEAD? | — |
| `ai_models.py:257` | def | `get_unet` | DEAD? | — |
| `ai_models.py:274` | def | `status` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/test_ai_models.py` |
| `archive/anls_full_test.py:25` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_major_update.py`, `archive/comprehensive_path_test.py` |
| `archive/anls_full_test.py:50` | const | `T_START` | USED | — |
| `archive/anls_full_test.py:51` | const | `PASS` | USED | `archive/mega_diagnostic_v2.py` |
| `archive/anls_full_test.py:52` | const | `FAIL` | USED | `archive/mega_diagnostic_v2.py` |
| `archive/anls_full_test.py:53` | const | `FAILURES` | USED | — |
| `archive/anls_full_test.py:55` | def | `ok` | USED-CROSSFILE | `archive/master_fix.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py`, `blender_demo/scripts/live_demo_simple.py`, `tools/verify_tumor_geometry.py` |
| `archive/anls_full_test.py:60` | def | `bad` | USED-CROSSFILE | `archive/surgical_fix.py` |
| `archive/anls_full_test.py:152` | const | `TUMOR_CENTER_3D` | USED | `archive/anls_major_update.py` |
| `archive/anls_full_test.py:320` | def | `contacts_needed` | USED-INFILE | — |
| `archive/anls_major_update.py:44` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py` |
| `archive/anls_major_update.py:47` | const | `TUMOR_CENTER_3D` | USED | `archive/anls_full_test.py` |
| `archive/anls_major_update.py:48` | const | `TUMOR_RADIUS_M` | USED | `archive/comprehensive_path_test.py` |
| `archive/anls_major_update.py:49` | const | `TUMOR_RADIUS_INNER` | USED | — |
| `archive/anls_major_update.py:307` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:310` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:316` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:317` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:318` | const | `B` | USED | `archive/reference_monolith.py`, `artery.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py`, `stream.py` |
| `archive/anls_major_update.py:339` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:342` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:346` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:347` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:348` | const | `B` | USED | `archive/reference_monolith.py`, `artery.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py`, `stream.py` |
| `archive/anls_major_update.py:368` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:371` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:375` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:376` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:377` | const | `B` | USED | `archive/reference_monolith.py`, `artery.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py`, `stream.py` |
| `archive/anls_major_update.py:400` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:403` | const | `T` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/trace_all_centerlines.py` |
| `archive/anls_major_update.py:407` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:408` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/lockIn_physics.py`, `archive/reference_monolith.py` |
| `archive/anls_major_update.py:409` | const | `B` | USED | `archive/reference_monolith.py`, `artery.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py`, `stream.py` |
| `archive/compare_monolith.py:15` | const | `DLINE` | USED | `archive/mega_audit.py` |
| `archive/compare_monolith.py:16` | const | `LINE` | USED | `archive/mega_audit.py` |
| `archive/compare_monolith.py:24` | def | `section` | USED-CROSSFILE | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `archive/compare_monolith.py:29` | def | `compare` | USED-INFILE | — |
| `archive/compare_monolith.py:62` | def | `mono_has` | USED-INFILE | — |
| `archive/compare_monolith.py:67` | def | `mod_has` | USED-INFILE | — |
| `archive/comprehensive_path_test.py:39` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `archive/comprehensive_path_test.py:63` | const | `TUMOR_CENTER` | USED | `archive/diagnose.py`, `blender/blender_anls_visualization.py`, `blender/blender_visualize_grid.py`, `tools/verify_tumor_geometry.py` |
| `archive/comprehensive_path_test.py:64` | const | `TUMOR_RADIUS_M` | USED | `archive/anls_major_update.py` |
| `archive/comprehensive_path_test.py:66` | const | `CAP_BRANCH_IDS` | USED | — |
| `archive/comprehensive_path_test.py:78` | def | `test_pass` | USED-INFILE | — |
| `archive/comprehensive_path_test.py:82` | def | `test_fail` | USED-INFILE | — |
| `archive/diagnose.py:14` | const | `BOT_R` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py` |
| `archive/diagnose.py:15` | const | `PARENT_R` | USED | `sim_engine.py` |
| `archive/diagnose.py:16` | const | `TUMOR_CENTER` | USED | `archive/comprehensive_path_test.py`, `blender/blender_anls_visualization.py`, `blender/blender_visualize_grid.py`, `tools/verify_tumor_geometry.py` |
| `archive/diagnose.py:17` | const | `TUMOR_RADIUS` | USED | `archive/mega_diagnostic_v2.py`, `blender/blender_anls_visualization.py`, `blender/blender_visualize_grid.py`, `constants.py`, `tools/verify_tumor_geometry.py`, `tumor.py` |
| `archive/diagnose.py:18` | const | `E_TUMOR` | USED | — |
| `archive/diagnose.py:19` | const | `E_HEALTHY` | USED | `archive/reference_monolith.py` |
| `archive/diagnose.py:20` | const | `EVIDENCE_THRESHOLD` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/live_trial.py`, `archive/mega_audit.py` |
| `archive/diagnose.py:21` | const | `DLC` | USED | `archive/master_fix.py`, `archive/state_dump.py` |
| `archive/diagnose.py:22` | const | `E_DLC` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/fix_all_audit.py` |
| `archive/diagnose.py:23` | const | `F_GRAD` | USED | `archive/fix_all_audit.py`, `archive/master_fix.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py`, `constants.py`, `training/retrain_coil_final.py` |
| `archive/diagnose.py:24` | const | `BOT_SPEED` | USED | — |
| `archive/diagnose.py:25` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `archive/diagnose.py:26` | const | `ARTERY_LENGTH` | USED | `constants.py`, `sim_engine.py` |
| `archive/diagnose.py:29` | const | `FATIGUE_CANCER` | USED | — |
| `archive/diagnose.py:30` | const | `FATIGUE_HEALTHY` | USED | — |
| `archive/diagnose.py:31` | const | `CELL_SPACING` | USED | `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py` |
| `archive/diagnose.py:32` | const | `INTERSTITIAL_SPEED` | USED | — |
| `archive/diagnose.py:37` | const | `BRANCHES` | USED | — |
| `archive/diagnose.py:74` | def | `tissue_stiffness` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/test_tumor_lysis_immune.py`, `archive/train_bc_then_ppo.py`, `bot.py` |
| `archive/diagnose.py:82` | def | `entry_probability` | USED-INFILE | — |
| `archive/diagnose.py:90` | def | `kill_math` | USED-INFILE | — |
| `archive/diagnose.py:106` | def | `run_diagnostic` | USED-INFILE | — |
| `archive/diagnose.py:209` | def | `main` | USED-CROSSFILE | `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py`, `archive/test_bot.py` |
| `archive/diagnose_full.py:9` | const | `WIDTH` | USED | — |
| `archive/diagnose_full.py:10` | def | `header` | USED-CROSSFILE | `archive/mega_diagnostic.py`, `blender/blender_visualize_grid.py` |
| `archive/diagnose_full.py:13` | def | `check` | USED-CROSSFILE | `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `tools/verify_tumor_geometry.py` |
| `archive/fix_all_audit.py:17` | def | `fix` | USED-CROSSFILE | `archive/fix_remaining_23.py`, `archive/surgical_fix.py` |
| `archive/fix_remaining_23.py:7` | def | `fix` | USED-CROSSFILE | `archive/fix_all_audit.py`, `archive/surgical_fix.py` |
| `archive/ifp_dwell_derivation.py:9` | const | `ECM_BOT_SPEED_MS` | USED | `archive/ifp_dwell_corrected.py`, `constants.py`, `interstitial.py` |
| `archive/ifp_dwell_derivation.py:10` | const | `F_GRAD_0` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/ifp_dwell_corrected.py` |
| `archive/ifp_dwell_derivation.py:14` | const | `GAMMA_0` | USED | `archive/fix_all_audit.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py`, `bot.py` |
| `archive/ifp_dwell_derivation.py:26` | const | `F_IFP` | USED | — |
| `archive/live_trial.py:35` | class | `LiveStepData` | DEAD? | — |
| `archive/live_trial.py:75` | def | `run_live_trial` | USED-INFILE | — |
| `archive/lockIn_physics.py:18` | def | `calculate_emf_physics` | USED-INFILE | — |
| `archive/master_fix.py:23` | const | `FIXES_APPLIED` | USED | — |
| `archive/master_fix.py:24` | const | `FIXES_FAILED` | USED | — |
| `archive/master_fix.py:25` | const | `FIXES_SKIPPED` | USED | — |
| `archive/master_fix.py:27` | def | `report` | USED-CROSSFILE | `blender_demo/scripts/anls_ui.py`, `sim_engine.py` |
| `archive/master_fix.py:35` | def | `skip` | USED-INFILE | — |
| `archive/master_fix.py:39` | def | `read_file` | USED-INFILE | — |
| `archive/master_fix.py:43` | def | `write_file` | USED-INFILE | — |
| `archive/master_fix.py:47` | def | `safe_replace` | USED-INFILE | — |
| `archive/master_fix.py:520` | const | `E_DLC` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py` |
| `archive/master_fix.py:523` | const | `F_GRAD` | USED | `archive/diagnose.py`, `archive/fix_all_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py`, `constants.py`, `training/retrain_coil_final.py` |
| `archive/master_fix.py:524` | const | `BOT_R` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py` |
| `archive/master_fix.py:525` | const | `DLC` | USED | `archive/diagnose.py`, `archive/state_dump.py` |
| `archive/master_fix.py:570` | const | `FILL` | USED | `archive/reference_monolith.py` |
| `archive/master_fix.py:571` | const | `V_SOLID` | USED | `archive/reference_monolith.py`, `constants.py` |
| `archive/mega_audit.py:14` | const | `LINE` | USED | `archive/compare_monolith.py` |
| `archive/mega_audit.py:15` | const | `DLINE` | USED | `archive/compare_monolith.py` |
| `archive/mega_audit.py:17` | def | `section` | USED-CROSSFILE | `archive/compare_monolith.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `archive/mega_audit.py:22` | def | `subsection` | USED-INFILE | — |
| `archive/mega_audit.py:27` | def | `check` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `tools/verify_tumor_geometry.py` |
| `archive/mega_audit.py:37` | def | `note` | USED-CROSSFILE | `blender_demo/scripts/anls_ui.py` |
| `archive/mega_audit.py:40` | def | `warn` | USED-CROSSFILE | `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py` |
| `archive/mega_audit.py:43` | def | `cite` | USED-INFILE | — |
| `archive/mega_audit.py:49` | def | `tally` | USED-INFILE | — |
| `archive/mega_audit.py:79` | const | `BOT_LENGTH` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `constants.py` |
| `archive/mega_audit.py:80` | const | `BOT_DIAMETER` | USED | — |
| `archive/mega_audit.py:130` | const | `WIRE_R` | USED | `constants.py`, `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `archive/mega_audit.py:147` | const | `GRAD_B` | USED | `archive/mega_diagnostic_v2.py`, `constants.py` |
| `archive/mega_audit.py:213` | const | `V_CENTER` | USED | `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/full_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py` |
| `archive/mega_audit.py:236` | const | `FATIGUE_DECAY` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/full_diagnostic.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `archive/mega_diagnostic.py:15` | def | `header` | USED-CROSSFILE | `archive/diagnose_full.py`, `blender/blender_visualize_grid.py` |
| `archive/mega_diagnostic.py:18` | def | `check` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `tools/verify_tumor_geometry.py` |
| `archive/mega_diagnostic.py:26` | def | `warn` | USED-CROSSFILE | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `archive/mega_diagnostic_v2.py:33` | const | `PASS` | USED | `archive/anls_full_test.py` |
| `archive/mega_diagnostic_v2.py:34` | const | `FAIL` | USED | `archive/anls_full_test.py` |
| `archive/mega_diagnostic_v2.py:35` | const | `WARN` | USED | — |
| `archive/mega_diagnostic_v2.py:36` | const | `RESULTS` | USED | — |
| `archive/mega_diagnostic_v2.py:38` | def | `check` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `tools/verify_tumor_geometry.py` |
| `archive/mega_diagnostic_v2.py:48` | def | `warn` | USED-CROSSFILE | `archive/mega_audit.py`, `archive/mega_diagnostic.py` |
| `archive/mega_diagnostic_v2.py:53` | def | `section` | USED-CROSSFILE | `archive/compare_monolith.py`, `archive/mega_audit.py`, `archive/reference_monolith.py` |
| `archive/new_forces_reference.py:23` | def | `rotational_drag_torque` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `archive/new_forces_reference.py:66` | def | `dlvo_repulsion` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `archive/new_forces_reference.py:115` | def | `acoustic_radiation_force` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `archive/new_forces_reference.py:145` | def | `glycocalyx_repulsion` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `archive/new_forces_reference.py:177` | def | `interstitial_fluid_pressure_force` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `archive/new_forces_reference.py:219` | def | `fibrin_drag_multiplier` | USED-CROSSFILE | `archive/reference_monolith.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `archive/new_forces_reference.py:254` | def | `step_out_frequency` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `archive/reference_monolith.py:40` | const | `NEW_FORCES_OK` | USED | — |
| `archive/reference_monolith.py:43` | const | `NEW_FORCES_OK` | USED | — |
| `archive/reference_monolith.py:84` | const | `CHRONO_OK` | USED | — |
| `archive/reference_monolith.py:88` | const | `CHRONO_OK` | USED | — |
| `archive/reference_monolith.py:97` | const | `TORCH_OK` | USED | — |
| `archive/reference_monolith.py:98` | const | `CNN_MODEL` | USED | — |
| `archive/reference_monolith.py:99` | const | `BC_MODEL` | USED | — |
| `archive/reference_monolith.py:100` | const | `PPO_MODEL` | USED | — |
| `archive/reference_monolith.py:105` | const | `TORCH_OK` | USED | — |
| `archive/reference_monolith.py:106` | const | `DEVICE` | USED | — |
| `archive/reference_monolith.py:113` | class | `_FakeModule` | USED-INFILE | — |
| `archive/reference_monolith.py:115` | class | `_FakeNN` | USED-INFILE | — |
| `archive/reference_monolith.py:117` | def | `__getattr__` | DEAD? | — |
| `archive/reference_monolith.py:124` | const | `PROJECT` | USED | — |
| `archive/reference_monolith.py:125` | const | `MESHES` | USED | — |
| `archive/reference_monolith.py:130` | const | `OUTPUT` | USED | — |
| `archive/reference_monolith.py:133` | const | `GLB_MAP` | USED | — |
| `archive/reference_monolith.py:145` | const | `PI` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:145` | const | `UM` | USED | `archive/mega_diagnostic_v2.py`, `artery.py`, `bot.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:148` | const | `BOT_R` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py` |
| `archive/reference_monolith.py:148` | const | `BOT_L` | USED | — |
| `archive/reference_monolith.py:148` | const | `BOT_TURNS` | USED | `constants.py`, `scripts/ecm_stepout_derivation.py` |
| `archive/reference_monolith.py:149` | const | `BOT_PITCH` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `constants.py`, `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `archive/reference_monolith.py:150` | const | `BOT_COIL_R` | USED | — |
| `archive/reference_monolith.py:151` | const | `FILL` | USED | `archive/master_fix.py` |
| `archive/reference_monolith.py:151` | const | `V_SOLID` | USED | `archive/master_fix.py`, `constants.py` |
| `archive/reference_monolith.py:152` | const | `V_MAG` | USED | `archive/mega_diagnostic_v2.py`, `constants.py` |
| `archive/reference_monolith.py:153` | const | `BOT_MASS` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/fix_all_audit.py`, `archive/full_diagnostic.py`, `archive/live_trial.py` |
| `archive/reference_monolith.py:156` | const | `B0` | USED | `archive/new_forces_reference.py`, `blender_demo/scripts/build_scene_baked.py` |
| `archive/reference_monolith.py:157` | const | `M_SAT` | USED | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py`, `constants.py`, `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `archive/reference_monolith.py:157` | const | `MAG_MOM` | USED | `archive/lockIn_physics.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py`, `bot.py`, `constants.py` |
| `archive/reference_monolith.py:158` | const | `TAU_MAG` | USED | — |
| `archive/reference_monolith.py:159` | const | `F_GRAD_0` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/ifp_dwell_corrected.py` |
| `archive/reference_monolith.py:161` | const | `VOL_RATIO` | USED | — |
| `archive/reference_monolith.py:165` | const | `F_OP` | USED | — |
| `archive/reference_monolith.py:165` | const | `OMEGA` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/mega_diagnostic_v2.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py` |
| `archive/reference_monolith.py:166` | const | `SLIP_FREE` | USED | — |
| `archive/reference_monolith.py:166` | const | `SLIP_WALL` | USED | — |
| `archive/reference_monolith.py:167` | const | `V_PROP_FREE` | USED | `archive/fix_all_audit.py`, `archive/mega_diagnostic_v2.py`, `constants.py` |
| `archive/reference_monolith.py:168` | const | `V_PROP_WALL` | USED | — |
| `archive/reference_monolith.py:174` | const | `VISC_0` | USED | `archive/mega_diagnostic_v2.py`, `blood.py`, `constants.py` |
| `archive/reference_monolith.py:174` | const | `RHO` | USED | — |
| `archive/reference_monolith.py:174` | const | `V_CENTER` | USED | `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py` |
| `archive/reference_monolith.py:175` | const | `TAU_Y` | USED | `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/sensitivity_analysis.py`, `archive/state_dump.py`, `blood.py` |
| `archive/reference_monolith.py:175` | const | `ETA_INF` | USED | `archive/mega_diagnostic_v2.py`, `blood.py`, `bot.py`, `constants.py` |
| `archive/reference_monolith.py:178` | const | `R_EFF` | USED | `archive/fix_all_audit.py`, `archive/full_diagnostic.py`, `archive/master_fix.py`, `archive/mega_audit.py`, `constants.py`, `training/train_ppo_v3.py` |
| `archive/reference_monolith.py:179` | const | `GAMMA_0` | USED | `archive/fix_all_audit.py`, `archive/ifp_dwell_derivation.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py`, `bot.py` |
| `archive/reference_monolith.py:180` | const | `TAU_I` | USED | — |
| `archive/reference_monolith.py:186` | const | `CORONA_RATE` | USED | `constants.py`, `immune.py` |
| `archive/reference_monolith.py:187` | const | `CORONA_MAX` | USED | `constants.py`, `immune.py` |
| `archive/reference_monolith.py:189` | def | `corona_drag_multiplier` | USED-CROSSFILE | `sim_engine.py` |
| `archive/reference_monolith.py:196` | const | `IMMUNE_ONSET_S` | USED | `immune.py` |
| `archive/reference_monolith.py:196` | const | `IMMUNE_MAX_DRAG` | USED | — |
| `archive/reference_monolith.py:196` | const | `IMMUNE_HALT_PROB` | USED | `constants.py` |
| `archive/reference_monolith.py:197` | def | `immune_drag_multiplier` | USED-INFILE | — |
| `archive/reference_monolith.py:201` | def | `immune_halt_check` | USED-INFILE | — |
| `archive/reference_monolith.py:206` | const | `MU_K_BASE` | USED | `constants.py` |
| `archive/reference_monolith.py:207` | const | `MU_K_STD` | USED | `constants.py` |
| `archive/reference_monolith.py:207` | const | `MU_K_MIN` | USED | `constants.py` |
| `archive/reference_monolith.py:207` | const | `MU_K_MAX` | USED | `constants.py` |
| `archive/reference_monolith.py:210` | const | `HEART_RATE_HZ` | USED | `archive/mega_diagnostic_v2.py`, `blood.py`, `bot.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:210` | const | `PULSE_AMP` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:211` | const | `COMPLIANCE_AMP` | USED | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py`, `blood.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:211` | const | `WOMERSLEY_PHASE_COEFF` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:212` | const | `CFL_THICKNESS` | USED | `constants.py` |
| `archive/reference_monolith.py:212` | const | `CFL_RBC_FACTOR` | USED | — |
| `archive/reference_monolith.py:212` | const | `DEAN_FACTOR` | USED | `blood.py` |
| `archive/reference_monolith.py:215` | const | `R_RBC` | USED | `constants.py` |
| `archive/reference_monolith.py:215` | const | `E_RBC` | USED | `constants.py` |
| `archive/reference_monolith.py:216` | const | `R_WBC` | USED | `constants.py` |
| `archive/reference_monolith.py:216` | const | `E_WBC` | USED | `constants.py` |
| `archive/reference_monolith.py:217` | const | `R_PLT` | USED | `constants.py` |
| `archive/reference_monolith.py:217` | const | `E_PLT` | USED | `constants.py` |
| `archive/reference_monolith.py:218` | const | `R_CANCER` | USED | `constants.py` |
| `archive/reference_monolith.py:218` | const | `E_CANCER` | USED | — |
| `archive/reference_monolith.py:219` | const | `R_HEALTHY` | USED | — |
| `archive/reference_monolith.py:219` | const | `E_HEALTHY` | USED | `archive/diagnose.py` |
| `archive/reference_monolith.py:220` | const | `E_BOT` | USED | `_QUARANTINE/scripts/blood_particles.py` |
| `archive/reference_monolith.py:224` | const | `S_DLC` | USED | `_QUARANTINE/scripts/blood_particles.py` |
| `archive/reference_monolith.py:227` | const | `STIFFNESS_TUMOR` | USED | — |
| `archive/reference_monolith.py:228` | const | `STIFFNESS_HEALTHY` | USED | — |
| `archive/reference_monolith.py:231` | const | `LYSIS_CANCER_PA` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py` |
| `archive/reference_monolith.py:232` | const | `LYSIS_CANCER_TIME` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py` |
| `archive/reference_monolith.py:233` | const | `LYSIS_HEALTHY_PA` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/sensitivity_analysis.py`, `archive/state_dump.py` |
| `archive/reference_monolith.py:234` | const | `LYSIS_HEALTHY_TIME` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/sensitivity_analysis.py`, `archive/state_dump.py` |
| `archive/reference_monolith.py:235` | const | `FATIGUE_THRESH_CANCER` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py` |
| `archive/reference_monolith.py:236` | const | `FATIGUE_THRESH_HEALTHY` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py` |
| `archive/reference_monolith.py:237` | const | `LYSIS_NEOENDO_PA` | USED | — |
| `archive/reference_monolith.py:238` | const | `LYSIS_NEOENDO_TIME` | USED | — |
| `archive/reference_monolith.py:239` | const | `FATIGUE_THRESH_NEOENDO` | USED | `lysis.py` |
| `archive/reference_monolith.py:240` | const | `FATIGUE_DECAY` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py` |
| `archive/reference_monolith.py:243` | const | `K_PER_CELL` | USED | `archive/mega_diagnostic_v2.py`, `constants.py`, `lysis.py`, `sim_engine.py` |
| `archive/reference_monolith.py:249` | const | `BLOOD_VOLUME_L` | USED | — |
| `archive/reference_monolith.py:250` | const | `K_DANGER_MMOL_L` | USED | `archive/mega_diagnostic_v2.py`, `constants.py`, `lysis.py` |
| `archive/reference_monolith.py:251` | const | `K_NORMAL_MMOL_L` | USED | — |
| `archive/reference_monolith.py:252` | const | `RENAL_K_CLEARANCE` | USED | — |
| `archive/reference_monolith.py:259` | const | `K_PAUSE_ACTIVE` | USED | — |
| `archive/reference_monolith.py:260` | const | `K_PAUSE_REST` | USED | — |
| `archive/reference_monolith.py:263` | const | `CAP_FLOW_FEEDER` | USED | `constants.py` |
| `archive/reference_monolith.py:264` | const | `CAP_FLOW_TERMINAL` | USED | `constants.py` |
| `archive/reference_monolith.py:265` | const | `CAP_SQUEEZE_FORCE` | USED | `constants.py` |
| `archive/reference_monolith.py:266` | const | `CAP_STALL_TIME` | USED | `constants.py` |
| `archive/reference_monolith.py:267` | const | `CAP_MIN_DIA` | USED | `constants.py` |
| `archive/reference_monolith.py:271` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `archive/reference_monolith.py:271` | const | `LOG_HZ` | USED | — |
| `archive/reference_monolith.py:271` | const | `MAX_CELLS` | USED | — |
| `archive/reference_monolith.py:271` | const | `COL_DT` | USED | `_QUARANTINE/scripts/blood_particles.py`, `constants.py` |
| `archive/reference_monolith.py:273` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `archive/reference_monolith.py:273` | const | `LOG_HZ` | USED | — |
| `archive/reference_monolith.py:273` | const | `MAX_CELLS` | USED | — |
| `archive/reference_monolith.py:273` | const | `COL_DT` | USED | `_QUARANTINE/scripts/blood_particles.py`, `constants.py` |
| `archive/reference_monolith.py:275` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `archive/reference_monolith.py:275` | const | `LOG_HZ` | USED | — |
| `archive/reference_monolith.py:275` | const | `MAX_CELLS` | USED | — |
| `archive/reference_monolith.py:275` | const | `COL_DT` | USED | `_QUARANTINE/scripts/blood_particles.py`, `constants.py` |
| `archive/reference_monolith.py:277` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `archive/reference_monolith.py:277` | const | `LOG_HZ` | USED | — |
| `archive/reference_monolith.py:277` | const | `MAX_CELLS` | USED | — |
| `archive/reference_monolith.py:277` | const | `COL_DT` | USED | `_QUARANTINE/scripts/blood_particles.py`, `constants.py` |
| `archive/reference_monolith.py:279` | const | `COOLDOWN` | USED | `_QUARANTINE/scripts/blood_particles.py` |
| `archive/reference_monolith.py:280` | const | `CELL_CORRIDOR_R` | USED | — |
| `archive/reference_monolith.py:280` | const | `CELL_CORRIDOR_TH` | USED | — |
| `archive/reference_monolith.py:281` | const | `CELL_BEHIND_GEN` | USED | — |
| `archive/reference_monolith.py:281` | const | `CELL_AHEAD_REMOVE` | USED | — |
| `archive/reference_monolith.py:281` | const | `CELL_SPACING` | USED | `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py` |
| `archive/reference_monolith.py:284` | const | `MAX_T_WALL` | USED | `bot.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:285` | const | `MAX_T_WALL` | USED | `bot.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:286` | const | `MAX_T_WALL` | USED | `bot.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:287` | const | `MAX_T_WALL` | USED | `bot.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:288` | const | `MAX_T_WALL` | USED | `bot.py`, `constants.py`, `sim_engine.py` |
| `archive/reference_monolith.py:289` | const | `MAX_T_CENTER` | USED | — |
| `archive/reference_monolith.py:297` | class | `TissueCNN` | USED-CROSSFILE | `ai_models.py`, `archive/test_ai_models.py`, `training/train_ppo_real_coil.py` |
| `archive/reference_monolith.py:302` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:310` | def | `forward` | USED-CROSSFILE | `ai_models.py` |
| `archive/reference_monolith.py:314` | const | `CNN_CLASSES` | USED | `ai_models.py`, `constants.py` |
| `archive/reference_monolith.py:316` | def | `load_cnn` | USED-INFILE | — |
| `archive/reference_monolith.py:342` | class | `PolicyNet` | USED-INFILE | — |
| `archive/reference_monolith.py:345` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:352` | def | `forward` | USED-CROSSFILE | `ai_models.py` |
| `archive/reference_monolith.py:355` | const | `BC_ACTIONS` | USED | `ai_models.py`, `constants.py` |
| `archive/reference_monolith.py:357` | def | `load_bc_policy` | USED-INFILE | — |
| `archive/reference_monolith.py:383` | const | `PPO_ACTIONS` | USED | — |
| `archive/reference_monolith.py:385` | class | `PPOActorCritic` | USED-INFILE | — |
| `archive/reference_monolith.py:390` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:399` | def | `forward` | USED-CROSSFILE | `ai_models.py` |
| `archive/reference_monolith.py:404` | def | `act` | USED-CROSSFILE | `archive/test_ai_models.py` |
| `archive/reference_monolith.py:410` | def | `load_ppo` | USED-CROSSFILE | `sim_engine.py` |
| `archive/reference_monolith.py:436` | class | `StiffnessField` | USED-INFILE | — |
| `archive/reference_monolith.py:439` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:449` | def | `_noise` | USED-INFILE | — |
| `archive/reference_monolith.py:454` | def | `stiffness_at` | USED-INFILE | — |
| `archive/reference_monolith.py:481` | def | `stiffness_gradient` | USED-INFILE | — |
| `archive/reference_monolith.py:491` | class | `EvidenceAccumulator` | USED-INFILE | — |
| `archive/reference_monolith.py:505` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:516` | def | `update` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/test_sim_engine.py`, `archive/test_tumor_lysis_immune.py` |
| `archive/reference_monolith.py:579` | def | `should_enter_feeder` | USED-INFILE | — |
| `archive/reference_monolith.py:583` | def | `get_state_vector` | USED-INFILE | — |
| `archive/reference_monolith.py:587` | def | `reset` | USED-CROSSFILE | `emf_environment.py`, `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2_emf.py`, `training/train_swarm_ppo.py` |
| `archive/reference_monolith.py:597` | def | `casson_viscosity` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `blood.py`, `bot.py` |
| `archive/reference_monolith.py:602` | def | `local_gamma` | USED-CROSSFILE | `bot.py` |
| `archive/reference_monolith.py:607` | def | `wall_roughness` | USED-INFILE | — |
| `archive/reference_monolith.py:615` | def | `faxen_wall_correction` | USED-CROSSFILE | `bot.py` |
| `archive/reference_monolith.py:627` | def | `womersley_velocity` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `blood.py` |
| `archive/reference_monolith.py:636` | def | `wall_velocity_full` | USED-INFILE | — |
| `archive/reference_monolith.py:661` | def | `parse_glb` | USED-INFILE | — |
| `archive/reference_monolith.py:684` | class | `CP` | USED-INFILE | — |
| `archive/reference_monolith.py:689` | def | `_smooth` | USED-INFILE | — |
| `archive/reference_monolith.py:696` | def | `extract_cl` | USED-INFILE | — |
| `archive/reference_monolith.py:739` | def | `cl_at` | USED-INFILE | — |
| `archive/reference_monolith.py:757` | def | `to3d` | USED-INFILE | — |
| `archive/reference_monolith.py:761` | def | `to3d_cap` | USED-INFILE | — |
| `archive/reference_monolith.py:781` | class | `Capillary` | USED-INFILE | — |
| `archive/reference_monolith.py:788` | class | `CapillaryTree` | USED-INFILE | — |
| `archive/reference_monolith.py:795` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:806` | def | `_generate_from_mesh` | USED-INFILE | — |
| `archive/reference_monolith.py:855` | def | `_generate` | USED-INFILE | — |
| `archive/reference_monolith.py:864` | def | `_generate_from_mesh` | USED-INFILE | — |
| `archive/reference_monolith.py:928` | def | `_generate_procedural` | USED-INFILE | — |
| `archive/reference_monolith.py:977` | def | `compute_tumor_sphere` | USED-INFILE | — |
| `archive/reference_monolith.py:991` | def | `get_nearest_terminal` | USED-INFILE | — |
| `archive/reference_monolith.py:1012` | def | `can_squeeze` | USED-INFILE | — |
| `archive/reference_monolith.py:1017` | def | `squeeze_drag` | DEAD? | — |
| `archive/reference_monolith.py:1027` | class | `BackEMFCoil` | USED-INFILE | — |
| `archive/reference_monolith.py:1028` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:1031` | def | `compute` | USED-INFILE | — |
| `archive/reference_monolith.py:1057` | def | `swarm_emf_snr` | DEAD? | — |
| `archive/reference_monolith.py:1064` | class | `VoxelTumorGrid` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py` |
| `archive/reference_monolith.py:1082` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:1105` | def | `_populate` | USED-CROSSFILE | `tumor.py` |
| `archive/reference_monolith.py:1188` | def | `_pos_to_voxel` | USED-CROSSFILE | `tumor.py` |
| `archive/reference_monolith.py:1194` | def | `activate_cells` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `interstitial.py`, `sim_engine.py` |
| `archive/reference_monolith.py:1222` | def | `record_lysis` | USED-CROSSFILE | `sim_engine.py` |
| `archive/reference_monolith.py:1235` | def | `stats` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `blender_demo/scripts/live_demo_full.py`, `lysis.py`, `sim_engine.py` |
| `archive/reference_monolith.py:1255` | const | `K_BOLTZMANN` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:1256` | const | `T_BODY` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:1260` | const | `GLYCOCALYX_THICKNESS` | USED | `archive/mega_diagnostic_v2.py`, `bot.py`, `constants.py` |
| `archive/reference_monolith.py:1261` | const | `GLYCOCALYX_DRAG_FACTOR` | USED | — |
| `archive/reference_monolith.py:1262` | const | `GLYCOCALYX_INTERACTION_RANGE` | USED | — |
| `archive/reference_monolith.py:1266` | const | `IFP_TUMOR_CORE_PA` | USED | — |
| `archive/reference_monolith.py:1267` | const | `IFP_TUMOR_PERIPH_PA` | USED | — |
| `archive/reference_monolith.py:1268` | const | `IFP_HEALTHY_PA` | USED | — |
| `archive/reference_monolith.py:1270` | def | `compute_brownian_force` | USED-INFILE | — |
| `archive/reference_monolith.py:1275` | def | `compute_glycocalyx_drag` | USED-INFILE | — |
| `archive/reference_monolith.py:1285` | def | `compute_ifp_force` | DEAD? | — |
| `archive/reference_monolith.py:1307` | def | `fahraeus_lindqvist_viscosity` | USED-INFILE | — |
| `archive/reference_monolith.py:1346` | const | `TISSUE_RELAX_TAU` | USED | `constants.py` |
| `archive/reference_monolith.py:1347` | const | `TISSUE_RELAX_BETA` | USED | `constants.py` |
| `archive/reference_monolith.py:1349` | def | `viscoelastic_stress` | USED-INFILE | — |
| `archive/reference_monolith.py:1371` | const | `SENSOR_MODEL` | USED | — |
| `archive/reference_monolith.py:1372` | const | `SENSOR_NOISE` | USED | — |
| `archive/reference_monolith.py:1379` | def | `add_sensor_noise` | USED-INFILE | — |
| `archive/reference_monolith.py:1409` | const | `RBC_DIAMETER` | USED | `constants.py` |
| `archive/reference_monolith.py:1410` | const | `RBC_SPACING_MIN` | USED | — |
| `archive/reference_monolith.py:1411` | const | `RBC_SPACING_MAX` | USED | — |
| `archive/reference_monolith.py:1413` | def | `rbc_train_blocking` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `sim_engine.py` |
| `archive/reference_monolith.py:1442` | const | `RECIRC_TRANSIT_TIME` | USED | — |
| `archive/reference_monolith.py:1443` | const | `RECIRC_RETURN_PROB` | USED | — |
| `archive/reference_monolith.py:1444` | const | `RECIRC_MAX_LOOPS` | USED | — |
| `archive/reference_monolith.py:1455` | const | `FOREARM_ANGLE_DEG` | USED | — |
| `archive/reference_monolith.py:1456` | const | `FOREARM_ANGLE_RAD` | USED | — |
| `archive/reference_monolith.py:1457` | const | `G_AXIAL` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:1459` | def | `compute_lubrication_drag` | DEAD? | — |
| `archive/reference_monolith.py:1506` | const | `ROT_DRAG_COEFF` | USED | — |
| `archive/reference_monolith.py:1507` | const | `F_STEPOUT` | USED | — |
| `archive/reference_monolith.py:1516` | const | `HAMAKER_CONST` | USED | — |
| `archive/reference_monolith.py:1517` | const | `VDW_MIN_GAP` | USED | — |
| `archive/reference_monolith.py:1517` | const | `VDW_MAX_GAP` | USED | — |
| `archive/reference_monolith.py:1519` | def | `compute_vdw_force` | USED-INFILE | — |
| `archive/reference_monolith.py:1528` | const | `EPSILON_R` | USED | — |
| `archive/reference_monolith.py:1528` | const | `EPSILON_0` | USED | — |
| `archive/reference_monolith.py:1529` | const | `ZETA_BOT` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:1529` | const | `ZETA_WALL` | USED | `bot.py`, `constants.py` |
| `archive/reference_monolith.py:1530` | const | `DEBYE_INV` | USED | — |
| `archive/reference_monolith.py:1532` | def | `compute_edl_force` | USED-INFILE | — |
| `archive/reference_monolith.py:1552` | class | `SwarmController` | USED-INFILE | — |
| `archive/reference_monolith.py:1563` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:1573` | def | `update` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/test_sim_engine.py`, `archive/test_tumor_lysis_immune.py` |
| `archive/reference_monolith.py:1635` | def | `_make_state_vec` | USED-INFILE | — |
| `archive/reference_monolith.py:1652` | def | `_get_field` | USED-INFILE | — |
| `archive/reference_monolith.py:1664` | class | `SwarmTrafficManager` | USED-CROSSFILE | `sim_engine.py` |
| `archive/reference_monolith.py:1677` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:1689` | def | `request_entry` | USED-CROSSFILE | `sim_engine.py` |
| `archive/reference_monolith.py:1703` | def | `exit_capillary` | USED-CROSSFILE | `sim_engine.py` |
| `archive/reference_monolith.py:1714` | def | `stats` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `blender_demo/scripts/live_demo_full.py`, `lysis.py`, `sim_engine.py` |
| `archive/reference_monolith.py:1731` | class | `IntegratedAgent` | USED-INFILE | — |
| `archive/reference_monolith.py:1739` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:1756` | def | `classify_tissue` | USED-INFILE | — |
| `archive/reference_monolith.py:1790` | def | `bc_decide` | USED-INFILE | — |
| `archive/reference_monolith.py:1805` | def | `ppo_decide` | USED-INFILE | — |
| `archive/reference_monolith.py:1821` | def | `act` | USED-CROSSFILE | `archive/test_ai_models.py` |
| `archive/reference_monolith.py:1937` | class | `ParticleBloodSystem` | USED-INFILE | — |
| `archive/reference_monolith.py:1957` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:1982` | def | `set_tumor` | USED-INFILE | — |
| `archive/reference_monolith.py:1985` | def | `lysis_rate` | USED-INFILE | — |
| `archive/reference_monolith.py:1989` | def | `_make_particles` | USED-INFILE | — |
| `archive/reference_monolith.py:2061` | def | `generate` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/apply_all_fixes.py`, `archive/live_trial.py` |
| `archive/reference_monolith.py:2075` | def | `advance` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/live_trial.py` |
| `archive/reference_monolith.py:2080` | def | `collide` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py` |
| `archive/reference_monolith.py:2127` | def | `decay_fatigue` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py` |
| `archive/reference_monolith.py:2133` | def | `stats` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `blender_demo/scripts/live_demo_full.py`, `lysis.py`, `sim_engine.py` |
| `archive/reference_monolith.py:2153` | class | `Cell` | USED-INFILE | — |
| `archive/reference_monolith.py:2158` | def | `pos3` | USED-INFILE | — |
| `archive/reference_monolith.py:2160` | class | `CellMgr` | USED-INFILE | — |
| `archive/reference_monolith.py:2161` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `archive/reference_monolith.py:2168` | def | `set_tumor` | USED-INFILE | — |
| `archive/reference_monolith.py:2170` | def | `lysis_rate` | USED-INFILE | — |
| `archive/reference_monolith.py:2174` | def | `spawn` | USED-INFILE | — |
| `archive/reference_monolith.py:2251` | def | `update` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/test_sim_engine.py`, `archive/test_tumor_lysis_immune.py` |
| `archive/reference_monolith.py:2271` | def | `hertz_Es` | USED-INFILE | — |
| `archive/reference_monolith.py:2274` | def | `hertz` | USED-INFILE | — |
| `archive/reference_monolith.py:2289` | def | `numerical_trial` | USED-INFILE | — |
| `archive/reference_monolith.py:3251` | def | `stiff_vec` | USED-INFILE | — |
| `archive/reference_monolith.py:3441` | def | `analytical_trial` | USED-INFILE | — |
| `archive/reference_monolith.py:3510` | def | `export_all` | USED-INFILE | — |
| `archive/reference_monolith.py:3513` | def | `write_csv` | USED-INFILE | — |
| `archive/reference_monolith.py:3590` | def | `parallel_swarm_trial` | USED-INFILE | — |
| `archive/reference_monolith.py:3691` | def | `pulse_factor` | USED-INFILE | — |
| `archive/reference_monolith.py:3937` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py`, `archive/test_bot.py` |
| `archive/sensitivity_analysis.py:15` | const | `TAU_Y_VALUES` | USED | — |
| `archive/sensitivity_analysis.py:16` | const | `E_HEALTHY_VALUES` | USED | — |
| `archive/sensitivity_analysis.py:17` | const | `DLC_VALUES` | USED | — |
| `archive/sensitivity_analysis.py:20` | const | `N_SEEDS` | USED | — |
| `archive/sensitivity_analysis.py:21` | const | `BASE_SEEDS` | USED | — |
| `archive/sensitivity_analysis.py:23` | def | `run_single` | USED-INFILE | — |
| `archive/sensitivity_analysis.py:71` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py`, `archive/test_bot.py` |
| `archive/state_dump.py:124` | const | `E_DLC` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py` |
| `archive/state_dump.py:127` | const | `F_GRAD` | USED | `archive/diagnose.py`, `archive/fix_all_audit.py`, `archive/master_fix.py`, `archive/mega_diagnostic_v2.py`, `constants.py`, `training/retrain_coil_final.py` |
| `archive/state_dump.py:128` | const | `BOT_R` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py` |
| `archive/state_dump.py:129` | const | `DLC` | USED | `archive/diagnose.py`, `archive/master_fix.py` |
| `archive/surgical_fix.py:20` | def | `fix` | USED-CROSSFILE | `archive/fix_all_audit.py`, `archive/fix_remaining_23.py` |
| `archive/surgical_fix.py:36` | def | `fix_swarm_fast_syntax` | USED-INFILE | — |
| `archive/surgical_fix.py:66` | def | `fix_slip_wall` | USED-INFILE | — |
| `archive/surgical_fix.py:89` | def | `fix_brownian` | USED-INFILE | — |
| `archive/surgical_fix.py:146` | def | `wire_fahraeus` | USED-INFILE | — |
| `archive/surgical_fix.py:185` | def | `wire_rbc_blocking` | USED-INFILE | — |
| `archive/surgical_fix.py:220` | def | `wire_ifp` | USED-INFILE | — |
| `archive/surgical_fix.py:262` | def | `wire_viscoelastic` | USED-INFILE | — |
| `archive/surgical_fix.py:327` | def | `wire_corona` | USED-INFILE | — |
| `archive/surgical_fix.py:364` | def | `wire_blood_collision` | USED-INFILE | — |
| `archive/test_ai_models.py:8` | const | `HAS_TORCH` | USED | — |
| `archive/test_ai_models.py:10` | const | `HAS_TORCH` | USED | — |
| `archive/test_ai_models.py:18` | def | `test_torch_available` | DEAD? | — |
| `archive/test_ai_models.py:23` | def | `test_cnn_architecture` | DEAD? | — |
| `archive/test_ai_models.py:32` | def | `test_cnn_param_count` | DEAD? | — |
| `archive/test_ai_models.py:40` | def | `test_bc_architecture` | DEAD? | — |
| `archive/test_ai_models.py:49` | def | `test_ppo_architecture` | DEAD? | — |
| `archive/test_ai_models.py:59` | def | `test_ppo_policy_sums_to_one` | DEAD? | — |
| `archive/test_ai_models.py:68` | def | `test_ppo_act` | DEAD? | — |
| `archive/test_ai_models.py:79` | def | `test_unet_architecture` | DEAD? | — |
| `archive/test_ai_models.py:88` | def | `test_unet_param_count` | DEAD? | — |
| `archive/test_ai_models.py:96` | def | `test_model_loader_status` | DEAD? | — |
| `archive/test_ai_models.py:108` | def | `test_model_loader_missing_dir` | DEAD? | — |
| `archive/test_artery.py:11` | def | `make_straight_centerline` | USED-INFILE | — |
| `archive/test_artery.py:25` | def | `test_interpolate_midpoint` | DEAD? | — |
| `archive/test_artery.py:33` | def | `test_interpolate_clamp` | DEAD? | — |
| `archive/test_artery.py:42` | def | `test_to_3d_centerline` | DEAD? | — |
| `archive/test_artery.py:51` | def | `test_to_3d_offset` | DEAD? | — |
| `archive/test_artery.py:59` | def | `test_wall_distance_center` | DEAD? | — |
| `archive/test_artery.py:66` | def | `test_wall_distance_near_wall` | DEAD? | — |
| `archive/test_artery.py:73` | def | `test_clamp_prevents_phasing` | DEAD? | — |
| `archive/test_artery.py:80` | def | `test_clamp_preserves_valid` | DEAD? | — |
| `archive/test_blood.py:11` | def | `test_blood_velocity_centerline` | DEAD? | — |
| `archive/test_blood.py:17` | def | `test_blood_velocity_wall_zero` | DEAD? | — |
| `archive/test_blood.py:23` | def | `test_blood_velocity_pulsatile` | DEAD? | — |
| `archive/test_blood.py:31` | def | `test_local_viscosity_high_shear` | DEAD? | — |
| `archive/test_blood.py:37` | def | `test_local_viscosity_small_vessel` | DEAD? | — |
| `archive/test_blood.py:44` | def | `test_shear_rate_wall` | DEAD? | — |
| `archive/test_blood.py:51` | def | `test_pulsatile_radius_mean` | DEAD? | — |
| `archive/test_blood.py:63` | def | `test_pulsatile_radius_range` | DEAD? | — |
| `archive/test_blood.py:73` | def | `test_capillary_flow` | DEAD? | — |
| `archive/test_blood.py:80` | def | `test_reynolds_ulnar` | DEAD? | — |
| `archive/test_blood.py:86` | def | `test_reynolds_capillary` | DEAD? | — |
| `archive/test_blood.py:92` | def | `test_womersley_ulnar` | DEAD? | — |
| `archive/test_blood.py:98` | def | `test_womersley_capillary` | DEAD? | — |
| `archive/test_blood.py:109` | def | `test_dean_zero_curvature` | DEAD? | — |
| `archive/test_blood.py:113` | def | `test_dean_curved` | DEAD? | — |
| `archive/test_blood.py:118` | def | `test_dean_number_low` | DEAD? | — |
| `archive/test_bot.py:14` | def | `make_test_centerline` | USED-INFILE | — |
| `archive/test_bot.py:28` | def | `test_initial_state` | DEAD? | — |
| `archive/test_bot.py:38` | def | `test_state_names` | DEAD? | — |
| `archive/test_bot.py:44` | def | `test_coating_degrades` | DEAD? | — |
| `archive/test_bot.py:53` | def | `test_coating_halflife` | DEAD? | — |
| `archive/test_bot.py:61` | def | `test_immune_capture_rare` | DEAD? | — |
| `archive/test_bot.py:74` | def | `test_evidence_accumulates_in_tumor` | DEAD? | — |
| `archive/test_bot.py:81` | def | `test_evidence_decays_outside_tumor` | DEAD? | — |
| `archive/test_bot.py:88` | def | `test_axial_velocity_positive` | DEAD? | — |
| `archive/test_bot.py:95` | def | `test_axial_velocity_cap_frozen` | DEAD? | — |
| `archive/test_bot.py:102` | def | `test_step_advances_time` | DEAD? | — |
| `archive/test_bot.py:111` | def | `test_step_moves_bot` | DEAD? | — |
| `archive/test_bot.py:121` | def | `test_treatment_timeout` | DEAD? | — |
| `archive/test_forces.py:19` | def | `test_magnetic_torque` | DEAD? | — |
| `archive/test_forces.py:25` | def | `test_helical_propulsion` | DEAD? | — |
| `archive/test_forces.py:31` | def | `test_magnetic_gradient_force` | DEAD? | — |
| `archive/test_forces.py:37` | def | `test_stokes_drag` | DEAD? | — |
| `archive/test_forces.py:43` | def | `test_casson_viscosity_high_shear` | DEAD? | — |
| `archive/test_forces.py:49` | def | `test_casson_viscosity_low_shear` | DEAD? | — |
| `archive/test_forces.py:55` | def | `test_hertzian_contact_cancer` | DEAD? | — |
| `archive/test_forces.py:62` | def | `test_hertzian_no_overlap` | DEAD? | — |
| `archive/test_forces.py:68` | def | `test_dlc_amplification` | DEAD? | — |
| `archive/test_forces.py:73` | def | `test_dlc_amplification_range` | DEAD? | — |
| `archive/test_forces.py:79` | def | `test_selectivity_mechanism` | DEAD? | — |
| `archive/test_forces.py:119` | def | `test_womersley_centerline` | DEAD? | — |
| `archive/test_forces.py:125` | def | `test_womersley_wall` | DEAD? | — |
| `archive/test_forces.py:131` | def | `test_womersley_pulsatile` | DEAD? | — |
| `archive/test_forces.py:140` | def | `test_fahraeus_capillary` | DEAD? | — |
| `archive/test_forces.py:146` | def | `test_fahraeus_large_vessel` | DEAD? | — |
| `archive/test_forces.py:151` | def | `test_wall_friction` | DEAD? | — |
| `archive/test_forces.py:157` | def | `test_vdw_attractive` | DEAD? | — |
| `archive/test_forces.py:165` | def | `test_dlvo_repulsive` | DEAD? | — |
| `archive/test_forces.py:173` | def | `test_vdw_dlvo_crossover` | DEAD? | — |
| `archive/test_forces.py:184` | def | `test_glycocalyx_far` | DEAD? | — |
| `archive/test_forces.py:189` | def | `test_glycocalyx_close` | DEAD? | — |
| `archive/test_forces.py:195` | def | `test_brownian_magnitude` | DEAD? | — |
| `archive/test_forces.py:219` | def | `test_rbc_no_blocking_wide_cap` | DEAD? | — |
| `archive/test_forces.py:226` | def | `test_rbc_blocking_tight_cap` | DEAD? | — |
| `archive/test_forces.py:238` | def | `test_blood_collision_magnitude` | DEAD? | — |
| `archive/test_forces.py:245` | def | `test_immune_drag_fresh_coating` | DEAD? | — |
| `archive/test_forces.py:251` | def | `test_immune_drag_degraded` | DEAD? | — |
| `archive/test_forces.py:257` | def | `test_gravity` | DEAD? | — |
| `archive/test_forces.py:263` | def | `test_gravity_vs_gradient` | DEAD? | — |
| `archive/test_forces.py:271` | def | `test_ifp_center` | DEAD? | — |
| `archive/test_forces.py:277` | def | `test_ifp_edge` | DEAD? | — |
| `archive/test_forces.py:283` | def | `test_ifp_outside` | DEAD? | — |
| `archive/test_forces.py:288` | def | `test_viscoelastic_initial` | DEAD? | — |
| `archive/test_forces.py:294` | def | `test_viscoelastic_decay` | DEAD? | — |
| `archive/test_forces.py:301` | def | `test_fatigue_fresh` | DEAD? | — |
| `archive/test_forces.py:306` | def | `test_fatigue_100_contacts` | DEAD? | — |
| `archive/test_forces.py:312` | def | `test_lubrication_far` | DEAD? | — |
| `archive/test_forces.py:318` | def | `test_lubrication_close` | DEAD? | — |
| `archive/test_forces.py:324` | def | `test_lubrication_cap` | DEAD? | — |
| `archive/test_forces.py:330` | def | `test_protein_corona_fresh` | DEAD? | — |
| `archive/test_forces.py:336` | def | `test_protein_corona_20min` | DEAD? | — |
| `archive/test_forces.py:343` | def | `test_protein_corona_long_term` | DEAD? | — |
| `archive/test_sim_engine.py:15` | def | `make_short_config` | USED-INFILE | — |
| `archive/test_sim_engine.py:33` | def | `test_engine_runs` | DEAD? | — |
| `archive/test_sim_engine.py:41` | def | `test_engine_multiple_heroes` | DEAD? | — |
| `archive/test_sim_engine.py:48` | def | `test_bot_moves_forward` | DEAD? | — |
| `archive/test_sim_engine.py:56` | def | `test_trajectory_recorded` | DEAD? | — |
| `archive/test_sim_engine.py:64` | def | `test_trajectory_3d` | DEAD? | — |
| `archive/test_sim_engine.py:73` | def | `test_coating_degrades_over_time` | DEAD? | — |
| `archive/test_sim_engine.py:82` | def | `test_k_safety` | DEAD? | — |
| `archive/test_sim_engine.py:89` | def | `test_immune_can_capture` | DEAD? | — |
| `archive/test_sim_engine.py:103` | def | `test_different_seeds_different_results` | DEAD? | — |
| `archive/test_sim_engine.py:113` | def | `test_summary_format` | DEAD? | — |
| `archive/test_sim_engine.py:124` | def | `test_dt_convergence_smoke` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:21` | def | `test_stiffness_in_tumor` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:28` | def | `test_stiffness_healthy` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:35` | def | `test_stiffness_transition` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:43` | def | `test_is_in_tumor` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:49` | def | `test_cell_type_in_tumor` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:58` | def | `test_voxel_grid_creates` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:65` | def | `test_voxel_selectivity_initial` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:75` | def | `test_contact_stress_positive` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:81` | def | `test_contact_stress_dlc_amplified` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:90` | def | `test_lysis_cancer_above_threshold` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:95` | def | `test_lysis_cancer_below_threshold` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:100` | def | `test_lysis_cancer_insufficient_time` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:105` | def | `test_lysis_healthy_safe` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:110` | def | `test_squeeze_contact` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:116` | def | `test_squeeze_no_contact` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:122` | def | `test_contact_probability_high_squeeze` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:128` | def | `test_contact_probability_low_squeeze` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:134` | def | `test_k_tracker_safe` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:143` | def | `test_lysis_tracker` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:156` | def | `test_encounter_rate_positive` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:162` | def | `test_evasion_fresh_coating` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:169` | def | `test_evasion_degraded_coating` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:176` | def | `test_tam_drag_outside_tumor` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:182` | def | `test_tam_drag_inside_tumor` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:189` | def | `test_damp_field` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:200` | def | `test_damp_decay` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:208` | def | `test_fibrin_drag_fresh` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:213` | def | `test_fibrin_drag_degraded` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:219` | def | `test_coating_degrades` | DEAD? | — |
| `archive/test_tumor_lysis_immune.py:226` | def | `test_coating_halflife` | DEAD? | — |
| `archive/trace_all_centerlines.py:30` | const | `OUTPUT_DIR` | USED | — |
| `archive/trace_all_centerlines.py:31` | const | `MESH_NAME` | USED | — |
| `archive/trace_all_centerlines.py:34` | const | `STEP_SIZE` | USED | — |
| `archive/trace_all_centerlines.py:35` | const | `MAX_STEPS` | USED | — |
| `archive/trace_all_centerlines.py:36` | const | `SEARCH_RADIUS` | USED | — |
| `archive/trace_all_centerlines.py:37` | const | `MIN_CROSS_SECTION` | USED | — |
| `archive/trace_all_centerlines.py:38` | const | `MIN_PATH_POINTS` | USED | — |
| `archive/trace_all_centerlines.py:39` | const | `DIRECTION_SMOOTHING` | USED | — |
| `archive/trace_all_centerlines.py:42` | def | `get_mesh_data` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:71` | def | `build_kdtree` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:80` | def | `find_cross_section` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:110` | def | `estimate_initial_direction` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:159` | def | `trace_centerline` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:222` | def | `trace_both_directions` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:245` | def | `load_existing_paths` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:263` | def | `load_gap_stubs` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:281` | def | `save_path` | USED-INFILE | — |
| `archive/trace_all_centerlines.py:292` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `archive/train_bc_then_ppo.py:134` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py`, `training/retrain_coil_final.py` |
| `archive/train_bc_then_ppo.py:136` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py`, `training/retrain_coil_final.py` |
| `artery.py:17` | class | `CenterlinePoint` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/test_artery.py`, `archive/test_bot.py`, `sim_engine.py` |
| `artery.py:30` | def | `load_centerline_from_csv` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `sim_engine.py`, `training/train_ppo_real_coil.py` |
| `artery.py:57` | def | `interpolate_centerline` | USED-CROSSFILE | `archive/live_trial.py`, `archive/test_artery.py`, `sim_engine.py`, `training/train_ppo_v2.py` |
| `artery.py:96` | def | `to_3d` | USED-CROSSFILE | `archive/test_artery.py`, `bot.py`, `sim_engine.py` |
| `artery.py:127` | def | `radial_frame` | USED-INFILE | — |
| `artery.py:159` | def | `azimuth_of` | USED-CROSSFILE | `sim_engine.py` |
| `artery.py:180` | def | `wall_distance` | USED-CROSSFILE | `archive/test_artery.py`, `sim_engine.py` |
| `artery.py:196` | def | `clamp_radial_position` | USED-CROSSFILE | `archive/test_artery.py`, `bot.py`, `sim_engine.py` |
| `blender/blender_add_trajectory.py:5` | const | `REBUILD_DIR` | USED | `blender/blender_trace_all_vessels.py`, `blender/blender_visualize_grid.py` |
| `blender/blender_anls_visualization.py:17` | const | `SCRIPT_DIR` | USED | — |
| `blender/blender_anls_visualization.py:19` | const | `DATA_DIR` | USED | — |
| `blender/blender_anls_visualization.py:20` | const | `CENTERLINE_CSV` | USED | — |
| `blender/blender_anls_visualization.py:21` | const | `MOUTHS_CSV` | USED | — |
| `blender/blender_anls_visualization.py:22` | const | `TRAJ_CSV` | USED | — |
| `blender/blender_anls_visualization.py:23` | const | `COMP_DIR` | USED | — |
| `blender/blender_anls_visualization.py:24` | const | `FULL_MESH` | USED | — |
| `blender/blender_anls_visualization.py:27` | const | `IMPORT_FULL_MESH` | USED | — |
| `blender/blender_anls_visualization.py:28` | const | `IMPORT_TUMOR_COMPS` | USED | — |
| `blender/blender_anls_visualization.py:30` | const | `IMPORT_HEALTHY_COMPS` | USED | — |
| `blender/blender_anls_visualization.py:31` | const | `DRAW_DIJKSTRA_TUMOR` | USED | — |
| `blender/blender_anls_visualization.py:32` | const | `DRAW_DIJKSTRA_HEALTHY` | USED | — |
| `blender/blender_anls_visualization.py:33` | const | `DRAW_HERO_TRAJ` | USED | — |
| `blender/blender_anls_visualization.py:35` | const | `TUMOR_VESSEL_IDS` | USED | — |
| `blender/blender_anls_visualization.py:36` | const | `HEALTHY_SHOW_IDS` | USED | — |
| `blender/blender_anls_visualization.py:39` | const | `TUMOR_CENTER` | USED | `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `blender/blender_visualize_grid.py`, `tools/verify_tumor_geometry.py` |
| `blender/blender_anls_visualization.py:40` | const | `TUMOR_RADIUS` | USED | `archive/diagnose.py`, `archive/mega_diagnostic_v2.py`, `blender/blender_visualize_grid.py`, `constants.py`, `tools/verify_tumor_geometry.py`, `tumor.py` |
| `blender/blender_anls_visualization.py:41` | const | `TUMOR_S_MM` | USED | — |
| `blender/blender_anls_visualization.py:42` | const | `EVIDENCE_S_START` | USED | — |
| `blender/blender_anls_visualization.py:43` | const | `EVIDENCE_S_END` | USED | — |
| `blender/blender_anls_visualization.py:44` | const | `TUMOR_BUFFER` | USED | — |
| `blender/blender_anls_visualization.py:47` | def | `setup_scene` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:57` | def | `make_mat` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:69` | def | `load_centerline` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py` |
| `blender/blender_anls_visualization.py:78` | def | `draw_centerline` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:97` | def | `draw_evidence_zone` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:117` | def | `draw_tumor` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:132` | def | `draw_dijkstra_arterioles` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:192` | def | `import_tumor_components` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:216` | def | `import_healthy_components` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:240` | def | `import_full_mesh` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:252` | def | `draw_arteriole_mouths` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:291` | def | `draw_hero_trajectory` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:296` | def | `interp` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `sim_engine.py`, `stream.py`, `training/train_ppo_v3_real.py` |
| `blender/blender_anls_visualization.py:325` | def | `setup_camera` | USED-INFILE | — |
| `blender/blender_anls_visualization.py:337` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `blender/blender_export_objs.py:4` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender/blender_particles.py:9` | def | `create_rbc_template` | USED-INFILE | — |
| `blender/blender_particles.py:30` | def | `create_wbc_template` | USED-INFILE | — |
| `blender/blender_particles.py:46` | def | `create_platelet_template` | USED-INFILE | — |
| `blender/blender_trace_all_vessels.py:8` | const | `REBUILD_DIR` | USED | `blender/blender_add_trajectory.py`, `blender/blender_visualize_grid.py` |
| `blender/blender_visualize_grid.py:6` | const | `REBUILD_DIR` | USED | `blender/blender_add_trajectory.py`, `blender/blender_trace_all_vessels.py` |
| `blender/blender_visualize_grid.py:7` | const | `TUMOR_CENTER` | USED | `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `blender/blender_anls_visualization.py`, `tools/verify_tumor_geometry.py` |
| `blender/blender_visualize_grid.py:8` | const | `TUMOR_RADIUS` | USED | `archive/diagnose.py`, `archive/mega_diagnostic_v2.py`, `blender/blender_anls_visualization.py`, `constants.py`, `tools/verify_tumor_geometry.py`, `tumor.py` |
| `blender_demo/scripts/anls_ui.py:66` | const | `CAMS` | USED | — |
| `blender_demo/scripts/anls_ui.py:73` | const | `BLOOD` | USED | — |
| `blender_demo/scripts/anls_ui.py:74` | const | `STATS_OBJ` | USED | — |
| `blender_demo/scripts/anls_ui.py:76` | const | `_STATS` | USED | — |
| `blender_demo/scripts/anls_ui.py:77` | const | `_SIM` | USED | — |
| `blender_demo/scripts/anls_ui.py:78` | const | `_KEYMAPS` | USED | — |
| `blender_demo/scripts/anls_ui.py:81` | def | `_stats` | USED-CROSSFILE | `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/anls_ui.py:109` | def | `_sim_seconds` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:129` | def | `apply_camera` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:150` | def | `_current_cam` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:161` | class | `ANLS_OT_set_camera` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:170` | def | `poll` | USED-CROSSFILE | `blender_demo/scripts/safe_blender.py` |
| `blender_demo/scripts/anls_ui.py:177` | def | `execute` | DEAD? | — |
| `blender_demo/scripts/anls_ui.py:189` | class | `ANLS_OT_look_through` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:195` | def | `execute` | DEAD? | — |
| `blender_demo/scripts/anls_ui.py:208` | class | `ANLS_PT_control` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:215` | def | `draw` | USED-CROSSFILE | `blender_demo/scripts/make_contact_sheet.py`, `blender_demo/scripts/make_master_sheet.py` |
| `blender_demo/scripts/anls_ui.py:255` | def | `field` | USED-CROSSFILE | `archive/live_trial.py`, `archive/reference_monolith.py`, `archive/test_tumor_lysis_immune.py`, `artery.py`, `bot.py`, `immune.py` |
| `blender_demo/scripts/anls_ui.py:282` | const | `HOTKEY_KEYMAP` | USED | — |
| `blender_demo/scripts/anls_ui.py:285` | def | `_conflicts` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:300` | def | `_register_keymaps` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:352` | def | `_unregister_keymaps` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:359` | def | `_hotkeys_update` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:366` | def | `_on_frame` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:377` | const | `_TAB_TRIES` | USED | — |
| `blender_demo/scripts/anls_ui.py:380` | def | `_sidebar_regions` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:392` | def | `_focus_tab` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:417` | def | `_retry_tab` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:431` | def | `_startup` | USED-INFILE | — |
| `blender_demo/scripts/anls_ui.py:452` | const | `CLASSES` | USED | — |
| `blender_demo/scripts/anls_ui.py:455` | def | `register` | USED-CROSSFILE | `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py`, `blender_demo/scripts/live_demo_simple.py`, `blender_demo/scripts/open_phase1.py` |
| `blender_demo/scripts/anls_ui.py:468` | def | `unregister` | DEAD? | — |
| `blender_demo/scripts/blender_live_subscriber.py:19` | const | `DEPS` | USED | `blender_demo/scripts/blender_validate_stream.py` |
| `blender_demo/scripts/blender_live_subscriber.py:20` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_validate_stream.py` |
| `blender_demo/scripts/blender_live_subscriber.py:21` | const | `ASSETS` | USED | `blender_demo/scripts/render_sample.py` |
| `blender_demo/scripts/blender_live_subscriber.py:22` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/blender_live_subscriber.py:32` | def | `get_bot_proxy` | USED-INFILE | — |
| `blender_demo/scripts/blender_live_subscriber.py:42` | def | `build_swarm` | USED-CROSSFILE | `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/blender_live_subscriber.py:71` | def | `_tick` | USED-CROSSFILE | `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/blender_validate_stream.py:10` | const | `DEPS` | USED | `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/blender_validate_stream.py:11` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/blender_validate_stream.py:20` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/bot_geometry.py:14` | def | `bot_axes` | USED-INFILE | — |
| `blender_demo/scripts/bot_geometry.py:38` | def | `nose_dir` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/bot_geometry.py:43` | def | `describe` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/bots_visible_render.py:5` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_major_update.py`, `archive/lockIn_physics.py` |
| `blender_demo/scripts/bots_visible_render.py:6` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/bots_visible_render.py:7` | const | `SCENE` | USED | `blender_demo/scripts/test_live_demo_stack.py` |
| `blender_demo/scripts/bots_visible_render.py:8` | const | `BOT` | USED | `blender_demo/scripts/build_swarm_view.py`, `blender_demo/scripts/test_live_demo_stack.py` |
| `blender_demo/scripts/bots_visible_render.py:9` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `blender_demo/scripts/bots_visible_render.py:10` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/bots_visible_render.py:27` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_all_library.py:5` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_all_library.py:6` | const | `THUMB` | USED | `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/make_contact_sheet.py`, `blender_demo/scripts/make_master_sheet.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/build_all_library.py:7` | const | `AS` | USED | — |
| `blender_demo/scripts/build_all_library.py:8` | const | `MOD` | USED | — |
| `blender_demo/scripts/build_all_library.py:11` | const | `JOBS` | USED | `blender_demo/scripts/diagnose_reshoot.py` |
| `blender_demo/scripts/build_all_library.py:24` | def | `shoot` | USED-CROSSFILE | `blender_demo/scripts/extract_library.py` |
| `blender_demo/scripts/build_assets_blend.py:7` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/open_phase1.py` |
| `blender_demo/scripts/build_assets_blend.py:8` | const | `OUT_BLEND` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `blender_demo/scripts/extract_and_shoot.py` |
| `blender_demo/scripts/build_assets_blend.py:9` | const | `CAST` | USED | `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/render_bot_check.py`, `blender_demo/scripts/render_sample.py`, `blender_demo/scripts/render_verify.py` |
| `blender_demo/scripts/build_assets_blend.py:22` | def | `mat` | USED-CROSSFILE | `_QUARANTINE/blender/blender_load_particles.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/trace_all_centerlines.py`, `blender/blender_add_trajectory.py`, `blender/blender_anls_visualization.py`, `blender/blender_particles.py` |
| `blender_demo/scripts/build_margination_view.py:17` | const | `OUTB` | USED | `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/build_margination_view.py:17` | const | `STILL` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `blender_demo/scripts/build_margination_view.py:18` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/build_margination_view.py:18` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_margination_view.py:19` | const | `RBCOBJ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/stress_density.py` |
| `blender_demo/scripts/build_margination_view.py:19` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/decimate_artery.py` |
| `blender_demo/scripts/build_margination_view.py:20` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/live_demo_full.py`, `training/retrain_coil_final.py` |
| `blender_demo/scripts/build_margination_view.py:20` | const | `LEN` | USED | — |
| `blender_demo/scripts/build_margination_view.py:20` | const | `DEPTH` | USED | — |
| `blender_demo/scripts/build_margination_view.py:20` | const | `SP` | USED | — |
| `blender_demo/scripts/build_margination_view.py:21` | const | `NF` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_margination_view.py:21` | const | `REVS` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `blender_demo/scripts/build_margination_view.py:21` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `blender_demo/scripts/build_margination_view.py:26` | def | `load` | USED-CROSSFILE | `_QUARANTINE/blender/blender_load_particles.py`, `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `blender_demo/scripts/build_margination_view.py:68` | const | `NOSE` | USED | `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/build_margination_view.py:70` | const | `FLOW` | USED | — |
| `blender_demo/scripts/build_margination_view.py:72` | def | `bot_state` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/live_trial.py`, `archive/reference_monolith.py`, `traffic.py` |
| `blender_demo/scripts/build_margination_view.py:84` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_margination_view.py:88` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_margination_view.py:100` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_margination_view.py:102` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_margination_view.py:104` | def | `cloud` | USED-CROSSFILE | `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/build_margination_view.py:154` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/build_scene_baked.py:23` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/open_phase1.py` |
| `blender_demo/scripts/build_scene_baked.py:24` | const | `PREFIX` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/capture_stream.py` |
| `blender_demo/scripts/build_scene_baked.py:25` | const | `OUTB` | USED | `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/build_scene_baked.py:26` | const | `NF` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/build_scene_baked.py:27` | const | `SRC_A` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:28` | const | `SRC_B` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:30` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/build_scene_baked.py:31` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/build_scene_baked.py:36` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `blender_demo/scripts/build_scene_baked.py:37` | const | `BOT_SRC` | USED | `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:38` | const | `RBC_OBJ` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:39` | const | `SIM_DT` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:40` | const | `HR` | USED | `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:41` | const | `BOT_SIZE` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:42` | const | `CELL_SPACING` | USED | `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:43` | const | `CELL_BOX` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:44` | const | `CELL_TIME_SCALE` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:46` | const | `HERO_LENS` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:53` | def | `deselect_all` | USED-CROSSFILE | `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/build_scene_baked.py:59` | def | `join_selected` | USED-INFILE | — |
| `blender_demo/scripts/build_scene_baked.py:69` | def | `load_asset` | USED-INFILE | — |
| `blender_demo/scripts/build_scene_baked.py:124` | const | `MODELS` | USED | `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/build_scene_baked.py:125` | const | `TEX` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:142` | def | `wire_pbr` | USED-INFILE | — |
| `blender_demo/scripts/build_scene_baked.py:148` | def | `img` | USED-CROSSFILE | `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/build_scene_baked.py:171` | def | `centerline` | USED-CROSSFILE | `archive/live_trial.py`, `archive/sensitivity_analysis.py`, `bot.py`, `scripts/map_endpoints.py`, `sim_engine.py`, `stream.py` |
| `blender_demo/scripts/build_scene_baked.py:178` | def | `frame_at` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:187` | def | `nearest_s` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py`, `scripts/map_endpoints.py` |
| `blender_demo/scripts/build_scene_baked.py:232` | const | `PTS` | USED | `blender_demo/scripts/make_bot_proxy.py` |
| `blender_demo/scripts/build_scene_baked.py:232` | const | `FRS` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:232` | const | `HEAD` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:233` | const | `PHASE` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:233` | const | `STATE` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:238` | const | `HERO_ID` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:304` | def | `build_swarm` | USED-CROSSFILE | `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:386` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/build_scene_baked.py:393` | const | `BOX_SHIFT` | USED | — |
| `blender_demo/scripts/build_scene_baked.py:432` | def | `build_blood` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_baked.py:517` | const | `HERO_BACK` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_scene_real.py:9` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/build_scene_real.py:10` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/build_scene_real.py:11` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/build_scene_real.py:12` | const | `COIL_LOC` | USED | — |
| `blender_demo/scripts/build_scene_real.py:16` | def | `append_mesh` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py` |
| `blender_demo/scripts/build_scene_real.py:29` | def | `normalize_mesh` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py` |
| `blender_demo/scripts/build_scene_real.py:38` | def | `pbsdf` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py` |
| `blender_demo/scripts/build_swarm_asy.py:8` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/build_swarm_asy.py:9` | const | `BASE` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_swarm_view.py`, `blender_demo/scripts/catalogue_scene.py`, `blender_demo/scripts/make_bot_lod.py` |
| `blender_demo/scripts/build_swarm_asy.py:10` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/decimate_artery.py` |
| `blender_demo/scripts/build_swarm_asy.py:11` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_swarm_asy.py:12` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/build_swarm_asy.py:13` | const | `PROOF` | USED | `blender_demo/scripts/catalogue_scene.py` |
| `blender_demo/scripts/build_swarm_asy.py:14` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_major_update.py`, `archive/lockIn_physics.py` |
| `blender_demo/scripts/build_swarm_asy.py:31` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/build_swarm_view.py:9` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/build_swarm_view.py:10` | const | `BASE` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/catalogue_scene.py`, `blender_demo/scripts/make_bot_lod.py` |
| `blender_demo/scripts/build_swarm_view.py:11` | const | `BOT` | USED | `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/test_live_demo_stack.py` |
| `blender_demo/scripts/build_swarm_view.py:12` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_swarm_view.py:13` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/build_swarm_view.py:14` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_major_update.py`, `archive/lockIn_physics.py` |
| `blender_demo/scripts/build_swarm_view.py:31` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/build_tumor_scene.py:23` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/open_phase1.py` |
| `blender_demo/scripts/build_tumor_scene.py:24` | const | `OUTB` | USED | `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_tumor_scene.py:25` | const | `N_CANCER` | USED | — |
| `blender_demo/scripts/build_tumor_scene.py:27` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/build_tumor_scene.py:28` | const | `MODELS` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_tumor_scene.py:32` | const | `CANCER_OBJ` | USED | — |
| `blender_demo/scripts/build_tumor_scene.py:33` | const | `BOT_SRC` | USED | `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/build_tumor_scene.py:34` | const | `CANCER_D` | USED | — |
| `blender_demo/scripts/build_tumor_scene.py:35` | const | `HEALTHY_D` | USED | — |
| `blender_demo/scripts/build_tumor_scene.py:36` | const | `BOT_LEN` | USED | `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/build_tumor_scene.py:44` | def | `deselect_all` | USED-CROSSFILE | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_tumor_scene.py:50` | def | `wire_cancer_material` | USED-INFILE | — |
| `blender_demo/scripts/build_tumor_scene.py:57` | def | `img` | USED-CROSSFILE | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/build_tumor_scene.py:149` | const | `NOSE` | USED | `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/build_tumor_scene.py:164` | const | `CE` | USED | — |
| `blender_demo/scripts/build_tumor_scene.py:168` | def | `cloud` | USED-CROSSFILE | `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/capture_and_verify.py:12` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/capture_and_verify.py:12` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/capture_and_verify.py:12` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/capture_and_verify.py:13` | const | `IDLE` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/capture_stream.py` |
| `blender_demo/scripts/capture_stream.py:18` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/capture_stream.py:18` | const | `PREFIX` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/capture_stream.py:19` | const | `IDLE` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/capture_and_verify.py` |
| `blender_demo/scripts/catalog_blends.py:7` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/catalog_blends.py:8` | const | `BLENDS` | USED | — |
| `blender_demo/scripts/catalog_blends.py:23` | const | `KW` | USED | `blender_demo/scripts/dump_scene.py` |
| `blender_demo/scripts/catalog_blends.py:29` | def | `scan` | USED-INFILE | — |
| `blender_demo/scripts/catalogue_scene.py:7` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/catalogue_scene.py:8` | const | `BASE` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/build_swarm_view.py`, `blender_demo/scripts/make_bot_lod.py` |
| `blender_demo/scripts/catalogue_scene.py:9` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/catalogue_scene.py:10` | const | `NT` | USED | `blender_demo/scripts/extract_library.py` |
| `blender_demo/scripts/catalogue_scene.py:11` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/catalogue_scene.py:12` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/catalogue_scene.py:13` | const | `PROOF` | USED | `blender_demo/scripts/build_swarm_asy.py` |
| `blender_demo/scripts/catalogue_scene.py:21` | def | `add_asset` | USED-INFILE | — |
| `blender_demo/scripts/decimate_artery.py:4` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `blender_demo/scripts/decimate_artery.py:5` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/diagnose_reshoot.py:6` | const | `HERO` | USED | `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/diagnose_reshoot.py:7` | const | `THUMB` | USED | `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/make_contact_sheet.py`, `blender_demo/scripts/make_master_sheet.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/diagnose_reshoot.py:9` | const | `JOBS` | USED | `blender_demo/scripts/build_all_library.py` |
| `blender_demo/scripts/diagnose_reshoot.py:11` | def | `clay` | USED-INFILE | — |
| `blender_demo/scripts/dump_scene.py:25` | const | `KW` | USED | `blender_demo/scripts/catalog_blends.py` |
| `blender_demo/scripts/dump_transforms.py:6` | const | `KEYS` | USED | — |
| `blender_demo/scripts/dump_transforms.py:17` | const | `L` | USED | `archive/new_forces_reference.py`, `blender_demo/scripts/bot_geometry.py`, `tools/audit_inventory.py`, `tools/audit_reachability.py` |
| `blender_demo/scripts/dump_transforms.py:17` | const | `D` | USED | — |
| `blender_demo/scripts/extract_library.py:6` | const | `HERO` | USED | `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/extract_library.py:7` | const | `THUMB` | USED | `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/make_contact_sheet.py`, `blender_demo/scripts/make_master_sheet.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/extract_library.py:8` | const | `NT` | USED | `blender_demo/scripts/catalogue_scene.py` |
| `blender_demo/scripts/extract_library.py:9` | const | `AK` | USED | — |
| `blender_demo/scripts/extract_library.py:13` | const | `MANIFEST` | USED | — |
| `blender_demo/scripts/extract_library.py:26` | def | `shoot` | USED-CROSSFILE | `blender_demo/scripts/build_all_library.py` |
| `blender_demo/scripts/live_demo.py:20` | const | `ARGS` | USED | `blender_demo/scripts/live_demo_full.py`, `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo.py:21` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo.py:22` | const | `HEADLESS_TEST` | USED | — |
| `blender_demo/scripts/live_demo.py:24` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/live_demo.py:25` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/live_demo.py:31` | const | `BOT_SRC` | USED | `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo.py:32` | const | `LODB` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py` |
| `blender_demo/scripts/live_demo.py:33` | const | `BOT_VIS_SCALE` | USED | — |
| `blender_demo/scripts/live_demo.py:37` | def | `build_stage` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo.py:89` | def | `load_bot` | USED-INFILE | — |
| `blender_demo/scripts/live_demo.py:124` | def | `build_swarm` | USED-CROSSFILE | `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo.py:162` | def | `headings` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py`, `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo.py:179` | def | `push_frame` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo.py:195` | def | `_run` | USED-INFILE | — |
| `blender_demo/scripts/live_demo.py:251` | def | `_tick` | USED-CROSSFILE | `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/live_demo.py:269` | def | `start` | USED-CROSSFILE | `archive/state_dump.py`, `blender_demo/scripts/live_demo_full.py`, `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo_full.py:34` | const | `ARGS` | USED | `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo_full.py:35` | def | `_flag` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:37` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/live_demo_full.py:38` | const | `SELFTEST` | USED | `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo_full.py:39` | const | `START_CAM` | USED | — |
| `blender_demo/scripts/live_demo_full.py:40` | const | `TRUE_SCALE` | USED | — |
| `blender_demo/scripts/live_demo_full.py:42` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/live_demo_full.py:43` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/live_demo_full.py:50` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:51` | const | `BOT_SRC` | USED | `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/live_demo_full.py:52` | const | `RBC_OBJ` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:54` | const | `BOT_TRUE` | USED | — |
| `blender_demo/scripts/live_demo_full.py:55` | const | `BOT_OVERVIEW` | USED | — |
| `blender_demo/scripts/live_demo_full.py:56` | const | `SIM_DT` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:57` | const | `HR` | USED | `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:60` | const | `CELL_SPACING` | USED | `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:61` | const | `CELL_BOX` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:62` | const | `CELL_TIME_SCALE` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:66` | const | `HERO_LENS` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:67` | const | `HERO_BACK` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:69` | const | `S` | USED | `archive/reference_monolith.py`, `training/train_ppo_v3_real.py` |
| `blender_demo/scripts/live_demo_full.py:73` | def | `load_centerline` | USED-CROSSFILE | `blender/blender_anls_visualization.py` |
| `blender_demo/scripts/live_demo_full.py:80` | def | `frame_at` | USED-CROSSFILE | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:91` | def | `nearest_s` | USED-CROSSFILE | `blender_demo/scripts/build_scene_baked.py`, `scripts/map_endpoints.py` |
| `blender_demo/scripts/live_demo_full.py:97` | def | `_join_selected` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:107` | def | `_deselect_all` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:114` | def | `load_mesh_asset` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:153` | def | `build_stage` | USED-CROSSFILE | `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/live_demo_full.py:190` | def | `build_bot_source` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:222` | def | `build_marker_source` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:244` | def | `build_swarm` | USED-CROSSFILE | `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/live_demo_full.py:253` | def | `tree` | USED-CROSSFILE | `archive/reference_monolith.py`, `tools/audit_inventory.py`, `tools/audit_reachability.py` |
| `blender_demo/scripts/live_demo_full.py:305` | def | `build_blood` | USED-CROSSFILE | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/live_demo_full.py:355` | def | `update_blood` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:422` | const | `CAM_NAMES` | USED | — |
| `blender_demo/scripts/live_demo_full.py:425` | def | `build_cameras` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:448` | def | `anls_cam` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:481` | def | `update_cameras` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:526` | def | `headings` | USED-CROSSFILE | `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo_full.py:543` | def | `push_frame` | USED-CROSSFILE | `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/live_demo_full.py:573` | def | `register_keys` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:574` | class | `ANLS_OT_cam` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_full.py:578` | def | `execute` | DEAD? | — |
| `blender_demo/scripts/live_demo_full.py:593` | def | `run` | USED-CROSSFILE | `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo_full.py:687` | def | `tick` | USED-CROSSFILE | `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo_full.py:708` | def | `start` | USED-CROSSFILE | `archive/state_dump.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_simple.py` |
| `blender_demo/scripts/live_demo_simple.py:19` | const | `ARGS` | USED | `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo_simple.py:20` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py` |
| `blender_demo/scripts/live_demo_simple.py:21` | const | `SELFTEST` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo_simple.py:23` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/live_demo_simple.py:29` | const | `BOT_LEN` | USED | `blender_demo/scripts/build_tumor_scene.py` |
| `blender_demo/scripts/live_demo_simple.py:30` | const | `CAM_BACK` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo_simple.py:31` | const | `CAM_LIFT` | USED | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo_simple.py:34` | def | `build` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_simple.py:141` | def | `headings` | USED-CROSSFILE | `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo_simple.py:157` | def | `push` | USED-INFILE | — |
| `blender_demo/scripts/live_demo_simple.py:186` | def | `run` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo_simple.py:223` | def | `tick` | USED-CROSSFILE | `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/live_demo_simple.py:238` | def | `start` | USED-CROSSFILE | `archive/state_dump.py`, `blender_demo/scripts/live_demo.py`, `blender_demo/scripts/live_demo_full.py` |
| `blender_demo/scripts/make_bot_lod.py:8` | const | `BASE` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_swarm_asy.py`, `blender_demo/scripts/build_swarm_view.py`, `blender_demo/scripts/catalogue_scene.py` |
| `blender_demo/scripts/make_bot_lod.py:9` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `blender_demo/scripts/make_bot_lod.py:10` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/make_bot_lod.py:11` | const | `TARGET` | USED | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/render_sample.py`, `blender_demo/scripts/render_verify.py` |
| `blender_demo/scripts/make_bot_lod_from_real.py:10` | const | `SRC` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_swarm_asy.py` |
| `blender_demo/scripts/make_bot_lod_from_real.py:11` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/make_bot_lod_from_real.py:12` | const | `LOD_FACES` | USED | — |
| `blender_demo/scripts/make_bot_proxy.py:11` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/make_bot_proxy.py:12` | const | `TURNS` | USED | — |
| `blender_demo/scripts/make_bot_proxy.py:13` | const | `RADIUS` | USED | — |
| `blender_demo/scripts/make_bot_proxy.py:14` | const | `LENGTH` | USED | — |
| `blender_demo/scripts/make_bot_proxy.py:15` | const | `PTS` | USED | `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/make_bot_proxy.py:16` | const | `BEVEL_DEPTH` | USED | — |
| `blender_demo/scripts/make_bot_proxy.py:17` | const | `BEVEL_RES` | USED | — |
| `blender_demo/scripts/make_coil_hero.py:5` | const | `OBJ` | USED | `blender_demo/scripts/extract_and_shoot.py` |
| `blender_demo/scripts/make_coil_hero.py:6` | const | `HERO` | USED | `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/make_coil_hero.py:7` | const | `THUMB` | USED | `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_contact_sheet.py`, `blender_demo/scripts/make_master_sheet.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/make_contact_sheet.py:5` | const | `THUMB` | USED | `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/make_master_sheet.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/make_contact_sheet.py:6` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/make_contact_sheet.py:7` | const | `ORDER` | USED | `blender_demo/scripts/make_master_sheet.py` |
| `blender_demo/scripts/make_contact_sheet.py:22` | const | `W` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/make_master_sheet.py` |
| `blender_demo/scripts/make_contact_sheet.py:23` | const | `H` | USED | `blender_demo/scripts/make_master_sheet.py` |
| `blender_demo/scripts/make_master_sheet.py:5` | const | `LIB` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/make_master_sheet.py:6` | const | `THUMB` | USED | `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/make_contact_sheet.py`, `blender_demo/scripts/reshoot_cells.py` |
| `blender_demo/scripts/make_master_sheet.py:7` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/make_master_sheet.py:10` | const | `ORDER` | USED | `blender_demo/scripts/make_contact_sheet.py` |
| `blender_demo/scripts/make_master_sheet.py:19` | const | `W` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/make_contact_sheet.py` |
| `blender_demo/scripts/make_master_sheet.py:20` | const | `H` | USED | `blender_demo/scripts/make_contact_sheet.py` |
| `blender_demo/scripts/open_assets_scene.py:8` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/open_phase1.py` |
| `blender_demo/scripts/open_assets_scene.py:9` | const | `CAST` | USED | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/render_bot_check.py`, `blender_demo/scripts/render_sample.py`, `blender_demo/scripts/render_verify.py` |
| `blender_demo/scripts/open_assets_scene.py:22` | def | `mat` | USED-CROSSFILE | `_QUARANTINE/blender/blender_load_particles.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/trace_all_centerlines.py`, `blender/blender_add_trajectory.py`, `blender/blender_anls_visualization.py`, `blender/blender_particles.py` |
| `blender_demo/scripts/open_phase1.py:11` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/open_assets_scene.py` |
| `blender_demo/scripts/open_phase1.py:12` | const | `CAM` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/render_scene.py` |
| `blender_demo/scripts/open_phase1.py:14` | const | `NAMES` | USED | `blender_demo/scripts/render_scene.py` |
| `blender_demo/scripts/open_phase1.py:17` | def | `apply` | USED-INFILE | — |
| `blender_demo/scripts/render_base_light.py:4` | const | `BLEND` | USED | `blender_demo/scripts/render_real_scene.py` |
| `blender_demo/scripts/render_base_light.py:5` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/render_bot_check.py:5` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/open_assets_scene.py` |
| `blender_demo/scripts/render_bot_check.py:6` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/render_bot_check.py:7` | const | `CAST` | USED | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/render_sample.py`, `blender_demo/scripts/render_verify.py` |
| `blender_demo/scripts/render_bot_check.py:12` | def | `mat` | USED-CROSSFILE | `_QUARANTINE/blender/blender_load_particles.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/trace_all_centerlines.py`, `blender/blender_add_trajectory.py`, `blender/blender_anls_visualization.py`, `blender/blender_particles.py` |
| `blender_demo/scripts/render_real_scene.py:4` | const | `BLEND` | USED | `blender_demo/scripts/render_base_light.py` |
| `blender_demo/scripts/render_real_scene.py:5` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/render_sample.py:10` | const | `ASSETS` | USED | `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/render_sample.py:11` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/render_sample.py:14` | const | `CAST` | USED | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/render_bot_check.py`, `blender_demo/scripts/render_verify.py` |
| `blender_demo/scripts/render_sample.py:21` | const | `TARGET` | USED | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/make_bot_lod.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/render_verify.py` |
| `blender_demo/scripts/render_sample.py:22` | const | `SPACING` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/stress_density.py` |
| `blender_demo/scripts/render_sample.py:27` | def | `mat` | USED-CROSSFILE | `_QUARANTINE/blender/blender_load_particles.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/trace_all_centerlines.py`, `blender/blender_add_trajectory.py`, `blender/blender_anls_visualization.py`, `blender/blender_particles.py` |
| `blender_demo/scripts/render_sample.py:67` | def | `add_light` | USED-INFILE | — |
| `blender_demo/scripts/render_scene.py:7` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/open_assets_scene.py` |
| `blender_demo/scripts/render_scene.py:8` | const | `CAM` | USED | `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/open_phase1.py` |
| `blender_demo/scripts/render_scene.py:8` | const | `OUTDIR` | USED | — |
| `blender_demo/scripts/render_scene.py:9` | const | `STEP` | USED | — |
| `blender_demo/scripts/render_scene.py:11` | const | `NAMES` | USED | `blender_demo/scripts/open_phase1.py` |
| `blender_demo/scripts/render_verify.py:8` | const | `A` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/build_scene_baked.py`, `blender_demo/scripts/build_tumor_scene.py`, `blender_demo/scripts/open_assets_scene.py` |
| `blender_demo/scripts/render_verify.py:9` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/render_verify.py:12` | const | `CAST` | USED | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/open_assets_scene.py`, `blender_demo/scripts/render_bot_check.py`, `blender_demo/scripts/render_sample.py` |
| `blender_demo/scripts/render_verify.py:25` | def | `mat` | USED-CROSSFILE | `_QUARANTINE/blender/blender_load_particles.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/trace_all_centerlines.py`, `blender/blender_add_trajectory.py`, `blender/blender_anls_visualization.py`, `blender/blender_particles.py` |
| `blender_demo/scripts/render_verify.py:33` | def | `label` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/fix_all_audit.py` |
| `blender_demo/scripts/render_verify.py:65` | def | `light` | USED-CROSSFILE | `blender_demo/scripts/build_assets_blend.py`, `blender_demo/scripts/open_assets_scene.py` |
| `blender_demo/scripts/reshoot_cells.py:6` | const | `HERO` | USED | `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_coil_hero.py` |
| `blender_demo/scripts/reshoot_cells.py:7` | const | `THUMB` | USED | `blender_demo/scripts/build_all_library.py`, `blender_demo/scripts/diagnose_reshoot.py`, `blender_demo/scripts/extract_library.py`, `blender_demo/scripts/make_coil_hero.py`, `blender_demo/scripts/make_contact_sheet.py`, `blender_demo/scripts/make_master_sheet.py` |
| `blender_demo/scripts/reshoot_cells.py:8` | const | `CLAY` | USED | — |
| `blender_demo/scripts/safe_blender.py:9` | const | `BLENDER` | USED | — |
| `blender_demo/scripts/safe_blender.py:10` | const | `RSS_KILL_GB` | USED | — |
| `blender_demo/scripts/safe_blender.py:12` | const | `AVAIL_MIN_GB` | USED | — |
| `blender_demo/scripts/safe_blender.py:14` | const | `PAGE` | USED | — |
| `blender_demo/scripts/safe_blender.py:17` | def | `avail_gb` | USED-INFILE | — |
| `blender_demo/scripts/safe_blender.py:29` | def | `rss_gb` | USED-CROSSFILE | `blender_demo/scripts/stress_density.py` |
| `blender_demo/scripts/safe_blender.py:37` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `blender_demo/scripts/stress_density.py:12` | const | `COUNTS` | USED | — |
| `blender_demo/scripts/stress_density.py:13` | const | `RBCOBJ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/build_margination_view.py` |
| `blender_demo/scripts/stress_density.py:14` | const | `SPACING` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `blender_demo/scripts/render_sample.py` |
| `blender_demo/scripts/stress_density.py:17` | def | `rss_gb` | USED-CROSSFILE | `blender_demo/scripts/safe_blender.py` |
| `blender_demo/scripts/stress_density.py:51` | def | `build_cloud` | USED-INFILE | — |
| `blender_demo/scripts/test_live_demo_stack.py:11` | const | `N` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_major_update.py`, `archive/lockIn_physics.py` |
| `blender_demo/scripts/test_live_demo_stack.py:12` | const | `REPO` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `blender_demo/scripts/blender_live_subscriber.py` |
| `blender_demo/scripts/test_live_demo_stack.py:13` | const | `SCENE` | USED | `blender_demo/scripts/bots_visible_render.py` |
| `blender_demo/scripts/test_live_demo_stack.py:14` | const | `BOT` | USED | `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_swarm_view.py` |
| `blender_demo/scripts/test_live_demo_stack.py:15` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `blender_demo/scripts/test_live_demo_stack.py:16` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `blender_demo/scripts/test_live_demo_stack.py:23` | const | `M` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py` |
| `blender_demo/scripts/test_live_demo_stack.py:24` | const | `P` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/new_forces_reference.py`, `archive/test_forces.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_margination_view.py` |
| `blood.py:21` | def | `blood_velocity` | USED-CROSSFILE | `archive/test_blood.py`, `sim_engine.py` |
| `blood.py:42` | def | `local_viscosity` | USED-CROSSFILE | `archive/test_blood.py`, `sim_engine.py` |
| `blood.py:64` | def | `shear_rate_at_wall` | USED-CROSSFILE | `archive/test_blood.py`, `sim_engine.py` |
| `blood.py:77` | def | `pulsatile_radius` | USED-CROSSFILE | `archive/test_blood.py`, `sim_engine.py` |
| `blood.py:93` | def | `capillary_flow_velocity` | USED-CROSSFILE | `archive/test_blood.py` |
| `blood.py:113` | def | `reynolds_number` | USED-CROSSFILE | `archive/test_blood.py` |
| `blood.py:131` | def | `womersley_number` | USED-CROSSFILE | `archive/test_blood.py` |
| `blood.py:156` | const | `DEAN_FACTOR` | USED | `archive/reference_monolith.py` |
| `blood.py:158` | def | `dean_secondary_velocity` | USED-CROSSFILE | `archive/test_blood.py`, `sim_engine.py` |
| `blood.py:170` | def | `dean_number` | USED-CROSSFILE | `archive/test_blood.py` |
| `bot.py:36` | const | `STATE_TRAVEL` | USED | `archive/reference_monolith.py`, `archive/test_bot.py`, `archive/test_sim_engine.py`, `sim_engine.py` |
| `bot.py:37` | const | `STATE_TUMOR` | USED | `archive/reference_monolith.py`, `archive/test_bot.py`, `archive/test_sim_engine.py`, `sim_engine.py` |
| `bot.py:38` | const | `STATE_QUEUE` | USED | `archive/reference_monolith.py` |
| `bot.py:39` | const | `STATE_CAP` | USED | `archive/reference_monolith.py`, `archive/test_bot.py`, `sim_engine.py` |
| `bot.py:40` | const | `STATE_DONE` | USED | `archive/reference_monolith.py`, `archive/test_bot.py`, `archive/test_sim_engine.py`, `sim_engine.py`, `traffic.py` |
| `bot.py:42` | const | `STATE_NAMES` | USED | `archive/test_bot.py`, `sim_engine.py` |
| `bot.py:52` | class | `BotState` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_bot.py`, `sim_engine.py` |
| `bot.py:96` | def | `update_coating` | USED-CROSSFILE | `archive/test_bot.py`, `sim_engine.py` |
| `bot.py:110` | def | `check_immune_capture` | USED-CROSSFILE | `archive/test_bot.py`, `sim_engine.py` |
| `bot.py:141` | def | `compute_wall_forces` | USED-CROSSFILE | `sim_engine.py` |
| `bot.py:188` | def | `faxen_wall_correction` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `bot.py:203` | def | `local_gamma` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `bot.py:214` | def | `compute_axial_velocity` | USED-CROSSFILE | `archive/test_bot.py`, `sim_engine.py` |
| `bot.py:292` | def | `update_evidence` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_bot.py`, `sim_engine.py` |
| `bot.py:390` | def | `try_capillary_entry` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `sim_engine.py` |
| `bot.py:430` | def | `step` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/diagnose.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/reference_monolith.py` |
| `constants.py:17` | const | `BOT_LENGTH` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:18` | const | `BOT_R` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py` |
| `constants.py:19` | const | `BOT_TURNS` | USED | `archive/reference_monolith.py`, `scripts/ecm_stepout_derivation.py` |
| `constants.py:20` | const | `BOT_PITCH` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/reference_monolith.py`, `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `constants.py:22` | const | `WIRE_R` | USED | `archive/mega_audit.py`, `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `constants.py:24` | const | `FILL_FRACTION` | USED | `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `constants.py:27` | const | `V_SOLID` | USED | `archive/master_fix.py`, `archive/reference_monolith.py` |
| `constants.py:28` | const | `BOT_MASS` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/fix_all_audit.py`, `archive/full_diagnostic.py`, `archive/live_trial.py` |
| `constants.py:37` | const | `E_IP_DIP` | USED | — |
| `constants.py:40` | const | `M_SAT` | USED | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py`, `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `constants.py:44` | const | `NI_THICKNESS` | USED | `archive/mega_diagnostic_v2.py`, `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py` |
| `constants.py:45` | const | `NI_DENSITY` | USED | — |
| `constants.py:48` | const | `E_DLC` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py` |
| `constants.py:49` | const | `DLC_THICKNESS` | USED | — |
| `constants.py:50` | const | `DLC_AMPLIFICATION` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/live_trial.py` |
| `constants.py:55` | const | `ZWITTER_THICKNESS` | USED | — |
| `constants.py:56` | const | `ZWITTER_EVASION` | USED | `archive/mega_diagnostic_v2.py`, `bot.py`, `immune.py`, `sim_engine.py` |
| `constants.py:57` | const | `ZWITTER_HALF_LIFE` | USED | `archive/mega_diagnostic_v2.py`, `bot.py`, `immune.py` |
| `constants.py:63` | const | `B_FIELD` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `bot.py` |
| `constants.py:64` | const | `FREQ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:65` | const | `OMEGA` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `constants.py:71` | const | `V_MAG` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `constants.py:73` | const | `MAG_MOM` | USED | `archive/lockIn_physics.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py`, `bot.py` |
| `constants.py:76` | const | `GRAD_B` | USED | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:77` | const | `F_GRAD` | USED | `archive/diagnose.py`, `archive/fix_all_audit.py`, `archive/master_fix.py`, `archive/mega_diagnostic_v2.py`, `archive/state_dump.py`, `training/retrain_coil_final.py` |
| `constants.py:82` | const | `_HELIX_ALPHA` | USED | — |
| `constants.py:85` | const | `_LN_TERM` | USED | — |
| `constants.py:86` | const | `_C_T` | USED | — |
| `constants.py:87` | const | `_C_N` | USED | — |
| `constants.py:89` | const | `_A_RFT` | USED | — |
| `constants.py:90` | const | `_B_RFT` | USED | — |
| `constants.py:92` | const | `V_PROP_FREE` | USED | `archive/fix_all_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `constants.py:95` | const | `WALL_ENHANCEMENT` | USED | `archive/mega_diagnostic_v2.py`, `scripts/ecm_stepout_derivation.py` |
| `constants.py:97` | const | `V_PROP_WALL_RFT` | USED | `archive/mega_diagnostic_v2.py` |
| `constants.py:98` | const | `V_PROP_WALL_FULL` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/anls_full_test.py`, `archive/diagnose_full.py`, `archive/fix_all_audit.py`, `archive/full_diagnostic.py` |
| `constants.py:104` | const | `ECM_STEPOUT_FREQ_HZ` | USED | — |
| `constants.py:105` | const | `ECM_BOT_SPEED_MS_SYNC_UPPER` | USED | — |
| `constants.py:106` | const | `ECM_BOT_SPEED_MS` | USED | `archive/ifp_dwell_corrected.py`, `archive/ifp_dwell_derivation.py`, `interstitial.py` |
| `constants.py:117` | const | `INTERSTITIAL_DWELL_TIME_S` | USED | `interstitial.py`, `sim_engine.py` |
| `constants.py:127` | const | `RHO_BLOOD` | USED | `archive/mega_diagnostic_v2.py`, `blood.py` |
| `constants.py:128` | const | `VISC_0` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blood.py` |
| `constants.py:133` | const | `TAU_Y` | USED | `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/state_dump.py` |
| `constants.py:134` | const | `TAU_Y_LEGACY` | USED | — |
| `constants.py:135` | const | `ETA_INF` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blood.py`, `bot.py` |
| `constants.py:137` | const | `HEMATOCRIT` | USED | `archive/mega_diagnostic_v2.py`, `blood.py`, `bot.py`, `sim_engine.py` |
| `constants.py:138` | const | `RBC_DIAMETER` | USED | `archive/reference_monolith.py` |
| `constants.py:143` | const | `HEART_RATE_HZ` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blood.py`, `bot.py`, `sim_engine.py` |
| `constants.py:144` | const | `SYSTOLIC_RATIO` | USED | `blood.py` |
| `constants.py:145` | const | `COMPLIANCE_AMP` | USED | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py`, `blood.py`, `sim_engine.py` |
| `constants.py:147` | const | `CARDIAC_PHASE_DEFAULT` | USED | — |
| `constants.py:152` | const | `ARTERY_RADIUS` | USED | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `sim_engine.py` |
| `constants.py:158` | const | `ARTERY_RADIUS_EFF` | USED | — |
| `constants.py:159` | const | `ARTERY_LENGTH` | USED | `archive/diagnose.py`, `sim_engine.py` |
| `constants.py:160` | const | `V_CENTER` | USED | `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `_QUARANTINE/scripts/blood_particles.py`, `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `constants.py:167` | const | `TUMOR_RADIUS` | USED | `archive/diagnose.py`, `archive/mega_diagnostic_v2.py`, `blender/blender_anls_visualization.py`, `blender/blender_visualize_grid.py`, `tools/verify_tumor_geometry.py`, `tumor.py` |
| `constants.py:168` | const | `TUMOR_STIFFNESS` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/fix_all_audit.py`, `archive/full_diagnostic.py`, `archive/live_trial.py` |
| `constants.py:169` | const | `HEALTHY_STIFFNESS` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/live_trial.py`, `archive/mega_audit.py` |
| `constants.py:179` | const | `ECM_RATIO` | USED | `archive/fix_all_audit.py`, `tumor.py` |
| `constants.py:189` | const | `LYSIS_CANCER_PA` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `constants.py:190` | const | `LYSIS_CANCER_TIME` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py` |
| `constants.py:191` | const | `LYSIS_HEALTHY_PA` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py` |
| `constants.py:192` | const | `LYSIS_HEALTHY_TIME` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py` |
| `constants.py:197` | const | `K_PER_CELL` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `lysis.py`, `sim_engine.py` |
| `constants.py:198` | const | `K_DANGER_MMOL_L` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `lysis.py` |
| `constants.py:199` | const | `RENAL_CLEARANCE` | USED | `archive/mega_diagnostic_v2.py`, `lysis.py` |
| `constants.py:204` | const | `MU_WALL` | USED | `archive/mega_diagnostic_v2.py`, `bot.py` |
| `constants.py:206` | const | `HAMAKER` | USED | `archive/mega_diagnostic_v2.py`, `bot.py` |
| `constants.py:208` | const | `DEBYE_LENGTH` | USED | `archive/mega_diagnostic_v2.py`, `bot.py` |
| `constants.py:209` | const | `ZETA_BOT` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:210` | const | `ZETA_WALL` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:211` | const | `GLYCOCALYX_THICKNESS` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `bot.py` |
| `constants.py:217` | const | `G` | USED | — |
| `constants.py:218` | const | `G_AXIAL` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:219` | const | `K_BOLTZMANN` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:220` | const | `T_BODY` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:225` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:226` | const | `MAX_T_WALL` | USED | `archive/reference_monolith.py`, `bot.py`, `sim_engine.py` |
| `constants.py:227` | const | `EVIDENCE_THRESHOLD` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/live_trial.py` |
| `constants.py:228` | const | `EVIDENCE_RATE_TUMOR` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `bot.py` |
| `constants.py:233` | const | `CNN_CLASSES` | USED | `ai_models.py`, `archive/reference_monolith.py` |
| `constants.py:234` | const | `BC_ACTIONS` | USED | `ai_models.py`, `archive/reference_monolith.py` |
| `constants.py:235` | const | `PPO_STATE_DIM` | USED | `ai_models.py` |
| `constants.py:236` | const | `PPO_HIDDEN` | USED | `ai_models.py` |
| `constants.py:241` | const | `IMMUNE_HALT_PROB` | USED | `archive/reference_monolith.py` |
| `constants.py:242` | const | `MACROPHAGE_SPEED` | USED | `immune.py` |
| `constants.py:264` | const | `F_GRAD_0` | USED | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/full_diagnostic.py`, `archive/ifp_dwell_corrected.py` |
| `constants.py:265` | const | `PULSE_AMP` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:266` | const | `WOMERSLEY_PHASE_COEFF` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:270` | const | `MU_K_BASE` | USED | `archive/reference_monolith.py` |
| `constants.py:271` | const | `MU_K_STD` | USED | `archive/reference_monolith.py` |
| `constants.py:272` | const | `MU_K_MIN` | USED | `archive/reference_monolith.py` |
| `constants.py:273` | const | `MU_K_MAX` | USED | `archive/reference_monolith.py` |
| `constants.py:278` | const | `CORONA_RATE` | USED | `archive/reference_monolith.py`, `immune.py` |
| `constants.py:279` | const | `CORONA_MAX` | USED | `archive/reference_monolith.py`, `immune.py` |
| `constants.py:284` | const | `CAP_FLOW_FEEDER` | USED | `archive/reference_monolith.py` |
| `constants.py:285` | const | `CAP_FLOW_TERMINAL` | USED | `archive/reference_monolith.py` |
| `constants.py:296` | const | `FATIGUE_DECAY_PER_SEC` | USED | `archive/mega_diagnostic_v2.py` |
| `constants.py:297` | const | `FATIGUE_DECAY` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:301` | const | `R_EFF` | USED | `archive/fix_all_audit.py`, `archive/full_diagnostic.py`, `archive/master_fix.py`, `archive/mega_audit.py`, `archive/reference_monolith.py`, `training/train_ppo_v3.py` |
| `constants.py:302` | const | `GAMMA_0` | USED | `archive/fix_all_audit.py`, `archive/ifp_dwell_derivation.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py` |
| `constants.py:303` | const | `UM` | USED | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `artery.py`, `bot.py`, `sim_engine.py` |
| `constants.py:304` | const | `PI` | USED | `archive/reference_monolith.py`, `bot.py` |
| `constants.py:309` | const | `SINGLE_BOT_EMF_T` | USED | — |
| `constants.py:313` | const | `SWARM_COUNT` | USED | `archive/lockIn_physics.py` |
| `constants.py:314` | const | `AGGREGATE_EMF_T` | USED | — |
| `constants.py:327` | const | `CAP_BOT_SPEED_HEALTHY` | USED | — |
| `constants.py:328` | const | `CAP_BOT_SPEED_TUMOR` | USED | — |
| `constants.py:333` | const | `TISSUE_RELAX_TAU` | USED | `archive/reference_monolith.py` |
| `constants.py:334` | const | `TISSUE_RELAX_BETA` | USED | `archive/reference_monolith.py` |
| `constants.py:336` | const | `T_TUMOR_EXCESS` | USED | — |
| `constants.py:338` | const | `CAP_SQUEEZE_FORCE` | USED | `archive/reference_monolith.py` |
| `constants.py:339` | const | `CAP_STALL_TIME` | USED | `archive/reference_monolith.py` |
| `constants.py:340` | const | `CAP_MIN_DIA` | USED | `archive/reference_monolith.py` |
| `constants.py:342` | const | `CELL_SPACING` | USED | `archive/diagnose.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_scene_baked.py` |
| `constants.py:345` | const | `CANCER_CELL_R_EFF` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:346` | const | `HEALTHY_CELL_R_EFF` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:349` | const | `CATHETER_OD` | USED | — |
| `constants.py:350` | const | `CATHETER_TIP_S` | USED | — |
| `constants.py:351` | const | `CATHETER_FLOW_REDUCTION` | USED | — |
| `constants.py:354` | const | `CAP_WALL_E` | USED | — |
| `constants.py:355` | const | `CAP_WALL_THICK` | USED | — |
| `constants.py:356` | const | `MAX_WALL_STRAIN` | USED | `interstitial.py` |
| `constants.py:362` | const | `R_RBC` | USED | `archive/reference_monolith.py` |
| `constants.py:363` | const | `R_WBC` | USED | `archive/reference_monolith.py` |
| `constants.py:364` | const | `R_PLT` | USED | `archive/reference_monolith.py` |
| `constants.py:365` | const | `R_CANCER` | USED | `archive/reference_monolith.py` |
| `constants.py:366` | const | `R_HEALTHY_CELL` | USED | — |
| `constants.py:369` | const | `E_RBC` | USED | `archive/reference_monolith.py` |
| `constants.py:370` | const | `E_WBC` | USED | `archive/reference_monolith.py` |
| `constants.py:371` | const | `E_PLT` | USED | `archive/reference_monolith.py` |
| `constants.py:372` | const | `E_CANCER_CELL` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:373` | const | `E_HEALTHY_CELL` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_diagnostic_v2.py` |
| `constants.py:376` | const | `D_RBC` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py` |
| `constants.py:377` | const | `D_WBC` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py` |
| `constants.py:378` | const | `D_PLT` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py` |
| `constants.py:381` | const | `CFL_THICKNESS` | USED | `archive/reference_monolith.py` |
| `constants.py:384` | const | `CONTACT_COOLDOWN` | USED | — |
| `constants.py:385` | const | `COL_DT` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py` |
| `constants.py:392` | const | `VORTEX_RADIUS` | USED | — |
| `constants.py:393` | const | `VORTEX_COUPLING` | USED | — |
| `constants.py:394` | const | `SWARM_JAM_THRESHOLD` | USED | — |
| `emf_environment.py:23` | class | `EMFSensor` | USED-CROSSFILE | `ppo_integration.py`, `sim_engine.py`, `training/train_ppo_real.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `emf_environment.py:26` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `emf_environment.py:33` | def | `phase_lag` | USED-CROSSFILE | `archive/reference_monolith.py`, `bot.py`, `ppo_integration.py`, `sim_engine.py`, `training/train_ppo_real.py`, `training/train_ppo_v3.py` |
| `emf_environment.py:39` | def | `single_bot_emf` | USED-CROSSFILE | `training/train_ppo_real.py`, `training/train_ppo_v3.py` |
| `emf_environment.py:46` | def | `aggregate_emf` | USED-INFILE | — |
| `emf_environment.py:54` | def | `emf_time_series` | DEAD? | — |
| `emf_environment.py:65` | class | `MicrobotGymEnv` | USED-CROSSFILE | `training/train_ppo_v2_emf.py` |
| `emf_environment.py:87` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `emf_environment.py:110` | def | `reset` | USED-CROSSFILE | `archive/reference_monolith.py`, `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2_emf.py`, `training/train_swarm_ppo.py` |
| `emf_environment.py:122` | def | `_get_state` | USED-INFILE | — |
| `emf_environment.py:159` | def | `step` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/diagnose.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/reference_monolith.py` |
| `emf_environment.py:206` | def | `state_dim` | USED-CROSSFILE | `ai_models.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_swarm_ppo.py` |
| `emf_environment.py:210` | def | `n_actions` | USED-CROSSFILE | `ai_models.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_swarm_ppo.py` |
| `forces.py:18` | def | `magnetic_torque` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py` |
| `forces.py:36` | def | `helical_propulsion_velocity` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/test_forces.py` |
| `forces.py:55` | def | `magnetic_gradient_force` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `bot.py` |
| `forces.py:72` | def | `stokes_drag` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py` |
| `forces.py:90` | def | `casson_viscosity` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/test_forces.py`, `blood.py`, `bot.py` |
| `forces.py:111` | def | `hertzian_contact_stress` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/fix_all_audit.py`, `archive/live_trial.py` |
| `forces.py:148` | def | `dlc_amplified_stress` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/fix_all_audit.py`, `archive/live_trial.py` |
| `forces.py:168` | def | `womersley_velocity` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/test_forces.py`, `blood.py` |
| `forces.py:196` | def | `fahraeus_lindqvist_ratio` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `blood.py`, `sim_engine.py` |
| `forces.py:226` | def | `wall_friction_force` | USED-CROSSFILE | `archive/test_forces.py` |
| `forces.py:246` | def | `van_der_waals_force` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `bot.py` |
| `forces.py:266` | def | `dlvo_electrostatic_force` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `bot.py` |
| `forces.py:297` | def | `glycocalyx_drag_multiplier` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `bot.py` |
| `forces.py:321` | def | `brownian_force_magnitude` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `bot.py`, `sim_engine.py` |
| `forces.py:347` | def | `rbc_train_blocking` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/test_forces.py`, `sim_engine.py` |
| `forces.py:383` | def | `blood_cell_collision_force` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `sim_engine.py` |
| `forces.py:417` | def | `immune_adhesion_drag` | USED-CROSSFILE | `archive/test_forces.py` |
| `forces.py:445` | def | `gravitational_force` | USED-CROSSFILE | `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_forces.py` |
| `forces.py:467` | def | `interstitial_fluid_pressure` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `sim_engine.py` |
| `forces.py:495` | def | `viscoelastic_stress_decay` | USED-CROSSFILE | `archive/test_forces.py` |
| `forces.py:518` | def | `cumulative_fatigue` | USED-CROSSFILE | `archive/test_forces.py`, `lysis.py` |
| `forces.py:538` | def | `lubrication_drag_multiplier` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_forces.py`, `bot.py` |
| `forces.py:572` | def | `protein_corona_drag` | USED-CROSSFILE | `archive/test_forces.py`, `bot.py` |
| `forces.py:615` | def | `swarm_vortex_velocity` | USED-INFILE | — |
| `forces.py:652` | def | `vortex_lateral_force` | DEAD? | — |
| `forces.py:673` | def | `swarm_spacing_check` | DEAD? | — |
| `immune.py:43` | class | `ImmuneState` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `immune.py:57` | def | `macrophage_encounter_rate` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py` |
| `immune.py:81` | def | `macrophage_evasion` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py` |
| `immune.py:96` | const | `IMMUNE_ONSET_S` | USED | `archive/reference_monolith.py` |
| `immune.py:97` | const | `IMMUNE_MAX_DRAG_MONO` | USED | — |
| `immune.py:99` | def | `process_macrophage_interaction` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `immune.py:137` | def | `tam_drag_multiplier` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `immune.py:172` | class | `DAMPSignal` | USED-INFILE | — |
| `immune.py:179` | class | `DAMPField` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `immune.py:194` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `immune.py:198` | def | `add_signal` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py` |
| `immune.py:202` | def | `update` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/reference_monolith.py`, `archive/test_sim_engine.py` |
| `immune.py:212` | def | `local_intensity` | USED-INFILE | — |
| `immune.py:229` | def | `immune_recruitment_multiplier` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `immune.py:249` | const | `CORONA_RATE` | USED | `archive/reference_monolith.py`, `constants.py` |
| `immune.py:250` | const | `CORONA_MAX` | USED | `archive/reference_monolith.py`, `constants.py` |
| `immune.py:252` | def | `corona_drag_multiplier` | USED-CROSSFILE | `archive/reference_monolith.py`, `sim_engine.py` |
| `immune.py:273` | def | `fibrin_drag_multiplier` | USED-CROSSFILE | `archive/new_forces_reference.py`, `archive/reference_monolith.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `immune.py:293` | def | `coating_degradation` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `interstitial.py:21` | def | `compute_wall_deformation` | DEAD? | — |
| `interstitial.py:72` | class | `InterstitialCell` | USED-INFILE | — |
| `interstitial.py:91` | class | `InterstitialSpace` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/mega_diagnostic.py` |
| `interstitial.py:111` | def | `populate` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/mega_diagnostic.py` |
| `interstitial.py:180` | def | `from_voxel_grid` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `sim_engine.py`, `training/retrain_coil_final.py` |
| `interstitial.py:246` | def | `nearest_cancer` | USED-CROSSFILE | `archive/diagnose_interstitial.py` |
| `interstitial.py:261` | def | `nearest_cell` | DEAD? | — |
| `interstitial.py:277` | def | `compute_contact_stress` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_interstitial.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `interstitial.py:359` | def | `simulate_interstitial` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/mega_diagnostic.py` |
| `lysis.py:20` | const | `FATIGUE_THRESH_CANCER` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py` |
| `lysis.py:21` | const | `FATIGUE_THRESH_HEALTHY` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py` |
| `lysis.py:22` | const | `FATIGUE_THRESH_BLOOD` | USED | — |
| `lysis.py:23` | const | `FATIGUE_THRESH_NEOENDO` | USED | `archive/reference_monolith.py` |
| `lysis.py:24` | const | `FATIGUE_DECAY` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/full_diagnostic.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py` |
| `lysis.py:26` | const | `FATIGUE_THRESHOLDS` | USED | `archive/anls_full_test.py` |
| `lysis.py:37` | class | `LysisEvent` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:47` | class | `CellFatigue` | USED-INFILE | — |
| `lysis.py:55` | class | `FatigueField` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py` |
| `lysis.py:56` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `lysis.py:60` | def | `get_or_create` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py` |
| `lysis.py:67` | def | `accumulate` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py` |
| `lysis.py:80` | def | `decay_all` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `sim_engine.py` |
| `lysis.py:85` | def | `stats` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/live_demo_full.py`, `sim_engine.py` |
| `lysis.py:97` | def | `check_lysis` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:106` | class | `KPotassiumTracker` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:111` | def | `release` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py` |
| `lysis.py:114` | def | `clear` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/reference_monolith.py` |
| `lysis.py:117` | def | `concentration_mmol_L` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_diagnostic.py`, `archive/test_tumor_lysis_immune.py` |
| `lysis.py:121` | def | `safety_ratio` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py` |
| `lysis.py:127` | def | `is_safe` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/test_sim_engine.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:131` | def | `compute_contact_stress` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_interstitial.py`, `archive/test_tumor_lysis_immune.py`, `interstitial.py` |
| `lysis.py:137` | def | `capillary_squeeze_contact` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:145` | def | `contact_probability` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:157` | class | `LysisTracker` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_sim_engine.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:164` | def | `record_kill` | USED-CROSSFILE | `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:172` | def | `selectivity` | USED-CROSSFILE | `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py` |
| `lysis.py:178` | def | `summary` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_sim_engine.py`, `sim_engine.py` |
| `make_demo_video.py:18` | const | `PORT` | USED | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py` |
| `make_demo_video.py:19` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `make_demo_video.py:20` | const | `DT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `make_demo_video.py:21` | const | `TUMOR` | USED | — |
| `make_demo_video.py:83` | def | `update` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/reference_monolith.py`, `archive/test_sim_engine.py` |
| `ppo_integration.py:44` | def | `load_ppo` | USED-CROSSFILE | `archive/reference_monolith.py`, `sim_engine.py` |
| `ppo_integration.py:67` | def | `load_real_ppo` | DEAD? | — |
| `ppo_integration.py:83` | const | `CONTROL_DT` | USED | — |
| `ppo_integration.py:88` | def | `build_ppo_state` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `sim_engine.py`, `training/retrain_coil_final.py` |
| `ppo_integration.py:130` | const | `PPO_VERSION` | USED | — |
| `ppo_integration.py:133` | const | `_EMF_PHASE_MIN` | USED | — |
| `ppo_integration.py:134` | const | `_EMF_PHASE_MAX` | USED | — |
| `ppo_integration.py:135` | def | `_emf_phase_norm` | USED-INFILE | — |
| `ppo_integration.py:149` | def | `load_coil_ppo` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py` |
| `ppo_integration.py:161` | class | `PPONetV3` | USED-INFILE | — |
| `ppo_integration.py:162` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ppo_integration.py:169` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `ppo_integration.py:186` | class | `PPONet` | USED-CROSSFILE | `training/retrain_ppo.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `ppo_integration.py:187` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ppo_integration.py:194` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `ppo_integration.py:210` | def | `ppo_continuous_control` | USED-CROSSFILE | `sim_engine.py` |
| `ppo_integration.py:286` | def | `v3real_action` | USED-CROSSFILE | `sim_engine.py` |
| `ppo_integration.py:294` | class | `_NetV3Real` | USED-INFILE | — |
| `ppo_integration.py:295` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `ppo_integration.py:301` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `ppo_integration.py:318` | def | `ppo_decide_entry` | USED-CROSSFILE | `sim_engine.py` |
| `scripts/ecm_speed_derivation.py:9` | const | `BOT_LENGTH` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `scripts/ecm_speed_derivation.py:10` | const | `BOT_R` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py` |
| `scripts/ecm_speed_derivation.py:11` | const | `BOT_PITCH` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/reference_monolith.py`, `constants.py`, `scripts/ecm_stepout_derivation.py` |
| `scripts/ecm_speed_derivation.py:12` | const | `WIRE_R` | USED | `archive/mega_audit.py`, `constants.py`, `scripts/ecm_stepout_derivation.py` |
| `scripts/ecm_speed_derivation.py:13` | const | `B_FIELD` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `bot.py` |
| `scripts/ecm_speed_derivation.py:14` | const | `FREQ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py` |
| `scripts/ecm_speed_derivation.py:15` | const | `OMEGA` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `scripts/ecm_speed_derivation.py:16` | const | `ETA_BLOOD` | USED | `scripts/ecm_stepout_derivation.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `scripts/ecm_speed_derivation.py:17` | const | `M_SAT` | USED | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py`, `constants.py`, `scripts/ecm_stepout_derivation.py` |
| `scripts/ecm_speed_derivation.py:18` | const | `NI_THICKNESS` | USED | `archive/mega_diagnostic_v2.py`, `constants.py`, `scripts/ecm_stepout_derivation.py` |
| `scripts/ecm_speed_derivation.py:19` | const | `FILL_FRACTION` | USED | `constants.py`, `scripts/ecm_stepout_derivation.py` |
| `scripts/ecm_speed_derivation.py:25` | const | `R_FIBER` | USED | — |
| `scripts/ecm_speed_derivation.py:26` | const | `PHI` | USED | — |
| `scripts/ecm_speed_derivation.py:27` | const | `R_PORE` | USED | — |
| `scripts/ecm_speed_derivation.py:29` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `scripts/ecm_stepout_derivation.py:21` | const | `BOT_LENGTH` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/live_trial.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py` |
| `scripts/ecm_stepout_derivation.py:22` | const | `BOT_R` | USED | `_QUARANTINE/scripts/blood_particles.py`, `archive/anls_full_test.py`, `archive/apply_all_fixes.py`, `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `archive/diagnose_full.py` |
| `scripts/ecm_stepout_derivation.py:23` | const | `BOT_TURNS` | USED | `archive/reference_monolith.py`, `constants.py` |
| `scripts/ecm_stepout_derivation.py:24` | const | `BOT_PITCH` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/reference_monolith.py`, `constants.py`, `scripts/ecm_speed_derivation.py` |
| `scripts/ecm_stepout_derivation.py:25` | const | `WIRE_R` | USED | `archive/mega_audit.py`, `constants.py`, `scripts/ecm_speed_derivation.py` |
| `scripts/ecm_stepout_derivation.py:26` | const | `FILL_FRACTION` | USED | `constants.py`, `scripts/ecm_speed_derivation.py` |
| `scripts/ecm_stepout_derivation.py:27` | const | `M_SAT` | USED | `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/state_dump.py`, `constants.py`, `scripts/ecm_speed_derivation.py` |
| `scripts/ecm_stepout_derivation.py:28` | const | `NI_THICKNESS` | USED | `archive/mega_diagnostic_v2.py`, `constants.py`, `scripts/ecm_speed_derivation.py` |
| `scripts/ecm_stepout_derivation.py:29` | const | `B_FIELD` | USED | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_audit.py`, `archive/mega_diagnostic_v2.py`, `bot.py` |
| `scripts/ecm_stepout_derivation.py:30` | const | `FREQ` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py` |
| `scripts/ecm_stepout_derivation.py:31` | const | `OMEGA` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/build_scene_baked.py` |
| `scripts/ecm_stepout_derivation.py:32` | const | `ETA_BLOOD` | USED | `scripts/ecm_speed_derivation.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `scripts/ecm_stepout_derivation.py:33` | const | `WALL_ENHANCEMENT` | USED | `archive/mega_diagnostic_v2.py`, `constants.py` |
| `scripts/ecm_stepout_derivation.py:36` | const | `G_PRIME` | USED | — |
| `scripts/ecm_stepout_derivation.py:37` | const | `G_DOUBLE_PRIME` | USED | — |
| `scripts/ecm_stepout_derivation.py:40` | def | `fmt` | USED-INFILE | — |
| `scripts/ecm_stepout_derivation.py:48` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `sim_dashboard.py:17` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `sim_engine.py:101` | class | `SimConfig` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/diagnose_full.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/sensitivity_analysis.py` |
| `sim_engine.py:150` | class | `TrialResult` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py` |
| `sim_engine.py:159` | def | `summary` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_sim_engine.py` |
| `sim_engine.py:177` | class | `SwarmResult` | DEAD? | — |
| `sim_engine.py:186` | def | `summary` | USED-CROSSFILE | `archive/mega_diagnostic_v2.py`, `archive/test_sim_engine.py` |
| `sim_engine.py:206` | def | `build_centerline` | USED-CROSSFILE | `archive/test_sim_engine.py` |
| `sim_engine.py:242` | def | `run_hero_trial` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/test_sim_engine.py` |
| `sim_engine.py:691` | def | `run_trial` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `archive/sensitivity_analysis.py`, `archive/test_hero.py`, `archive/test_interstitial.py` |
| `sim_engine.py:807` | def | `run_swarm` | DEAD? | — |
| `sim_engine.py:1014` | class | `_R` | USED-INFILE | — |
| `sim_engine.py:1027` | def | `run_swarm_fast` | DEAD? | — |
| `sim_engine.py:1656` | class | `_R` | USED-INFILE | — |
| `stream.py:26` | const | `MAGIC` | USED | — |
| `stream.py:27` | const | `STRIDE` | USED | — |
| `stream.py:28` | const | `HEADER_FMT` | USED | — |
| `stream.py:31` | def | `centerline_arrays` | USED-INFILE | — |
| `stream.py:39` | def | `project_bots_3d` | USED-INFILE | — |
| `stream.py:72` | class | `BotStreamPublisher` | USED-CROSSFILE | `sim_engine.py` |
| `stream.py:75` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `stream.py:87` | def | `publish` | USED-CROSSFILE | `sim_engine.py` |
| `stream.py:102` | def | `close` | USED-CROSSFILE | `blender_demo/scripts/anls_ui.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/open_phase1.py`, `blender_demo/scripts/render_scene.py`, `make_demo_video.py`, `sim_engine.py` |
| `stream.py:109` | def | `parse_frame` | USED-CROSSFILE | `_QUARANTINE/blender_demo/scripts/capture_anim.py`, `blender_demo/scripts/blender_live_subscriber.py`, `blender_demo/scripts/blender_validate_stream.py`, `blender_demo/scripts/capture_and_verify.py`, `blender_demo/scripts/capture_stream.py`, `blender_demo/scripts/live_demo.py` |
| `tools/audit_inventory.py:20` | const | `ROOT` | USED | `tools/audit_reachability.py`, `tools/verify_tumor_geometry.py` |
| `tools/audit_inventory.py:21` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `tools/audit_inventory.py:23` | const | `SKIP_DIRS` | USED | `tools/audit_reachability.py` |
| `tools/audit_inventory.py:27` | def | `py_files` | USED-CROSSFILE | `tools/audit_reachability.py` |
| `tools/audit_inventory.py:37` | def | `first_doc` | USED-INFILE | — |
| `tools/audit_inventory.py:44` | def | `analyse` | USED-INFILE | — |
| `tools/audit_inventory.py:54` | class | `V` | USED-INFILE | — |
| `tools/audit_inventory.py:55` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `tools/audit_inventory.py:58` | def | `visit_FunctionDef` | USED-INFILE | — |
| `tools/audit_inventory.py:66` | def | `visit_ClassDef` | DEAD? | — |
| `tools/audit_inventory.py:72` | def | `visit_Assign` | DEAD? | — |
| `tools/audit_inventory.py:80` | def | `visit_Name` | DEAD? | — |
| `tools/audit_inventory.py:83` | def | `visit_Attribute` | DEAD? | — |
| `tools/audit_inventory.py:86` | def | `visit_Import` | DEAD? | — |
| `tools/audit_inventory.py:90` | def | `visit_ImportFrom` | DEAD? | — |
| `tools/audit_inventory.py:99` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `tools/audit_reachability.py:23` | const | `ROOT` | USED | `tools/audit_inventory.py`, `tools/verify_tumor_geometry.py` |
| `tools/audit_reachability.py:24` | const | `OUT` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `_QUARANTINE/blender_demo/scripts/build_overview_anim.py`, `archive/anls_full_test.py`, `archive/anls_major_update.py` |
| `tools/audit_reachability.py:25` | const | `SKIP_DIRS` | USED | `tools/audit_inventory.py` |
| `tools/audit_reachability.py:28` | const | `ENTRIES` | USED | — |
| `tools/audit_reachability.py:46` | def | `py_files` | USED-CROSSFILE | `tools/audit_inventory.py` |
| `tools/audit_reachability.py:56` | def | `module_key` | USED-INFILE | — |
| `tools/audit_reachability.py:60` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `tools/verify_tumor_geometry.py:26` | const | `ROOT` | USED | `tools/audit_inventory.py`, `tools/audit_reachability.py` |
| `tools/verify_tumor_geometry.py:27` | const | `CSV` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_anim.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py`, `blender_demo/scripts/bots_visible_render.py`, `blender_demo/scripts/build_scene_baked.py` |
| `tools/verify_tumor_geometry.py:30` | const | `TUMOR_CENTER` | USED | `archive/comprehensive_path_test.py`, `archive/diagnose.py`, `blender/blender_anls_visualization.py`, `blender/blender_visualize_grid.py` |
| `tools/verify_tumor_geometry.py:31` | const | `TUMOR_RADIUS` | USED | `archive/diagnose.py`, `archive/mega_diagnostic_v2.py`, `blender/blender_anls_visualization.py`, `blender/blender_visualize_grid.py`, `constants.py`, `tumor.py` |
| `tools/verify_tumor_geometry.py:32` | const | `SHELL` | USED | — |
| `tools/verify_tumor_geometry.py:33` | const | `CLAIMED_GATES_MM` | USED | — |
| `tools/verify_tumor_geometry.py:34` | const | `CLAIMED` | USED | — |
| `tools/verify_tumor_geometry.py:38` | const | `CLAIMED_TIPS_INSIDE_TOTAL` | USED | — |
| `tools/verify_tumor_geometry.py:39` | const | `CLAIMED_N_VESSELS` | USED | — |
| `tools/verify_tumor_geometry.py:42` | def | `main` | USED-CROSSFILE | `archive/diagnose.py`, `archive/reference_monolith.py`, `archive/sensitivity_analysis.py`, `archive/test_ai_models.py`, `archive/test_artery.py`, `archive/test_blood.py` |
| `tools/verify_tumor_geometry.py:55` | def | `check` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_audit.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py` |
| `traffic.py:16` | class | `SwarmTrafficManager` | USED-CROSSFILE | `archive/reference_monolith.py`, `sim_engine.py` |
| `traffic.py:29` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `traffic.py:44` | def | `request_entry` | USED-CROSSFILE | `archive/reference_monolith.py`, `sim_engine.py` |
| `traffic.py:58` | def | `exit_capillary` | USED-CROSSFILE | `archive/reference_monolith.py`, `sim_engine.py` |
| `traffic.py:69` | def | `stats` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/live_demo_full.py`, `lysis.py`, `sim_engine.py` |
| `training/retrain_coil_final.py:20` | const | `STATE_DIM` | USED | `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_swarm_ppo.py` |
| `training/retrain_coil_final.py:21` | const | `N_ACTIONS` | USED | `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_swarm_ppo.py` |
| `training/retrain_coil_final.py:23` | class | `RealArteryEnv` | USED-INFILE | — |
| `training/retrain_coil_final.py:29` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `training/retrain_coil_final.py:44` | def | `reset` | USED-CROSSFILE | `archive/reference_monolith.py`, `emf_environment.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2_emf.py`, `training/train_swarm_ppo.py` |
| `training/retrain_coil_final.py:66` | def | `voxel_grid` | USED-CROSSFILE | `archive/live_trial.py`, `interstitial.py`, `sim_engine.py` |
| `training/retrain_coil_final.py:72` | def | `_make_bot` | USED-INFILE | — |
| `training/retrain_coil_final.py:85` | def | `_stiffness` | USED-INFILE | — |
| `training/retrain_coil_final.py:94` | def | `_cap_proximity` | DEAD? | — |
| `training/retrain_coil_final.py:99` | def | `_n_nearby` | DEAD? | — |
| `training/retrain_coil_final.py:102` | def | `_state` | USED-CROSSFILE | `training/retrain_ppo.py` |
| `training/retrain_coil_final.py:112` | def | `step` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/diagnose.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/reference_monolith.py` |
| `training/retrain_coil_final.py:218` | def | `train` | USED-CROSSFILE | `ppo_integration.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/retrain_ppo.py:23` | const | `STATE_DIM` | USED | `training/retrain_coil_final.py`, `training/train_ppo_real_coil.py`, `training/train_swarm_ppo.py` |
| `training/retrain_ppo.py:24` | const | `N_ACTIONS` | USED | `training/retrain_coil_final.py`, `training/train_ppo_real_coil.py`, `training/train_swarm_ppo.py` |
| `training/retrain_ppo.py:26` | class | `PPONet` | USED-CROSSFILE | `ppo_integration.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/retrain_ppo.py:27` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `training/retrain_ppo.py:38` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/retrain_ppo.py:44` | class | `BranchEnv` | USED-INFILE | — |
| `training/retrain_ppo.py:46` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `training/retrain_ppo.py:55` | def | `reset` | USED-CROSSFILE | `archive/reference_monolith.py`, `emf_environment.py`, `training/retrain_coil_final.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2_emf.py`, `training/train_swarm_ppo.py` |
| `training/retrain_ppo.py:66` | def | `_stiffness_at` | USED-CROSSFILE | `training/train_ppo_real_coil.py` |
| `training/retrain_ppo.py:77` | def | `_state` | USED-CROSSFILE | `training/retrain_coil_final.py` |
| `training/retrain_ppo.py:104` | def | `step` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/diagnose.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/reference_monolith.py` |
| `training/retrain_ppo.py:148` | def | `train_ppo` | USED-INFILE | — |
| `training/train_ppo_3d.py:59` | def | `sim_episode` | USED-INFILE | — |
| `training/train_ppo_3d.py:164` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py` |
| `training/train_ppo_3d.py:166` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py` |
| `training/train_ppo_real.py:19` | def | `real_kill` | USED-INFILE | — |
| `training/train_ppo_real.py:32` | def | `interstitial_ep` | USED-INFILE | — |
| `training/train_ppo_real.py:65` | class | `RealPPO` | USED-CROSSFILE | `ppo_integration.py` |
| `training/train_ppo_real.py:66` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2.py` |
| `training/train_ppo_real.py:71` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/train_ppo_real.py:117` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py` |
| `training/train_ppo_real.py:118` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py` |
| `training/train_ppo_real_coil.py:45` | const | `STATE_DIM` | USED | `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_swarm_ppo.py` |
| `training/train_ppo_real_coil.py:46` | const | `N_ACTIONS` | USED | `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_swarm_ppo.py` |
| `training/train_ppo_real_coil.py:55` | class | `RealPPONet` | USED-CROSSFILE | `training/retrain_coil_final.py` |
| `training/train_ppo_real_coil.py:57` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_v2.py` |
| `training/train_ppo_real_coil.py:75` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/train_ppo_real_coil.py:87` | class | `RealCoilEnv` | USED-INFILE | — |
| `training/train_ppo_real_coil.py:92` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_v2.py` |
| `training/train_ppo_real_coil.py:128` | def | `reset` | USED-CROSSFILE | `archive/reference_monolith.py`, `emf_environment.py`, `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_ppo_v2_emf.py`, `training/train_swarm_ppo.py` |
| `training/train_ppo_real_coil.py:150` | def | `_stiffness_at` | USED-CROSSFILE | `training/retrain_ppo.py` |
| `training/train_ppo_real_coil.py:155` | def | `_emf_signal` | USED-INFILE | — |
| `training/train_ppo_real_coil.py:178` | def | `_cnn_classify` | USED-INFILE | — |
| `training/train_ppo_real_coil.py:197` | def | `_compute_state` | USED-CROSSFILE | `training/train_swarm_ppo.py` |
| `training/train_ppo_real_coil.py:236` | def | `step` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/diagnose.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/reference_monolith.py` |
| `training/train_ppo_real_coil.py:323` | def | `train_real_ppo` | USED-INFILE | — |
| `training/train_ppo_v2.py:24` | const | `_ROOT` | USED | `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:32` | const | `ARTERY_LEN` | USED | `ppo_integration.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:33` | const | `TUMOR_S` | USED | — |
| `training/train_ppo_v2.py:34` | const | `V_PROP` | USED | `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_v2.py` |
| `training/train_ppo_v2.py:35` | const | `V_AVG` | USED | `training/train_ppo_v3.py` |
| `training/train_ppo_v2.py:36` | const | `R_ART` | USED | `ppo_integration.py`, `sim_engine.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:37` | const | `DT_CTRL` | USED | `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:38` | const | `MAX_TIME` | USED | `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:39` | const | `EVIDENCE_THR` | USED | `training/train_ppo_v3.py` |
| `training/train_ppo_v2.py:40` | const | `SIGMA_C` | USED | `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:41` | const | `SIGMA_H` | USED | `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:53` | const | `_TUMOR_BUFFER` | USED | `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:68` | const | `TUMOR_CAP_S` | USED | — |
| `training/train_ppo_v2.py:71` | const | `ALL_CAP_S` | USED | — |
| `training/train_ppo_v2.py:77` | class | `PPONet` | USED-CROSSFILE | `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:96` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `training/train_ppo_v2.py:105` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/train_ppo_v2.py:113` | def | `run_episode` | USED-CROSSFILE | `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2.py:238` | def | `train` | USED-CROSSFILE | `ppo_integration.py`, `training/retrain_coil_final.py`, `training/train_ppo_v3.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v2_emf.py:13` | class | `PPOv2` | USED-INFILE | — |
| `training/train_ppo_v2_emf.py:15` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `training/train_ppo_v2_emf.py:23` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/train_ppo_v2_emf.py:93` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py` |
| `training/train_ppo_v2_emf.py:95` | const | `R` | USED | `_QUARANTINE/blender_demo/scripts/build_base_scene.py`, `_QUARANTINE/blender_demo/scripts/build_closeup_live.py`, `_QUARANTINE/blender_demo/scripts/cell_flow.py`, `archive/train_bc_then_ppo.py`, `blender_demo/scripts/build_margination_view.py`, `blender_demo/scripts/live_demo_full.py` |
| `training/train_ppo_v3.py:36` | const | `_ROOT` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:44` | const | `ARTERY_LEN` | USED | `ppo_integration.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:45` | const | `V_AVG` | USED | `training/train_ppo_v2.py` |
| `training/train_ppo_v3.py:46` | const | `V_PROP_BASE` | USED | `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:47` | const | `ETA_BLOOD` | USED | `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:48` | const | `ETA_PLASMA` | USED | `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:49` | const | `R_ART` | USED | `ppo_integration.py`, `sim_engine.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:50` | const | `R_EFF` | USED | `archive/fix_all_audit.py`, `archive/full_diagnostic.py`, `archive/master_fix.py`, `archive/mega_audit.py`, `archive/reference_monolith.py`, `constants.py` |
| `training/train_ppo_v3.py:57` | const | `DT_CTRL` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:58` | const | `MAX_TIME` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:59` | const | `EVIDENCE_THR` | USED | `training/train_ppo_v2.py` |
| `training/train_ppo_v3.py:60` | const | `SIGMA_C` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:61` | const | `SIGMA_H` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:62` | const | `CFL_THRESH` | USED | `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:66` | const | `_PHASE_MIN` | USED | `sim_engine.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:67` | const | `_PHASE_MAX` | USED | `sim_engine.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:68` | const | `_EMF_MIN` | USED | — |
| `training/train_ppo_v3.py:69` | const | `_EMF_MAX` | USED | — |
| `training/train_ppo_v3.py:71` | def | `get_emf_state` | USED-INFILE | — |
| `training/train_ppo_v3.py:89` | const | `_TUMOR_BUFFER` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:103` | const | `TUMOR_CAPS` | USED | `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:104` | const | `ALL_CAPS` | USED | `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:111` | class | `PPONet` | USED-CROSSFILE | `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:113` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `training/train_ppo_v3.py:122` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/train_ppo_v3.py:128` | def | `run_episode` | USED-CROSSFILE | `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3.py:252` | def | `train` | USED-CROSSFILE | `ppo_integration.py`, `training/retrain_coil_final.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3_real.py` |
| `training/train_ppo_v3_real.py:54` | const | `_ROOT` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:62` | const | `ARTERY_LEN` | USED | `ppo_integration.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:63` | const | `ETA_BLOOD` | USED | `scripts/ecm_speed_derivation.py`, `scripts/ecm_stepout_derivation.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:64` | const | `ETA_PLASMA` | USED | `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:65` | const | `V_PROP_BASE` | USED | `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:66` | const | `R_ART` | USED | `ppo_integration.py`, `sim_engine.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:67` | const | `DT_CTRL` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:68` | const | `MAX_TIME` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:69` | const | `SIGMA_C` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:70` | const | `SIGMA_H` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:71` | const | `CFL_THRESH` | USED | `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:72` | const | `TAU_R` | USED | `sim_engine.py` |
| `training/train_ppo_v3_real.py:73` | const | `ENTRY_WALL` | USED | — |
| `training/train_ppo_v3_real.py:74` | const | `EMF_NOISE` | USED | `sim_engine.py` |
| `training/train_ppo_v3_real.py:75` | const | `DWELL_COST` | USED | — |
| `training/train_ppo_v3_real.py:76` | const | `W_CANCER` | USED | — |
| `training/train_ppo_v3_real.py:77` | const | `W_HEALTHY` | USED | — |
| `training/train_ppo_v3_real.py:78` | const | `K_GRAD` | USED | — |
| `training/train_ppo_v3_real.py:86` | def | `_phase` | USED-INFILE | — |
| `training/train_ppo_v3_real.py:89` | const | `_PHASE_MIN` | USED | `sim_engine.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:90` | const | `_PHASE_MAX` | USED | `sim_engine.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:107` | def | `_v_avg_local` | USED-INFILE | — |
| `training/train_ppo_v3_real.py:112` | const | `_TUMOR_BUFFER` | USED | `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:122` | const | `ALL_CAPS` | USED | `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:123` | const | `TUMOR_CAPS` | USED | `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:129` | class | `PPONet` | USED-CROSSFILE | `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:131` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `training/train_ppo_v3_real.py:138` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/train_ppo_v3_real.py:143` | def | `run_episode` | USED-CROSSFILE | `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:241` | def | `_oracle_action` | USED-INFILE | — |
| `training/train_ppo_v3_real.py:249` | def | `bc_warmstart` | USED-INFILE | — |
| `training/train_ppo_v3_real.py:274` | def | `_oracle_rollout` | USED-INFILE | — |
| `training/train_ppo_v3_real.py:305` | def | `train` | USED-CROSSFILE | `ppo_integration.py`, `training/retrain_coil_final.py`, `training/train_ppo_v2.py`, `training/train_ppo_v3.py` |
| `training/train_ppo_v3_real.py:314` | def | `greedy_score` | USED-INFILE | — |
| `training/train_swarm_ppo.py:16` | const | `STATE_DIM` | USED | `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py` |
| `training/train_swarm_ppo.py:17` | const | `N_ACTIONS` | USED | `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py` |
| `training/train_swarm_ppo.py:44` | class | `SwarmCoilPPO` | USED-INFILE | — |
| `training/train_swarm_ppo.py:46` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `training/train_swarm_ppo.py:57` | def | `forward` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py` |
| `training/train_swarm_ppo.py:62` | class | `SwarmCoilEnv` | USED-INFILE | — |
| `training/train_swarm_ppo.py:67` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `training/train_swarm_ppo.py:79` | def | `reset` | USED-CROSSFILE | `archive/reference_monolith.py`, `emf_environment.py`, `training/retrain_coil_final.py`, `training/retrain_ppo.py`, `training/train_ppo_real_coil.py`, `training/train_ppo_v2_emf.py` |
| `training/train_swarm_ppo.py:100` | def | `_stiffness_field` | USED-INFILE | — |
| `training/train_swarm_ppo.py:109` | def | `_compute_state` | USED-CROSSFILE | `training/train_ppo_real_coil.py` |
| `training/train_swarm_ppo.py:135` | def | `step` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/diagnose.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/reference_monolith.py` |
| `training/train_swarm_ppo.py:214` | def | `train_swarm_ppo` | USED-INFILE | — |
| `tumor.py:34` | class | `TumorConfig` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/test_sim_engine.py`, `archive/test_tumor_lysis_immune.py` |
| `tumor.py:53` | def | `tissue_stiffness` | USED-CROSSFILE | `archive/diagnose.py`, `archive/live_trial.py`, `archive/mega_diagnostic_v2.py`, `archive/reference_monolith.py`, `archive/test_tumor_lysis_immune.py`, `archive/train_bc_then_ppo.py` |
| `tumor.py:104` | def | `is_in_tumor` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/live_trial.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py`, `training/train_ppo_3d.py` |
| `tumor.py:114` | def | `cell_at_position` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/comprehensive_path_test.py`, `archive/mega_diagnostic_v2.py`, `archive/test_tumor_lysis_immune.py`, `sim_engine.py`, `training/train_ppo_3d.py` |
| `tumor.py:159` | class | `VoxelTumorGrid` | USED-CROSSFILE | `archive/anls_full_test.py`, `archive/diagnose_full.py`, `archive/diagnose_interstitial.py`, `archive/live_trial.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py` |
| `tumor.py:182` | def | `__init__` | USED-CROSSFILE | `ai_models.py`, `archive/reference_monolith.py`, `ppo_integration.py`, `training/retrain_ppo.py`, `training/train_ppo_real.py`, `training/train_ppo_real_coil.py` |
| `tumor.py:215` | def | `_populate` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `tumor.py:292` | def | `_pos_to_voxel` | USED-CROSSFILE | `archive/reference_monolith.py` |
| `tumor.py:298` | def | `activate_cells` | USED-CROSSFILE | `archive/diagnose_full.py`, `archive/mega_diagnostic.py`, `archive/mega_diagnostic_v2.py`, `interstitial.py`, `sim_engine.py` |
| `tumor.py:329` | def | `record_lysis` | USED-CROSSFILE | `archive/reference_monolith.py`, `sim_engine.py` |
| `tumor.py:342` | def | `stats` | USED-CROSSFILE | `_QUARANTINE/scripts/blood_particles.py`, `archive/reference_monolith.py`, `blender_demo/scripts/live_demo_full.py`, `lysis.py`, `sim_engine.py` |