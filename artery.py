"""
ANLS Artery Model
==================
Centerline representation, radius interpolation, and
vessel geometry queries for the ulnar artery mesh.

The artery is parameterized by arc-length coordinate s (meters).
At each s, we know: position (3D), tangent, normal, radius, curvature.
"""
import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
import numpy as np


@dataclass
class CenterlinePoint:
    """Single point on the artery centerline."""
    s: float           # arc-length position (m)
    x: float           # 3D position
    y: float
    z: float
    r: float           # vessel radius at this point (m)
    T: np.ndarray      # unit tangent vector
    N: np.ndarray = field(default_factory=lambda: np.array([0,1,0], dtype=float))
    curvature: float = 0.0
    stiffness: float = 500.0


def load_centerline_from_csv(filepath: str) -> List[CenterlinePoint]:
    """
    Load centerline data from simulation CSV output.
    Expected columns: s, x, y, z, r, tx, ty, tz, curvature
    """
    import csv
    points = []
    with open(filepath) as f:
        reader = csv.DictReader(f)
        for row in reader:
            T = np.array([float(row['tx']), float(row['ty']), float(row['tz'])])
            T_norm = np.linalg.norm(T)
            if T_norm > 0:
                T = T / T_norm
            cp = CenterlinePoint(
                s=float(row['s']),
                x=float(row['x']),
                y=float(row['y']),
                z=float(row['z']),
                r=float(row['r']),
                T=T,
                curvature=float(row.get('curvature', 0))
            )
            points.append(cp)
    return sorted(points, key=lambda p: p.s)


def interpolate_centerline(cl: List[CenterlinePoint], s: float) -> CenterlinePoint:
    """
    Linear interpolation along centerline at arc-length s.
    Clamps to endpoints if s is outside range.
    """
    if s <= cl[0].s:
        return cl[0]
    if s >= cl[-1].s:
        return cl[-1]

    lo, hi = 0, len(cl) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if cl[mid].s <= s:
            lo = mid
        else:
            hi = mid

    ds = cl[hi].s - cl[lo].s
    if ds < 1e-12:
        return cl[lo]
    t = (s - cl[lo].s) / ds

    result = CenterlinePoint(
        s=s,
        x=cl[lo].x + t * (cl[hi].x - cl[lo].x),
        y=cl[lo].y + t * (cl[hi].y - cl[lo].y),
        z=cl[lo].z + t * (cl[hi].z - cl[lo].z),
        r=cl[lo].r + t * (cl[hi].r - cl[lo].r),
        T=(1-t) * cl[lo].T + t * cl[hi].T,
        curvature=cl[lo].curvature + t * (cl[hi].curvature - cl[lo].curvature),
        stiffness=cl[lo].stiffness + t * (cl[hi].stiffness - cl[lo].stiffness)
    )
    T_norm = np.linalg.norm(result.T)
    if T_norm > 0:
        result.T = result.T / T_norm
    return result


def to_3d(s: float, r: float, theta: float,
          cl: List[CenterlinePoint], in_cap: bool = False) -> np.ndarray:
    """
    Convert cylindrical artery coordinates (s, r, theta) to 3D world position.
    
    Uses parallel transport to avoid N-vector flipping at curve points.
    When in_cap=True, returns centerline position (capillary offset is
    handled separately by capillary geometry, not artery coordinates).
    """
    cp = interpolate_centerline(cl, s)
    center = np.array([cp.x, cp.y, cp.z])
    
    # In capillary: just return centerline position at entry point
    # (capillary branch geometry not in artery coordinate system)
    if in_cap:
        return center
    
    # Radial offset < 2μm in a 1.5mm artery = 0.1%
    # Only apply if r is significant relative to vessel radius
    if r < 1e-6 or cp.r < 1e-6:
        return center
    
    frame = radial_frame(cp)
    if frame is None:
        return center
    N, B = frame

    offset = r * (math.cos(theta) * N + math.sin(theta) * B)
    return center + offset


def radial_frame(cp):
    """The (N, B) basis of the cross-section at a centerline point, or None if degenerate.

    Extracted verbatim out of to_3d 2026-08-03 so exactly ONE definition of "which way is theta=0"
    exists. azimuth_of() below is the angular inverse of to_3d and MUST use the same basis;
    duplicating these eight lines would let the forward and inverse maps drift apart silently,
    which is the same defect class as a physics constant re-typed in two places.
    """
    T = cp.T
    T_norm = np.linalg.norm(T)
    if T_norm < 1e-10:
        return None
    T = T / T_norm

    # Stable normal computation using double cross product
    # Pick reference vector most perpendicular to T
    ref = np.array([0, 0, 1])
    if abs(np.dot(T, ref)) > 0.9:
        ref = np.array([1, 0, 0])

    # First cross gives a vector perpendicular to T
    N = np.cross(T, ref)
    n_norm = np.linalg.norm(N)
    if n_norm < 1e-10:
        return None
    N = N / n_norm

    # B completes the right-handed frame
    B = np.cross(T, N)
    return N, B


def azimuth_of(point, s: float, cl: List[CenterlinePoint]) -> float:
    """Azimuth theta of a world-space point about the centerline at arc-length s.

    The angular inverse of to_3d: to_3d(s, r, azimuth_of(P, s, cl), cl) lies on the ray from the
    centerline through P, for any r > 0. Used to ask WHICH of the many capillaries sharing one
    branch site a wall-pinned bot is actually next to, rather than taking whichever happened to be
    first in the CSV. Returns 0.0 where the frame is degenerate or the point sits on the axis.
    """
    cp = interpolate_centerline(cl, s)
    center = np.array([cp.x, cp.y, cp.z])
    frame = radial_frame(cp)
    if frame is None:
        return 0.0
    N, B = frame
    v = np.asarray(point, dtype=float) - center
    v_n, v_b = float(np.dot(v, N)), float(np.dot(v, B))
    if abs(v_n) < 1e-15 and abs(v_b) < 1e-15:
        return 0.0
    return math.atan2(v_b, v_n)


def wall_distance(s: float, r: float,
                  cl: List[CenterlinePoint], t: float = 0,
                  heart_rate: float = 1.2, compliance: float = 0.03,
                  cardiac_phase: float = 0.0) -> float:
    """
    Distance from bot surface to vessel wall, accounting for
    pulsatile compliance. Returns gap >= 0.
    """
    from constants import BOT_R
    cp = interpolate_centerline(cl, s)
    omega_t = 2 * math.pi * heart_rate * t + cardiac_phase
    R_pulse = cp.r * (1.0 + compliance * math.sin(omega_t))
    gap = R_pulse - r - BOT_R
    return max(gap, 0)


def clamp_radial_position(r: float, s: float,
                          cl: List[CenterlinePoint], t: float = 0,
                          heart_rate: float = 1.2, compliance: float = 0.03,
                          cardiac_phase: float = 0.0) -> float:
    """
    Enforce wall boundary — bot cannot phase through wall.

    CRITICAL anti-phasing function. Called every timestep after
    force integration to ensure bot stays inside vessel.
    """
    from constants import BOT_R, UM
    cp = interpolate_centerline(cl, s)
    omega_t = 2 * math.pi * heart_rate * t + cardiac_phase
    R_pulse = cp.r * (1.0 + compliance * math.sin(omega_t))

    r = min(r, R_pulse - BOT_R)
    r = max(r, 0)  # prevent negative radius
    return r
