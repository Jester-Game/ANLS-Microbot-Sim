"""
Standalone test receiver for the ANLS live bot-position stream (no Blender).
=============================================================================
Subscribes to run_swarm_fast's ZeroMQ PUB, decodes frames, validates them, and
prints stats. This is the stand-in for the Blender subscriber — when the Blender
side is built it does the same recv+parse, then foreach_set into a point mesh.

Usage:
    python stream_receiver.py [port] [--frames N]
Then run the sim with stream_port=<port>. Exits after N frames or 5s of silence.
"""
import sys
import time
import numpy as np
import zmq

from stream import parse_frame

port = 5556
max_frames = None
args = sys.argv[1:]
for i, a in enumerate(args):
    if a == "--frames" and i + 1 < len(args):
        max_frames = int(args[i + 1])
    elif a.isdigit():
        port = int(a)

ctx = zmq.Context.instance()
sock = ctx.socket(zmq.SUB)
sock.setsockopt(zmq.SUBSCRIBE, b"")          # all topics
sock.setsockopt(zmq.RCVTIMEO, 5000)          # 5s silence -> stop
sock.setsockopt(zmq.CONFLATE, 0)             # see every frame in the test (Blender uses CONFLATE=1)
sock.connect(f"tcp://127.0.0.1:{port}")
print(f"[receiver] SUB connected to tcp://127.0.0.1:{port}; waiting for frames...", flush=True)

frames = 0
first_idx = last_idx = None
t0 = None
try:
    while True:
        try:
            msg = sock.recv(copy=True)
        except zmq.Again:
            print("[receiver] no frame for 5s — stopping.", flush=True)
            break
        parsed = parse_frame(msg)
        if parsed is None:
            continue
        frame_idx, arr = parsed
        if t0 is None:
            t0 = time.time()
            first_idx = frame_idx
        last_idx = frame_idx
        frames += 1
        # sanity: every value finite, positions in a plausible arm-scale box (< ~0.5 m)
        finite = np.isfinite(arr).all()
        xyz = arr[:, 0:3]
        in_box = (np.abs(xyz) < 0.5).all()
        if frames <= 3 or frames % 50 == 0:
            print(f"[receiver] frame {frame_idx}: {arr.shape[0]} bots | "
                  f"x[{xyz[:,0].min()*1e3:7.1f},{xyz[:,0].max()*1e3:7.1f}]mm "
                  f"y[{xyz[:,1].min()*1e3:7.1f},{xyz[:,1].max()*1e3:7.1f}] "
                  f"z[{xyz[:,2].min()*1e3:7.1f},{xyz[:,2].max()*1e3:7.1f}] | "
                  f"kills={arr[:,3].sum():.0f} in_cap={int(arr[:,4].sum())} | "
                  f"finite={finite} in_box={in_box}", flush=True)
        if max_frames and frames >= max_frames:
            print(f"[receiver] reached --frames {max_frames}, stopping.", flush=True)
            break
finally:
    dt = (time.time() - t0) if t0 else 0.0
    rate = frames / dt if dt > 0 else 0.0
    span = f"{first_idx}..{last_idx}" if first_idx is not None else "—"
    print(f"[receiver] DONE: {frames} frames (steps {span}) in {dt:.1f}s ~ {rate:.0f} frames/s", flush=True)
    sock.close(0)
