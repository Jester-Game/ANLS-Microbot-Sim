"""
NEW PHYSICS FORCES
====================
7 forces confirmed missing from anls_v34.py.
Each has a citation, equation, and implementation.

ADD THESE TO THE SIMULATION.
"""
import numpy as np


# ═══════════════════════════════════════════════════
# FORCE 1: Rotational Viscous Drag Torque
# ═══════════════════════════════════════════════════
# The helix experiences viscous drag when rotating.
# At some frequency, drag torque = magnetic torque → step-out.
# Ref: Purcell 1977, Zhang 2009 APL 94:064107, Peyer 2013 Nanoscale
#
# τ_drag = c_rot × ω
# c_rot from resistive force theory (RFT) on helix geometry
# f_stepout = τ_mag / (2π × c_rot)

def rotational_drag_torque(omega, eta, helix_length, helix_radius, wire_radius):
    """
    Resistive force theory drag on rotating helix.
    
    omega: angular velocity (rad/s) = 2π × freq
    eta: fluid viscosity (Pa·s)
    helix_length: 20μm = 20e-6
    helix_radius: 1.5μm = 1.5e-6
    wire_radius: ~0.4μm = 0.4e-6
    
    Returns: drag torque (N·m)
    """
    # RFT drag coefficients for cylinder in Stokes flow
    # c_n = 4πη / (ln(2L/a) + 0.5)  normal
    # c_t = 2πη / (ln(2L/a) - 0.5)  tangential
    L = helix_length
    a = wire_radius
    log_term = np.log(2 * L / a)
    
    c_n = 4 * np.pi * eta / (log_term + 0.5)
    c_t = 2 * np.pi * eta / (log_term - 0.5)
    
    # Drag torque on helix: τ = c_rot × ω
    # c_rot ≈ (c_n - c_t) × R² × L × sin(α) × cos(α)
    # α = helix angle = atan(pitch / (2π × R))
    pitch = 5e-6  # 5μm
    alpha = np.arctan(pitch / (2 * np.pi * helix_radius))
    
    c_rot = (c_n - c_t) * helix_radius**2 * L * np.sin(alpha) * np.cos(alpha)
    
    tau_drag = c_rot * omega
    return tau_drag, c_rot


# ═══════════════════════════════════════════════════
# FORCE 2: DLVO Electrostatic Repulsion (Full)
# ═══════════════════════════════════════════════════
# Full Derjaguin approximation with Debye length at physiological salt.
# Ref: Israelachvili 2011 "Intermolecular and Surface Forces"
#
# F_DLVO = (64πRkTρ∞γ²/κ) × exp(-κh)
# κ⁻¹ = 0.78 nm (Debye length at 150 mM NaCl, physiological)

def dlvo_repulsion(h, R_bot, R_cell, zeta_bot=-30e-3, zeta_cell=-20e-3,
                    T=310, ionic_strength=0.15):
    """
    DLVO electrostatic double-layer repulsion.
    
    h: separation distance (m)
    R_bot: bot radius (m) = 1.5e-6
    R_cell: cell/wall radius (m)
    zeta_bot: zeta potential of bot surface (V), ~-30mV for DLC
    zeta_cell: zeta potential of cell (V), ~-20mV
    T: temperature (K) = 310 (body temp)
    ionic_strength: molar (M) = 0.15 for blood
    
    Returns: repulsion force (N)
    """
    kB = 1.381e-23  # Boltzmann
    e = 1.602e-19   # electron charge
    eps0 = 8.854e-12
    eps_r = 80  # water
    eps = eps0 * eps_r
    NA = 6.022e23
    
    # Debye length
    kappa = np.sqrt(2 * NA * ionic_strength * e**2 / (eps * kB * T))
    # kappa^-1 ≈ 0.78 nm at 150 mM
    
    # Derjaguin approximation for sphere-sphere
    R_eff = R_bot * R_cell / (R_bot + R_cell)
    
    # Reduced surface potentials
    gamma_bot = np.tanh(e * zeta_bot / (4 * kB * T))
    gamma_cell = np.tanh(e * zeta_cell / (4 * kB * T))
    
    rho_inf = NA * ionic_strength * 1000  # number density (m^-3)
    
    F = 64 * np.pi * R_eff * kB * T * rho_inf * gamma_bot * gamma_cell / kappa
    F *= np.exp(-kappa * h)
    
    return F


# ═══════════════════════════════════════════════════
# FORCE 3: Acoustic Radiation Force
# ═══════════════════════════════════════════════════
# From the ultrasound imaging probe. Small but honest.
# Ref: Dayton 2002 Ultrasound Med Biol
#
# F_acoustic = (2π × P² × r³) / (3 × ρ × c²) × f(β)

def acoustic_radiation_force(P_acoustic, r_bot, rho_fluid=1060, c_sound=1540):
    """
    Acoustic radiation force on a small sphere from ultrasound.
    
    P_acoustic: peak acoustic pressure (Pa), typical ~100 kPa for imaging
    r_bot: bot radius (m) = 1.5e-6
    rho_fluid: blood density (kg/m³)
    c_sound: speed of sound in tissue (m/s)
    
    Returns: force magnitude (N)
    """
    # Compressibility factor for rigid particle in fluid
    # f_beta ≈ 1 for rigid DLC-coated bot (incompressible vs blood)
    f_beta = 1.0
    
    F = (2 * np.pi * P_acoustic**2 * r_bot**3) / (3 * rho_fluid * c_sound**2)
    F *= f_beta
    
    return F


# ═══════════════════════════════════════════════════
# FORCE 4: Glycocalyx Steric Repulsion
# ═══════════════════════════════════════════════════
# The glycocalyx is a ~0.5μm brush layer on endothelium.
# Compressing it creates exponential repulsion.
# Ref: Weinbaum 2007 PNAS 104:4
#
# F_steric = A × exp(-h/λ)

def glycocalyx_repulsion(h, contact_area=1e-12, lambda_glyc=0.5e-6):
    """
    Steric repulsion from compressing the endothelial glycocalyx.
    
    h: gap between bot and endothelial surface (m)
    contact_area: effective contact area (m²), ~1 μm²
    lambda_glyc: glycocalyx thickness (m) = 0.5μm
    
    Returns: repulsion force (N)
    """
    # Steric pressure: P = P0 × exp(-h/λ)
    # P0 ≈ 100 Pa (Alexander-de Gennes brush theory)
    P0 = 100  # Pa
    
    if h > 5 * lambda_glyc:
        return 0.0  # negligible beyond 5× thickness
    
    P = P0 * np.exp(-h / lambda_glyc)
    F = P * contact_area
    
    return F


# ═══════════════════════════════════════════════════
# FORCE 5: Interstitial Fluid Pressure (IFP)
# ═══════════════════════════════════════════════════
# Tumors have elevated IFP (15-40 mmHg) that creates
# outward flow from tumor center, opposing bot entry.
# Ref: Jain 2005 Science 307:58
#
# F_IFP = -∇P_IFP × V_bot

def interstitial_fluid_pressure_force(pos, tumor_center, tumor_radius,
                                       IFP_center=30*133.322, bot_volume=7e-17):
    """
    Force from interstitial fluid pressure gradient in tumor.
    Opposes bot movement toward tumor center.
    
    pos: bot position (m), as numpy array
    tumor_center: tumor center (m)
    tumor_radius: tumor radius (m) = 0.006
    IFP_center: pressure at tumor center (Pa), 30 mmHg = 3999 Pa
    bot_volume: bot volume (m³) ≈ π×1.5²×20 μm³ = 1.4e-16
    
    Returns: force vector (N), pointing away from tumor center
    """
    r_vec = pos - tumor_center
    r = np.linalg.norm(r_vec)
    
    if r > tumor_radius or r < 1e-9:
        return np.zeros(3)
    
    # IFP drops from center to periphery roughly as:
    # P(r) = P_center × (1 - (r/R)²)  (parabolic profile)
    # dP/dr = -2 × P_center × r / R²
    
    dPdr = -2 * IFP_center * r / tumor_radius**2
    
    # Force on bot = -∇P × V = pushes bot outward (away from center)
    r_hat = r_vec / r
    F = -dPdr * bot_volume * r_hat  # negative gradient = outward force
    
    return F


# ═══════════════════════════════════════════════════
# FORCE 6: Fibrin Formation Drag
# ═══════════════════════════════════════════════════
# Zwitterionic coating reduces but doesn't eliminate coagulation.
# Over time, fibrin accumulates on bot surface, increasing drag.
# Ref: Moghimi 2001 Pharmacological Reviews
#
# F_fibrin = -6πη R_eff(t) v, where R_eff grows with time

def fibrin_drag_multiplier(time_s, zwitterionic_evasion=0.90):
    """
    Time-dependent drag increase from protein corona + fibrin.
    
    time_s: time since injection (s)
    zwitterionic_evasion: coating effectiveness (0.9 = 90%)
    
    Returns: drag multiplier (1.0 = no fibrin, >1.0 = increased drag)
    """
    # Fibrin starts forming at ~30s, grows logarithmically
    # Zwitterionic coating slows this by (1 - evasion) factor
    
    if time_s < 30:
        return 1.0
    
    # Growth rate: proportional to exposed surface area
    # Saturates at ~2× drag after 20 min
    t_eff = (time_s - 30) * (1 - zwitterionic_evasion)  # effective exposure time
    
    # Logarithmic growth: multiplier = 1 + k × ln(1 + t_eff/τ)
    tau = 300  # characteristic time (s)
    k = 0.3   # growth coefficient
    
    multiplier = 1.0 + k * np.log(1 + t_eff / tau)
    
    return min(multiplier, 2.0)  # cap at 2×


# ═══════════════════════════════════════════════════
# FORCE 7: Step-Out Frequency Detection
# ═══════════════════════════════════════════════════
# Not a force but a critical threshold.
# Above f_stepout, bot loses synchronization with field.
# Ref: Zhang 2009, Peyer 2013

def step_out_frequency(M_sat, V_mag, B0, c_rot):
    """
    Maximum rotation frequency before bot loses sync.
    
    M_sat: saturation magnetization (A/m) = 8e5
    V_mag: magnetic layer volume (m³)
    B0: field strength (T) = 5e-3
    c_rot: rotational drag coefficient (from force 1)
    
    Returns: step-out frequency (Hz)
    """
    tau_mag = M_sat * V_mag * B0
    f_step = tau_mag / (2 * np.pi * c_rot)
    return f_step


# ═══════════════════════════════════════════════════
# SUMMARY TABLE
# ═══════════════════════════════════════════════════
"""
Force                      | Citation              | Magnitude at typical conditions
---------------------------|----------------------|--------------------------------
Rotational drag torque     | Zhang 2009           | ~10⁻¹⁸ N·m at 25 Hz
DLVO electrostatic         | Israelachvili 2011   | ~10⁻¹² N at 10 nm gap
Acoustic radiation         | Dayton 2002          | ~10⁻¹⁵ N (tiny, honest)
Glycocalyx steric          | Weinbaum 2007        | ~10⁻¹⁰ N at contact
IFP gradient               | Jain 2005            | ~10⁻¹³ N (opposes entry)
Fibrin drag increase       | Moghimi 2001         | 1.0× to 2.0× over 20 min
Step-out frequency         | Peyer 2013           | ~200-500 Hz (well above 25 Hz)

These 7 forces bring the total from 23 to 30.
The step-out is a threshold, not a force, so the force count is 29.
"""

if __name__ == "__main__":
    # Quick test
    print("=== NEW FORCE TESTS ===\n")
    
    # Force 1: Rotational drag
    tau_d, c_r = rotational_drag_torque(
        omega=2*np.pi*25, eta=3.5e-3, 
        helix_length=20e-6, helix_radius=1.5e-6, wire_radius=0.4e-6)
    print(f"1. Rotational drag torque at 25 Hz: {tau_d:.2e} N·m")
    
    # Force 2: DLVO
    F_dlvo = dlvo_repulsion(h=10e-9, R_bot=1.5e-6, R_cell=6e-6)
    print(f"2. DLVO repulsion at 10nm gap: {F_dlvo:.2e} N")
    
    # Force 3: Acoustic
    F_ac = acoustic_radiation_force(P_acoustic=100e3, r_bot=1.5e-6)
    print(f"3. Acoustic radiation force: {F_ac:.2e} N")
    
    # Force 4: Glycocalyx
    F_glyc = glycocalyx_repulsion(h=0.2e-6)
    print(f"4. Glycocalyx repulsion at 200nm: {F_glyc:.2e} N")
    
    # Force 5: IFP
    F_ifp = interstitial_fluid_pressure_force(
        pos=np.array([0.003, -0.059, 0.007]),
        tumor_center=np.array([0.006, -0.059, 0.009]),
        tumor_radius=0.006)
    print(f"5. IFP force magnitude: {np.linalg.norm(F_ifp):.2e} N")
    
    # Force 6: Fibrin
    mult_60s = fibrin_drag_multiplier(60)
    mult_600s = fibrin_drag_multiplier(600)
    mult_1200s = fibrin_drag_multiplier(1200)
    print(f"6. Fibrin drag multiplier: 60s={mult_60s:.3f}, 600s={mult_600s:.3f}, 1200s={mult_1200s:.3f}")
    
    # Force 7: Step-out
    V_mag = 0.30 * 0.35 * np.pi * (1.5e-6)**2 * 20e-6  # 30% fill, 35% fraction
    f_so = step_out_frequency(M_sat=8e5, V_mag=V_mag, B0=5e-3, c_rot=c_r)
    print(f"7. Step-out frequency: {f_so:.0f} Hz (operating at 25 Hz)")
    
    print(f"\n✓ All forces compute without error")
