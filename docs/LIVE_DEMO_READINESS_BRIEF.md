<!-- Auto-generated 2026-06-23 by the anls-immersion multi-agent workflow (8 agents, 785K tokens). -->
<!-- Durable copy; source was ephemeral /tmp. Honest brief — flags gaps + unmeasured unknowns. -->

# ANLS LIVE-DEMO READINESS BRIEF
**Real-time Blender swarm visualization + synthetic-ultrasound perception, driven by `run_swarm_fast`, on a 16 GB Apple Silicon Mac**
Synthesized from 7 parallel investigations. Honest about gaps and unknowns; nothing rigged.

---

## 1. ASSET INVENTORY & GAPS

### 1.1 What exists (exported OBJs — `/Users/sid/Downloads/ANLS_Rebuild/exported_models/`)
All meshes pure-triangulated (good for instancing), exported in-place from the master scene (shared world offset ~ -0.0062, 0.0094, 0.1071 m). Real-world sizes are biologically sane.

| Asset | Verts | Tris | Size (µm) | Material / Texture | Weight |
|---|---|---|---|---|---|
| `CancerCell_Template_1` | 642 | 1,280 | 23×25×20 | `Cancer_Cell_v4` grey, no tex | ready, light |
| `HealthyCell_Template_1` | 642 | 1,280 | 11³ sphere | blue, no tex | ready, light |
| `Macrophage_2_Bake_…001` | 1,853 | 3,512 | 12×6×8 | `map_Kd`+`map_Bump` PNGs **MISSING on disk** | ready, light (relink) |
| `Main_Blood` | 530 | 1,056 | 5×7×7 **ovoid** | `map_Ns` erythrocyte normal **MISSING** | not a biconcave RBC |
| `Microbot_Asy` | 71,176 | **128,076** | 26×3×3 rod | grey emissive, no tex | **VERY HEAVY — hero only** |
| `Platelet` | 400 | 736 | 2×2×1 disc | **empty .mtl (no material)** | geometry good |
| `WBlood_cells_001..004` | 7.7k–13.9k | 15.4k–27.6k | 12–13³ | WBC materials, no tex | 4 variants, heavy |

**Vessel / source assets (project root, not in exported_models):**
- `Ulnar_Artery_current.glb` — **368 MB, 7.68M verts, 15.36M tris** (`Artery_Wall_FINAL`). The artery, but unusable as-is.
- `colored_components/` — 51 `.glb`+51 `.obj` (~205 MB), trimesh connected-component split of `Ulnar_Artery`. **1,872,639 verts / 3,742,196 tris total.** Bimodal: **22 are junk "cap ring" disks** (46–66 faces — cut faces, NOT vessels); 13 mid arteriole stubs; 16 large trees (up to comp_31 = 368k verts). **No baked color/material** — POSITION-only geometry; "colored" = ID-assigned at import (`TUMOR_VESSEL_IDS={31,35,29,33,34}`).
- Master scene `ANLS FINAL NEW FINAL CAP ARTERI ART.blend` (177 MB raw) — holds **un-exported** `RBC_Template`(+`RBC_Mat`), `Platelet_Template`(+`PLT_Mat`), `Microbot`, `Bot_Hero`, `Portable Coil`, plus the 4-tier tumor zones (`Zone_Core/Margin/Periphery/Viable`) + 8× `HealthyZone`.

### 1.2 Anatomy / Z-Anatomy / antibody blends
- **`Ulnar.blend`** (Z-Anatomy extract) — **CLEAN, single-piece `Ulnar artery.l`, procedural `Artery` material, no broken textures. Best clean source for the vessel.**
- **Z-Anatomy `Startup.blend`** (293 MB, ~7,441 objects: 417 artery, includes Ulnar recurrent / Brachial) — donor library only; uses procedural `key_color` per-object shading (NO image textures = no missing-texture risk), heavy → append only what you need.
- **`antikoerper.blend`** (antibody) — single clean `antibody` mesh but **Blender 2.79 (2019)**; legacy `surface` material needs Principled-BSDF rebuild on conversion.
- Three big project scenes (`anls_video`, `ANLS FINAL…ART`, `anls_no_trace`) are **NOT fragmented** — ~93% of the 500+ objects are bot-trajectory curves (`dijkstra_*`, `branch_path_*`); the real biology cast is ~36–37 props and `Ulnar_Artery` is a single intact object in every file.

### 1.3 Role mapping
| Required role | Best existing asset | State |
|---|---|---|
| Artery/vessel | `Ulnar.blend` (clean) for geometry; or decimate `Ulnar_Artery_current.glb` | usable after cleanup/decimation |
| RBC | `RBC_Template` **inside master blend (un-exported)**; `Main_Blood.obj` is an ovoid, not biconcave | **export it / model biconcave disc** |
| Platelet | `Platelet.obj` (correct 2×2×1 µm) | needs `PLT_Mat` assigned |
| WBC | `WBlood_cells_001..004` (4 variants) | decimate for background instancing |
| Bot (swarm) | `Microbot_Asy` (128k tris) | **needs <800-tri LOD** |
| Bot (hero) | `Bot_Hero` in master blend | likely already hero-grade |
| Cancer / Healthy cell | templates, 1,280 tris each | ready |
| Macrophage | `Macrophage_2_Bake` (3,512 tris) | relink 2 PNGs |
| Plasma medium | **NONE EXISTS** | **must be authored** |

### 1.4 Concrete GAPS to fill
1. **Plasma volume — MISSING entirely.** No serum/fluid object anywhere. Author a translucent yellow Principled-Volume / tinted tube inside the lumen.
2. **Biconcave-disc RBC — missing from exports.** Export `RBC_Template` from master blend, or model a ~200–500-tri biconcave disc for the dominant cell population.
3. **Microbot swarm LOD — missing.** Decimate 128,076 → ~500 tris (**>99% reduction**); reserve `Microbot_Asy`/`Bot_Hero` for close-ups. Without this, 20k instances = ~2.56 BILLION tris/frame → will not run real-time.
4. **3 broken texture paths:** Macrophage `map_Kd`/`map_Bump`; `Main_Blood` `map_Ns`. The root cause across all project scenes is a missing folder `red-blood-cells-erythrocytes/` and a wall-texture (`Rough_Painted_Wall_001_NORM`) mis-applied to a blood cell.
5. **Platelet has no material** — assign `PLT_Mat`.
6. **Artery is 368 MB / 15.4M tris** — decimate or rebuild a clean tube from `centerline_blender_FULL.csv`.
7. **Broken linked library:** all three project scenes reference `/Users/sid/Downloads/Veins Demo.blend` which **does not exist** — remove/relink.
8. **Cull the 22 junk cap-ring components** before any colored_components render.

> Note: `~/Downloads/Platelet.blend` is misnamed (it's a "stellate cell 3d model") — ignore.

---

## 2. SIM PIPELINE MAP & STREAM TAP-POINTS

### 2.1 Production data flow
**`run_swarm_fast(config)`** (sim_engine.py L999–1455) is THE production path — fully vectorized NumPy, 1000–20000 bots. (`run_trial`→`run_hero_trial` is single-bot validation; `run_swarm()` L779 is **deprecated/broken** — `NotImplementedError`.)

**Inputs:** `centerline_blender_FULL.csv` (394 pts, columns `s,x,y,z,r,tx,ty,tz,nx..bx..,curvature`; arc-length 0–250.5 mm, lumen r 0.368–1.837 mm) → `artery.load_centerline_from_csv`; `arteriole_mouths_blender.csv` (51 rows, `id`↔`comp_N` 1:1, `mouth_x/y/z`) → tumor-cap mask via 12 mm buffer (sim_engine L1063–1097); `ppo_v3_real_best.pth` (9D state → 3 actions, hard `FileNotFoundError` if absent); hardcoded tumor center `[0.007982,-0.059003,0.009018]` → `tumor_s≈53.7mm`.

**Module graph:** `run_swarm_fast` pulls `artery` (geometry/`to_3d`), `tumor` (VoxelTumorGrid stiffness), `constants`, `traffic` (per-cap capacity/jams), `emf_environment` (back-EMF phase), `ppo_integration.v3real_action` (global coil), `interstitial.simulate_interstitial` (**the kill model**). **Architectural note:** `forces.py`, `blood.py`, `bot.py`, `lysis.py` are wired into the **hero path only** — the swarm inlines a simplified flow + immune model.

**Per-step (dt=2e-3):** sense back-EMF→evidence integrator → global coil @2Hz sets gradient/freq/speed → axial move (continuity + parabolic + propulsion) → radial relax `rf_eq=0.55+0.40·grad` over TAU_R → cap entry when `r>0.90` AND `|s−cap_s|<2mm` AND traffic capacity → in capillary `cap_prog+=spd·dt`, at 2mm exit → **KILL CALL** `simulate_interstitial(dwell=25s)` (Hertz+DLC Δσ; cancer dies ≥1.5 mN/m, healthy ≥3.83). `use_ai=False` ⇒ no PUSH_WALL ⇒ 0 entries ⇒ 0 kills (control essential).

**Reference benchmark (single-thread, OMP_NUM_THREADS=1):** seed42 13186c/198h sel 98.5%; seed100 12858c/196h; seed200 12881c/204h.

### 2.2 Per-frame state arrays available to stream (all length-`n` NumPy)
| Array | Stream? | Blender use |
|---|---|---|
| `s[i]` arc-length | ✅ **currently the ONLY thing written** | → centerline interp |
| `r[i]` radial **fraction** ∈[0,1] | ✅ exists, NOT written | needs ×`R_local(s)` before `to_3d` |
| `theta[i]` | ⚠️ **initialized but NEVER integrated** — static helix angle | KNOWN LOOSE END |
| `in_cap`, `cap_entries`, `active`, `immune_caught` | ✅ | color/branch/despawn |
| `c_kills`, `h_kills` | ✅ (kills written) | emissive kill pulse |
| `coating`, `evidence`, `ot_harm` | ✅ | optional shading |
| `cap_tumor[ci]` (per-cap) | ✅ | tumor vs healthy branch color |

**3D conversion:** `artery.to_3d(s, r·R_local(s), theta, centerline)` (artery.py L96) does the full parallel-transport-frame job — `offset = r·(cosθ·N + sinθ·B)`.

**Streaming loose ends (confirmed in code + Brain):**
1. Trajectory writer (`swarm_trajectory_final.csv`, L1192–1223) emits only `t_s, bot_id, s_m, in_cap, kills` — **1D `s` only**; `r`/`theta`/flags dropped. To stream true 3D, write `r` and feed `to_3d` with `r·R_local`.
2. `theta` never updated (no helical motion). Hero path explicitly zeroes r & θ.
3. Capillary/interstitial motion is non-spatial in the swarm (abstract 20µm cylinder); `dijkstra_*.csv` 3D paths are loaded by the **hero path only**, not `run_swarm_fast`.

### 2.3 Existing reusable Blender scripts (`/blender/`)
- **`blender_anls_visualization.py`** (HIGH) — canonical scene scaffold at correct scale (1 unit=1m): centerline poly-curve (1.25mm bevel), gold evidence zone, 6mm tumor sphere, arteriole tubes/mouths, `cap_tumor` 12mm classification, catheter tip at 5mm. Reuse its scale + material setup.
- **`blender_particles.py`** (HIGH for visual physics test) — RBC biconcave-torus / WBC / platelet particle templates.
- **`blender_particles_camera.py`** (MED-HIGH) — camera follow-path along centerline + cinematic timing.
- **`blender_load_particles.py`** (MED) — JSON→vertex-mesh loader + cap recolor (pattern reusable for streaming positions into a point mesh).
- `blender_visualize_grid.py` (MED — tumor zone shells), `blender_add_trajectory.py` (MED), `blender_trace_all_vessels.py` (LOW). **None stream live data yet** — all read static CSV/JSON.

---

## 3. OUTSTANDING TASKS & KNOWN (non-live) LIMITATIONS

### 3.1 Outstanding tasks
**Sim (Tasks.md):** (1) hero trajectory export with full columns `t,s,r,theta,state,kills_total` (>20K rows); (2) IFP sensitivity sweep (dwell 7.87/25/129s = 15/5.5/2 mmHg); (3) unify the 3 divergent immune models (hero / legacy 50-agent / inline DAMP); (4) PPO retrain verifying AI=True beats AI=False (partly done via v3-real); (5) full 20K/1200s run for final paper numbers.

**Live-critical (Brain):** load 523 real Dijkstra 3D paths instead of 44 simplified caps; macrophage onset <300s + intelligent behavior; bot recirculation/venous return (currently single-pass); wire back-EMF→CNN→evidence (U-Net has no weights); per-swarm-bot `theta` tracking; capillary 3D Dijkstra nav; VoxelGrid depletion feedback (currently fresh 120 cells per visit).

**Repo hygiene:** push outstanding commits to `origin/main`; CLAUDE.md benchmark numbers flagged stale by Brain (note: project CLAUDE.md was updated 2026-06-17 with the v3-real reference — confirm which is current).

### 3.2 Known (non-live) limitations — honest list
1. **σ_rupture_cancer = 1.5 mN/m is ESTIMATED**, not measured for sarcoma. At the modulus-ratio value (~2.2) contact-mechanics selectivity collapses to ~1× — the 98% then rests **entirely on geometric capillary gating** (which the sweep confirms robust: 98.2–98.4% flat over 10× E_healthy).
2. Single vessel geometry, single tumor position (s≈53.7mm), single tumor type (sarcoma; real ones have 3–5 feeders).
3. **Single-pass, no recirculation** — ~150K cancer/session ≈ 31% of mouse 5e5, sub-ICD-threshold; needs multi-session.
4. Immune disabled in 300s benchmark (onset=300s).
5. Single-bot EMF (0.724 pT) below commercial fluxgate floor (1 nT) — only **aggregate** 14.5 nT detectable; back-EMF→CNN chain not wired.
6. ECM bot speed 0.2117 µm/s **asserted, not rigorously derived** (needs pore-scale model).
7. Hero recorded at r=0 (centerline); swarm theta never integrated.
8. PPO v3-real: BC-warmstart ships (pure PPO collapses on sparse reward); global-coil lag wastes some leading bots on healthy caps (sel unharmed).
9. DLC 7.5× amplification speculative (5–10× bounded); 27.5 kPa·s healthy fatigue threshold phenomenological.
10. ~150 vessel bifurcations untraced.
11. **No in-vivo validation** — computational proof-of-concept only.
12. Dead code: `lysis.py` + `run_swarm()` deprecated; `cap_opening=75e-6` is a placeholder TODO. (AUDIT "inverted σ" item is **already fixed** — cancer=1.5, healthy=3.83.)

---

## 4. LIVE-DEMO RISK REGISTER (prioritized)

Priority = likelihood on 16 GB Mac running EEVEE-Next live × blast radius to a one-shot demo. **Core shift: offline's only variable is the seed; live makes wall-clock time a free variable in the control loop.**

### P0 — will likely break the demo; mitigate before going live
- **P0-1 Memory pressure / swap death on 16 GB.** EEVEE-Next + Metal targets + Core ML + OBS + sim share one unified pool. Blender 4.2.0–4.2.3 had a confirmed **~10× EEVEE-Next memory bug on macOS** (#124137); swap turns 16ms frames into hundreds of ms. **Mitigate:** Blender ≥4.3 (bug fixed + threaded shader compile); cap render to perception resolution (not 1080p), single light, no volumetrics/SSR; LOD swarm; RSS/`vm_stat` **watchdog** that auto-degrades to half-res *before* swap; rehearse full 300s+ on the demo machine.
- **P0-2 Datablock/orphan leak → unbounded RAM growth.** Blender ref-counts; "unlink" does NOT free. 5min×30fps ≈ 9,000 frames; any per-frame `bpy.data.*.new()` leaks. **Mitigate:** allocate swarm geometry ONCE, per-frame only update attributes; if you must churn, `bpy.data.meshes.remove()` (not unlink); `orphans_purge` only from a clean timer; RSS-monotonic assertion in watchdog.
- **P0-3 Rate desync: sim-step ≠ render-rate ≠ perception-rate.** Coupling three async loops either gates everything to the worst frame or feeds **stale** perception into the controller. **Mitigate:** latest-value **mailbox** (overwrite, not queue); drop-stale with max-age bound; sim on fixed `dt` decoupled from wall clock; tag every frame/result with sim-step; loop rate = slowest sustainable stage + headroom.
- **P0-4 Core ML UNet variable/nondeterministic latency.** ANE↔GPU↔CPU auto-dispatch can switch mid-demo (thermal/contention with EEVEE); cold-start compile far slower. **Mitigate:** warm up before recording; **pin `computeUnits`**; fixed crop input shape; measure p99 under concurrent render load and use it for the P0-3 budget.
- **P0-5 bpy threading crash (classic killer).** `bpy` is not thread-safe; touching it from a worker "seems to work for a while" then crashes live. **Mitigate:** worker→atomic queue→`bpy.app.timers` callback (main thread) is the ONLY safe pattern; modal operator if viewport interaction needed; `atexit` cleanup of worker threads.

### P1 — high impact
- **P1-1 Determinism loss.** Live result = f(threading + render timing + UNet jitter + frame drops); two "same-seed" runs diverge. **Mitigate:** control decisions depend only on sim-step-indexed data, not wall time; **pre-bake a golden deterministic offline render**; seed everything; show bench number as canonical + live as demonstration (state honestly).
- **P1-2 GN re-eval cliff + instance caps.** A single keyframe/driver on the GN tree drops 50→4 fps (#123598). **Mitigate:** move bots by **attribute write only**, never keyframes/drivers; Global Undo OFF; instance one low-poly proxy via Instance-on-Points; don't touch node editor during render; profile the *animated* full-swarm scene beforehand.
- **P1-3 No crash-recovery / fallback.** Single-point-of-failure in front of an audience. **Mitigate:** pre-render golden run to video, loaded as a hidden OBS source one hotkey away; automated degradation ladder (full → half-res → frozen render + numeric overlay → cut to video); sim and render as separate processes (already true).

### P2 — moderate
- **P2-1 OBS VFR / dropped frames.** OBS fixed clock; feed≠OBS FPS → dropped/duplicated frames. **Mitigate:** `force-cfr=1`, VideoToolbox HW encoder, canvas FPS = output FPS = native capture, record local MKV → remux MP4.
- **P2-2 GPU→CPU readback stall (~3 frames).** Naive read-render-infer bottlenecks. **Mitigate:** lag-one-frame async readback; read at crop resolution; 4-channel format.

### P3 — polish
- **P3-1 Shader compile / first-frame freeze.** **Mitigate:** warm the rendered view before OBS starts; Blender ≥4.3; minimal/shared materials.
- **P3-2 Intel-Mac/Metal hard incompatibility** (EEVEE-Next unusable on Intel). **Mitigate:** demo on Apple Silicon, Blender ≥4.3; confirm exact machine + build day-before.

---

## 5. TECHNICAL BUILD PLAYBOOK

### 5.1 Blender real-time pipeline (stream → foreach_set → GN instancing → EEVEE)
**Stack:** Blender **4.5 LTS** (not 4.2 — EEVEE-Next regressions; ≥4.3 fixes the 10× memory bug + adds threaded shader compile). ZeroMQ PUB/SUB (sim=PUB binds `tcp://127.0.0.1:5556`, Blender=SUB), drained on `bpy.app.timers`.

1. **Install pyzmq into Blender's bundled Python** (`.../Resources/4.5/python/bin/python3.11 -m pip install pyzmq numpy`); match `pyzmq>=24` in the sim env.
2. **Sim PUB** sends `[topic, uint32 frame_idx, raw float32 blob]` — fixed stride per agent (e.g. `[x,y,z,qx,qy,qz,qw]` or `[x,y,z,scale,r,g,b]`). **No JSON** (stalls at 20k×7 floats).
3. **Blender SUB** with `setsockopt(zmq.CONFLATE,1)` (only-latest, no backlog); timer polls `poller.poll(0)` (zero-timeout, never blocks UI); all `bpy` access inside the timer (main thread); return a float to reschedule (~1/60).
4. **Host mesh once:** N loose verts, add POINT attributes `scale_attr`(FLOAT), `rot_attr`(FLOAT_VECTOR), `col_attr`(FLOAT_COLOR).
5. **Static GN tree:** Group Input → Mesh to Points → Instance on Points (instance = low-poly bot) with Rotation/Scale from Named Attributes → Set Material (reads `col_attr`) → Output. **Do NOT realize instances. Do NOT keyframe/drive any GN input** (the 50→4 fps cliff).
6. **Hot path — one `foreach_set` per attribute:** `me.attributes['position'].data.foreach_set("vector", state[:,0:3].ravel())` (float32 contiguous, ~1.1M coords/s); then `me.update_tag()`. Property names: vector→`"vector"`, float→`"value"`, color→`"color"`.
7. **EEVEE-Next live settings:** Ray Tracing OFF (or 1/4 res), shadows 1024 not 4096 + shrink shadow pool, volumetrics/SSR/motion-blur/bloom/AO/DoF OFF, viewport samples 4–16, work in Material Preview during dev. Keep one shared low-poly instance (~80–320 tris); avoid Realize Instances.

**Failure cheat sheet:** viewport freeze → used blocking poll/threading (use `poll(0)`); growing lag → add `CONFLATE`; 50→4 fps → remove keyframes/drivers; updates not showing → missing `update_tag()`; pink mesh → Find Missing Files + pack relative.

### 5.2 Model cleanup (pieces + textures + Z-Anatomy)
- **Pieces:** Select by type Mesh → `Ctrl+J` join (make instances real first if needed) → `Ctrl+A → All Transforms` → `Object > Set Origin > Origin to Geometry` → check Scene Units (glTF is meters/Y-up; wrong Unit Scale = 1000× off). Scripted equivalent: select-by-name `ulnar` → `join()` → `transform_apply(rotation,scale)` → `origin_set(ORIGIN_GEOMETRY)`.
- **Missing textures:** `File > External Data > Find Missing Files` (auto-relinks by exact filename only); else click the broken Image Texture node's folder icon; then **Pack Resources** + **Make Paths Relative**. Fix the dead `Veins Demo.blend` link and the missing `red-blood-cells-erythrocytes/` folder.
- **OBJ vs glTF materials:** glTF imports clean PBR into Principled; OBJ `.mtl` (Ka/Kd/Ks/Ns Phong) usually looks "off" — rebuild with **Node Wrangler `Ctrl+Shift+T`**. For 2.79 antibody, rebuild `surface` as Principled.
- **Z-Anatomy:** no image textures — procedural `key_color` per object. Extract one artery: search by Terminologia name → isolate → `File > Append` into a fresh .blend (brings only that part's material) → replace with fresh Principled (red base, subsurface) → `File > Clean Up > Purge Unused Data`.

### 5.3 Perception pipeline (synthetic ultrasound → Core ML UNet → free labels)
- **Env (CRITICAL):** `chrono_env` is **Python 3.9**; **k-wave-python 0.6.2 needs ≥3.10**. Make a separate `conda create -n perception python=3.11`; `pip install segmentation-models-pytorch coremltools opencv-python scikit-image pillow k-wave-python`. (`coremltools`, `smp`, `kwave` are NOT installed anywhere yet.)
- **Free labels (Blender, Cycles only):** set per-object **Pass Index** 1–5 (tumor/wall/lumen/swarm/tissue) → enable Object Index pass → Compositor: one **ID Mask node per class with Anti-Aliasing OFF** (hard 0/1 integer masks — AA would corrupt boundaries) → composite to one integer-label PNG. Render (beauty, label) pairs across many camera poses/swarm states.
- **Synthetic US v1 (live, real-time, no solver):** NumPy/OpenCV transform of the beauty/echogenicity render: echogenicity LUT by region → **multiplicative Rayleigh speckle** (Goodman) → anisotropic Gaussian PSF (axial sharper than lateral) → depth attenuation → log compression → downsample-and-upsample → additive noise floor. **Domain-randomize every param per frame** (+ shadow wedges, reverb streaks, dropout columns) for sim-to-real robustness.
- **k-Wave = OFFLINE ONLY** (CPU-OMP arm64 binary on M3; accurate but seconds–minutes/frame). Use it once to validate that v1 matches full-wave look; never in the 30fps loop.
- **Model:** `smp.Unet("timm-mobilenetv3_small_100", in_channels=1, classes=5)`, Dice+CE loss, 256×256, train on MPS.
- **Deploy:** `torch.jit.trace` → `ct.convert(..., convert_to="mlprogram", compute_precision=FLOAT16, compute_units=ComputeUnit.ALL)` → `.mlpackage`. **Time it** (expect ~5–20 ms/frame on M3 — measure, don't quote). Run in a **separate process** reading freshest frame from a size-1 queue; UI reads a double-buffered mask.
- **Fusion narrative:** present the swarm class as the "**MPI channel**" overlaid on the US anatomy — MPI is the swarm-native modality (sees magnetic agents, no anatomy), US gives anatomy; MPI+US fusion is the citable real-system pairing. Precedent: Field-II-trained-UNet (arXiv 1904.11031), cardiac-US navigation (PMC11347295).

---

## 6. RECOMMENDED PHASED PLAN & IMMEDIATE NEXT ACTIONS

### 6.1 Phased sequence (build order, lowest-risk first)
- **Phase 0 — Pre-work / env:** install Blender 4.5 LTS; create `perception` (py3.11) env; confirm demo machine is Apple Silicon. Decide which CLAUDE.md benchmark is canonical.
- **Phase 1 — Visual physics test FIRST (Brain mandate, use existing assets).** Build the blood environment from `blender_anls_visualization.py` (scaffold) + `blender_particles.py` (RBC/WBC/platelet). Goal: watch bots + blood *look physically right* before any ML. This validates assets/scale/flow with zero perception risk.
- **Phase 2 — Live stream.** Add ZeroMQ PUB to `run_swarm_fast` (extend the trajectory writer to emit `r` alongside `s`, fix `theta` if cheap); Blender SUB + timer + static GN instancing; bot LOD. Verify the 50→4 fps cliff is avoided.
- **Phase 3 — Detailed scene.** Clean artery (from `Ulnar.blend`), author plasma volume, export RBC_Template, relink textures, decimate WBC/artery, LOD budget under 16 GB.
- **Phase 4 — Perception training data.** Cycles Object-Index labels + v1 synthetic-US transform over the existing trajectory; validate against offline k-Wave.
- **Phase 5 — Perception in-loop** (mailbox, separate process, warm-up, pinned computeUnits).
- **Phase 6 — Harden + cinematic.** Watchdog, golden-run backup video in OBS, degradation ladder, CFR recording.

### 6.2 First concrete actions for next session
1. **Run the sanity benchmark** (CLAUDE.md, use_ai=True, 120s, single-thread) to confirm `STATUS: OK` before touching anything.
2. **Install Blender 4.5 LTS** + pyzmq into its bundled Python; **create the `perception` py3.11 env** and install the 5 packages.
3. **Export `RBC_Template` and `Platelet_Template` (+ materials) from the master blend** to OBJ; author a low-poly biconcave RBC if the template is heavy.
4. **Decimate `Microbot_Asy` 128k → ~500 tris** as the swarm LOD proxy; keep `Bot_Hero` for close-ups.
5. **Relink the 3 broken textures** + remove the dead `Veins Demo.blend` link in the master scene; pack + make-relative.
6. **Build the Phase-1 visual physics test** from `blender_anls_visualization.py` + `blender_particles.py` in `Ulnar.blend` and eyeball blood-flow realism — this is the gate before any streaming or ML.

### 6.3 Honest unknowns / risks to flag to the lead
- **σ_rupture_cancer=1.5 mN/m is estimated** — selectivity may rest entirely on geometric gating; state this in any claim.
- **No in-vivo validation**; single geometry/tumor; single-pass kills are sub-therapeutic per session.
- **Core ML latency, EEVEE fps at 20k instances, and 16 GB memory headroom are all unmeasured** — must be profiled on the actual demo machine at full length/swarm before committing to a live (vs pre-recorded) demo. The pre-rendered golden run is the non-negotiable safety net.
- `theta` is never integrated (no helical swarm motion) and capillary kills are spatially abstract — visually acceptable for a swarm cloud, but don't claim per-bot 3D capillary navigation in the swarm path.

**Key paths:** assets `/Users/sid/Downloads/ANLS_Rebuild/exported_models/`; master scene `/Users/sid/Downloads/ANLS FINAL NEW FINAL CAP ARTERI ART.blend`; clean vessel `Ulnar.blend`; `Ulnar_Artery_current.glb`; `colored_components/`; `centerline_blender_FULL.csv`; `arteriole_mouths_blender.csv`; engine `sim_engine.py` (`run_swarm_fast` L999–1455, trajectory writer L1192–1223); `interstitial.py`; `artery.py` (`to_3d` L96); `ppo_integration.py`; `blender/blender_anls_visualization.py` + `blender_particles.py`; `Tasks.md`; `ANLS-Brain.md`.