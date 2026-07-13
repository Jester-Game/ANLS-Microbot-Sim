"""
Quick demo video from the live ANLS position stream (no Blender).
Subscribes to run_swarm_fast's ZeroMQ PUB, collects frames, and renders a small
3D animation (artery + tumor + bots flowing/lysing) to mp4 via ffmpeg.

Usage: python make_demo_video.py [port] [out.mp4]   (run the sim with stream_port=port)
"""
import sys, csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, FFMpegWriter
import zmq
from stream import parse_frame

plt.rcParams["animation.ffmpeg_path"] = "/opt/homebrew/bin/ffmpeg"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5557
OUT = sys.argv[2] if len(sys.argv) > 2 else "anls_swarm_demo.mp4"
DT = 2e-3
TUMOR = np.array([0.007982, -0.059003, 0.009018])

# ---- artery centerline for context ----
cl = []
with open("centerline_blender_FULL.csv") as f:
    for row in csv.DictReader(f):
        cl.append((float(row["x"]), float(row["y"]), float(row["z"])))
cl = np.array(cl)

# ---- collect frames off the live stream ----
ctx = zmq.Context.instance()
sock = ctx.socket(zmq.SUB)
sock.setsockopt(zmq.SUBSCRIBE, b"")
sock.setsockopt(zmq.RCVTIMEO, 8000)
sock.connect(f"tcp://127.0.0.1:{PORT}")
print("[video] collecting frames from stream...", flush=True)
frames = []
while True:
    try:
        msg = sock.recv(copy=True)
    except zmq.Again:
        break
    p = parse_frame(msg)
    if p:
        frames.append(p)        # (frame_idx, arr[n,5])
sock.close(0)
print(f"[video] collected {len(frames)} frames", flush=True)
if not frames:
    sys.exit("[video] no frames received")

# downsample to a tiny clip (~160 frames)
step = max(1, len(frames) // 160)
frames = frames[::step]
print(f"[video] rendering {len(frames)} frames -> {OUT}", flush=True)

# ---- figure ----
fig = plt.figure(figsize=(7, 5), facecolor="black")
ax = fig.add_subplot(111, projection="3d", facecolor="black")

allpts = np.vstack([a[:, :3] for _, a in frames] + [TUMOR[None, :]])
lo, hi = allpts.min(0), allpts.max(0)
c = (lo + hi) / 2.0
span = float((hi - lo).max()) * 0.55 + 0.004
for setlim, ci in ((ax.set_xlim, 0), (ax.set_ylim, 1), (ax.set_zlim, 2)):
    setlim(c[ci] - span, c[ci] + span)
try:
    ax.set_box_aspect((1, 1, 1))
except Exception:
    pass
ax.set_axis_off()
ax.view_init(elev=20, azim=-62)

# static context: artery centerline + tumor
ax.plot(cl[:, 0], cl[:, 1], cl[:, 2], color=(0.55, 0.16, 0.16), lw=1.0, alpha=0.55)
ax.scatter(*TUMOR, s=900, c="red", alpha=0.13, edgecolors="none")
ax.scatter(*TUMOR, s=70, c="red", alpha=0.55, marker="*", edgecolors="none")
ax.text2D(0.02, 0.93, "ANLS microbot swarm — live from sim stream",
          transform=ax.transAxes, color="white", fontsize=10)
hud = ax.text2D(0.02, 0.04, "", transform=ax.transAxes, color="0.8", fontsize=8)

scat = ax.scatter([], [], [], s=6)

def update(i):
    global scat
    scat.remove()
    idx, a = frames[i]
    xyz, kills, in_cap = a[:, :3], a[:, 3], a[:, 4]
    col = np.tile(np.array([0.25, 0.8, 1.0]), (len(a), 1))   # cyan = transiting
    col[in_cap > 0.5] = np.array([1.0, 0.65, 0.1])           # orange = entering capillary
    col[kills > 0] = np.array([1.0, 0.2, 0.12])              # red = lysing tumor
    sizes = np.where(kills > 0, 22, 7)
    scat = ax.scatter(xyz[:, 0], xyz[:, 1], xyz[:, 2], s=sizes, c=col,
                      depthshade=True, edgecolors="none")
    hud.set_text(f"t = {idx*DT:5.1f}s    bots = {len(a):4d}    cumulative tumor kills = {int(kills.sum())}")
    return ()

anim = FuncAnimation(fig, update, frames=len(frames), interval=42, blit=False)
anim.save(OUT, writer=FFMpegWriter(fps=24, bitrate=2600),
          dpi=110, savefig_kwargs={"facecolor": "black"})
print(f"[video] saved {OUT}", flush=True)
