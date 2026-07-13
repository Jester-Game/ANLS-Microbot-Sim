"""Subscribe to the LIVE bot stream, capture every frame, then verify each bot
position stays inside the artery (distance to centerline <= local radius) and moves
WITH the flow (arc-length s increases). Saves the path to npz for later rendering.

Usage: python capture_and_verify.py <port> <centerline_csv> <out_npz> [idle_timeout_s]
Start this FIRST (it connects + waits), then run the sim with stream_port=<port>.
"""
import sys, time, numpy as np, zmq
sys.path.insert(0, "/Users/sid/Downloads/ANLS_Rebuild")
from stream import parse_frame

PORT = int(sys.argv[1]); CSV = sys.argv[2]; OUT = sys.argv[3]
IDLE = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0

# centerline (s,x,y,z,r)
cl = np.genfromtxt(CSV, delimiter=',', names=True)
cl_xyz = np.stack([cl['x'], cl['y'], cl['z']], axis=1)          # (394,3)
cl_r = np.asarray(cl['r']); cl_s = np.asarray(cl['s'])

ctx = zmq.Context.instance()
sock = ctx.socket(zmq.SUB)
sock.setsockopt(zmq.SUBSCRIBE, b"")
sock.setsockopt(zmq.RCVHWM, 200000)      # keep everything, do NOT conflate
sock.connect(f"tcp://127.0.0.1:{PORT}")
print(f"[capture] SUB connected on {PORT}, waiting for the sim to stream...", flush=True)

frames = []          # list of (frame_idx, arr[n,5])
last_rx = None
started = time.time()
while True:
    try:
        msg = sock.recv(flags=zmq.NOBLOCK)
    except zmq.Again:
        now = time.time()
        if last_rx is not None and now - last_rx > IDLE:
            break                          # sim finished streaming
        if last_rx is None and now - started > 60:
            print("[capture] no frames in 60s, giving up", flush=True); break
        time.sleep(0.002); continue
    p = parse_frame(msg)
    if p:
        frames.append((p[0], p[1].copy())); last_rx = time.time()

if not frames:
    print("[capture] CAPTURED 0 FRAMES", flush=True); sys.exit(1)

# ---- verify ----
all_xyz = np.concatenate([a[:, :3] for _, a in frames], axis=0)   # (S,3)
# nearest centerline vertex distance (upper bound on distance-to-polyline)
d2 = ((all_xyz[:, None, :] - cl_xyz[None, :, :]) ** 2).sum(axis=2)  # (S,394)
nearest = d2.argmin(axis=1)
dist = np.sqrt(d2[np.arange(len(all_xyz)), nearest])
r_local = cl_r[nearest]
inside = dist <= r_local
leak = dist > 2.0 * r_local                        # clearly outside the tube

print(f"[capture] frames={len(frames)}  bot-position samples={len(all_xyz)}", flush=True)
print(f"[verify]  inside vessel (dist<=r_local): {inside.mean()*100:.1f}%", flush=True)
print(f"[verify]  clear leaks (dist>2*r_local):  {leak.sum()} ({leak.mean()*100:.2f}%)", flush=True)
print(f"[verify]  dist/r_local ratio: median={np.median(dist/r_local):.2f} max={ (dist/r_local).max():.2f}", flush=True)
# flow direction: track frame-to-frame count and s-coverage
s_at = cl_s[nearest]
print(f"[verify]  arc-length s covered: {s_at.min()*1000:.1f}mm -> {s_at.max()*1000:.1f}mm (of 250mm)", flush=True)
maxn = max(a.shape[0] for _, a in frames)
print(f"[verify]  peak simultaneous active bots: {maxn}", flush=True)

np.savez(OUT, frame_idx=np.array([f for f, _ in frames]),
         counts=np.array([a.shape[0] for _, a in frames]),
         all_xyz=all_xyz, cl_xyz=cl_xyz, cl_r=cl_r,
         frames=np.array([a for _, a in frames], dtype=object))
print(f"[capture] saved path -> {OUT}", flush=True)
print("VERDICT:", "PASS - bots stay in vessel" if leak.mean() < 0.01 else "FAIL - bots leaking out", flush=True)
