"""
ANLS Blood Flow Model
======================
Computes blood velocity, viscosity, and cardiac cycle effects
at any point in the vessel.

The blood is modeled as a non-Newtonian Casson fluid with
Womersley pulsatile flow and Fahraeus-Lindqvist correction
for small vessels.
"""
import math
from constants import (
    RHO_BLOOD, VISC_0, TAU_Y, ETA_INF, HEMATOCRIT,
    HEART_RATE_HZ, SYSTOLIC_RATIO, COMPLIANCE_AMP, V_CENTER,
)
from forces import (
    womersley_velocity, casson_viscosity, fahraeus_lindqvist_ratio,
)


def blood_velocity(r_pos: float, R_vessel: float, t: float,
                   v_mean: float = None,
                   cardiac_phase: float = 0.0) -> float:
    """
    Blood velocity at radial position r at time t.
    
    Combines Womersley pulsatile profile with local mean velocity.
    
    - r_pos: radial distance from centerline (m)
    - R_vessel: local vessel radius (m)
    - t: simulation time (s)
    - v_mean: mean flow velocity (m/s), default from V_CENTER
    - cardiac_phase: phase offset (rad)
    Returns: axial blood velocity (m/s)
    """
    if v_mean is None:
        v_mean = V_CENTER
    return womersley_velocity(r_pos, R_vessel, v_mean, t,
                              HEART_RATE_HZ, SYSTOLIC_RATIO)


def local_viscosity(shear_rate: float, vessel_diameter_um: float = None) -> float:
    """
    Effective blood viscosity at a given shear rate and vessel size.
    
    Combines Casson non-Newtonian model with Fahraeus-Lindqvist
    correction for small vessels.
    
    - shear_rate: local shear rate (1/s)
    - vessel_diameter_um: vessel diameter in micrometers (None = large vessel)
    Returns: effective viscosity (Pa·s)
    """
    # Casson model for shear-dependent viscosity
    eta = casson_viscosity(shear_rate, TAU_Y, ETA_INF)
    
    # Fahraeus-Lindqvist correction for small vessels
    if vessel_diameter_um is not None and vessel_diameter_um < 300:
        fl_ratio = fahraeus_lindqvist_ratio(vessel_diameter_um)
        eta *= fl_ratio
    
    return eta


def shear_rate_at_wall(v_center: float, R_vessel: float) -> float:
    """
    Wall shear rate for Poiseuille flow.
    
    γ̇_wall = 4·v_center / R
    
    Returns: shear rate (1/s)
    """
    if R_vessel <= 0:
        return 0.0
    return 4.0 * v_center / R_vessel


def pulsatile_radius(R_static: float, t: float,
                     cardiac_phase: float = 0.0) -> float:
    """
    Vessel radius with pulsatile compliance.
    
    R(t) = R_0 × (1 + A·sin(2π·f·t + φ))
    
    The wall expands during systole and contracts during diastole.
    Compliance amplitude is 3% (typical for muscular arteries).
    
    Returns: instantaneous radius (m)
    """
    omega_t = 2 * math.pi * HEART_RATE_HZ * t + cardiac_phase
    return R_static * (1.0 + COMPLIANCE_AMP * math.sin(omega_t))


def capillary_flow_velocity(cap_radius: float,
                            pressure_drop_per_length: float = 50.0) -> float:
    """
    Poiseuille flow velocity in a capillary.
    
    v_mean = R²·(dP/dL) / (8·η)
    
    - cap_radius: capillary radius (m), typically 3-5 μm
    - pressure_drop_per_length: Pa/m, typical ~50 for terminal capillaries
    Returns: mean flow velocity (m/s)
    
    Physics: Flow in capillaries is Poiseuille (steady, not pulsatile)
    because the Womersley number α < 0.01 at this scale.
    """
    eta = local_viscosity(100.0, cap_radius * 2e6)  # approx shear rate
    if eta <= 0:
        return 0.0
    return (cap_radius ** 2) * pressure_drop_per_length / (8.0 * eta)


def reynolds_number(velocity: float, diameter: float,
                    viscosity: float = None) -> float:
    """
    Reynolds number for flow characterization.
    
    Re = ρ·v·D / η
    
    For the ulnar artery: Re ≈ 239 (laminar flow, well below turbulent ~2000)
    For the bot: Re ≈ 1e-5 (Stokes regime — Stokes drag is valid)
    For capillaries: Re ≈ 1e-4
    
    Returns: dimensionless Reynolds number
    """
    if viscosity is None:
        viscosity = VISC_0
    return RHO_BLOOD * velocity * diameter / viscosity


def womersley_number(R_vessel: float, viscosity: float = None) -> float:
    """
    Womersley number — ratio of transient inertial to viscous forces.
    
    α = R·√(ω·ρ/η)
    
    For ulnar artery (R=1.58mm): α ≈ 2.4 (validates simplified pulsatile model)
    For arterioles: α < 1
    For capillaries: α << 1 (Poiseuille is exact)
    
    When α < 1, the Womersley pulsatile solution reduces to
    quasi-steady Poiseuille flow. Our use of Womersley is
    justified for α ≈ 3.4 in the main artery.
    
    Returns: dimensionless Womersley number
    """
    if viscosity is None:
        viscosity = VISC_0
    omega = 2 * math.pi * HEART_RATE_HZ
    return R_vessel * math.sqrt(omega * RHO_BLOOD / viscosity)


# ═══════════════════════════════════════════════════
# Dean Flow Correction (curved vessel sections)
# ═══════════════════════════════════════════════════
DEAN_FACTOR = 0.01  # monolith line 212

def dean_secondary_velocity(v_center, curvature, rf, R_vessel, dean_factor=DEAN_FACTOR):
    """
    Secondary (tangential) flow from vessel curvature.
    v_dean = k * V_center * (kappa * R_vessel) * (1 - (r/R)^2)   [m/s]
    kappa*R_vessel = R_vessel/R_curvature is the dimensionless curvature ratio
    (d/Rc scaling for small Dean number). Without R_vessel the expression has
    units 1/s, not velocity — fixed 2026-06-17.
    Ref: Dean 1927, Phil. Mag. 4:208-223
    """
    return dean_factor * v_center * (curvature * R_vessel) * (1.0 - rf ** 2)


def dean_number(velocity, diameter, radius_curvature, viscosity=None):
    """
    De = Re * sqrt(d / 2R_c). For De<40, first-order correction valid.
    Our artery: De ~ 0.1-5.
    """
    Re = reynolds_number(velocity, diameter, viscosity)
    if radius_curvature <= 0:
        return 0.0
    return Re * math.sqrt(diameter / (2 * radius_curvature))
