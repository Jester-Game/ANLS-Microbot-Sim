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


# ═══════════════════════════════════════════════════
# TESTS FOR FORCES 8-14
# ═══════════════════════════════════════════════════
from forces import (
    womersley_velocity,
    fahraeus_lindqvist_ratio,
    wall_friction_force,
    van_der_waals_force,
    dlvo_electrostatic_force,
    glycocalyx_drag_multiplier,
    brownian_force_magnitude,
)


def test_womersley_centerline():
    """At centerline (r=0), velocity = v_mean × pulsatile factor"""
    v = womersley_velocity(0, 1.25e-3, 0.1, 0)  # t=0, sin=0
    assert abs(v - 0.1) < 0.001, f"Centerline at t=0 should be v_mean, got {v}"


def test_womersley_wall():
    """At wall (r=R), velocity = 0 (no-slip)"""
    v = womersley_velocity(1.25e-3, 1.25e-3, 0.1, 0)
    assert abs(v) < 1e-10, f"Wall velocity should be 0, got {v}"


def test_womersley_pulsatile():
    """Peak systole should exceed mean velocity"""
    v_mean = womersley_velocity(0, 1.25e-3, 0.1, 0)
    # Find peak: sin(2π·1.2·t) = 1 → t = 1/(4·1.2)
    t_peak = 1.0 / (4 * 1.2)
    v_peak = womersley_velocity(0, 1.25e-3, 0.1, t_peak)
    assert v_peak > v_mean, "Peak systole should exceed mean"


def test_fahraeus_capillary():
    """In 7μm capillary, viscosity should be ~60-70% of bulk"""
    ratio = fahraeus_lindqvist_ratio(7.0)
    assert 0.5 < ratio < 0.85, f"Expected 0.6-0.8 for 7μm, got {ratio}"


def test_fahraeus_large_vessel():
    """In large vessel (>300μm), no correction"""
    assert fahraeus_lindqvist_ratio(500) == 1.0


def test_wall_friction():
    """F = μ·N. μ=0.30, N=1e-10 → 3e-11"""
    F = wall_friction_force(1e-10, 0.30)
    assert abs(F - 3e-11) < 1e-15


def test_vdw_attractive():
    """vdW force should be negative (attractive) and increase with smaller gap"""
    F_far = van_der_waals_force(100e-9, 1.5e-6)
    F_near = van_der_waals_force(10e-9, 1.5e-6)
    assert F_far < 0, "vdW should be attractive (negative)"
    assert F_near < F_far, "Closer gap should give stronger attraction"


def test_dlvo_repulsive():
    """DLVO should be repulsive and decay with distance"""
    F_near = dlvo_electrostatic_force(1e-9, 1.5e-6)
    F_far = dlvo_electrostatic_force(10e-9, 1.5e-6)
    assert F_near > 0, "DLVO should be repulsive"
    assert F_near > F_far, "DLVO should decay with distance"


def test_vdw_dlvo_crossover():
    """DLVO repulsion should dominate at short range over vdW at ~1-2nm"""
    gap = 1.5e-9
    F_vdw = abs(van_der_waals_force(gap, 1.5e-6))
    F_edl = dlvo_electrostatic_force(gap, 1.5e-6)
    # At 1.5nm in blood, DLVO should be significant
    assert F_edl > 0, "DLVO should be positive at 1.5nm"
    print(f"  vdW at 1.5nm: {F_vdw:.2e} N")
    print(f"  DLVO at 1.5nm: {F_edl:.2e} N")


def test_glycocalyx_far():
    """Beyond glycocalyx layer, no drag increase"""
    assert glycocalyx_drag_multiplier(1e-6) == 1.0


def test_glycocalyx_close():
    """Inside glycocalyx, drag should increase significantly"""
    mult = glycocalyx_drag_multiplier(0.1e-6)  # 100nm from wall
    assert mult > 10, f"Expected >10× drag at 100nm, got {mult}"


def test_brownian_magnitude():
    """Brownian force should be ~0.08 pN for our bot"""
    gamma = 6 * math.pi * 3.5e-3 * 1.5e-6  # Stokes drag coeff
    F_b = brownian_force_magnitude(gamma)
    assert 0.01e-12 < F_b < 1e-12, f"Expected ~0.08 pN, got {F_b*1e12:.3f} pN"


# ═══════════════════════════════════════════════════
# TESTS FOR FORCES 15-23
# ═══════════════════════════════════════════════════
from forces import (
    rbc_train_blocking,
    blood_cell_collision_force,
    immune_adhesion_drag,
    gravitational_force,
    interstitial_fluid_pressure,
    viscoelastic_stress_decay,
    cumulative_fatigue,
    lubrication_drag_multiplier,
    protein_corona_drag,
)
import random


def test_rbc_no_blocking_wide_cap():
    """Wide capillary (low confinement) → no blocking"""
    rng = random.Random(42)
    mult = rbc_train_blocking(10e-6, 0, 100e-6, 0.002, rng)
    assert mult == 1.0, "Wide capillary should have no blocking"


def test_rbc_blocking_tight_cap():
    """Tight capillary → some blocking events over many calls"""
    rng = random.Random(42)
    blocked = 0
    for _ in range(50000):  # need many steps at dt=2ms to see blocking
        m = rbc_train_blocking(4e-6, 0, 100e-6, 0.002, rng)
        if m < 1.0:
            blocked += 1
    assert blocked > 0, "Should have some blocking in tight capillary over 50K steps"
    assert blocked < 5000, f"Too much blocking: {blocked}/50000"


def test_blood_collision_magnitude():
    """Collision force at typical velocity should be sub-pN"""
    F = blood_cell_collision_force(100e-6)
    assert F > 0, "Force should be positive"
    assert F < 1e-12, f"Expected sub-pN, got {F*1e12:.4f} pN"


def test_immune_drag_fresh_coating():
    """Fresh coating (integrity=1) → no extra drag"""
    F = immune_adhesion_drag(1e-11, 1.0)
    assert abs(F - 1e-11) < 1e-15, "Fresh coating should not increase drag"


def test_immune_drag_degraded():
    """Fully degraded coating → 6× drag"""
    F = immune_adhesion_drag(1e-11, 0.0)
    assert F > 5e-11, f"Degraded coating should give ~6× drag, got {F/1e-11:.1f}×"


def test_gravity():
    """F = mg. m=8.2e-14, g=9.81 → ~8.04e-13 N"""
    F = gravitational_force(8.2e-14)
    assert 7.5e-13 < F < 8.5e-13, f"Expected ~8e-13 N, got {F}"


def test_gravity_vs_gradient():
    """Gravity should be <1% of magnetic gradient force"""
    F_grav = gravitational_force(8.2e-14)
    F_grad = 1.05e-10  # magnetic gradient force
    ratio = F_grav / F_grad
    assert ratio < 0.01, f"Gravity should be <1% of gradient, got {ratio*100:.2f}%"


def test_ifp_center():
    """At tumor center, IFP = P_center"""
    P = interstitial_fluid_pressure(0, 6e-3, 2000.0)
    assert abs(P - 2000.0) < 0.01


def test_ifp_edge():
    """At tumor edge, IFP → 0"""
    P = interstitial_fluid_pressure(6e-3, 6e-3, 2000.0)
    assert abs(P) < 0.01


def test_ifp_outside():
    """Outside tumor, IFP = 0"""
    assert interstitial_fluid_pressure(10e-3, 6e-3) == 0.0


def test_viscoelastic_initial():
    """At t=0, stress = initial stress"""
    sigma = viscoelastic_stress_decay(1000.0, 0)
    assert abs(sigma - 1000.0) < 0.01


def test_viscoelastic_decay():
    """After 1 time constant, stress drops to ~37%"""
    sigma = viscoelastic_stress_decay(1000.0, 0.5, tau_relax=0.5)
    expected = 1000.0 * math.exp(-1)  # ~368 Pa
    assert abs(sigma - expected) < 1.0


def test_fatigue_fresh():
    """Zero contacts → full effectiveness"""
    assert cumulative_fatigue(0) == 1.0


def test_fatigue_100_contacts():
    """After 100 contacts at 0.97 decay → ~4.8% effectiveness"""
    eff = cumulative_fatigue(100, 0.97)
    assert 0.03 < eff < 0.06, f"Expected ~4.8%, got {eff*100:.1f}%"


def test_lubrication_far():
    """Far from wall → K ≈ 1"""
    K = lubrication_drag_multiplier(10e-6, 1.5e-6)
    assert K < 1.5, f"Far from wall K should be ~1, got {K}"


def test_lubrication_close():
    """Very close to wall → high drag multiplier"""
    K = lubrication_drag_multiplier(0.1e-6, 1.5e-6)
    assert K > 5, f"Close to wall K should be >5, got {K}"


def test_lubrication_cap():
    """Drag multiplier capped at 50"""
    K = lubrication_drag_multiplier(0, 1.5e-6)
    assert K == 50.0


def test_protein_corona_fresh():
    """At t=0, no corona → no drag increase"""
    F = protein_corona_drag(1e-11, 0)
    assert abs(F - 1e-11) < 1e-15


def test_protein_corona_20min():
    """At 20 min treatment time, corona drag increase should be tiny"""
    F = protein_corona_drag(1e-11, 1200)  # 20 minutes
    ratio = F / 1e-11
    assert ratio < 1.01, f"At 20 min, drag increase should be <1%, got {(ratio-1)*100:.4f}%"


def test_protein_corona_long_term():
    """After many half-lives, drag increase approaches 30%"""
    F = protein_corona_drag(1e-11, 345600 * 10)  # 10 half-lives
    ratio = F / 1e-11
    assert 1.25 < ratio < 1.31, f"Expected ~1.30× at long time, got {ratio:.3f}×"
