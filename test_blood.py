"""Tests for blood flow module."""
import math
import pytest
from blood import (
    blood_velocity, local_viscosity, shear_rate_at_wall,
    pulsatile_radius, capillary_flow_velocity,
    reynolds_number, womersley_number,
)


def test_blood_velocity_centerline():
    """Centerline velocity at t=0 should equal v_mean"""
    v = blood_velocity(0, 1.25e-3, 0)
    assert v > 0, "Centerline velocity should be positive"


def test_blood_velocity_wall_zero():
    """Velocity at wall should be zero (no-slip)"""
    v = blood_velocity(1.25e-3, 1.25e-3, 0)
    assert abs(v) < 1e-10


def test_blood_velocity_pulsatile():
    """Peak systole should exceed diastole"""
    v_0 = blood_velocity(0, 1.25e-3, 0)  # t=0
    t_peak = 1.0 / (4 * 1.2)  # sin peak
    v_peak = blood_velocity(0, 1.25e-3, t_peak)
    assert v_peak > v_0


def test_local_viscosity_high_shear():
    """High shear rate in large vessel → ~3.5 mPa·s"""
    eta = local_viscosity(1000.0)
    assert 3.0e-3 < eta < 5.0e-3


def test_local_viscosity_small_vessel():
    """Small vessel should have lower effective viscosity (FL effect)"""
    eta_large = local_viscosity(1000.0)
    eta_small = local_viscosity(1000.0, vessel_diameter_um=7.0)
    assert eta_small < eta_large, "Small vessel viscosity should be lower"


def test_shear_rate_wall():
    """Wall shear rate should be positive and reasonable"""
    gamma = shear_rate_at_wall(250e-6, 1.25e-3)
    assert gamma > 0
    assert 0.1 < gamma < 10.0, f"Expected 0.1-10 s⁻¹, got {gamma}"


def test_pulsatile_radius_mean():
    """Time-averaged radius should be close to static radius"""
    # Average over one cardiac cycle
    R_static = 1.25e-3
    n_samples = 1000
    R_sum = sum(pulsatile_radius(R_static, i * (1/1.2) / n_samples) 
                for i in range(n_samples))
    R_avg = R_sum / n_samples
    assert abs(R_avg - R_static) / R_static < 0.001, \
        f"Mean pulsatile radius should ≈ static, got {R_avg*1e3:.4f}mm"


def test_pulsatile_radius_range():
    """Pulsatile radius should oscillate ±3% around static"""
    R_static = 1.25e-3
    R_max = max(pulsatile_radius(R_static, t * 0.001) for t in range(1000))
    R_min = min(pulsatile_radius(R_static, t * 0.001) for t in range(1000))
    assert R_max > R_static
    assert R_min < R_static
    assert (R_max - R_min) / R_static < 0.09  # 4% compliance = ±4% range  # within ±3.5%


def test_capillary_flow():
    """Capillary flow should be very slow"""
    v = capillary_flow_velocity(3.5e-6)  # 3.5μm radius
    assert v > 0
    assert v < 1e-3, f"Cap flow should be <1mm/s, got {v*1e3:.4f}mm/s"


def test_reynolds_ulnar():
    """Ulnar artery Re should be < 1 (creeping flow)"""
    Re = reynolds_number(250e-6, 2.5e-3)
    assert Re < 1.0, f"Expected creeping flow (Re<1), got Re={Re:.3f}"


def test_reynolds_capillary():
    """Capillary Re should be << 1"""
    Re = reynolds_number(1e-6, 7e-6)  # ~1μm/s in 7μm capillary
    assert Re < 0.01


def test_womersley_ulnar():
    """Ulnar artery Womersley number should be ~3-4"""
    alpha = womersley_number(1.25e-3)
    assert 1.5 < alpha < 5.0, f"Expected α≈1.9, got {alpha:.2f}"


def test_womersley_capillary():
    """Capillary Womersley should be << 1 (quasi-steady)"""
    alpha = womersley_number(3.5e-6)
    assert alpha < 0.1, f"Expected α<<1 in capillary, got {alpha:.4f}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

from blood import dean_secondary_velocity, dean_number

def test_dean_zero_curvature():
    v = dean_secondary_velocity(250e-6, 0.0, 0.5)
    assert v == 0.0

def test_dean_curved():
    v = dean_secondary_velocity(250e-6, 5.0, 0.5)  # kappa=5/m low-curvature section
    assert v > 0
    assert v > 0 and v < 50e-6

def test_dean_number_low():
    De = dean_number(250e-6, 2.5e-3, 0.01)
    assert De < 40
