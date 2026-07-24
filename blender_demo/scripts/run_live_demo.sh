#!/bin/bash
# ANLS LIVE DEMO launcher: starts Blender (subscriber) then the sim (publisher), wired together.
#
#   ./run_live_demo.sh [n_bots] [sim_seconds] [port]
#
# Cameras once it is up: press 1-4 in the 3D viewport, or run anls_cam(2) in Blender's console.
#   1 Overview        whole vessel, bots exaggerated so they read at that scale
#   2 InLumenFollow   camera inside the lumen riding with the swarm
#   3 HeroFollow      one bot at TRUE 26um in true-density marginated blood  <- the money shot
#   4 TopDownMap      orthographic map, every bot a marker
#
# stream_every=2 keeps the 25 Hz corkscrew smooth (at the default 25 it aliases: 1.25 turns/frame).
set -e
N_BOTS=${1:-600}
SIM_T=${2:-600}
PORT=${3:-5556}
REPO=/Users/sid/Downloads/ANLS_Rebuild
BL=/Applications/Blender.app/Contents/MacOS/Blender
PY=/Users/sid/miniforge3/envs/chrono_env/bin/python
LOG=${TMPDIR:-/tmp}/anls_live

mkdir -p "$LOG"
echo "[run] Blender subscriber on port $PORT (cameras 1-4)..."
"$BL" --python "$REPO/blender_demo/scripts/live_demo_full.py" -- "$PORT" --cam 3 --bots-true-scale \
      > "$LOG/blender.log" 2>&1 &
BLPID=$!
sleep 14

echo "[run] sim: $N_BOTS bots, ${SIM_T}s sim-time, streaming to $PORT..."
env -u PYTHONPATH OMP_NUM_THREADS=1 "$PY" -c "
from sim_engine import SimConfig, run_swarm_fast
run_swarm_fast(SimConfig(n_heroes=0, seed=42, dt=2e-3, max_time=$SIM_T, use_immune=True, use_ai=True,
                         n_swarm=$N_BOTS, save_trajectory=False,
                         centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050,
                         stream_port=$PORT, stream_every=2))
" > "$LOG/sim.log" 2>&1 &
SIMPID=$!

echo "[run] live. Blender pid=$BLPID  sim pid=$SIMPID"
echo "[run] logs: $LOG/blender.log  $LOG/sim.log"
echo "[run] stop with: kill $BLPID $SIMPID"
wait $SIMPID
echo "[run] sim finished; Blender still open."
