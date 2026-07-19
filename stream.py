"""
ANLS live position stream — vectorized 3D projection + ZeroMQ publisher.
=========================================================================
Broadcasts per-frame ACTIVE-bot world positions (x,y,z) + state to any
subscriber (the Blender live demo, or stream_receiver.py for testing).

Design (matches the researched architecture):
  - The sim process is the ZeroMQ PUB (binds a localhost port).
  - Each frame: project (s, r_fraction, theta) -> world (x,y,z) for active bots,
    pack a compact binary message, send it. Subscribers use CONFLATE (latest-only).
  - OPT-IN: run_swarm_fast only streams when SimConfig.stream_port is set; with it
    None, none of this runs and the benchmark is byte-identical.

project_bots_3d() is the exact vectorized equivalent of artery.to_3d(): linear
interpolation of centerline position + tangent at each bot's s, then the same
stable double-cross-product frame (ref=[0,0,1], or [1,0,0] when |T.z|>0.9),
offset = r*(cos(theta)*N + sin(theta)*B).

Wire format (one ZMQ message, little-endian):
  b'BOTS' | uint32 frame_idx | uint32 n_bots | float32[n_bots, 5]
  the 5 per-bot floats are: x, y, z (metres), cum_kills, in_cap(0/1)
"""
import struct
import numpy as np

MAGIC = b'BOTS'
STRIDE = 6          # floats per bot: x,y,z,cum_kills,in_cap,bot_id (id appended -> 1:1 backend correspondence)
HEADER_FMT = '<II'  # frame_idx, n_bots


def centerline_arrays(centerline):
    """Extract (s, pos[N,3], T[N,3]) numpy arrays from a CenterlinePoint list, once."""
    s = np.array([p.s for p in centerline], dtype=np.float64)
    pos = np.array([[p.x, p.y, p.z] for p in centerline], dtype=np.float64)
    T = np.array([np.asarray(p.T, dtype=np.float64) for p in centerline], dtype=np.float64)
    return s, pos, T


def project_bots_3d(s_bot, r_abs, theta, cl_s, cl_pos, cl_T):
    """Vectorized artery.to_3d for many bots. Returns world xyz, shape (n, 3).

    s_bot: (n,) arc-length (m); r_abs: (n,) ABSOLUTE radial offset (m, = r_frac*R_local);
    theta: (n,) angle (rad). cl_* are from centerline_arrays().
    """
    s_bot = np.asarray(s_bot, dtype=np.float64)
    n = s_bot.shape[0]
    if n == 0:
        return np.zeros((0, 3), dtype=np.float64)

    # Linear interpolation of centerline position + tangent at each bot's s
    center = np.stack([np.interp(s_bot, cl_s, cl_pos[:, k]) for k in range(3)], axis=1)
    T = np.stack([np.interp(s_bot, cl_s, cl_T[:, k]) for k in range(3)], axis=1)
    Tn = np.linalg.norm(T, axis=1, keepdims=True)
    T = np.divide(T, Tn, out=np.zeros_like(T), where=Tn > 1e-10)

    # Stable frame: ref = [0,0,1], or [1,0,0] where the tangent is near-vertical
    ref = np.tile(np.array([0.0, 0.0, 1.0]), (n, 1))
    ref[np.abs(T[:, 2]) > 0.9] = np.array([1.0, 0.0, 0.0])
    N = np.cross(T, ref)
    Nn = np.linalg.norm(N, axis=1, keepdims=True)
    N = np.divide(N, Nn, out=np.zeros_like(N), where=Nn > 1e-10)
    B = np.cross(T, N)

    r_abs = np.asarray(r_abs, dtype=np.float64)
    theta = np.asarray(theta, dtype=np.float64)
    offset = r_abs[:, None] * (np.cos(theta)[:, None] * N + np.sin(theta)[:, None] * B)
    # Match artery.to_3d: no radial offset for sub-micron r (returns bare centerline).
    offset[r_abs < 1e-6] = 0.0
    return center + offset


class BotStreamPublisher:
    """ZeroMQ PUB that broadcasts projected bot positions. Localhost by default."""

    def __init__(self, port, centerline, host="127.0.0.1"):
        import zmq
        self.ctx = zmq.Context.instance()
        self.sock = self.ctx.socket(zmq.PUB)
        # Don't let unsent frames pile up if a subscriber stalls.
        self.sock.setsockopt(zmq.SNDHWM, 4)
        self.sock.setsockopt(zmq.LINGER, 0)
        self.endpoint = f"tcp://{host}:{port}"
        self.sock.bind(self.endpoint)
        self.cl_s, self.cl_pos, self.cl_T = centerline_arrays(centerline)
        self.n_sent = 0

    def publish(self, frame_idx, s_bot, r_abs, theta, cum_kills, in_cap, bot_id=None):
        """Project active bots and broadcast one frame.
        bot_id = each bot's true backend index so the visual side maps 1:1 to the sim
        (and can compute per-bot heading across frames as the active set changes)."""
        xyz = project_bots_3d(s_bot, r_abs, theta, self.cl_s, self.cl_pos, self.cl_T)
        n = xyz.shape[0]
        blob = np.empty((n, STRIDE), dtype=np.float32)
        blob[:, 0:3] = xyz
        blob[:, 3] = np.asarray(cum_kills, dtype=np.float32)
        blob[:, 4] = np.asarray(in_cap, dtype=np.float32)
        blob[:, 5] = np.arange(n, dtype=np.float32) if bot_id is None else np.asarray(bot_id, dtype=np.float32)
        msg = MAGIC + struct.pack(HEADER_FMT, int(frame_idx) & 0xFFFFFFFF, n) + blob.tobytes()
        self.sock.send(msg)
        self.n_sent += 1

    def close(self):
        try:
            self.sock.close(0)
        except Exception:
            pass


def parse_frame(msg):
    """Decode one stream message -> (frame_idx, arr[n,6]) or None if not a BOTS frame.
    Columns: 0:3=xyz, 3=cum_kills, 4=in_cap, 5=bot_id (true backend index)."""
    if len(msg) < 12 or msg[:4] != MAGIC:
        return None
    frame_idx, n = struct.unpack(HEADER_FMT, msg[4:12])
    arr = np.frombuffer(msg[12:12 + n * STRIDE * 4], dtype=np.float32).reshape(n, STRIDE)
    return frame_idx, arr
