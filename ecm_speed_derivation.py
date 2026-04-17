#!/usr/bin/env python3
"""
Derivation of ECM traversal speed using Brinkman hydrodynamics and Ogston steric hindrance.
Task 3 implementation.
"""
import math

# Exact physics geometry from constants.py
BOT_LENGTH = 20e-6      # m
BOT_R = 1.5e-6          # m
BOT_PITCH = 5e-6        # m
WIRE_R = 0.5e-6         # m
B_FIELD = 5e-3          # T
FREQ = 25.0             # Hz
OMEGA = 2 * math.pi * FREQ
ETA_BLOOD = 3.5e-3      # Pa*s
M_SAT = 8e5             # A/m
NI_THICKNESS = 300e-9   # m
FILL_FRACTION = 0.30

# ECM Parameters (sarcoma specific, verified from literature)
# Published sarcoma ECM pore radius is typically 1.0 - 3.0 um. Central estimate: 2.0 um.
# Collagen fibril radius AFM measurements: 25 - 50 nm. Central estimate: 35 nm.
# Sarcoma collagen volume fraction: 0.05 - 0.15. Central estimate: 0.10.
R_FIBER = 35e-9         # m
PHI = 0.10              # volume fraction
R_PORE = 2.0e-6         # m (reference only, Ogston uses phi and R_FIBER directly)

def main():
    # 1. Magnetic torque
    v_mag = math.pi * (BOT_R**2 - (BOT_R - NI_THICKNESS) ** 2) * BOT_LENGTH * FILL_FRACTION
    mag_mom = M_SAT * v_mag
    tau_mag = mag_mom * B_FIELD

    # 2. Base blood RFT parameters
    alpha = math.atan(BOT_PITCH / (2 * math.pi * BOT_R))
    log_term_pitch = math.log(2 * BOT_PITCH / WIRE_R)
    
    c_t_blood = 2 * math.pi * ETA_BLOOD / (log_term_pitch - 0.5)
    c_n_blood = 4 * math.pi * ETA_BLOOD / (log_term_pitch + 0.5)
    a_rft_blood = c_t_blood * math.cos(alpha)**2 + c_n_blood * math.sin(alpha)**2
    b_rft_blood = BOT_R * math.sin(alpha) * math.cos(alpha) * (c_n_blood - c_t_blood)
    
    v_free_blood = (b_rft_blood / a_rft_blood) * OMEGA

    # 3. Permeability from Jackson-James (1986)
    # kappa = (r_fiber^2 / (4*phi)) * (-ln(phi) - 0.931)
    kappa = (R_FIBER**2 / (4 * PHI)) * (-math.log(PHI) - 0.931)

    # 4. Brinkman Effective Viscosity
    # eta_eff = eta_blood * (1 + R_bot^2 / (3*kappa))
    eta_eff = ETA_BLOOD * (1 + BOT_R**2 / (3 * kappa))

    # 5. Fiber Number Density (Length per unit volume)
    # phi = rho_fiber * pi * r_fiber^2  => rho_fiber = phi / (pi * r_fiber^2)
    rho_fiber = PHI / (math.pi * R_FIBER**2)

    # 6. Ogston Steric Hindrance
    # K_steric = exp(-pi * L_bot * (R_bot + R_fiber)^2 * rho_fiber)
    k_steric = math.exp(-math.pi * BOT_LENGTH * (BOT_R + R_FIBER)**2 * rho_fiber)

    # 7. Final ECM Speed
    # v_ECM = v_free_blood * (eta_blood/eta_eff) * K_steric
    v_ecm = v_free_blood * (ETA_BLOOD / eta_eff) * k_steric
    
    # 8. Step-out frequency check with eta_eff
    c_t_ecm = 2 * math.pi * eta_eff / (log_term_pitch - 0.5)
    c_n_ecm = 4 * math.pi * eta_eff / (log_term_pitch + 0.5)
    c_rot_helical = (c_n_ecm * math.sin(alpha)**2 + c_t_ecm * math.cos(alpha)**2) * BOT_R**2 * BOT_LENGTH
    f_step = tau_mag / (2 * math.pi * c_rot_helical)

    print("=== ECM Speed Derivation (Brinkman + Ogston) ===")
    print(f"R_FIBER: {R_FIBER*1e9:.1f} nm")
    print(f"PHI: {PHI:.2f}")
    print(f"Kappa: {kappa:.3e} m^2")
    print(f"eta_eff: {eta_eff:.3e} Pa*s (Multiplier: {eta_eff/ETA_BLOOD:.2f}x)")
    print(f"rho_fiber: {rho_fiber:.3e} m/m^3")
    print(f"K_steric: {k_steric:.4f}")
    print(f"v_free_blood: {v_free_blood*1e6:.2f} um/s")
    print(f"v_ECM: {v_ecm*1e6:.2f} um/s")
    print(f"v_ECM_m_s: {v_ecm:.3e}")
    print(f"f_step: {f_step:.1f} Hz (Required: > 25 Hz)")
    
    if v_ecm > 10e-6 or v_ecm < 0.5e-6:
        print("WARNING: Speed out of expected bounds (0.5 - 10 um/s).")
    else:
        print("SUCCESS: Speed is physically plausible.")

if __name__ == "__main__":
    main()
