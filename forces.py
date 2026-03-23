"""
ANLS Force Library
==================
Each force function is standalone with:
  - Docstring citing the source paper
  - Equation shown explicitly
  - SI units throughout (meters, seconds, Pascals, Newtons)

All functions return force in Newtons (or torque in N·m where noted).
"""
import math
import numpy as np


# ═══════════════════════════════════════════════════
# FORCE 1: Magnetic Torque
# ═══════════════════════════════════════════════════
def magnetic_torque(mag_moment, B_field, angle=math.pi/4):
    """
    Torque on a magnetic dipole in an external field.

    τ = m × B = m·B·sin(θ)

    Ref: Zhang et al. 2009, APL 94:064107
    - mag_moment: magnetic moment (A·m²), typical ~1.19e-11
    - B_field: external field (T), typical 5e-3
    - angle: angle between m and B (rad), default π/4
    Returns: torque (N·m)
    """
    return mag_moment * B_field * math.sin(angle)


# ═══════════════════════════════════════════════════
# FORCE 2: Helical Propulsion (low Re swimming)
# ═══════════════════════════════════════════════════
def helical_propulsion_velocity(pitch, frequency, slip=0.09):
    """
    Velocity of a rotating helix at low Reynolds number.

    v = pitch × frequency × slip_coefficient

    Ref: Purcell 1977, Am. J. Phys. 45:3-11
         Zhang et al. 2009, APL 94:064107
    - pitch: helix pitch (m), typical 5e-6
    - frequency: rotation frequency (Hz), typical 25
    - slip: slip coefficient (dimensionless), ~0.09 for wall-proximal
    Returns: propulsion velocity (m/s)
    """
    return pitch * frequency * slip


# ═══════════════════════════════════════════════════
# FORCE 3: Magnetic Gradient Pinning Force
# ═══════════════════════════════════════════════════
def magnetic_gradient_force(mag_moment, grad_B):
    """
    Force on a magnetic dipole in a field gradient.

    F = m · ∇B

    Ref: Nelson et al. 2010, Ann. Rev. Biomed. Eng. 12:55-85
    - mag_moment: magnetic moment (A·m²), typical ~1.19e-11
    - grad_B: field gradient (T/m), typical ~8.875
    Returns: force (N), positive = toward wall
    """
    return mag_moment * grad_B


# ═══════════════════════════════════════════════════
# FORCE 4: Stokes Drag
# ═══════════════════════════════════════════════════
def stokes_drag(velocity, radius, viscosity):
    """
    Viscous drag on a sphere at low Reynolds number.

    F_drag = 6π·η·r·v

    Ref: Goldman et al. 1967, Chem. Eng. Sci. 22:637-651
    - velocity: relative velocity (m/s)
    - radius: effective hydrodynamic radius (m), typical 1.5e-6
    - viscosity: dynamic viscosity (Pa·s), typical 3.5e-3
    Returns: drag force (N)
    """
    return 6.0 * math.pi * viscosity * radius * velocity


# ═══════════════════════════════════════════════════
# FORCE 5: Casson Viscosity Model
# ═══════════════════════════════════════════════════
def casson_viscosity(shear_rate, tau_y=4e-3, eta_inf=3.0e-3):
    """
    Apparent viscosity of blood using the Casson model.

    √τ = √τ_y + √(η_∞ · γ̇)
    η_apparent = τ / γ̇ = (√τ_y + √(η_∞ · γ̇))² / γ̇

    Ref: Pries et al. 1992, Circ. Res. 75:904-915
    - shear_rate: γ̇ (1/s), typical 100-1000 in arterioles
    - tau_y: yield stress (Pa), 4e-3 (Casson parameter, NOT whole blood yield)
    - eta_inf: high-shear viscosity (Pa·s), 3.0e-3
    Returns: apparent viscosity (Pa·s)

    Note: tau_y=4mPa is the Casson model parameter for blood in
    microvasculature (Pries 1992), NOT the bulk yield stress of
    whole blood (~14mPa). This distinction matters.
    """
    if shear_rate < 1e-6:
        return eta_inf * 100.0  # cap at very low shear
    sqrt_tau = math.sqrt(tau_y) + math.sqrt(eta_inf * shear_rate)
    return (sqrt_tau ** 2) / shear_rate


# ═══════════════════════════════════════════════════
# FORCE 6: Hertzian Contact Stress
# ═══════════════════════════════════════════════════
def hertzian_contact_stress(E_bot, E_cell, R_bot, R_cell, overlap):
    """
    Contact stress between bot and cell using Hertz theory.

    F = (4/3)·E*·√R*·δ^(3/2)
    σ_max = (6·F·E*²)/(π³·R*²))^(1/3)

    Simplified: σ ≈ E* · √(δ / R*)

    Ref: Kim et al. 2007, J. Biomech. 40:S364
         Johnson 1985, Contact Mechanics, Cambridge UP
    - E_bot: bot surface Young's modulus (Pa), DLC ~170e9
    - E_cell: cell Young's modulus (Pa), cancer ~500, healthy ~5000
    - R_bot: bot radius (m), 1.5e-6
    - R_cell: cell radius (m), ~7.5e-6
    - overlap: contact overlap (m)
    Returns: contact stress (Pa)
    """
    if overlap <= 0:
        return 0.0
    # Effective modulus: 1/E* = (1-v1²)/E1 + (1-v2²)/E2
    # Assume v=0.3 for DLC, v=0.5 for cell (incompressible)
    nu_bot, nu_cell = 0.3, 0.5
    E_star = 1.0 / ((1 - nu_bot**2) / E_bot + (1 - nu_cell**2) / E_cell)
    # Effective radius: 1/R* = 1/R1 + 1/R2
    R_star = 1.0 / (1.0/R_bot + 1.0/R_cell)
    # Hertz: sigma ~ E* * sqrt(overlap / R*)
    return E_star * math.sqrt(overlap / R_star)


# ═══════════════════════════════════════════════════
# FORCE 7: DLC Stress Amplification
# ═══════════════════════════════════════════════════
def dlc_amplified_stress(base_stress, amplification=7.5):
    """
    Nano-asperity stress concentration from DLC coating.

    σ_effective = σ_hertz × amplification_factor

    Ref: Persson 2023, Tribology Letters 71:99
    - base_stress: Hertzian contact stress (Pa)
    - amplification: stress concentration factor, 7.5× (midpoint of 5-10× range)
    Returns: effective stress at nano-asperity tips (Pa)

    Note: 7.5× is the midpoint estimate. Published range is 5-10×.
    The 100nm DLC asperity geometry is speculative but bounded.
    """
    return base_stress * amplification
