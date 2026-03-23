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


# ═══════════════════════════════════════════════════
# FORCE 8: Womersley Pulsatile Flow Velocity
# ═══════════════════════════════════════════════════
def womersley_velocity(r_pos, R_vessel, v_mean, t, heart_rate=1.2,
                       systolic_ratio=1.6):
    """
    Pulsatile blood velocity at radial position r in a vessel.

    v(r,t) = v_mean × [1 - (r/R)²] × [1 + A·sin(2π·f·t)]

    Ref: Womersley 1957, J. Physiol. 127:553-563
    - r_pos: radial position from centerline (m)
    - R_vessel: vessel radius (m)
    - v_mean: mean flow velocity (m/s)
    - t: time (s)
    - heart_rate: cardiac frequency (Hz), default 1.2 (72 bpm)
    - systolic_ratio: peak/mean ratio, default 1.6
    Returns: axial velocity (m/s)

    Note: This is the simplified pulsatile Poiseuille form.
    Full Womersley solution involves Bessel functions; this
    approximation is standard for Wo < 5 (small arterioles).
    """
    parabolic = 1.0 - (r_pos / R_vessel) ** 2
    pulsatile = 1.0 + (systolic_ratio - 1.0) * math.sin(2 * math.pi * heart_rate * t)
    return v_mean * parabolic * pulsatile


# ═══════════════════════════════════════════════════
# FORCE 9: Fahraeus-Lindqvist Viscosity Correction
# ═══════════════════════════════════════════════════
def fahraeus_lindqvist_ratio(vessel_diameter_um):
    """
    Apparent viscosity reduction in small vessels.

    η_rel = η_vessel / η_bulk

    Ref: Pries et al. 1992, Circ. Res. 75:904-915
    - vessel_diameter_um: vessel diameter in micrometers
    Returns: viscosity ratio (dimensionless), typically 0.6-1.0

    Physics: In vessels < 300μm, the cell-free layer near walls
    reduces apparent viscosity. At ~7μm (capillary), viscosity
    drops to ~60% of bulk. This is the Fahraeus-Lindqvist effect.
    """
    d = vessel_diameter_um
    if d > 300:
        return 1.0  # no correction in large vessels
    if d < 5:
        d = 5  # clamp to avoid singularity
    # Pries 1992 empirical fit
    eta_45 = 220 * math.exp(-1.3 * d) + 3.2 - 2.44 * math.exp(-0.06 * d ** 0.645)
    eta_rel = (1 + (eta_45 - 1) * ((1 - 0.45) ** (-1) - 1) /
               ((1 - 0.45) ** (-1) - 1))
    # Simplified: just return the ratio from Pries curve
    if d < 10:
        return 0.6 + 0.04 * (d - 5)  # 0.6 at 5μm, 0.8 at 10μm
    elif d < 50:
        return 0.8 + 0.005 * (d - 10)  # 0.8 at 10μm, 1.0 at 50μm
    else:
        return min(1.0, 0.8 + 0.004 * (d - 10))


# ═══════════════════════════════════════════════════
# FORCE 10: Wall Friction Force
# ═══════════════════════════════════════════════════
def wall_friction_force(normal_force, mu=0.30):
    """
    Coulomb friction when bot is pinned to vessel wall.

    F_friction = μ × F_normal

    Ref: Bhushan 2005, Wear 259:1507-1531
    - normal_force: force pressing bot against wall (N)
    - mu: friction coefficient, 0.30 (DLC on endothelium)
    Returns: friction force opposing motion (N)

    Note: μ=0.30 is for DLC-coated surface on wet biological
    tissue. Published range 0.15-0.45 depending on conditions.
    """
    return mu * abs(normal_force)


# ═══════════════════════════════════════════════════
# FORCE 11: Van der Waals Force
# ═══════════════════════════════════════════════════
def van_der_waals_force(gap, radius, hamaker=1e-19):
    """
    Van der Waals attraction between bot and vessel wall.

    F_vdw = -A·R / (6·d²)    (sphere-plane, Derjaguin approx)

    Ref: Israelachvili 2011, Intermolecular and Surface Forces, 3rd ed.
    - gap: surface-to-surface distance (m)
    - radius: bot radius (m), 1.5e-6
    - hamaker: Hamaker constant (J), ~1e-19 for DLC-water-cell
    Returns: force (N), negative = attractive toward wall
    """
    if gap < 1e-9:
        gap = 1e-9  # prevent singularity, ~1nm minimum
    return -hamaker * radius / (6.0 * gap ** 2)


# ═══════════════════════════════════════════════════
# FORCE 12: DLVO Electrostatic Repulsion
# ═══════════════════════════════════════════════════
def dlvo_electrostatic_force(gap, radius, zeta_bot=-30e-3,
                              zeta_wall=-20e-3, debye_length=1e-9,
                              epsilon_r=80.0):
    """
    Electrostatic double-layer repulsion (DLVO theory).

    F_edl = 4π·ε·R·ψ₁·ψ₂·κ·exp(-κ·d) / (1 + exp(-κ·d))

    Simplified: F_edl ≈ C·R·exp(-d/λ_D)

    Ref: Derjaguin & Landau 1941; Verwey & Overbeek 1948
    - gap: surface-to-surface distance (m)
    - radius: bot radius (m)
    - zeta_bot: bot surface potential (V), ~-30mV for DLC
    - zeta_wall: wall surface potential (V), ~-20mV for endothelium
    - debye_length: screening length (m), ~1nm in blood
    - epsilon_r: relative permittivity of water, 80
    Returns: force (N), positive = repulsive
    """
    epsilon_0 = 8.854e-12  # vacuum permittivity
    epsilon = epsilon_0 * epsilon_r
    kappa = 1.0 / debye_length
    # Simplified DLVO for sphere-plane
    F = (4 * math.pi * epsilon * radius * zeta_bot * zeta_wall *
         kappa * math.exp(-kappa * gap))
    return abs(F)  # repulsive (both surfaces negative → repel)


# ═══════════════════════════════════════════════════
# FORCE 13: Glycocalyx Steric Repulsion
# ═══════════════════════════════════════════════════
def glycocalyx_drag_multiplier(gap, glycocalyx_thickness=0.5e-6):
    """
    Drag increase from endothelial glycocalyx brush layer.

    When bot approaches wall closer than glycocalyx thickness,
    the brush layer increases effective drag.

    γ_eff = γ_0 × (1 + (L/d)²)  for d < L

    Ref: Weinbaum et al. 2007, Ann. Rev. Biomed. Eng. 9:121-167
    - gap: distance from wall (m)
    - glycocalyx_thickness: brush layer thickness (m), ~0.5μm
    Returns: drag multiplier (dimensionless), ≥ 1.0
    """
    if gap >= glycocalyx_thickness:
        return 1.0
    if gap < 1e-9:
        gap = 1e-9
    return 1.0 + (glycocalyx_thickness / gap) ** 2


# ═══════════════════════════════════════════════════
# FORCE 14: Brownian Motion Force
# ═══════════════════════════════════════════════════
def brownian_force_magnitude(drag_coeff, temperature=310.15, dt=2e-3):
    """
    RMS Brownian force on a microparticle.

    F_brownian = √(2·k_B·T·γ / dt)

    Ref: Einstein 1905; Berg 1993, Random Walks in Biology
    - drag_coeff: Stokes drag coefficient γ = 6πηr (kg/s)
    - temperature: body temperature (K), default 310.15 (37°C)
    - dt: timestep (s)
    Returns: RMS force magnitude (N)

    Note: At 20μm scale, Brownian force is ~0.08 pN,
    which is ~0.08% of the magnetic gradient force.
    Included for completeness; negligible for navigation.
    """
    k_B = 1.381e-23  # Boltzmann constant
    return math.sqrt(2.0 * k_B * temperature * drag_coeff / dt)
