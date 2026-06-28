<!-- Verified 2026-06-23 by a 6-agent proof-based sweep. Every fact here was produced by a
command shown to the agent; items that could NOT be verified are in §7 UNKNOWNS. No assumptions. -->

# ANLS — MACHINE RESOURCE & VERSION INVENTORY (verified 2026-06-23)

## 1. System & hardware (PROVEN)
| Item | Value | Proof |
|---|---|---|
| macOS | 15.7.3 (build 24G419) | `sw_vers` |
| Chip | Apple M3, 8 cores | `sysctl machdep.cpu.brand_string`, `hw.ncpu` |
| RAM | 16 GB (17179869184 B) | `sysctl hw.memsize` |
| Model | Mac15,13 | `sysctl hw.model` |

## 2. Software versions (PROVEN)
| Component | Version | Proof |
|---|---|---|
| **Blender** | **5.0.0** (bundled Python **3.11.13**) | Info.plist `CFBundleShortVersionString`; `.../5.0/python/bin/python3.11 --version` |
| Blender addons | `addons_core` only (gltf, fbx, node_wrangler, rigify, cycles…); NO legacy `addons/` dir; `extensions/` not enumerated | `ls .../5.0/scripts/addons_core` |
| miniforge base | Python **3.12.12** | `~/miniforge3/bin/python --version` |
| **chrono_env** (sim env) | Python **3.9.23** | `chrono_env/bin/python --version` |
| Other Pythons | system 3.9.6, framework 3.11.9 & 3.13.1, brew 3.13.7 | `--version` each |
| conda | 26.3.2 | `conda --version` |
| git | 2.39.5 (Apple Git-154) | `git --version` |
| ffmpeg | 8.1.1 (brew; has videotoolbox/x264/x265/prores) | `ffmpeg -version` |
| node / npm | 22.14.0 / 10.9.2 | `--version` |
| clang | Apple clang 17.0.0, arm64 | `clang --version` |
| OBS | **NOT INSTALLED** (fallbacks: `screencapture`, QuickTime, iMovie, ffmpeg) | `ls /Applications \| grep -i obs` (no match) |
| Xcode | Xcode.app present but `xcode-select` → CommandLineTools (need `xcode-select -s /Applications/Xcode.app` for CoreML/ANE) | `xcode-select -p`, `xcodebuild -version` (errored) |

### Package versions per env (PROVEN, `pip list`)
- **chrono_env (3.9.23):** numpy 1.26.4, pandas 2.3.3, torch 2.8.0, trimesh 4.11.3, opencv 4.12.0. **MISSING:** scipy, matplotlib, torchvision, gymnasium, stable-baselines3, numba, pyzmq, pillow, onnxruntime.
- **base (3.12.12):** numpy 2.4.3, scipy 1.15.3, pandas 3.0.1, matplotlib 3.10.8, torch 2.11.0, numba 0.65.0, **pyzmq 27.1.0**, **onnxruntime 1.25.1**, opencv 4.13.0, pillow 12.1.1. MISSING: torchvision, gymnasium, sb3, trimesh, open3d.
- **Blender bundled py (3.11.13):** numpy 1.26.4, pandas 3.0.0, + native MaterialX/OpenImageIO/openvdb/USD. **NO pyzmq.**

### Perception / live-stream GAPS (PROVEN ABSENT — failing import shown)
| Need | Where present | Where ABSENT |
|---|---|---|
| pyzmq (Blender↔sim stream) | base 27.1.0 | **Blender py, chrono_env** ← must `pip install` into Blender's 3.11 |
| coremltools (ANE) | nowhere | base, chrono_env |
| segmentation-models-pytorch | nowhere | base, chrono_env |
| k-wave-python / kwave | nowhere | base, chrono_env (and chrono_env py3.9 < 3.10 min) |
| scikit-image | nowhere | base, chrono_env |
| onnxruntime | base 1.25.1 | chrono_env, Blender |
| gymnasium, stable-baselines3 | **nowhere** (training stack not found in base/chrono_env) | both |

> **Implication:** no `perception` env exists; the whole UNet stack is unbuilt. `chrono_env` (py3.9) is too old for k-wave. A fresh `perception` env (py3.11) is needed, and pyzmq must go into Blender's bundled Python.

## 3. ANLS asset map — where everything actually lives (PROVEN)
ANLS **code+knowledge** is in `~/Downloads/ANLS_Rebuild` + `~/Documents/ANLSVault`; ANLS **3D assets/data (~9 GB)** are spread across `~/Downloads` and a few home-root/Desktop spots. None in iCloud (verified empty), none on the mounted volumes (DMG installers).

| Resource | Path | Size | What it is (proof) |
|---|---|---|---|
| **Live sim repo** | `~/Downloads/ANLS_Rebuild` | 1.2G | sim_engine.py, ppo_v3_real_best.pth, centerlines |
| **CURATED ASSET LIBRARY** ⭐ | `~/Downloads/ANLS_Models` | 892M | **13 folders**: 01_CancerCell, 02_NKCell, 03_TCell_CAR, 04_BloodClot_Fibrin, 05_Lymphocyte, 06_DendriticCell, **07_RBC**, 08_Fibroblast, 09_SmoothMuscle, 10_Pericyte, 11_Collagen, **12_UltrasoundProbe**, **13_HelmholtzCoil** |
| Prior sim generation | `~/Downloads/ANLS_Mechanical_Lysis` | 5.1G | PyChrono batches, CNN/PPO training data, blender exports |
| Artery mesh (raw) | `~/Downloads/ANLS_Parts/Ulnar_Artery.obj` | 873M | 915 MB OBJ |
| Artery (deployed) | `~/Downloads/ANLS_Rebuild/Ulnar_Artery_current.glb` | 369M | 15.4 M tris |
| Master render scene | `~/Downloads/ANLS FINAL NEW FINAL CAP ARTERI ART.blend` | 73M | holds RBC_Template, Platelet_Template, Bot_Hero, 8 HealthyZones (see §4) |
| Deployed render scene | `~/Downloads/ANLS_Rebuild/ANLS_video.blend` | 163M | the Comp_* vessel + templates scene |
| Clean ulnar artery | `~/Downloads/Models-of-human-anatomy-master/Z-Anatomy/Ulnar.blend` | 172K | single `Ulnar artery.l`, `Artery` mat, no cells/tex |
| Big anatomy lib | `~/Desktop/Z-Anatomy-PC-Version/` | 1.1G | CardioVascular41.fbx (62M, contains ulnar), full body systems |
| SimVascular origin | `~/ANLS_Mechanical Lysis/` (home root) | 1.1M | ulnar-artery.vtp, segmentations, paths — the geometry source |
| Geometry spreadsheet | `~/Documents/Blood Map Center Geometry.numbers` | 12M | artery centerline/blood-map source (not parsed) |
| Loose home-root assets | `~/Cancer-Killer.blend`, `~/Microbot_Asy.glb` (3M), `~/Ulnar_Artery.stl` (101K) | — | older orphan copies |
| Loose meshes | `~/Downloads/Capillary.stl` (238M), `Platelet.stl` (45M), `WBlood_cells.stl` | — | bio meshes |
| RBC PBR textures | `~/Downloads/Blood Clot Thrombus/` & `ANLS_Models/04_BloodClot_Fibrin/` | — | RBC_Base_Color/Normal/Roughness/AO/Metallic (the real PBR set) |
| Hardware models | `Helmholz Coil - Current Configuration/` (6 obj), `Sonoque C3 ultrasound probe/` | — | mirrored in ANLS_Models 12/13 |

**UNRELATED (verified, leave alone):** `~/Downloads/High Field/` (1.3G NMR spectroscopy), `10_4231_R7V40S43*` (genomics), `coppeliaSim.app`, Falcon UAV venvs, MiniBot, /Volumes DMGs.

## 4. Asset technical facts — VERIFIED (every count from grep/parse)
| File | Verts | Faces | Note |
|---|---|---|---|
| **Microbot_Asy.obj** | 71,176 | **128,076** | the ONE heavy asset (needs ~500-tri LOD for 20k swarm) |
| CancerCell / HealthyCell | 642 | 1,280 | light |
| Macrophage_2_Bake | 1,853 | 3,512 | light; **2 textures MISSING** |
| Main_Blood | 530 | 1,056 | bbox **5×7×7 µm ovoid** (aspect 1.0–1.4) — NOT biconcave RBC; map_Ns MISSING |
| Platelet | 400 | 736 | **empty .mtl** (no material) |
| WBlood_cells_001-004 | 7.7k–13.9k | 15k–28k ea | **MEDIUM, not light** (~95k combined) |
| colored_components/ | 1,872,639 | 3,742,196 | **exactly 22 junk cap-rings (<100 f) + 29 vessel meshes** (clean bimodal) |

**Missing textures (VERIFIED absent on disk):** Macrophage color+normal PNGs; Main_Blood `map_Ns` → `/Users/sid/Downloads/red-blood-cells-erythrocytes/textures/Rough_Painted_Wall_001_NORM.jpeg` (file AND parent dir do not exist — and it's a wall-normal, i.e. a misapplied placeholder). The actual RBC PBR set lives in `Blood Clot Thrombus/` (see §3).

**.blend interiors (names-from-strings, NOT opened):**
- `ANLS FINAL…ART.blend` (the master) DOES contain `RBC_Template`, `Platelet_Template`, `Bot_Hero`, `WBC_Template`, `HealthyZone_0..7`, `RBC_Mat`, `WBC_Mat`.
- `ANLS_video.blend` (deployed) does NOT contain RBC_Template/Platelet_Template/Bot_Hero — only `Microbot`, `Comp_*`, cell templates.
- **`plasma`/`serum`/`erythrocyte` objects: ABSENT from ALL three blends** → plasma volume genuinely must be authored (unless 07_RBC / ANLS_Models supplies one — UNVERIFIED, see §7).

## 5. Git & backup state (PROVEN)
- Remote: `https://github.com/Jester-Game/ANLS-Microbot-Sim.git`.
- **9 commits UNPUSHED** (`git log origin/main..HEAD | wc -l` = 9). Working tree clean except 1 untracked: `docs/LIVE_DEMO_READINESS_BRIEF.md` (now + this file).
- `.git` = 28M. (Did NOT `git fetch` — origin tip is last-known-local; flag.)
- **Backup `~/Downloads/ANLS_Rebuild_BACKUP_20260614` (2.9G) is on a DIVERGENT, UNMERGEABLE history** — its HEAD `7150dc9` (June 3) doesn't exist in current repo (history was rewritten/squashed). It predates the June-17 work and is the pre-reorg flat layout. Its `.git` alone is 1.7G.

## 6. Corrections to the prior LIVE_DEMO_READINESS_BRIEF (honesty)
1. **Asset gaps were OVERSTATED** — I missed `~/Downloads/ANLS_Models` (892M, 13 folders) entirely. It includes **07_RBC, 12_UltrasoundProbe, 13_HelmholtzCoil** — likely fills the RBC, ultrasound, and coil "gaps" (pending a look inside 07_RBC).
2. **RBC location made precise:** RBC_Template is in the MASTER `ANLS FINAL…ART.blend`, NOT the deployed `ANLS_video.blend`. Plus the `07_RBC` folder + RBC PBR textures exist independently.
3. **Blender is 5.0.0**, not 4.5 LTS (bundled py 3.11.13).
4. **WBlood_cells are medium (15–28k faces), not light.**
5. **Plasma still genuinely missing** (verified absent in all blends) — that gap stands.
6. The `red-blood-cells-erythrocytes/` folder genuinely does not exist anywhere; the RBC textures live in `Blood Clot Thrombus/`.

## 7. UNKNOWNS / still-unverified (no assumptions)
- **Contents of `ANLS_Models/07_RBC, 12_UltrasoundProbe, 13_HelmholtzCoil`** — folders confirmed to exist; the actual mesh quality / whether 07_RBC is a usable biconcave RBC was NOT inspected (next session, in Blender, with you).
- **`.blend` interiors** — inventoried by decompressed `strings` only; node graphs, modifiers, exact geometry, animations NOT seen (deliberate: did not open Blender).
- **`Blood Map Center Geometry.numbers`** — size/location confirmed, contents not parsed.
- **Whether SB3/gymnasium live in a non-conda Python** — not exhaustively scanned; the PPO `.pth` implies a training stack existed somewhere.
- **torch MPS/Metal availability** — not tested.
- **Backup content drift** — same-named files (e.g. sim_engine.py) not byte-diffed vs current.
- **`Unnamed.FCStd`, `aitest.FCStd`, `.CoppeliaSim/*.ttt`, `AI Smartest Version`** — ANLS relevance unconfirmed.
