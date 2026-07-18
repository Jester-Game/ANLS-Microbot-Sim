"""Capture the live swarm stream to raw binary per-frame animation data (no pickle):
writes <prefix>_xyz.f32, <prefix>_counts.i64, <prefix>_incap.f32 + <prefix>_meta.json.
Reconstruct per-frame in Blender via cumulative offsets of counts.
Usage: capture_anim.py <port> <prefix> [idle_s]
"""
import sys, time, json, numpy as np, zmq
sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
from stream import parse_frame

PORT = int(sys.argv[1]); PREFIX = sys.argv[2]; IDLE = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0
ctx = zmq.Context.instance(); s = ctx.socket(zmq.SUB)
s.setsockopt(zmq.SUBSCRIBE, b""); s.setsockopt(zmq.RCVHWM, 500000)
s.connect(f"tcp://127.0.0.1:{PORT}")
print("[cap] connected on", PORT, flush=True)
frames = []; last = None; t0 = time.time()
while True:
    try:
        msg = s.recv(flags=zmq.NOBLOCK)
    except zmq.Again:
        now = time.time()
        if last is not None and now - last > IDLE: break
        if last is None and now - t0 > 150: print("[cap] no frames", flush=True); break
        time.sleep(0.002); continue
    p = parse_frame(msg)
    if p:
        idx, arr = p
        frames.append((arr[:, :3].copy(), arr[:, 4].copy()))
        last = time.time()
if not frames:
    print("[cap] CAPTURED 0", flush=True); sys.exit(1)
counts = np.array([f[0].shape[0] for f in frames], dtype=np.int64)
xyz = np.concatenate([f[0] for f in frames], axis=0).astype(np.float32)
incap = np.concatenate([f[1] for f in frames]).astype(np.float32)
xyz.tofile(PREFIX + "_xyz.f32")
counts.tofile(PREFIX + "_counts.i64")
incap.tofile(PREFIX + "_incap.f32")
with open(PREFIX + "_meta.json", "w") as fh:
    json.dump({"n_frames": len(frames), "total_pts": int(xyz.shape[0]), "peak": int(counts.max())}, fh)
print(f"[cap] CAPTURED {len(frames)} frames, {xyz.shape[0]} samples, peak {counts.max()} bots -> {PREFIX}_*", flush=True)
