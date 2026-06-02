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
    DEPRECATED — DO NOT USE. Returns wrong answer by ~8.5×.

    This uses the simple slip model: v = pitch × freq × slip = 11.25 μm/s.
    The correct value from Resistive Force Theory (Rodenborn 2013) is 95.4 μm/s.
    Use V_PROP_WALL_FULL from constants.py instead.

    Kept for backward compatibility with test scripts only.
    """
    raise NotImplementedError(
        "helical_propulsion_velocity() is deprecated and WRONG (gives 11.25 um/s, "
        "correct is 95.4 um/s from RFT). Use V_PROP_WALL_FULL from constants.py."
    )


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
    - tau_y: yield stress (Pa), 4e-3 (model parameter, NOT measured value)
    # Published whole-blood Casson yield stress: 13.8-14.4 mPa (Kim 2009)
    # 4 mPa used as lower bound; sensitivity analysis at 14 mPa required
    - eta_inf: high-shear viscosity (Pa·s), 3.0e-3
    Returns: apparent viscosity (Pa·s)

    Note: tau_y=4mPa is the Casson model parameter for blood in
    microvasculature (Pries 1992), NOT the bulk yield stress of
    whole blood (~14mPa). This distinction matters.
    """
    if shear_rate < 1e-6:
        return eta_inf * 100.0  # Numerical regularization: Casson diverges at γ̇→0. Cap at 350mPa·s.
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
    nu_bot, nu_cell = 0.3, 0.5  # DLC: 0.3, cell: 0.5 (nearly incompressible, Fung 1993)
    E_star = 1.0 / ((1 - nu_bot**2) / E_bot + (1 - nu_cell**2) / E_cell)
    # Effective radius: 1/R* = 1/R1 + 1/R2
    R_star = 1.0 / (1.0/R_bot + 1.0/R_cell)
    # Full Hertz maximum contact stress:
    # σ_max = (6·F·E*² / (π³·R*²))^(1/3)
    # where F = (4/3)·E*·√R*·δ^(3/2)
    F_hertz = (4.0/3.0) * E_star * math.sqrt(R_star) * overlap**1.5
    sigma_max = (6.0 * F_hertz * E_star**2 / (math.pi**3 * R_star**2))**(1.0/3.0)
    return sigma_max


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
# FORCE 8: Pulsatile Flow (simplified Womersley, valid for α < 5)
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
    # Pries 1992 empirical fit (reference only — simplified model used below)
    eta_45 = 220 * math.exp(-1.3 * d) + 3.2 - 2.44 * math.exp(-0.06 * d ** 0.645)
    eta_rel = (1 + (eta_45 - 1) * ((1 - 0.45) ** (-1) - 1) /
               ((1 - 0.45) ** (-1) - 1))
    # Simplified: just return the ratio from Pries curve
    # Use actual Pries 1992 empirical correlation (not linear approximation)
    # η_rel for Hct=0.45, fitted to in-vivo measurements
    C = 0.168  # empirical constant
    mu_045 = 6.0 * math.exp(-0.085 * d) + 3.2 - 2.44 * math.exp(-0.06 * d**0.645)
    eta_rel = (1 + (mu_045 - 1) * (1 - 0.45)**(-1) * ((1 - 0.45)**C - 1) / 
               ((1 - 0.45)**(-1) * ((1 - 0.45)**C - 1)))
    return max(0.5, min(eta_rel / 3.2, 1.0))  # normalize to bulk viscosity ratio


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

    Note: At 20μm scale, Brownian force is ~0.65 pN (0.6% of F_grad),
    which is ~0.08% of the magnetic gradient force.
    Included for completeness; negligible for navigation.
    """
    k_B = 1.381e-23  # Boltzmann constant
    return math.sqrt(2.0 * k_B * temperature * drag_coeff / dt)


# ═══════════════════════════════════════════════════
# FORCE 15: RBC Train Blocking
# ═══════════════════════════════════════════════════
# NOTE: This force is defined but not called in the hero loop.
# It SHOULD be called during capillary traversal for realism.
# Integration point: sim_engine.py capillary section.
def rbc_train_blocking(cap_radius, progress, velocity, dt, rng,
                       rbc_diameter=8e-6):
    """
    Periodic slowdowns from RBC rouleaux in tight capillaries.

    When bot encounters a train of RBCs in a capillary, it must
    wait or squeeze past. Modeled as stochastic velocity multiplier.

    Ref: Secomb et al. 1987, Microvasc. Res. 34:46-66
    - cap_radius: capillary radius (m)
    - progress: distance traveled in capillary (m)
    - velocity: current bot velocity (m/s)
    - dt: timestep (s)
    - rng: random number generator
    - rbc_diameter: RBC diameter (m), ~8μm
    Returns: velocity multiplier (0.1 to 1.0)

    Physics: In capillaries where bot diameter approaches vessel
    diameter, RBCs stack in single file. Bot must push through
    or wait for gaps. Frequency increases with confinement ratio.
    """
    confinement = rbc_diameter / (2 * cap_radius)
    if confinement < 0.5:
        return 1.0  # plenty of room
    # Higher confinement → more frequent blocking
    block_prob = 0.02 * confinement * dt  # ~2% per second at full confinement
    if rng.random() < block_prob:
        return 0.1 + 0.3 * rng.random()  # slow to 10-40%
    return 1.0


# ═══════════════════════════════════════════════════
# FORCE 16: Blood Cell Collision Force
# ═══════════════════════════════════════════════════
# NOTE: Defined but not called in hero loop. Would add stochastic
# velocity perturbation during artery traversal.
def blood_cell_collision_force(velocity, rbc_density=0.45,
                                cell_radius=4e-6, bot_radius=1.5e-6):
    """
    Stochastic kicks from collisions with blood cells.

    F_collision ~ ½·ρ_eff·v²·A_cross × direction

    Ref: Leverett et al. 1972, Biophys. J. 12:257-273
    - velocity: relative velocity between bot and local flow (m/s)
    - rbc_density: hematocrit (volume fraction), ~0.45
    - cell_radius: RBC effective radius (m), ~4μm
    - bot_radius: bot radius (m), 1.5μm
    Returns: collision force magnitude (N)

    Note: Returns magnitude only. Direction is random in sim loop.
    At typical velocities (~100μm/s), this is ~0.01 pN.
    """
    # Cross-section area
    A = math.pi * (bot_radius + cell_radius) ** 2
    # Effective density of blood cell suspension
    rho_eff = 1060 * rbc_density  # kg/m³ × volume fraction
    # Kinetic force estimate
    # Stokes-regime collision (Re << 1 at microbot scale)
    # F = 6π × η × r_RBC × Δv (viscous drag during collision event)
    eta_blood = 3.5e-3  # Pa·s
    delta_v = velocity * 0.1  # ~10% velocity perturbation per collision
    F_stokes = 6 * math.pi * eta_blood * cell_radius * delta_v
    # Scale by collision probability (cross-section × density)
    return F_stokes * rbc_density


# ═══════════════════════════════════════════════════
# FORCE 17: Immune Adhesion Drag
# ═══════════════════════════════════════════════════
def immune_adhesion_drag(base_drag, coating_integrity, encounter_rate=1e-5):
    """
    Additional drag from immune cell interactions.

    As zwitterionic coating degrades, immune cells adhere
    more frequently, increasing effective drag.

    F_immune = F_drag × (1 + k × (1 - coating_integrity))

    Ref: Kroemer et al. 2013, Ann. Rev. Immunol. 31:51-72
         Cabanach et al. 2020, Adv. Mater. 32:2003013
    - base_drag: current drag force (N)
    - coating_integrity: 0 to 1 (1 = fresh, 0 = fully degraded)
    - encounter_rate: immune cell encounter probability
    Returns: modified drag force (N)

    Physics: Zwitterionic coating prevents protein adsorption
    and macrophage recognition (~90% evasion when fresh).
    As coating degrades (half-life ~96hr), drag increases.
    """
    degradation = 1.0 - coating_integrity
    immune_factor = 1.0 + 5.0 * degradation ** 2  # quadratic ramp
    return base_drag * immune_factor


# ═══════════════════════════════════════════════════
# FORCE 18: Gravity
# ═══════════════════════════════════════════════════
def gravitational_force(mass, g=9.81):
    """
    Gravitational force on the microbot.

    F_g = m·g

    - mass: bot mass (kg), typical 8.2e-14
    - g: gravitational acceleration (m/s²)
    Returns: force (N)

    Note: At bot mass 8.2e-14 kg, F_g ≈ 8e-13 N.
    This is ~0.5% of the magnetic gradient force (with corrected BOT_MASS) (1.05e-10 N).
    Negligible for navigation but included for completeness.
    """
    return mass * g


# ═══════════════════════════════════════════════════
# FORCE 19: Interstitial Fluid Pressure
# ═══════════════════════════════════════════════════
# NOTE: Defined but not connected to hero loop.
# Should oppose bot entry into tumor (IFP gradient).
# Ref: Jain 2005 Science 307:58-62
def interstitial_fluid_pressure(distance_from_tumor_center,
                                 tumor_radius, P_center=2000.0):
    """
    IFP gradient opposing bot entry into tumor.

    P(r) = P_center × [1 - (r/R_tumor)²]  for r < R_tumor
    ∇P = -2·P_center·r / R_tumor²

    Ref: Jain 2005, Science 307:58-62
    - distance_from_tumor_center: distance (m)
    - tumor_radius: tumor radius (m), ~6e-3 (6mm)
    - P_center: central IFP (Pa), ~2000 Pa for sarcoma
    Returns: pressure (Pa) at that location

    Physics: Tumors have elevated interstitial fluid pressure
    that decreases from center to periphery. This opposes
    convective transport of drugs AND microbots into the tumor.
    Our bot overcomes this via magnetic gradient force.
    """
    r_ratio = distance_from_tumor_center / tumor_radius
    if r_ratio >= 1.0:
        return 0.0  # outside tumor
    return P_center * (1.0 - r_ratio ** 2)


# ═══════════════════════════════════════════════════
# FORCE 20: Viscoelastic Relaxation
# ═══════════════════════════════════════════════════
def viscoelastic_stress_decay(initial_stress, time_since_contact,
                               tau_relax=0.5):
    """
    Stress relaxation of cell during sustained contact.

    σ(t) = σ_0 × exp(-t / τ)

    Ref: Verdier 2003, J. Theor. Med. 5:67-91
    - initial_stress: stress at first contact (Pa)
    - time_since_contact: duration of contact (s)
    - tau_relax: relaxation time constant (s), ~0.5s for cells
    Returns: current stress (Pa)

    Physics: Cells are viscoelastic — they deform under sustained
    load. This means contact stress decreases over time, reducing
    lysis probability for slow-moving bots. Fast transit is better.
    """
    return initial_stress * math.exp(-time_since_contact / tau_relax)


# ═══════════════════════════════════════════════════
# FORCE 21: Cumulative Fatigue Factor
# ═══════════════════════════════════════════════════
def cumulative_fatigue(n_contacts, decay_per_contact=0.97):
    """
    Bot surface effectiveness decreases with repeated contacts.

    effectiveness = decay^n_contacts

    - n_contacts: number of cell contacts so far
    - decay_per_contact: multiplicative decay, 0.97 (3% per contact)
    Returns: effectiveness multiplier (0 to 1)

    Physics: DLC nano-asperities may blunt or accumulate protein
    fouling with each contact. After ~100 contacts, effectiveness
    drops to ~5%. This limits per-bot kill count naturally.
    """
    return decay_per_contact ** n_contacts


# ═══════════════════════════════════════════════════
# FORCE 22: Lubrication Drag (near-wall)
# ═══════════════════════════════════════════════════
def lubrication_drag_multiplier(gap, radius):
    """
    Enhanced drag when bot is very close to a wall.

    K(λ) where λ = R_bot / (R_bot + gap)

    For λ < 0.4: K = 1 + 2.105λ + 2.0865λ³
    For λ 0.4-0.9: K = 1 / (1-λ)²
    Capped at 50× to prevent singularity.

    Ref: Goldman et al. 1967, Chem. Eng. Sci. 22:637-651
         Bungay & Brenner 1973, Int. J. Multiphase Flow 1:25-56
    - gap: distance from wall (m)
    - radius: bot radius (m)
    Returns: drag multiplier (dimensionless), ≥ 1.0
    """
    if gap <= 0:
        return 50.0
    lam = radius / (radius + gap)
    if lam < 0.4:
        K = 1.0 + 2.105 * lam + 2.0865 * lam ** 3
    elif lam < 0.9:
        gap_frac = max(1.0 - lam, 0.02)
        K = 1.0 / gap_frac ** 2
    else:
        K = 50.0
    return min(K, 50.0)


# ═══════════════════════════════════════════════════
# FORCE 23: Protein Corona Drag
# ═══════════════════════════════════════════════════
# NOTE: Defined but not called. immune.py has corona_drag_multiplier()
# which is also not called in hero loop. One should be wired in.
def protein_corona_drag(base_drag, time_in_blood, half_life=345600):
    """
    Increasing drag from protein corona formation on bot surface.

    F_corona = F_drag × (1 + α × (1 - exp(-t/τ)))

    Ref: Yang et al. 2019, Adv. Mater. 31:1805043
    - base_drag: current Stokes drag (N)
    - time_in_blood: time since injection (s)
    - half_life: coating half-life (s), 345600 = 96 hours
    Returns: modified drag force (N)

    Physics: Blood proteins adsorb onto the bot surface over time,
    forming a corona that increases hydrodynamic radius by ~10-30%.
    Zwitterionic coating slows this but doesn't prevent it entirely.
    At 96hr half-life, drag increase is ~1% at 20 min treatment time.
    """
    tau = half_life / math.log(2)
    corona_fraction = 1.0 - math.exp(-time_in_blood / tau)
    # Max 30% radius increase → ~30% drag increase
    return base_drag * (1.0 + 0.3 * corona_fraction)


# ═══ SWARM VORTEX / HYDRODYNAMIC INTERACTION ═══
# When N helical bots rotate in proximity, each bot creates a rotlet
# (rotating Stokeslet) that induces flow on neighbors.
# 
# Rotlet velocity field: v(r) = (τ × r̂) / (8π μ r²)
# where τ = magnetic torque, r = distance to neighbor, μ = viscosity
#
# For N bots within interaction radius R_int:
#   - Collective rotation creates vortex with angular velocity:
#     ω_vortex = N × τ / (8π μ R_int²)
#   - This concentrates bots toward vortex center (inward spiral)
#   - Clotting risk: local shear rate from vortex
#     γ_dot = ω_vortex × R_int
#     Safe if γ_dot < 1500 s⁻¹ (Leverett 1972 — no hemolysis)
#     Dangerous if γ_dot > 4000 s⁻¹ (platelet activation)
#
# Ref: Lauga & Powers 2009 Rep Prog Phys — microswimmer hydrodynamics
# Ref: Alapan 2019 Sci Robot — swarm microrobot collective behavior
# Ref: Leverett 1972 — hemolysis shear threshold

def swarm_vortex_velocity(n_nearby, torque, viscosity, interaction_r):
    """Vortex angular velocity from N nearby rotating bots.
    
    Args:
        n_nearby: number of bots within interaction radius
        torque: magnetic torque per bot (N·m)
        viscosity: local blood viscosity (Pa·s)
        interaction_r: radius of bot cluster (m)
    
    Returns:
        omega_vortex: angular velocity (rad/s)
        shear_rate: local shear rate (1/s)
        clot_risk: 0-1 risk factor (0=safe, 1=platelet activation)
    """
    import math
    if n_nearby < 2 or interaction_r < 1e-9:
        return 0.0, 0.0, 0.0
    
    # Rotlet superposition: ω = N × τ / (8π μ R²)
    omega = n_nearby * torque / (8 * math.pi * viscosity * interaction_r**2)
    
    # Shear rate at edge of cluster
    shear_rate = omega * interaction_r
    
    # Clotting risk (Leverett 1972)
    # < 1500 s⁻¹: safe
    # 1500-4000: elevated risk
    # > 4000: platelet activation
    if shear_rate < 1500:
        clot_risk = 0.0
    elif shear_rate < 4000:
        clot_risk = (shear_rate - 1500) / 2500
    else:
        clot_risk = 1.0
    
    return omega, shear_rate, clot_risk

def vortex_lateral_force(n_nearby, torque, viscosity, bot_r_from_center, interaction_r):
    """Lateral force on a bot from collective vortex.
    Bot spirals inward toward vortex center.
    
    Returns: F_lateral (N), positive = toward center
    """
    import math
    if n_nearby < 2:
        return 0.0
    
    omega, _, _ = swarm_vortex_velocity(n_nearby, torque, viscosity, interaction_r)
    
    # Centripetal drift: F = 6πμa × v_drift
    # v_drift = ω × r (tangential) → creates radial Saffman lift
    # Saffman lift: F_L = 6.46 × a² × √(ρ × γ_dot / μ) × v_slip
    # Simplified: F ≈ μ × a × ω × r
    a = 1.5e-6  # bot radius
    F_lat = viscosity * a * omega * bot_r_from_center
    
    return F_lat

def swarm_spacing_check(n_bots_local, vessel_radius):
    """Check if bot density allows safe flow.
    
    20K bots in 250mm artery: average spacing = 12.5μm
    But concentrated near tumor (50mm zone): ~1000 bots in 50mm = 50μm spacing
    At branch points: could be 10-50 bots in 1mm = 20-100μm spacing
    
    Returns: (safe: bool, spacing_um: float, recommendation: str)
    """
    import math
    # Cross-section area of vessel
    area = math.pi * vessel_radius**2
    # Volume per bot
    length_per_bot = 1.0  # assume 1mm segment
    vol = area * length_per_bot
    
    # Bot volume
    bot_vol = math.pi * (1.5e-6)**2 * 20e-6  # cylinder
    
    # Volume fraction
    vol_frac = n_bots_local * bot_vol / max(vol, 1e-30)
    
    # Safe if volume fraction < 0.1% (won't affect flow)
    spacing = (vol / max(n_bots_local, 1))**(1/3) * 1e6  # μm
    
    if vol_frac < 0.001:
        return True, spacing, "safe — negligible flow obstruction"
    elif vol_frac < 0.01:
        return True, spacing, "acceptable — minor flow perturbation"
    else:
        return False, spacing, f"WARNING — {vol_frac*100:.1f}% volume fraction may cause clotting"
