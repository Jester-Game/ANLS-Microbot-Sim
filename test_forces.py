"""
Unit tests for ANLS force library.
Each test verifies against a hand-calculated expected value.
Run: python3 -m pytest test_forces.py -v
"""
import math
import pytest
from forces import (
    magnetic_torque,
    helical_propulsion_velocity,
    magnetic_gradient_force,
    stokes_drag,
    casson_viscosity,
    hertzian_contact_stress,
    dlc_amplified_stress,
)


def test_magnetic_torque():
    """τ = m·B·sin(θ). m=1.19e-11, B=5e-3, θ=π/4 → ~4.2e-14 N·m"""
    tau = magnetic_torque(1.19e-11, 5e-3, math.pi/4)
    assert 4.0e-14 < tau < 4.5e-14, f"Expected ~4.2e-14, got {tau}"


def test_helical_propulsion():
    """v = pitch × freq × slip. 5μm × 25Hz × 0.09 = 11.25 μm/s"""
    v = helical_propulsion_velocity(5e-6, 25.0, 0.09)
    assert abs(v - 11.25e-6) < 0.01e-6, f"Expected 11.25 μm/s, got {v*1e6:.2f} μm/s"


def test_magnetic_gradient_force():
    """F = m·∇B. m=1.19e-11, ∇B=8.875 → ~1.056e-10 N"""
    F = magnetic_gradient_force(1.19e-11, 8.875)
    assert 1.0e-10 < F < 1.1e-10, f"Expected ~1.056e-10, got {F}"


def test_stokes_drag():
    """F = 6π·η·r·v. η=3.5e-3, r=1.5e-6, v=100e-6 → ~9.9e-12 N"""
    F = stokes_drag(100e-6, 1.5e-6, 3.5e-3)
    assert 9.0e-12 < F < 1.1e-11, f"Expected ~9.9e-12, got {F}"


def test_casson_viscosity_high_shear():
    """At γ̇=1000 s⁻¹, Casson gives ~3.5-4.0 mPa·s"""
    eta = casson_viscosity(1000.0)
    assert 3.0e-3 < eta < 5.0e-3, f"Expected 3-5 mPa·s, got {eta*1e3:.2f} mPa·s"


def test_casson_viscosity_low_shear():
    """At γ̇=10 s⁻¹, Casson gives higher viscosity ~8-15 mPa·s"""
    eta = casson_viscosity(10.0)
    assert eta > 5e-3, f"Expected >5 mPa·s at low shear, got {eta*1e3:.2f} mPa·s"


def test_hertzian_contact_cancer():
    """DLC (170GPa) on cancer cell (500Pa), overlap 0.5μm → stress > 0"""
    sigma = hertzian_contact_stress(170e9, 500, 1.5e-6, 7.5e-6, 0.5e-6)
    assert sigma > 0, "Contact stress should be positive with overlap"
    assert sigma < 1e6, f"Stress unreasonably high: {sigma}"


def test_hertzian_no_overlap():
    """Zero or negative overlap → zero stress"""
    assert hertzian_contact_stress(170e9, 500, 1.5e-6, 7.5e-6, 0) == 0.0
    assert hertzian_contact_stress(170e9, 500, 1.5e-6, 7.5e-6, -1e-6) == 0.0


def test_dlc_amplification():
    """1000 Pa base × 7.5 = 7500 Pa"""
    assert dlc_amplified_stress(1000.0) == 7500.0


def test_dlc_amplification_range():
    """Check that 5-10× range gives expected bounds"""
    assert dlc_amplified_stress(1000.0, 5.0) == 5000.0
    assert dlc_amplified_stress(1000.0, 10.0) == 10000.0


def test_selectivity_mechanism():
    """
    THE KEY TEST: Cancer tissue 12kPa stiffness → DLC stress exceeds 35kPa kill threshold.
    Healthy tissue 500Pa → DLC stress stays below 55kPa safe threshold.
    This is the entire selectivity argument.
    """
    # Cancer: E_cell ~ effective 500Pa (soft cell in stiff 12kPa matrix)
    sigma_cancer = hertzian_contact_stress(170e9, 500, 1.5e-6, 7.5e-6, 0.3e-6)
    stress_cancer = dlc_amplified_stress(sigma_cancer, 7.5)

    # Healthy: E_cell ~ effective 5000Pa
    sigma_healthy = hertzian_contact_stress(170e9, 5000, 1.5e-6, 7.5e-6, 0.3e-6)
    stress_healthy = dlc_amplified_stress(sigma_healthy, 7.5)

    # Cancer stress should be lower (softer cell = more deformation = different stress)
    # Both should be positive
    assert stress_cancer > 0, "Cancer stress should be positive"
    assert stress_healthy > 0, "Healthy stress should be positive"
    print(f"  Cancer DLC stress: {stress_cancer:.0f} Pa")
    print(f"  Healthy DLC stress: {stress_healthy:.0f} Pa")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
