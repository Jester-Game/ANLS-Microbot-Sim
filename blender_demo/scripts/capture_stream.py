"""Capture the live sim stream to disk, INCLUDING bot_id, so a Blender scene can be baked from a
real run instead of depending on a live sim at view time.

Writes  <prefix>_xyz.f32   (concatenated float32 [N,3] per frame)
        <prefix>_state.f32 (in_cap per bot, concatenated)
        <prefix>_id.i32    (true backend bot_id per bot, concatenated)
        <prefix>_counts.i64(bots per frame -> gives the per-frame offsets)
        <prefix>_frames.i64(the sim step index of each frame -> gives true sim time)
        <prefix>_meta.json

Usage: capture_stream.py <port> <prefix> [idle_timeout_s]
"""
import sys, time, json, numpy as np, zmq

sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
from stream import parse_frame

PORT = int(sys.argv[1]); PREFIX = sys.argv[2]
IDLE = float(sys.argv[3]) if len(sys.argv) > 3 else 8.0

ctx = zmq.Context.instance()
sock = ctx.socket(zmq.SUB)
sock.setsockopt(zmq.SUBSCRIBE, b"")
sock.setsockopt(zmq.RCVHWM, 2_000_000)      # buffer, do NOT conflate: we want every frame
sock.connect(f"tcp://127.0.0.1:{PORT}")
print(f"[cap] listening on {PORT}", flush=True)

xyz, state, ids, counts, steps = [], [], [], [], []
last, t0 = None, time.time()
while True:
    try:
        msg = sock.recv(flags=zmq.NOBLOCK)
    except zmq.Again:
        now = time.time()
        if last is not None and now - last > IDLE:
            break
        if last is None and now - t0 > 180:
            print("[cap] no frames arrived", flush=True); sys.exit(1)
        time.sleep(0.002); continue
    p = parse_frame(msg)
    if p:
        step, arr = p
        xyz.append(arr[:, 0:3].astype(np.float32))
        state.append(arr[:, 4].astype(np.float32))
        ids.append(arr[:, 5].astype(np.int32))
        counts.append(arr.shape[0])
        steps.append(int(step))
        last = time.time()
        if len(counts) % 250 == 0:
            print(f"[cap] {len(counts)} frames, step {step}, {arr.shape[0]} bots", flush=True)

if not counts:
    print("[cap] CAPTURED 0 FRAMES", flush=True); sys.exit(1)

np.concatenate(xyz).tofile(PREFIX + "_xyz.f32")
np.concatenate(state).tofile(PREFIX + "_state.f32")
np.concatenate(ids).tofile(PREFIX + "_id.i32")
np.array(counts, dtype=np.int64).tofile(PREFIX + "_counts.i64")
np.array(steps, dtype=np.int64).tofile(PREFIX + "_frames.i64")
meta = {"n_frames": len(counts), "peak_bots": int(max(counts)),
        "first_step": steps[0], "last_step": steps[-1],
        "sim_dt": 2e-3, "sim_time_s": (steps[-1] - steps[0]) * 2e-3}
with open(PREFIX + "_meta.json", "w") as fh:
    json.dump(meta, fh)
print(f"[cap] DONE {len(counts)} frames | peak {max(counts)} bots | "
      f"sim time {meta['sim_time_s']:.1f}s | steps {steps[0]}..{steps[-1]}", flush=True)
