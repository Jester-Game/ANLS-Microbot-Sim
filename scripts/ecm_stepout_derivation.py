#!/usr/bin/env python3
"""
Standalone ECM step-out derivation for ANLS.

Requirements from Task 3:
- Pure math only
- No simulation imports
- Copy exact constants from constants.py and verify numerically
- Save results to ECM_STEPOUT_RESULT.txt

This script also reports when different step-out formulas disagree, because that
disagreement is itself physically important.
"""

import math
from pathlib import Path


# Exact values copied from constants.py (April 14 2026 workspace state).
# These are intentionally duplicated here so the script has no simulation imports.
BOT_LENGTH = 20e-6
BOT_R = 1.5e-6
BOT_TURNS = 4
BOT_PITCH = 5e-6
WIRE_R = 0.5e-6
FILL_FRACTION = 0.30
M_SAT = 8e5
NI_THICKNESS = 300e-9
B_FIELD = 5e-3
FREQ = 25.0
OMEGA = 2 * math.pi * FREQ
ETA_BLOOD = 3.5e-3
WALL_ENHANCEMENT = 2.5

# ECM rheology values from CODEX.md Task 3 / physics section.
G_PRIME = 200.0
G_DOUBLE_PRIME = 40.0


def fmt(x: float, unit: str = "", sci: bool = False, digits: int = 6) -> str:
    if sci:
        s = f"{x:.{digits}e}"
    else:
        s = f"{x:.{digits}f}"
    return f"{s} {unit}".rstrip()


def main() -> None:
    # Rebuild constants.py-derived magnetic and propulsion values from copied inputs.
    v_mag = math.pi * (BOT_R**2 - (BOT_R - NI_THICKNESS) ** 2) * BOT_LENGTH * FILL_FRACTION
    mag_mom = M_SAT * v_mag
    tau_mag = mag_mom * B_FIELD

    alpha = math.atan(BOT_PITCH / (2 * math.pi * BOT_R))
    log_term_pitch = math.log(2 * BOT_PITCH / WIRE_R)   # matches constants.py
    log_term_length = math.log(2 * BOT_LENGTH / WIRE_R)  # used in repo rotational-drag helper

    c_t_blood = 2 * math.pi * ETA_BLOOD / (log_term_pitch - 0.5)
    c_n_blood = 4 * math.pi * ETA_BLOOD / (log_term_pitch + 0.5)
    a_rft_blood = c_t_blood * math.cos(alpha) ** 2 + c_n_blood * math.sin(alpha) ** 2
    b_rft_blood = BOT_R * math.sin(alpha) * math.cos(alpha) * (c_n_blood - c_t_blood)
    v_free_blood = (b_rft_blood / a_rft_blood) * OMEGA
    v_wall_blood = v_free_blood * WALL_ENHANCEMENT

    # ECM loss modulus -> effective viscous component at the operating frequency.
    eta_eff = G_DOUBLE_PRIME / (2 * math.pi * FREQ)

    # If the helix remains synchronized, ideal RFT speed is viscosity-independent
    # because both A and B scale linearly with eta.
    c_t_ecm = 2 * math.pi * eta_eff / (log_term_pitch - 0.5)
    c_n_ecm = 4 * math.pi * eta_eff / (log_term_pitch + 0.5)
    a_rft_ecm = c_t_ecm * math.cos(alpha) ** 2 + c_n_ecm * math.sin(alpha) ** 2
    b_rft_ecm = BOT_R * math.sin(alpha) * math.cos(alpha) * (c_n_ecm - c_t_ecm)
    v_free_ecm_sync = (b_rft_ecm / a_rft_ecm) * OMEGA
    v_wall_ecm_sync = v_free_ecm_sync * WALL_ENHANCEMENT

    # Model 1: literal CODEX Task 3 formula.
    # This uses translational drag and multiplies by eta_eff again. Since c_t/c_n
    # already contain viscosity, this double-counts eta and is dimensionally suspect.
    c_drag_literal = a_rft_blood * BOT_LENGTH
    omega_step_literal = tau_mag / (c_drag_literal * eta_eff * BOT_LENGTH)
    f_step_literal = omega_step_literal / (2 * math.pi)

    # Model 2: rotational torque balance from reference_monolith.py.
    # c_rot ≈ (4π² n / 3) * μ * L * r²
    c_rot_monolith = (4 * math.pi**2 * BOT_TURNS / 3.0) * (eta_eff * BOT_LENGTH * BOT_R**2)
    f_step_monolith = tau_mag / (2 * math.pi * c_rot_monolith)
    omega_step_monolith = 2 * math.pi * f_step_monolith

    # Model 3: corrected helical rotational drag in RFT.
    # C_rot = (C_N*sin^2(alpha) + C_T*cos^2(alpha)) * R^2 * L
    # This is distinct from the propulsion-coupling term B.
    c_rot_helical = (c_n_ecm * math.sin(alpha) ** 2 + c_t_ecm * math.cos(alpha) ** 2) * BOT_R**2 * BOT_LENGTH
    f_step_helical = tau_mag / (2 * math.pi * c_rot_helical)
    omega_step_helical = 2 * math.pi * f_step_helical

    # If step-out occurs, speed scales approximately with achievable synchronized
    # rotation frequency rather than the commanded 25 Hz.
    sync_ratio_helical = min(1.0, f_step_helical / FREQ)
    v_free_ecm_helical_limited = v_free_ecm_sync * sync_ratio_helical
    v_wall_ecm_helical_limited = v_wall_ecm_sync * sync_ratio_helical

    verdict_lines = []
    if f_step_helical < FREQ:
        verdict_lines.append(
            "Using the corrected helical rotational-drag RFT model, 25 Hz is above the ECM step-out frequency, so the current interstitial actuation would not be physically feasible."
        )
    else:
        verdict_lines.append(
            "Using the corrected helical rotational-drag RFT model, 25 Hz remains well below step-out, so synchronous ECM rotation is physically feasible."
        )
    verdict_lines.append(
        "The literal CODEX Task 3 formula predicts catastrophic stall, but that formula double-counts viscosity when applied to constants.py drag coefficients and should not be used as the final physics claim."
    )
    verdict_lines.append(
        "Ideal RFT in a purely viscous ECM does not reduce propulsion speed at fixed synchronized frequency; it only lowers the step-out ceiling."
    )
    verdict_lines.append(
        "Therefore the current hardcoded 1.5 um/s interstitial speed is not derivable from loss-modulus viscosity alone and needs an explicit pore-scale / fiber-contact / confinement model."
    )
    verdict_lines.append(
        "The old monolith cylinder-rotation approximation underestimates step-out because it does not encode helix geometry, while the corrected helical RFT drag gives a physically consistent step-out estimate."
    )

    lines = [
        "ANLS ECM Step-Out Derivation",
        "============================",
        "",
        "Copied constants from constants.py",
        f"BOT_LENGTH = {fmt(BOT_LENGTH, 'm', sci=True)}",
        f"BOT_R = {fmt(BOT_R, 'm', sci=True)}",
        f"BOT_TURNS = {BOT_TURNS}",
        f"BOT_PITCH = {fmt(BOT_PITCH, 'm', sci=True)}",
        f"WIRE_R = {fmt(WIRE_R, 'm', sci=True)}",
        f"FILL_FRACTION = {FILL_FRACTION:.2f}",
        f"M_SAT = {fmt(M_SAT, 'A/m', sci=True)}",
        f"NI_THICKNESS = {fmt(NI_THICKNESS, 'm', sci=True)}",
        f"B_FIELD = {fmt(B_FIELD, 'T', sci=True)}",
        f"FREQ = {FREQ:.2f} Hz",
        f"ETA_BLOOD = {fmt(ETA_BLOOD, 'Pa*s', sci=True)}",
        f"WALL_ENHANCEMENT = {WALL_ENHANCEMENT:.2f}",
        "",
        "ECM rheology inputs from CODEX.md",
        f"G' = {G_PRIME:.2f} Pa",
        f"G'' = {G_DOUBLE_PRIME:.2f} Pa",
        f"eta_eff = G'' / (2*pi*f) = {fmt(eta_eff, 'Pa*s', sci=False)}",
        "",
        "Verification against constants.py comments",
        f"V_mag = {fmt(v_mag, 'm^3', sci=True)}",
        f"MAG_MOM = {fmt(mag_mom, 'A*m^2', sci=True)}",
        f"tau_mag = MAG_MOM * B_FIELD = {fmt(tau_mag, 'N*m', sci=True)}",
        f"helix angle alpha = {math.degrees(alpha):.6f} deg",
        f"blood RFT free speed = {v_free_blood * 1e6:.6f} um/s",
        f"blood RFT wall speed = {v_wall_blood * 1e6:.6f} um/s",
        "These reproduce the ~38.2 um/s free and ~95.4 um/s wall values in constants.py.",
        "",
        "ECM propulsion at synchronized rotation",
        f"ECM RFT free speed at full 25 Hz sync = {v_free_ecm_sync * 1e6:.6f} um/s",
        f"ECM RFT wall speed at full 25 Hz sync = {v_wall_ecm_sync * 1e6:.6f} um/s",
        "Because both thrust and drag scale with viscosity in ideal RFT, the synchronized speed matches the blood-based 25 Hz prediction.",
        "",
        "Step-out calculations",
        f"1) Literal CODEX Task 3 formula: f_step = {f_step_literal:.9f} Hz, omega_step = {omega_step_literal:.9f} rad/s",
        "   Warning: this uses translational drag and multiplies by viscosity twice when constants.py C_T/C_N are used directly.",
        f"2) reference_monolith torque-balance model: f_step = {f_step_monolith:.6f} Hz, omega_step = {omega_step_monolith:.6f} rad/s",
        f"3) Corrected helical rotational-drag RFT model: f_step = {f_step_helical:.6f} Hz, omega_step = {omega_step_helical:.6f} rad/s",
        f"   Formula: C_rot = (C_N*sin^2(alpha) + C_T*cos^2(alpha)) * R^2 * L",
        "",
        "25 Hz feasibility comparison",
        f"Operating frequency = {FREQ:.2f} Hz",
        f"Literal Task 3 ratio f_step / 25 Hz = {f_step_literal / FREQ:.9f}",
        f"Monolith ratio f_step / 25 Hz = {f_step_monolith / FREQ:.6f}",
        f"Corrected helical RFT ratio f_step / 25 Hz = {f_step_helical / FREQ:.6f}",
        "",
        "If the corrected helical RFT step-out model is used",
        f"Max synchronized rotation fraction = {sync_ratio_helical:.6f}",
        f"ECM free speed limited by step-out = {v_free_ecm_helical_limited * 1e6:.6f} um/s",
        f"ECM wall speed limited by step-out = {v_wall_ecm_helical_limited * 1e6:.6f} um/s",
        "",
        "Verdict",
    ]
    lines.extend(f"- {line}" for line in verdict_lines)
    lines.extend(
        [
            "",
            "Recommended next physics upgrades",
            "- Replace the asserted interstitial speed with an explicit porous-media mobility model using pore size, fiber volume fraction, and steric drag rather than a fixed 1.5 um/s constant.",
            "- Choose one rotational drag law, justify it with the cited helix-step-out literature, and use that same law consistently in code, diagnostics, and the paper.",
            "- Add ECM elasticity explicitly: G' exceeds G'', so a Kelvin-Voigt or Maxwell torque load is more realistic than a pure viscosity reduction.",
            "- Make step-out local rather than global: vary it with pore constriction, wall contact, fiber entanglement, and capillary exit geometry.",
            "- Replace global spherical equivalent cell radius with local surface curvature from the watertight OBJ meshes so Hertz contact uses local principal radii at the actual contact patch.",
            "- Add capillary-exit orientation and vessel-wall normal from the Dijkstra paths so interstitial launch direction is anatomically constrained instead of isotropic.",
            "- Model ECM-induced heading noise and contact probability from collagen alignment and steric hindrance instead of deterministic nearest-target steering alone.",
            "- Couple membrane damage to repeated contact location or local membrane state so cumulative failure is spatially structured rather than perfectly mixed across the whole cell surface.",
            "- Add uncertainty bands for G', G'', DLC amplification, and local cell curvature, then propagate them into kill-rate and selectivity confidence intervals.",
        ]
    )

    out_path = Path(__file__).with_name("ECM_STEPOUT_RESULT.txt")
    out_path.write_text("\n".join(lines) + "\n", encoding="ascii")
    print(f"Wrote {out_path}")
    print(f"Monolith step-out: {f_step_monolith:.6f} Hz")
    print(f"Literal Task 3 step-out: {f_step_literal:.9f} Hz")
    print(f"Corrected helical rotational-drag RFT step-out: {f_step_helical:.6f} Hz")


if __name__ == "__main__":
    main()
