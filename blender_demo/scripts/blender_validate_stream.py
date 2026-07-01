"""
Blender-headless VALIDATION of the sim->Blender live data path (no viewport).
Proves Blender 5.0's Python can: import pyzmq (from workspace deps), subscribe to
run_swarm_fast's stream, decode frames, and foreach_set the positions into a mesh
with a correct round-trip. This is the exact data path the live visual will use.
Run via: python safe_blender.py blender_validate_stream.py   (with the sim streaming)
"""
import bpy, sys

DEPS = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/deps"
REPO = "/Users/sid/Downloads/ANLS_Rebuild"
for p in (DEPS, REPO):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import zmq
from stream import parse_frame

PORT = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 5560
ctx = zmq.Context.instance()
sock = ctx.socket(zmq.SUB)
sock.setsockopt(zmq.SUBSCRIBE, b"")
sock.setsockopt(zmq.RCVTIMEO, 12000)
sock.setsockopt(zmq.CONFLATE, 1)          # latest-frame-only, as the live visual will use
sock.connect(f"tcp://127.0.0.1:{PORT}")
print(f"[bl-sub] Blender py SUB connected on {PORT} (pyzmq {zmq.__version__})", flush=True)

mesh = bpy.data.meshes.new("BotPoints")
obj = bpy.data.objects.new("BotPoints", mesh)
bpy.context.collection.objects.link(obj)

ok = 0
max_err = 0.0
while ok < 60:
    try:
        msg = sock.recv()
    except zmq.Again:
        break
    p = parse_frame(msg)
    if not p:
        continue
    idx, arr = p
    n = arr.shape[0]
    xyz = np.ascontiguousarray(arr[:, :3], dtype=np.float32)
    # resize point mesh to the active-bot count for this frame
    mesh.clear_geometry()
    mesh.vertices.add(n)
    mesh.vertices.foreach_set("co", xyz.ravel())
    mesh.update()
    # round-trip read back from the Blender mesh
    back = np.empty(n * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", back)
    err = float(np.abs(back.reshape(n, 3) - xyz).max())
    max_err = max(max_err, err)
    ok += 1
    if ok <= 3 or ok % 20 == 0:
        print(f"[bl-sub] frame {idx}: {n} pts -> mesh | roundtrip err {err:.2e} m", flush=True)

sock.close(0)
verdict = "PASS" if (ok > 0 and max_err < 1e-5) else "FAIL"
print(f"[bl-sub] {verdict}: {ok} frames into Blender mesh via foreach_set, max roundtrip err {max_err:.2e} m", flush=True)
