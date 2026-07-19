"""Derive the microbot's TRUE geometric properties from its ACTUAL mesh points.

Why: orientation must come from the real model, not a guessed "longest bounding-box axis".
Microbot_Asy's long axis is local X, but its POINTY NOSE is at -X (measured: mean cross-section
radius 0.2um at the low-X end vs 1.0um at the high-X end). Aligning +X to the swim direction made
the bot drive TAIL-FIRST. These helpers measure the mesh so the tip leads, like a drill.

Used by every render script and by the live demo so they all share one exact source of truth.
"""
import numpy as np
from mathutils import Vector


def bot_axes(ob, end_frac=0.15):
    """Measure (long_axis_index, nose_local_dir, length_m, mean_radius_m) from ob's vertices.

    nose_local_dir: unit Vector in LOCAL coords pointing tail -> nose. The pointy end is the one
    with the SMALLER mean cross-sectional radius. Feed this to rotation_difference(swim_dir) so
    the nose leads.
    """
    v = np.array([list(x.co) for x in ob.data.vertices], dtype=np.float64)
    if len(v) == 0:
        return 0, Vector((1.0, 0.0, 0.0)), 0.0, 0.0
    extent = v.max(axis=0) - v.min(axis=0)
    L = int(np.argmax(extent))
    a = v[:, L]
    rad = np.linalg.norm(np.delete(v, L, axis=1), axis=1)
    lo, hi = float(a.min()), float(a.max())
    span = max(hi - lo, 1e-30)
    r_low = float(rad[a < lo + end_frac * span].mean())
    r_high = float(rad[a > hi - end_frac * span].mean())
    sign = -1.0 if r_low < r_high else 1.0        # nose = smaller-radius end
    d = [0.0, 0.0, 0.0]
    d[L] = sign
    return L, Vector(d), span, float(rad.mean())


def nose_dir(ob):
    """Just the local tail->nose unit Vector (what you align to the swim direction)."""
    return bot_axes(ob)[1]


def describe(ob):
    """Human-readable geometry report (for logs / verification)."""
    L, nose, span, r = bot_axes(ob)
    return (f"long_axis={'XYZ'[L]} length={span*1e6:.1f}um mean_radius={r*1e6:.2f}um "
            f"nose_local={'-' if nose[L] < 0 else '+'}{'XYZ'[L]}")
