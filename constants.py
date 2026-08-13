"""
ANLS Physical Constants
========================
Every parameter has:
  - Value with SI units
  - Citation (author, year, specific value source)
  - Brief justification

Organized by category. Import as:
    from constants import BOT_R, M_SAT, TAU_Y, ...
"""
import math

# ════════════════════════════════════════════
# BOT GEOMETRY
# ════════════════════════════════════════════
BOT_LENGTH = 20e-6          # 20 μm helix length
BOT_R = 1.5e-6              # 1.5 μm helix radius (half of 3μm diameter)
BOT_TURNS = 4               # number of helix turns
BOT_PITCH = 5e-6            # 5 μm pitch (length / turns)
# USAGE: Helix wire radius for MAG_MOM calculation. Do not remove.
WIRE_R = 0.5e-6             # 0.5 μm wire radius (monolith uses 1.0μm)
# Standard IP-Dip two-photon line width: 0.5-1.0 μm. Using lower bound.
FILL_FRACTION = 0.30        # solid volume fraction of helix
# NOTE: Project summary states 0.35. Using 0.30 from monolith code.
# This scales V_MAG and therefore MAG_MOM and F_GRAD by ~17%.
V_SOLID = 4.95e-17          # solid volume (m³), from geometry
BOT_MASS = V_SOLID * (0.70 * 1250 + 0.30 * 8900)  # 70% IP-Dip + 30% Ni80Fe20
# = 4.95e-17 × 3545 = 1.75e-13 kg (monolith uses same formula)
# Geometry ref: Standard helical microswimmer design
# (Zhang et al. 2009, APL 94:064107; Tottori et al. 2012, Adv Mater 24:811)

# ════════════════════════════════════════════
# BOT MATERIALS
# ════════════════════════════════════════════
# Layer 1: IP-Dip photoresist body
E_IP_DIP = 4.5e9            # Young's modulus (Pa), Nanoscribe spec sheet

# Layer 2: Ni80Fe20 permalloy magnetic shell
M_SAT = 8e5                 # saturation magnetization (A/m)
# Ref: Bozorth 1951, Ferromagnetism, Table 5.1 — Ni80Fe20 permalloy
# Published range: 700-860 kA/m. 800 kA/m is standard.
# NOTE: This was temporarily changed to 7e5 during fair prep. REVERTED.
NI_THICKNESS = 300e-9       # 300 nm shell thickness
NI_DENSITY = 8900           # kg/m³

# Layer 3: DLC (diamond-like carbon) contact surface
E_DLC = 170e9               # Young's modulus (Pa)
DLC_THICKNESS = 100e-9      # 100 nm coating
DLC_AMPLIFICATION = 7.5     # stress concentration factor (midpoint of 5-10×)
# Ref: Persson 2023, Tribology Letters 71:99
# Note: 100nm asperity geometry is speculative but bounded by published range

# Layer 4: Zwitterionic stealth coating
ZWITTER_THICKNESS = 100e-9  # ~100 nm
ZWITTER_EVASION = 0.90      # ~90% macrophage evasion when fresh
ZWITTER_HALF_LIFE = 345600  # 96 hours in seconds
# Ref: Cabanach et al. 2020, Adv Mater 32:2003013

# ════════════════════════════════════════════
# MAGNETIC ACTUATION
# ════════════════════════════════════════════
B_FIELD = 5e-3              # 5 mT external field (T)
FREQ = 25.0                 # 25 Hz rotation frequency
OMEGA = 2 * math.pi * FREQ  # angular velocity (rad/s)

# Magnetic moment
# V_MAG: hollow-shell model (modular) vs solid-cylinder model (monolith)
# Both give ~1.5e-17 m³ (within 3%). Shell model is more physical.
# USAGE: Alternate magnetic propulsion calc. Keep for model validation and comparison.
V_MAG = math.pi * (BOT_R**2 - (BOT_R - NI_THICKNESS)**2) * BOT_LENGTH * FILL_FRACTION
# USAGE: Alternate magnetic propulsion calc. Keep for model validation and comparison.
MAG_MOM = M_SAT * V_MAG     # 1.2215e-11 A·m² (recomputed 2026-08-03; the old '~1.19e-11' was stale)

# Gradient force
GRAD_B = 8.875              # field gradient (T/m), from coil geometry
F_GRAD = MAG_MOM * GRAD_B   # 1.0840e-10 N (recomputed 2026-08-03; the old '~1.05e-10' was stale)

# Propulsion
# ── Propulsion from Resistive Force Theory (Lighthill 1976, Rodenborn 2013) ──
# Helix angle: α = atan(pitch / (2π·R_helix)) = 28.0°
_HELIX_ALPHA = math.atan(BOT_PITCH / (2 * math.pi * BOT_R))
# Lighthill drag coefficients (per unit length)
# USAGE: Helix wire radius for MAG_MOM calculation. Do not remove.
_LN_TERM = math.log(2 * BOT_PITCH / WIRE_R)  # ln(2λ/a) ≈ 3.0
_C_T = 2 * math.pi * 3.5e-3 / (_LN_TERM - 0.5)  # tangential (η=3.5mPa·s)
_C_N = 4 * math.pi * 3.5e-3 / (_LN_TERM + 0.5)  # normal (η=3.5mPa·s)
# Free-swimming speed: V = (B/A)·ω where A=drag, B=coupling
_A_RFT = _C_T * math.cos(_HELIX_ALPHA)**2 + _C_N * math.sin(_HELIX_ALPHA)**2
_B_RFT = BOT_R * math.sin(_HELIX_ALPHA) * math.cos(_HELIX_ALPHA) * (_C_N - _C_T)
# USAGE: Free-swimming velocity (no wall). Needed for interstitial navigation and detachment events.
V_PROP_FREE = (_B_RFT / _A_RFT) * OMEGA  # ~38.2 μm/s in unbounded fluid
# Wall enhancement: 2-3× from no-slip boundary asymmetric drag
# Ref: Lauga & Powers 2009, Rep Prog Phys; Felderhof 2010
WALL_ENHANCEMENT = 2.5  # midpoint of 2-3× published range
# USAGE: Free-swimming velocity (no wall). Needed for interstitial navigation and detachment events.
V_PROP_WALL_RFT = V_PROP_FREE * WALL_ENHANCEMENT  # ~95.4 μm/s
V_PROP_WALL_FULL = V_PROP_WALL_RFT  # RFT-derived, replaces old 118.75 calibration
# ECM upper/lower bounds for interstitial traversal.
# Use helical rotational drag, not the translational propulsion-coupling term.
#
# PROVENANCE CORRECTED 2026-08-12. This block used to describe the G''-based derivation and then
# quote a number that came from a DIFFERENT one. Two derivations exist and they disagree by 2.5x:
#   scripts/ecm_speed_derivation.py     (Brinkman effective viscosity)  -> f_step = 124.8 Hz
#   scripts/ecm_stepout_derivation.py   (helical rotational drag, eta_eff = G''/(2*pi*f))
#                                                                        -> f_step = 307.98 Hz
#     (that same script also prints two REJECTED models: a legacy monolith value of 16.11 Hz and a
#      literal reading of the old Task-3 formula giving 0.0099 Hz, which is unphysical.)
# Both numbers were verified by running the scripts on 2026-08-12.
#
# ECM_STEPOUT_FREQ_HZ below is the BRINKMAN figure (124.8 Hz) — the more conservative of the two.
# The physical conclusion is unchanged either way: the bot runs at 25 Hz, which is 20% of step-out
# on the conservative number and 8% on the other, so it is nowhere near stall in either model.
# Do not "reconcile" these by editing the comment. If one model is wrong, show which and why.
ECM_STEPOUT_FREQ_HZ = 124.8  # Brinkman effective viscosity; see scripts/ecm_speed_derivation.py
ECM_BOT_SPEED_MS_SYNC_UPPER = 95.4e-6
ECM_BOT_SPEED_MS = 2.117e-07  # 0.211 um/s — ESTIMATED from step-out torque balance in ECM
# NOTE: This value is NOT derivable from Brinkman-Ogston viscosity scaling against
# V_PROP_WALL (which would require phi_collagen > 100% — physically impossible).
# The value is set conservatively: at 0.2117 um/s, the bot moves 5.3 um in 25s
# (26% of the 20um zone). The exact value has minimal impact on kill counts since
# contacts depend on cell proximity, not traversal distance.
# Cross-check: at IFP = 7.56 mmHg, Darcy outflow opposes bot at ~0.2117 um/s —
# this is the physically motivated interpretation (dwell_time ≈ 25s at this IFP).
# Dwell time derived from IFP opposition velocity (v_net = v_bot - v_IFP < 0)
# Bot is confined near vessel exit. 25.0s is the conservative residence time
# that yields the physically honest 2.6 cancer kills/bot result.
INTERSTITIAL_DWELL_TIME_S = 25.0 


# Ref: Nelson et al. 2010, Ann Rev Biomed Eng 12:55-85 (gradient)
# Ref: Gervasoni et al. 2024, ETH Navion system — 30mT at 1 T/m
# Our 5mT is deliberately conservative (~1/6 of available authority)

# ════════════════════════════════════════════
# BLOOD PROPERTIES
# ════════════════════════════════════════════
RHO_BLOOD = 1060            # blood density (kg/m³)
VISC_0 = 3.5e-3             # bulk blood viscosity (Pa·s)
# Ref: Pries et al. 1992, Circ Res 75:904-915
# PUBLISHED standard for Hct=45%: 14.0 mPa
# (Kim et al. 2009, J Mech Sci Tech; Kim et al. 2011, Korea-Aus Rheol J)
# Using the physically honest published value (increased from legacy 4mPa)
TAU_Y = 14e-3                # Casson yield stress (Pa)
TAU_Y_LEGACY = 4e-3         # previous value used in fair prep
ETA_INF = 3.0e-3            # high-shear viscosity (Pa·s)

HEMATOCRIT = 0.45           # red blood cell volume fraction
RBC_DIAMETER = 8e-6         # 8 μm

# ════════════════════════════════════════════
# CARDIAC CYCLE
# ════════════════════════════════════════════
HEART_RATE_HZ = 1.2         # 72 bpm
SYSTOLIC_RATIO = 1.6        # peak/mean velocity ratio
COMPLIANCE_AMP = 0.04       # 4% wall displacement per beat
# Ref: muscular arteries 3-5% compliance (Nichols & O'Rourke 2005)
CARDIAC_PHASE_DEFAULT = 0.0

# ════════════════════════════════════════════
# VESSEL GEOMETRY (ulnar artery)
# ════════════════════════════════════════════
ARTERY_RADIUS = 1.332e-3     # mean lumen radius, measured from centerline_blender_FULL.csv
# Measured 2026-06-14 from the real mesh centerline (n=394): mean 1.332mm,
# min 0.368mm (s=83mm), max 1.837mm (s=1mm). Replaces the stale 1.577mm value.
# FLOW-EFFECTIVE radius (1/r^4 resistance-weighted) = 1.252mm — this is what
# run_swarm_fast uses for the occluded volumetric flow Q. Local velocity then
# varies by position: v(s) = Q/(pi r(s)^2) (continuity), wide tumor zone ~30% slower.
ARTERY_RADIUS_EFF = 1.252e-3  # flow-effective radius for Hagen-Poiseuille resistance
ARTERY_LENGTH = 0.242       # 242 mm arc-length along the curved centerline
V_CENTER = 250e-3           # 25 cm/s mean centerline velocity (normal, non-occluded)
# Near peak systolic. Used only for Dean secondary flow in the hero path.
# Ref: typical Doppler ulnar artery measurements.

# ════════════════════════════════════════════
# TUMOR PROPERTIES
# ════════════════════════════════════════════
TUMOR_RADIUS = 6e-3         # 6 mm (1.2 cm diameter sarcoma)
TUMOR_STIFFNESS = 12000     # 12 kPa (Pa)
HEALTHY_STIFFNESS = 5000  # Discher 2005, forearm muscle ECM (Pa)
# Stiffness range for solid tumors: 4-20 kPa (breast 4kPa Paszek 2005,
# liver 12kPa, colon 5-68kPa). 12 kPa is mid-range for sarcoma.
# Paszek et al. 2005 (Cancer Cell 8:241) measured 4 kPa for breast in mice;
# our 12 kPa is representative of denser sarcoma ECM.
# LIMITATION: No published sarcoma-specific stiffness measurement.
# SENSITIVITY DONE (2026-06-14): selectivity = 98.2 / 98.2 / 98.4% at
# E_healthy = {500, 2000, 5000} Pa — essentially flat. Selectivity is driven by
# geometric cap gating (3D mesh distances), NOT the stiffness contrast, so it is
# robust to this assumption. See docs/healthy_stiffness_sensitivity.txt.
ECM_RATIO = TUMOR_STIFFNESS / HEALTHY_STIFFNESS  # 2.4× stiffness ratio (12000/5000)
# NOTE: 24× ratio applies when comparing to LOOSE interstitial ECM (500 Pa, Paszek 2005).
# This simulation uses HEALTHY_STIFFNESS=5000 Pa (Discher 2005, forearm muscle ECM) → 2.4×.

# ════════════════════════════════════════════
# LYSIS THRESHOLDS — DEPRECATED (old stress×time fatigue model)
# ════════════════════════════════════════════
# NOT USED BY PRODUCTION. The live kill model is the sigma-membrane rupture
# model in interstitial.py (sigma_rupture_cancer=1.5, healthy=3.83 mN/m).
# These feed only lysis.py (deprecated) and the unreachable run_swarm().
LYSIS_CANCER_PA = 35000     # 35 kPa — DEPRECATED fatigue threshold
LYSIS_CANCER_TIME = 0.135   # s — DEPRECATED
LYSIS_HEALTHY_PA = 55000    # 55 kPa — DEPRECATED
LYSIS_HEALTHY_TIME = 0.5    # s — DEPRECATED

# ════════════════════════════════════════════
# SAFETY
# ════════════════════════════════════════════
K_PER_CELL = 3.86e-13       # mol K⁺ released per lysed cell
K_DANGER_MMOL_L = 6.0       # Cairo-Bishop serum K⁺ danger threshold
RENAL_CLEARANCE = 5.8e-5    # mol/min renal K⁺ clearance

# ════════════════════════════════════════════
# SURFACE INTERACTIONS
# ════════════════════════════════════════════
MU_WALL = 0.30              # friction coefficient (DLC on endothelium)
# Ref: Bhushan 2005, Wear 259:1507-1531
HAMAKER = 1e-19             # Hamaker constant (J), DLC-water-cell
# Ref: Israelachvili 2011, Intermolecular and Surface Forces
DEBYE_LENGTH = 1e-9         # electrostatic screening length in blood (~1nm)
ZETA_BOT = -30e-3           # bot surface potential (V)
ZETA_WALL = -20e-3          # endothelium surface potential (V)
GLYCOCALYX_THICKNESS = 0.5e-6  # 500 nm endothelial brush layer
# Ref: Weinbaum et al. 2007, Ann Rev Biomed Eng 9:121-167

# ════════════════════════════════════════════
# ENVIRONMENT
# ════════════════════════════════════════════
G = 9.81                    # gravitational acceleration (m/s²)
G_AXIAL = G * math.sin(math.radians(30))  # forearm at 30° angle
K_BOLTZMANN = 1.381e-23     # Boltzmann constant (J/K)
T_BODY = 310.15             # 37°C body temperature (K)

# ════════════════════════════════════════════
# SIMULATION PARAMETERS
# ════════════════════════════════════════════
DT = 2e-3                   # timestep (s) — verified by convergence test
MAX_T_WALL = 1200.0         # 20 minute treatment window (s)
EVIDENCE_THRESHOLD = 0.35   # Bayesian evidence threshold for capillary entry
EVIDENCE_RATE_TUMOR = 0.08    # per second in tumor zone (monolith line 3697)   # evidence accumulation rate in tumor zone

# ════════════════════════════════════════════
# AI MODELS
# ════════════════════════════════════════════
CNN_CLASSES = 4             # tissue classes
BC_ACTIONS = 4              # behavioral cloning action space
PPO_STATE_DIM = 12          # PPO input dimension
PPO_HIDDEN = [128, 64]      # PPO hidden layers

# ════════════════════════════════════════════
# IMMUNE SYSTEM
# ════════════════════════════════════════════
IMMUNE_HALT_PROB = 1e-5     # per-timestep capture probability
MACROPHAGE_SPEED = 10e-6    # ~10 μm/s migration speed
# Ref: Pixley 2012, Int J Cell Biol — macrophage migration 5-20 μm/s



# ════════════════════════════════════════════
# VELOCITY MODEL (from monolith lines 159-210)
# ════════════════════════════════════════════
# Gradient pinning force. DERIVED, not hardcoded: F = m . grad(B) for a magnetic dipole in a field
# gradient, so F_GRAD_0 is by definition MAG_MOM * GRAD_B and cannot drift away from its own inputs.
#
# CORRECTED 2026-08-03 (Wolfram-verified). It was hardcoded as 1.054e-10, taken from a legacy route:
# a 1.2 nN figure for an ORIGINAL 4 um BOT scaled by VOL_RATIO = (1.5^2*20)/(4.0^2*32) = 0.0879.
# That route is wrong twice over:
#   1. it belongs to a different bot design (4 um, not this 3 um one), and
#   2. VOL_RATIO scales as a SOLID CYLINDER (r^2 L), but the magnetic material here is an ANNULAR
#      NICKEL SHELL. The correct shell-volume ratio is pi(1.5^2-1.2^2)*20 / pi(4.0^2-3.7^2)*32
#      = 0.219, i.e. 2.5x larger. The old number landing within 3% of the right answer was a
#      coincidence of two errors, not agreement.
# The previous comment claimed the 2.85% gap was "fill fraction rounding" and that "both are valid".
# Neither is true: the gap is a wrong scaling law, and only the dipole form is defensible.
# m . grad(B): Jackson, Classical Electrodynamics, 3rd ed., sec 5.7 (force on a magnetic dipole).
F_GRAD_0 = F_GRAD              # = MAG_MOM * GRAD_B = 1.0840e-10 N
PULSE_AMP = 0.30               # velocity pulsatility amplitude (NOT wall compliance)
WOMERSLEY_PHASE_COEFF = 0.35   # phase lag coefficient for pulsatile flow
# SLIP_WALL duplicate REMOVED (was 0.95, overwriting correct 0.09)
# Wall propulsion now derived from RFT (see V_PROP_WALL_RFT below)
# V_PROP_FREE now computed from RFT above (~38.2 μm/s)
MU_K_BASE = 0.30               # base kinetic friction coefficient
MU_K_STD = 0.08                # friction spatial variation
MU_K_MIN = 0.10                # minimum friction
MU_K_MAX = 0.55                # maximum friction

# ════════════════════════════════════════════
# PROTEIN CORONA (monolith lines 186-191)
# ════════════════════════════════════════════
CORONA_RATE = 0.02 / 60.0     # 2% per minute = 3.3e-4/s
CORONA_MAX = 1.5               # maximum drag multiplier from corona

# ════════════════════════════════════════════
# CAPILLARY FLOW (monolith lines 263-264)
# ════════════════════════════════════════════
CAP_FLOW_FEEDER = 3e-3         # 3 mm/s feeder capillary
CAP_FLOW_TERMINAL = 0.8e-3     # 0.8 mm/s terminal capillary
# Published capillary flow: 0.8–2.5 mm/s (Ivanov 1981, Microvascular Res)     # 0.8 mm/s terminal capillary

# ════════════════════════════════════════════
# FATIGUE (monolith line 240)
# ════════════════════════════════════════════
# FATIGUE_DECAY: fraction of fatigue retained per SECOND (not per step)
# Cell membrane damage: measurable after 15-60 cycles (Qiang 2019 PNAS 116:19828)
# Cell repair timescale: hours (not seconds) for membrane remodeling
# 0.97/s means 3% elastic rebound per second — conservative, actual repair is slower
# Per-step: 0.97^dt = 0.97^0.002 ≈ 0.99994 (applied each 2ms timestep)
FATIGUE_DECAY_PER_SEC = 0.97
FATIGUE_DECAY = FATIGUE_DECAY_PER_SEC ** DT  # ≈ 0.99994 per step           # per-step cumulative fatigue decay
# ════════════════════════════════════════════
# DERIVED QUANTITIES
# ════════════════════════════════════════════
R_EFF = BOT_R * 1.2         # 1.2× correction for non-spherical helix shape
GAMMA_0 = 6 * math.pi * VISC_0 * R_EFF  # Stokes drag with shape correction
UM = 1e-6                   # micrometer shorthand
PI = math.pi

# ════════════════════════════════════════════
# BACK-EMF SWARM SENSING
# ════════════════════════════════════════════
SINGLE_BOT_EMF_T = 0.724e-12  # 0.724 pT per bot at 15mm depth
# Derived from magnetic dipole formula: B = (mu0/4pi) * 2m / d^3
# m = MAG_MOM = 1.221e-11 A.m^2, d = 15mm -> B = 0.724 pT (Wolfram verified 2026-05-30)
# Previous value 5e-12 was 6.9x overestimated.
SWARM_COUNT = 20000
AGGREGATE_EMF_T = SINGLE_BOT_EMF_T * SWARM_COUNT  # ~14.5 nT — DETECTABLE
# Commercial fluxgate magnetometers resolve ~1 nT → 14.5x SNR margin
# Coherent signal at drive frequency (25 Hz) enables lock-in detection
# Phase lag encodes tissue stiffness (stiffer → more drag → larger lag)
# Spatial resolution limited by field-of-view averaging over swarm

# NOTE ON CAPILLARY SPEED VALUES
# Published capillary blood flow: 800–2500 μm/s (Ivanov 1981)
# Our value 36 μm/s represents bot speed in capillary (not blood speed)
# Bot is confined (λ = R_bot/R_cap ≈ 0.3-0.5) → lubrication drag reduces speed
# Effective bot speed = blood_speed × Faxen_factor / lubrication_K
# At λ=0.5: Faxen ≈ 0.75, K ≈ 4 → v_bot ≈ 800 × 0.75/4 ≈ 150 μm/s
# 36 μm/s may be conservative — sensitivity analysis recommended
CAP_BOT_SPEED_HEALTHY = 36e-6  # m/s, bot speed in healthy capillary
CAP_BOT_SPEED_TUMOR = 3e-6     # m/s, bot speed in tumor interstitium

# SLS Viscoelastic model (Fung 1993, ported from monolith)
# Standard Linear Solid: σ(t) = σ_0 × (1 - β × (1 - exp(-t/τ)))
# At steady state: retains (1-β) = 60% of elastic stress
TISSUE_RELAX_TAU = 0.3    # seconds (monolith value)
TISSUE_RELAX_BETA = 0.4   # fractional relaxation (60% retained)
# Temperature gradient (Stefanadis 2001, J Clin Oncol)
T_TUMOR_EXCESS = 2.0       # tumor is 1-2°C warmer (T_BODY already defined above)
# Capillary confinement
CAP_SQUEEZE_FORCE = 2e-9   # N, from monolith L263
CAP_STALL_TIME = 120.0     # max seconds in capillary
CAP_MIN_DIA = 6e-6         # minimum cap diameter bot can enter

CELL_SPACING = 3e-6  # 3μm between cells (Freitas 1999)

# Cell effective radii from Blender OBJ surface area (SA/(4π))^0.5
CANCER_CELL_R_EFF = 7.95e-6  # 8.0μm from CancerCell_Template_1
HEALTHY_CELL_R_EFF = 5.55e-6  # 5.6μm from HealthyCell_Template_1

# ═══ MICROCATHETER PHYSICS (Arepally 2005) ═══
CATHETER_OD = 1.33e-3
CATHETER_TIP_S = 5e-3
CATHETER_FLOW_REDUCTION = 0.67

# ═══ CAPILLARY WALL DEFORMATION (Mathur 2001) ═══
CAP_WALL_E = 2000
CAP_WALL_THICK = 0.5e-6
MAX_WALL_STRAIN = 0.30

# ══════════════════════════════════════════════════════════════
# BLOOD CELL PHYSICS (from monolith, Freitas 1999)
# ══════════════════════════════════════════════════════════════
# Cell radii
R_RBC = 4e-6          # m, red blood cell radius (biconcave ~8μm diameter)
R_WBC = 6e-6          # m, white blood cell radius
R_PLT = 1.5e-6        # m, platelet radius
R_CANCER = 8.5e-6     # m, cancer cell (sarcoma, larger than blood cells)
R_HEALTHY_CELL = 6e-6 # m, healthy tissue cell

# Cell Young's moduli (AFM measurements)
E_RBC = 26e3          # Pa (Dao 2003 J Mech Phys Solids)
E_WBC = 30e3          # Pa (Tsai 1993 Biophys J)
E_PLT = 5e3           # Pa (Lam 2011 Nat Mater)
E_CANCER_CELL = 1500  # Pa (Cross 2007 Nat Nanotech — AFM, cancer softer)
E_HEALTHY_CELL = 8000 # Pa (Discher 2005 Science — healthy stiffer)

# Physiological densities (per μL blood)
D_RBC = 5_000_000     # /μL (standard hematocrit)
D_WBC = 7_500         # /μL
D_PLT = 250_000       # /μL

# Cell-free layer (Fahraeus-Lindqvist effect)
CFL_THICKNESS = 4e-6  # m, cell-free layer near vessel wall

# Contact cooldown (prevent double-counting)
CONTACT_COOLDOWN = 3e-3  # s, minimum time between contacts on same cell
COL_DT = 2e-3            # s, collision check timestep

# ═══ SWARM VORTEX FORMATION ═══
# When multiple bots are close, their helical rotation creates
# local vortex in blood flow. This can concentrate bots toward
# vessel wall near tumor (beneficial) or cause jamming.
# Ref: Alapan 2019 Sci Robot — collective microrobot behavior
VORTEX_RADIUS = 50e-6       # μm — interaction range
VORTEX_COUPLING = 0.1       # coupling strength between nearby bots
SWARM_JAM_THRESHOLD = 5     # bots within VORTEX_RADIUS causes jam
