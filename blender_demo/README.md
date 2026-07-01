# ANLS live-demo workspace (`blender_demo/`)

The working space for the real-time Blender demo. Established 2026-06-30 (autopilot).

## Layout
| Folder | Purpose |
|---|---|
| `assets/` | curated **symlinks** (0 B, no copies) to every demo asset, role-named. See `ASSET_MANIFEST.md`. Also holds `bot_proxy.obj` (created). |
| `deps/` | Python deps for **Blender's** interpreter (currently `pyzmq`) — added to `sys.path` by the subscriber, so the app bundle is never modified. |
| `scripts/` | the Blender + runner scripts (below). |
| `scenes/` | (empty) for the demo `.blend` scenes. |
| `labels/` | (empty) for UNet Object-Index label renders (perception phase). |
| `output/` | (empty) for renders / recordings. |

## Scripts
- **`safe_blender.py`** — run Blender **headless with RAM monitoring + auto-kill** (RSS>4 GB or free<1.5 GB → kill). Always launch Blender through this in autopilot. Usage: `python safe_blender.py <script.py> [args]`.
- **`make_bot_proxy.py`** — builds the low-poly helical bot LOD (`assets/bot_proxy.obj`, 324 f). *(make_bot_lod.py = the failed decimate attempt; kept for reference.)*
- **`blender_validate_stream.py`** — headless proof that the sim→Blender data path works (recv → `foreach_set`). **PASSED** (0.00 m roundtrip, 60 frames).
- **`blender_live_subscriber.py`** — the live subscriber for the **GUI**: point mesh + Geometry-Nodes Instance-on-Points (bot proxy) + a `bpy.app.timers` callback that draws the swarm from the stream.

## How the live visual runs (next session, in the GUI)
1. Terminal — start the sim streaming:
   `python -c "from sim_engine import SimConfig, run_swarm_fast; run_swarm_fast(SimConfig(n_heroes=0, seed=42, dt=2e-3, max_time=300, use_immune=True, use_ai=True, n_swarm=2000, centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050, stream_port=5560, stream_every=25))"`
2. Blender 5.0 GUI → Scripting → open + run `scripts/blender_live_subscriber.py` → watch the swarm move.

## Status
- ✅ pyzmq in Blender's Python (via `deps/`); sim→Blender data path validated; bot LOD made; assets consolidated + cataloged.
- ⏳ next (with Sid): author plasma, build the scene (`artery_clean.blend` + cells + plasma), then run the live subscriber for the first real 3D swarm.

## Safety
16 GB machine, ~5 GB typically free. **Headless only in autopilot**, always via `safe_blender.py`. Avoid the 369 MB artery GLB and the 73 MB master scene unless RAM is confirmed free.
