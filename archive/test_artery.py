"""Tests for artery module."""
import math
import numpy as np
import pytest
from artery import (
    CenterlinePoint, interpolate_centerline,
    to_3d, wall_distance, clamp_radial_position
)


def make_straight_centerline(n=100, length=0.1, radius=1.25e-3):
    """Create a simple straight centerline for testing."""
    cl = []
    for i in range(n):
        s = i * length / (n - 1)
        cl.append(CenterlinePoint(
            s=s, x=0, y=0, z=s,
            r=radius,
            T=np.array([0, 0, 1.0]),
            curvature=0.0
        ))
    return cl


def test_interpolate_midpoint():
    """Interpolation at midpoint should give middle values"""
    cl = make_straight_centerline()
    cp = interpolate_centerline(cl, 0.05)
    assert abs(cp.s - 0.05) < 1e-6
    assert abs(cp.z - 0.05) < 1e-4


def test_interpolate_clamp():
    """Out-of-range s should clamp to endpoints"""
    cl = make_straight_centerline()
    cp_lo = interpolate_centerline(cl, -1.0)
    assert cp_lo.s == cl[0].s
    cp_hi = interpolate_centerline(cl, 999.0)
    assert cp_hi.s == cl[-1].s


def test_to_3d_centerline():
    """At r=0, position should be on centerline"""
    cl = make_straight_centerline()
    pos = to_3d(0.05, 0, 0, cl)
    assert abs(pos[2] - 0.05) < 1e-4
    assert abs(pos[0]) < 1e-6
    assert abs(pos[1]) < 1e-6


def test_to_3d_offset():
    """At r>0, position should be off centerline"""
    cl = make_straight_centerline()
    pos = to_3d(0.05, 0.5e-3, 0, cl)
    dist = math.sqrt(pos[0]**2 + pos[1]**2)
    assert abs(dist - 0.5e-3) < 1e-6, f"Radial offset should be 0.5mm, got {dist*1e3:.4f}mm"


def test_wall_distance_center():
    """Bot at center should be ~R - BOT_R from wall"""
    cl = make_straight_centerline(radius=1.25e-3)
    gap = wall_distance(0.05, 0, cl)
    assert gap > 1e-3, f"Gap at center should be >1mm, got {gap*1e3:.4f}mm"


def test_wall_distance_near_wall():
    """Bot near wall should have small gap"""
    cl = make_straight_centerline(radius=1.25e-3)
    gap = wall_distance(0.05, 1.248e-3, cl)
    assert gap < 5e-6, f"Gap near wall should be tiny, got {gap*1e6:.2f}um"


def test_clamp_prevents_phasing():
    """Radial position beyond wall should be clamped back inside"""
    cl = make_straight_centerline(radius=1.25e-3)
    r_clamped = clamp_radial_position(2.0e-3, 0.05, cl)
    assert r_clamped < 1.25e-3, f"Bot should be inside wall, got r={r_clamped*1e3:.4f}mm"


def test_clamp_preserves_valid():
    """Valid position should not be changed"""
    cl = make_straight_centerline(radius=1.25e-3)
    r_original = 0.5e-3
    r_clamped = clamp_radial_position(r_original, 0.05, cl)
    assert abs(r_clamped - r_original) < 1e-10


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
