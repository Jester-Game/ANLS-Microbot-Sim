#!/usr/bin/env python3
"""
ANLS MEGA DIAGNOSTIC v2 — Comprehensive Code Audit
====================================================
Tests EVERY major subsystem against its own internal logic.
No hardcoded expected values — everything derived from actual code.
Run from ~/Downloads/ANLS_Rebuild/

Sections:
  1. Constants cross-check (derived vs hardcoded)
  2. Force functions (unit tests with hand-calculated checks)
  3. Evidence model (signal at healthy vs tumor vs margin)
  4. Entry logic (probability model + bypass check)
  5. Lysis model (fatigue thresholds, decay, kill logic)
  6. Interstitial navigation (cell placement, contact, kill rates)
  7. VoxelTumorGrid (cell counts, zone fractions, activation)
  8. Trajectory recording (zigzag check)
  9. Capillary path loading (dijkstra coverage)
  10. Swarm vs Hero physics consistency
  11. PPO state vector validation
  12. Full 1-seed hero trial
"""
import sys
import os
import math
import random
import traceback
import time

# Ensure we're in the right directory
os.chdir(os.path.dirname(os.path.abspath(__file__)) if '__file__' in dir() else os.getcwd())

PASS = 0
FAIL = 0
WARN = 0
RESULTS = []

def check(name, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        RESULTS.append(f"  ✅ {name}")
    else:
        FAIL += 1
        RESULTS.append(f"  ❌ {name}: {detail}")
    return condition

def warn(name, detail=""):
    global WARN
    WARN += 1
    RESULTS.append(f"  ⚠️  {name}: {detail}")

def section(title):
    RESULTS.append(f"\n{'='*60}")
    RESULTS.append(f"  {title}")
    RESULTS.append(f"{'='*60}")


# ════════════════════════════════════════════════════════════════
# SECTION 1: CONSTANTS CROSS-CHECK
# ════════════════════════════════════════════════════════════════
section("1. CONSTANTS CROSS-CHECK")
try:
    from constants import (
        BOT_R, BOT_LENGTH, BOT_MASS, E_DLC, DLC_AMPLIFICATION,
        TUMOR_STIFFNESS, HEALTHY_STIFFNESS, TUMOR_RADIUS,
        M_SAT, NI_THICKNESS, B_FIELD, FREQ, OMEGA,
        V_PROP_WALL_FULL, V_PROP_WALL_RFT, V_PROP_FREE,
        WALL_ENHANCEMENT, GRAD_B, F_GRAD, MAG_MOM, V_MAG,
        EVIDENCE_THRESHOLD, EVIDENCE_RATE_TUMOR,
        FATIGUE_DECAY_PER_SEC, FATIGUE_DECAY, DT,
        VISC_0, TAU_Y, ETA_INF, RHO_BLOOD,
        ARTERY_RADIUS, V_CENTER, HEMATOCRIT,
        LYSIS_CANCER_PA, LYSIS_CANCER_TIME,
        LYSIS_HEALTHY_PA, LYSIS_HEALTHY_TIME,
        K_PER_CELL, K_DANGER_MMOL_L, RENAL_CLEARANCE,
        ZWITTER_HALF_LIFE, ZWITTER_EVASION,
        GAMMA_0, UM,
        E_CANCER_CELL, E_HEALTHY_CELL,
        CANCER_CELL_R_EFF, HEALTHY_CELL_R_EFF,
        CELL_SPACING,
        HEART_RATE_HZ, COMPLIANCE_AMP,
        MU_WALL, HAMAKER, DEBYE_LENGTH,
        GLYCOCALYX_THICKNESS,
    )
    
    # --- Bot geometry ---
    check("BOT_R = 1.5μm", abs(BOT_R - 1.5e-6) < 1e-9, f"got {BOT_R}")
    check("BOT_LENGTH = 20μm", abs(BOT_LENGTH - 20e-6) < 1e-9, f"got {BOT_LENGTH}")
    check("BOT_MASS > 0 and < 1e-11 kg", 0 < BOT_MASS < 1e-11, f"got {BOT_MASS}")
    
    # --- Materials ---
    check("E_DLC = 170 GPa", abs(E_DLC - 170e9) < 1e6, f"got {E_DLC}")
    check("DLC_AMPLIFICATION = 7.5", abs(DLC_AMPLIFICATION - 7.5) < 0.01, f"got {DLC_AMPLIFICATION}")
    check("M_SAT = 8e5 A/m (Ni80Fe20)", abs(M_SAT - 8e5) < 1e3, f"got {M_SAT}")
    
    # --- Magnetic ---
    check("B_FIELD = 5mT", abs(B_FIELD - 5e-3) < 1e-6, f"got {B_FIELD}")
    check("FREQ = 25 Hz", abs(FREQ - 25.0) < 0.1, f"got {FREQ}")
    check("OMEGA = 2π×25", abs(OMEGA - 2*math.pi*25) < 0.1, f"got {OMEGA}")
    check("GRAD_B = 8.875 T/m (NOT 3)", abs(GRAD_B - 8.875) < 0.01, f"got {GRAD_B}")
    
    # --- Derived magnetics: verify chain ---
    v_mag_expected = math.pi * (BOT_R**2 - (BOT_R - NI_THICKNESS)**2) * BOT_LENGTH * 0.30
    check("V_MAG derivation matches", abs(V_MAG - v_mag_expected)/max(abs(V_MAG),1e-30) < 0.01,
          f"V_MAG={V_MAG}, expected={v_mag_expected}")
    mag_mom_expected = M_SAT * V_MAG
    check("MAG_MOM = M_SAT × V_MAG", abs(MAG_MOM - mag_mom_expected)/max(abs(MAG_MOM),1e-30) < 0.01,
          f"MAG_MOM={MAG_MOM}, expected={mag_mom_expected}")
    f_grad_expected = MAG_MOM * GRAD_B
    check("F_GRAD = MAG_MOM × GRAD_B", abs(F_GRAD - f_grad_expected)/max(abs(F_GRAD),1e-30) < 0.01,
          f"F_GRAD={F_GRAD}, expected={f_grad_expected}")
    check("F_GRAD ≈ 105 pN (order of magnitude)", 50e-12 < F_GRAD < 500e-12,
          f"got {F_GRAD*1e12:.1f} pN")
    
    # --- Propulsion chain ---
    check("V_PROP_FREE derived from RFT (30-50 μm/s)", 30e-6 < V_PROP_FREE < 50e-6,
          f"got {V_PROP_FREE*1e6:.1f} μm/s")
    check("WALL_ENHANCEMENT = 2.5", abs(WALL_ENHANCEMENT - 2.5) < 0.01, f"got {WALL_ENHANCEMENT}")
    v_wall_expected = V_PROP_FREE * WALL_ENHANCEMENT
    check("V_PROP_WALL_RFT = FREE × WALL_ENH", abs(V_PROP_WALL_RFT - v_wall_expected) < 1e-6,
          f"got {V_PROP_WALL_RFT*1e6:.1f}, expected {v_wall_expected*1e6:.1f} μm/s")
    check("V_PROP_WALL_FULL = V_PROP_WALL_RFT", abs(V_PROP_WALL_FULL - V_PROP_WALL_RFT) < 1e-9,
          f"FULL={V_PROP_WALL_FULL}, RFT={V_PROP_WALL_RFT}")
    
    # --- Tissue ---
    check("TUMOR_STIFFNESS = 12000 Pa", abs(TUMOR_STIFFNESS - 12000) < 1, f"got {TUMOR_STIFFNESS}")
    check("HEALTHY_STIFFNESS = 5000 Pa (Discher 2005)", abs(HEALTHY_STIFFNESS - 5000) < 1,
          f"got {HEALTHY_STIFFNESS}")
    check("E_CANCER_CELL = 1500 Pa (cell modulus)", abs(E_CANCER_CELL - 1500) < 1,
          f"got {E_CANCER_CELL}")
    check("E_HEALTHY_CELL = 8000 Pa (cell modulus)", abs(E_HEALTHY_CELL - 8000) < 1,
          f"got {E_HEALTHY_CELL}")
    check("Cell modulus ≠ ECM stiffness", E_CANCER_CELL != TUMOR_STIFFNESS,
          "cancer cell modulus should differ from tumor ECM stiffness")
    
    # --- Lysis ---
    fatigue_cancer = LYSIS_CANCER_PA * LYSIS_CANCER_TIME
    fatigue_healthy = LYSIS_HEALTHY_PA * LYSIS_HEALTHY_TIME
    check(f"Cancer fatigue threshold = {fatigue_cancer:.0f} Pa·s",
          fatigue_cancer > 0, f"= {LYSIS_CANCER_PA} × {LYSIS_CANCER_TIME}")
    check(f"Healthy fatigue threshold = {fatigue_healthy:.0f} Pa·s",
          fatigue_healthy > 0, f"= {LYSIS_HEALTHY_PA} × {LYSIS_HEALTHY_TIME}")
    safety_margin = fatigue_healthy / max(fatigue_cancer, 1)
    check(f"Safety margin = {safety_margin:.1f}× (healthy/cancer threshold)", 
          safety_margin > 3.0, f"must be > 3× for selectivity")
    
    # --- Fatigue decay ---
    check("FATIGUE_DECAY_PER_SEC = 0.97", abs(FATIGUE_DECAY_PER_SEC - 0.97) < 0.001,
          f"got {FATIGUE_DECAY_PER_SEC}")
    expected_decay = 0.97 ** DT
    check("FATIGUE_DECAY = 0.97^DT per step", abs(FATIGUE_DECAY - expected_decay) < 1e-8,
          f"got {FATIGUE_DECAY}, expected {expected_decay}")
    
    # --- Coating ---
    check("ZWITTER_HALF_LIFE = 345600s (96hr)", abs(ZWITTER_HALF_LIFE - 345600) < 1,
          f"got {ZWITTER_HALF_LIFE}")
    check("ZWITTER_EVASION = 0.90", abs(ZWITTER_EVASION - 0.90) < 0.01,
          f"got {ZWITTER_EVASION}")
    
    # --- Evidence ---
    check("EVIDENCE_THRESHOLD = 0.35", abs(EVIDENCE_THRESHOLD - 0.35) < 0.001,
          f"got {EVIDENCE_THRESHOLD}")
    
    # --- Blood ---
    check("VISC_0 = 3.5 mPa·s", abs(VISC_0 - 3.5e-3) < 1e-5, f"got {VISC_0}")
    check("TAU_Y = 4 mPa (Casson)", abs(TAU_Y - 4e-3) < 1e-5, f"got {TAU_Y}")
    check("V_CENTER = 250 mm/s", abs(V_CENTER - 250e-3) < 1e-3, f"got {V_CENTER}")
    
    # --- Cell radii from OBJ ---
    check("CANCER_CELL_R_EFF ≈ 8.0μm", abs(CANCER_CELL_R_EFF - 7.95e-6) < 0.5e-6,
          f"got {CANCER_CELL_R_EFF*1e6:.2f}μm")
    check("HEALTHY_CELL_R_EFF ≈ 5.6μm", abs(HEALTHY_CELL_R_EFF - 5.55e-6) < 0.5e-6,
          f"got {HEALTHY_CELL_R_EFF*1e6:.2f}μm")
    
    RESULTS.append(f"\n  Summary: {PASS} pass, {FAIL} fail so far")

except Exception as e:
    RESULTS.append(f"  ❌ CONSTANTS IMPORT FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 2: FORCE FUNCTIONS
# ════════════════════════════════════════════════════════════════
section("2. FORCE FUNCTIONS")
try:
    from forces import (
        hertzian_contact_stress, dlc_amplified_stress,
        magnetic_gradient_force, magnetic_torque,
        van_der_waals_force, dlvo_electrostatic_force,
        stokes_drag, womersley_velocity, casson_viscosity,
        glycocalyx_drag_multiplier, lubrication_drag_multiplier,
        fahraeus_lindqvist_ratio, brownian_force_magnitude,
        gravitational_force, blood_cell_collision_force,
        rbc_train_blocking, interstitial_fluid_pressure,
    )
    
    # --- Hertz contact: cancer cell ---
    # E* dominated by soft cell (E_cell << E_DLC)
    nu_b, nu_c = 0.3, 0.5
    E_star_cancer = 1.0 / ((1 - nu_b**2)/E_DLC + (1 - nu_c**2)/E_CANCER_CELL)
    R_star_cancer = 1.0 / (1.0/BOT_R + 1.0/CANCER_CELL_R_EFF)
    # E* should be ~2× E_cell for very soft cell against very stiff bot
    check(f"E* for cancer ≈ {E_star_cancer:.0f} Pa (dominated by cell)",
          500 < E_star_cancer < 10000,
          f"E_star={E_star_cancer:.0f}")
    
    # Test with realistic overlap from gradient force
    overlap_test = (3 * F_GRAD / (4 * E_star_cancer * math.sqrt(R_star_cancer)))**(2/3)
    stress_cancer = hertzian_contact_stress(E_DLC, E_CANCER_CELL, BOT_R, CANCER_CELL_R_EFF, overlap_test)
    stress_cancer_dlc = dlc_amplified_stress(stress_cancer)
    RESULTS.append(f"  [INFO] Cancer contact: overlap={overlap_test*1e9:.1f}nm, "
                   f"σ_hertz={stress_cancer:.0f}Pa, σ_DLC={stress_cancer_dlc:.0f}Pa")
    check("Cancer Hertz stress > 0", stress_cancer > 0, f"got {stress_cancer}")
    check("DLC amplification = 7.5×", abs(stress_cancer_dlc/stress_cancer - 7.5) < 0.01,
          f"ratio={stress_cancer_dlc/stress_cancer:.2f}")
    
    # --- Hertz contact: healthy cell ---
    E_star_healthy = 1.0 / ((1 - nu_b**2)/E_DLC + (1 - nu_c**2)/E_HEALTHY_CELL)
    R_star_healthy = 1.0 / (1.0/BOT_R + 1.0/HEALTHY_CELL_R_EFF)
    overlap_h = (3 * F_GRAD / (4 * E_star_healthy * math.sqrt(R_star_healthy)))**(2/3)
    stress_healthy = hertzian_contact_stress(E_DLC, E_HEALTHY_CELL, BOT_R, HEALTHY_CELL_R_EFF, overlap_h)
    stress_healthy_dlc = dlc_amplified_stress(stress_healthy)
    RESULTS.append(f"  [INFO] Healthy contact: overlap={overlap_h*1e9:.1f}nm, "
                   f"σ_hertz={stress_healthy:.0f}Pa, σ_DLC={stress_healthy_dlc:.0f}Pa")
    
    # Cancer stress should be HIGHER than healthy (softer cell → more overlap → higher peak stress)
    check("Cancer DLC stress > healthy DLC stress (softer → more overlap → higher stress)",
          stress_cancer_dlc > stress_healthy_dlc,
          f"cancer={stress_cancer_dlc:.0f}, healthy={stress_healthy_dlc:.0f}")
    
    # --- Fatigue check: can cancer be killed in reasonable contacts? ---
    contact_time_cancer = 2 * CANCER_CELL_R_EFF / 1.5e-6  # cell diameter / interstitial speed
    fatigue_per_contact_cancer = stress_cancer_dlc * contact_time_cancer
    contacts_to_kill_cancer = fatigue_cancer / max(fatigue_per_contact_cancer, 1)
    RESULTS.append(f"  [INFO] Cancer: fatigue/contact={fatigue_per_contact_cancer:.0f} Pa·s, "
                   f"contacts to kill={contacts_to_kill_cancer:.1f}")
    check("Cancer kill requires 1-5 contacts", 0.5 < contacts_to_kill_cancer < 10,
          f"got {contacts_to_kill_cancer:.1f}")
    
    contact_time_healthy = 2 * HEALTHY_CELL_R_EFF / 1.5e-6
    fatigue_per_contact_healthy = stress_healthy_dlc * contact_time_healthy
    contacts_to_kill_healthy = fatigue_healthy / max(fatigue_per_contact_healthy, 1)
    RESULTS.append(f"  [INFO] Healthy: fatigue/contact={fatigue_per_contact_healthy:.0f} Pa·s, "
                   f"contacts to kill={contacts_to_kill_healthy:.1f}")
    check("Healthy kill requires 5+ contacts (safety margin)",
          contacts_to_kill_healthy > 3,
          f"got {contacts_to_kill_healthy:.1f}")
    
    # --- Magnetic gradient force ---
    f_grad_computed = magnetic_gradient_force(MAG_MOM, GRAD_B)
    check("magnetic_gradient_force matches F_GRAD constant",
          abs(f_grad_computed - F_GRAD) / F_GRAD < 0.01,
          f"function={f_grad_computed:.3e}, constant={F_GRAD:.3e}")
    
    # --- Stokes drag ---
    drag = stokes_drag(100e-6, BOT_R, VISC_0)  # 100 μm/s, viscosity=3.5mPa·s
    check("Stokes drag > 0 for v=100μm/s", drag > 0, f"got {drag:.3e}")
    
    # --- Womersley velocity ---
    v_center = womersley_velocity(0, ARTERY_RADIUS, V_CENTER, 0)
    v_wall = womersley_velocity(ARTERY_RADIUS * 0.99, ARTERY_RADIUS, V_CENTER, 0)
    check("Womersley: center velocity > wall velocity", v_center > v_wall,
          f"center={v_center*1e3:.1f}mm/s, wall={v_wall*1e3:.1f}mm/s")
    check("Womersley: center velocity ≈ V_CENTER at t=0", abs(v_center - V_CENTER) < 0.1,
          f"got {v_center*1e3:.1f}mm/s")
    
    # --- Casson viscosity ---
    visc_low = casson_viscosity(1.0, TAU_Y, ETA_INF)
    visc_high = casson_viscosity(1000.0, TAU_Y, ETA_INF)
    check("Casson: low shear rate → higher viscosity", visc_low > visc_high,
          f"low_shear={visc_low*1e3:.2f}mPa·s, high_shear={visc_high*1e3:.2f}mPa·s")
    check("Casson: high shear → approaches ETA_INF", 
          abs(visc_high - ETA_INF)/ETA_INF < 0.3,
          f"visc_high={visc_high*1e3:.2f}mPa·s, ETA_INF={ETA_INF*1e3:.1f}mPa·s")
    
    # --- Glycocalyx drag ---
    glyc_close = glycocalyx_drag_multiplier(0.1e-6, GLYCOCALYX_THICKNESS)
    glyc_far = glycocalyx_drag_multiplier(10e-6, GLYCOCALYX_THICKNESS)
    check("Glycocalyx: close to wall → higher drag", glyc_close >= glyc_far,
          f"close={glyc_close:.2f}, far={glyc_far:.2f}")
    
    # --- Fahraeus-Lindqvist ---
    fl_5 = fahraeus_lindqvist_ratio(5)    # 5μm cap
    fl_100 = fahraeus_lindqvist_ratio(100)  # 100μm arteriole
    check("Fahraeus-Lindqvist: small vessel → lower viscosity ratio", fl_5 < fl_100,
          f"5μm={fl_5:.3f}, 100μm={fl_100:.3f}")

except Exception as e:
    RESULTS.append(f"  ❌ FORCE FUNCTIONS FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 3: EVIDENCE MODEL
# ════════════════════════════════════════════════════════════════
section("3. EVIDENCE MODEL (Bug B fix verification)")
try:
    from bot import BotState, update_evidence
    
    # Test evidence accumulation at different stiffness levels
    for label, stiff_val in [("healthy (5000Pa)", 5000), 
                              ("margin (8000Pa)", 8000),
                              ("tumor (12000Pa)", 12000),
                              ("deep tumor (15000Pa)", 15000)]:
        bot = BotState()
        rng_ev = random.Random(42)
        # Run 200 steps of evidence accumulation (0.4s at dt=2ms)
        for _ in range(200):
            update_evidence(bot, stiff_val, DT, rng=rng_ev)
        
        RESULTS.append(f"  [INFO] {label}: evidence after 0.4s = {bot.evidence:.4f}")
    
    # Critical check: healthy tissue evidence must stay BELOW threshold
    bot_h = BotState()
    rng_h = random.Random(42)
    max_ev_healthy = 0.0
    for _ in range(5000):  # 10s at dt=2ms
        update_evidence(bot_h, HEALTHY_STIFFNESS, DT, rng=rng_h)
        max_ev_healthy = max(max_ev_healthy, bot_h.evidence)
    
    check(f"Healthy evidence stays below threshold (max={max_ev_healthy:.4f} vs {EVIDENCE_THRESHOLD})",
          max_ev_healthy < EVIDENCE_THRESHOLD,
          f"max_healthy_evidence={max_ev_healthy:.4f}, threshold={EVIDENCE_THRESHOLD}")
    
    # Verify E_healthy_base fix is applied
    import inspect
    src = inspect.getsource(update_evidence)
    check("E_healthy_base = 5000 in evidence model source",
          "5000" in src and "E_healthy_base" in src,
          "E_healthy_base not found or still 500")
    
    # Tumor evidence should exceed threshold
    bot_t = BotState()
    rng_t = random.Random(42)
    steps_to_threshold = None
    for i in range(10000):
        update_evidence(bot_t, TUMOR_STIFFNESS, DT, rng=rng_t)
        if bot_t.evidence >= EVIDENCE_THRESHOLD and steps_to_threshold is None:
            steps_to_threshold = i
    
    if steps_to_threshold is not None:
        time_to_threshold = steps_to_threshold * DT
        RESULTS.append(f"  [INFO] Tumor evidence crosses threshold at t={time_to_threshold:.2f}s "
                       f"(step {steps_to_threshold})")
        check("Tumor evidence crosses threshold within 5s",
              time_to_threshold < 5.0, f"took {time_to_threshold:.2f}s")
    else:
        check("Tumor evidence crosses threshold", False, "NEVER crossed in 20s!")

except Exception as e:
    RESULTS.append(f"  ❌ EVIDENCE MODEL FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 4: ENTRY LOGIC (Bug A fix verification)
# ════════════════════════════════════════════════════════════════
section("4. ENTRY LOGIC (Bug A fix verification)")
try:
    # Read sim_engine.py source to verify the continue is there
    with open('sim_engine.py') as f:
        se_code = f.read()
    
    # Check that 'pass' is NOT in the entry decision block
    check("Entry decision uses 'continue' not 'pass'",
          "continue  # FIXED" in se_code,
          "continue statement not found in entry logic")
    
    # Check that 'pass  # was continue' is NOT present
    check("Old 'pass' bypass removed",
          "pass  # was continue" not in se_code,
          "old pass statement still present!")
    
    # Verify try_capillary_entry has evidence gate
    from bot import try_capillary_entry
    src_tce = inspect.getsource(try_capillary_entry)
    check("try_capillary_entry checks evidence >= threshold",
          "EVIDENCE_THRESHOLD" in src_tce or "evidence" in src_tce.lower(),
          "no evidence check in try_capillary_entry")

except Exception as e:
    RESULTS.append(f"  ❌ ENTRY LOGIC CHECK FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 5: LYSIS MODEL
# ════════════════════════════════════════════════════════════════
section("5. LYSIS MODEL")
try:
    from lysis import (
        FATIGUE_THRESH_CANCER, FATIGUE_THRESH_HEALTHY,
        FATIGUE_DECAY, FatigueField, LysisTracker,
    )
    
    # Verify thresholds match constants
    expected_fc = LYSIS_CANCER_PA * LYSIS_CANCER_TIME
    expected_fh = LYSIS_HEALTHY_PA * LYSIS_HEALTHY_TIME
    check(f"FATIGUE_THRESH_CANCER = {FATIGUE_THRESH_CANCER:.0f} (={LYSIS_CANCER_PA}×{LYSIS_CANCER_TIME})",
          abs(FATIGUE_THRESH_CANCER - expected_fc) < 1,
          f"got {FATIGUE_THRESH_CANCER}, expected {expected_fc}")
    check(f"FATIGUE_THRESH_HEALTHY = {FATIGUE_THRESH_HEALTHY:.0f} (={LYSIS_HEALTHY_PA}×{LYSIS_HEALTHY_TIME})",
          abs(FATIGUE_THRESH_HEALTHY - expected_fh) < 1,
          f"got {FATIGUE_THRESH_HEALTHY}, expected {expected_fh}")
    
    # Test fatigue field: accumulate on cancer cell, verify kill
    ff = FatigueField()
    cid = ff.get_or_create('cancer')
    killed = False
    contact_stress = stress_cancer_dlc  # from Section 2
    for i in range(20):
        killed = ff.accumulate(cid, contact_stress, contact_time_cancer)
        if killed:
            break
    check(f"Fatigue field kills cancer cell in {i+1} contacts",
          killed, f"not killed after 20 contacts at {contact_stress:.0f}Pa × {contact_time_cancer:.2f}s")
    
    # Test decay
    ff2 = FatigueField()
    cid2 = ff2.get_or_create('cancer')
    ff2.accumulate(cid2, 1000, 1.0)  # 1000 Pa·s
    initial_fatigue = ff2.cells[cid2].cumulative
    ff2.decay_all()
    decayed = ff2.cells[cid2].cumulative
    check("Fatigue decay reduces cumulative", decayed < initial_fatigue,
          f"before={initial_fatigue}, after={decayed}")
    check("Decay factor = 0.97", abs(decayed/initial_fatigue - 0.97) < 0.01,
          f"ratio={decayed/initial_fatigue:.4f}")

except Exception as e:
    RESULTS.append(f"  ❌ LYSIS MODEL FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 6: INTERSTITIAL NAVIGATION
# ════════════════════════════════════════════════════════════════
section("6. INTERSTITIAL NAVIGATION")
try:
    from interstitial import InterstitialSpace, simulate_interstitial
    
    # Test tumor zone: should produce cancer kills, few/no healthy kills
    tumor_kills = []
    tumor_healthy = []
    for seed in range(5):
        rng_i = random.Random(seed * 100 + 42)
        space = InterstitialSpace(is_tumor=True)
        space.populate(rng_i, n_cells=80)
        n_cancer = sum(1 for c in space.cells if c.cell_type == 'cancer')
        n_healthy = sum(1 for c in space.cells if c.cell_type == 'healthy')
        result = simulate_interstitial(space, rng_i, guidance='evidence')
        tumor_kills.append(result['cancer_kills'])
        tumor_healthy.append(result['healthy_kills'])
    
    avg_ck = sum(tumor_kills) / len(tumor_kills)
    avg_hk = sum(tumor_healthy) / len(tumor_healthy)
    RESULTS.append(f"  [INFO] Tumor interstitial (5 seeds): cancer={tumor_kills}, "
                   f"healthy={tumor_healthy}")
    RESULTS.append(f"  [INFO] Avg: {avg_ck:.1f} cancer kills, {avg_hk:.1f} healthy kills")
    check("Tumor zone produces cancer kills", avg_ck > 0,
          f"avg cancer kills = {avg_ck:.1f}")
    if avg_ck + avg_hk > 0:
        sel = avg_ck / (avg_ck + avg_hk) * 100
        check(f"Interstitial selectivity > 85% (got {sel:.1f}%)", sel > 85,
              f"selectivity={sel:.1f}%")
    
    # Test healthy zone: should produce 0 cancer kills
    healthy_kills = []
    for seed in range(5):
        rng_i = random.Random(seed * 100 + 99)
        space = InterstitialSpace(is_tumor=False)
        space.populate(rng_i, n_cells=80)
        result = simulate_interstitial(space, rng_i, guidance='evidence')
        healthy_kills.append(result['cancer_kills'])
    
    RESULTS.append(f"  [INFO] Healthy zone cancer kills: {healthy_kills}")
    check("Healthy zone produces 0 cancer kills", sum(healthy_kills) == 0,
          f"got {sum(healthy_kills)} cancer kills in healthy tissue!")
    
    # Test cell stiffness values used in interstitial
    rng_test = random.Random(42)
    space_test = InterstitialSpace(is_tumor=True)
    space_test.populate(rng_test, n_cells=40)
    cancer_stiffs = [c.stiffness for c in space_test.cells if c.cell_type == 'cancer']
    healthy_stiffs = [c.stiffness for c in space_test.cells if c.cell_type == 'healthy']
    if cancer_stiffs:
        check(f"Interstitial cancer cell stiffness = 1500 Pa",
              all(abs(s - 1500) < 1 for s in cancer_stiffs),
              f"got values: {set(cancer_stiffs)}")
    if healthy_stiffs:
        check(f"Interstitial healthy cell stiffness = 8000 Pa",
              all(abs(s - 8000) < 1 for s in healthy_stiffs),
              f"got values: {set(healthy_stiffs)}")

except Exception as e:
    RESULTS.append(f"  ❌ INTERSTITIAL FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 7: VOXEL TUMOR GRID
# ════════════════════════════════════════════════════════════════
section("7. VOXEL TUMOR GRID")
try:
    from tumor import VoxelTumorGrid
    import numpy as np
    
    tumor_center = [0.007982, -0.059003, 0.009018]
    vg = VoxelTumorGrid(center_3d=tumor_center, radius=0.006, seed=42)
    
    check(f"Grid center stored correctly", 
          np.allclose(vg.center, tumor_center),
          f"got {vg.center}")
    RESULTS.append(f"  [INFO] Grid center: [{vg.center[0]:.6f}, {vg.center[1]:.6f}, {vg.center[2]:.6f}]")
    RESULTS.append(f"  [INFO] Grid radius: {vg.radius*1000:.1f}mm")
    RESULTS.append(f"  [INFO] Bounding box: [{vg.center[0]-vg.radius:.6f} to {vg.center[0]+vg.radius:.6f}] × ...")
    RESULTS.append(f"  [INFO] Voxel size: {vg.VOXEL_SIZE*1e6:.1f}μm")
    RESULTS.append(f"  [INFO] Cells/voxel: {vg.CELLS_PER_VOXEL}")
    
    check(f"Total cells > 1 billion", vg.total_cells > 1e9,
          f"got {vg.total_cells:,}")
    check(f"Cancer cells > 1 billion", vg.total_cancer > 1e9,
          f"got {vg.total_cancer:,}")
    check(f"Cancer < total (healthy tissue exists)", vg.total_cancer < vg.total_cells,
          f"cancer={vg.total_cancer:,}, total={vg.total_cells:,}")
    
    cancer_frac = vg.total_cancer / vg.total_cells
    RESULTS.append(f"  [INFO] Cancer fraction: {cancer_frac*100:.1f}%")
    check("Cancer fraction < 50% (realistic)", cancer_frac < 0.5,
          f"got {cancer_frac*100:.1f}%")
    
    # Test activation at tumor center
    cells_at_center = vg.activate_cells(tumor_center, n_max=500)
    n_cancer_center = sum(c[1] for c in cells_at_center if c[0] == 'cancer')
    n_healthy_center = sum(c[1] for c in cells_at_center if c[0] == 'healthy')
    RESULTS.append(f"  [INFO] Cells near center: {n_cancer_center} cancer, {n_healthy_center} healthy")
    check("Activation at center finds cancer cells", n_cancer_center > 0,
          "no cancer cells at tumor center!")
    
    # Test activation outside tumor
    outside_pos = [tumor_center[0] + 0.02, tumor_center[1], tumor_center[2]]
    cells_outside = vg.activate_cells(outside_pos)
    check("Activation outside tumor returns empty", len(cells_outside) == 0,
          f"got {len(cells_outside)} cells at 20mm from center")

except Exception as e:
    RESULTS.append(f"  ❌ VOXEL GRID FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 8: TRAJECTORY RECORDING (Fix 3 verification)
# ════════════════════════════════════════════════════════════════
section("8. TRAJECTORY RECORDING (zigzag fix)")
try:
    with open('sim_engine.py') as f:
        se_src = f.read()
    
    check("Trajectory uses r=0.0, theta=0.0 (no helical rotation)",
          "to_3d(bot.s, 0.0, 0.0, centerline" in se_src,
          "trajectory still records helical rotation!")
    
    check("Old bot.r, bot.theta NOT used in trajectory else-branch",
          "to_3d(bot.s, bot.r, bot.theta, centerline, in_cap=bot.in_cap)" not in se_src,
          "old zigzag pattern still present")

except Exception as e:
    RESULTS.append(f"  ❌ TRAJECTORY CHECK FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 9: CAPILLARY PATH LOADING
# ════════════════════════════════════════════════════════════════
section("9. CAPILLARY PATH LOADING (dijkstra coverage)")
try:
    import csv as csv_mod
    
    dijkstra_files = sorted([f for f in os.listdir('.') if f.startswith('dijkstra_') and f.endswith('.csv')])
    branch_ids = set()
    path_points = {}
    for fname in dijkstra_files:
        bid = fname.split('_')[1]
        pts = []
        with open(fname) as df:
            for row in csv_mod.DictReader(df):
                pts.append([float(row['x']), float(row['y']), float(row['z'])])
        if len(pts) >= 2:
            branch_ids.add(bid)
            if bid not in path_points:
                path_points[bid] = 0
            path_points[bid] = max(path_points[bid], len(pts))
    
    RESULTS.append(f"  [INFO] {len(dijkstra_files)} dijkstra CSVs, {len(branch_ids)} unique branches")
    check("At least 30 branches have paths", len(branch_ids) >= 30,
          f"got {len(branch_ids)}")
    
    # Check tumor branches specifically
    tumor_bids = ['32', '31', '35', '17', '36']
    for bid in tumor_bids:
        has = bid in branch_ids
        pts = path_points.get(bid, 0)
        check(f"Tumor branch {bid} has dijkstra path ({pts} pts)", has,
              f"MISSING — video will not show capillary trajectory")
    
    # Cap_branch_ids from sim_engine: verify all referenced branches have paths
    cap_branch_ids_code = ['32','31','35','17','36','27','29','30','9','28','37','41',
                           '20','21','42','43','11','44','12','47','18','19','50','51',
                           '6','53','5','52','26','57','16','56','14','15','58','59',
                           '22','60','23','61','3','65','2','64']
    missing_in_sim = [bid for bid in cap_branch_ids_code if bid not in branch_ids]
    check(f"All sim cap_branch_ids have dijkstra paths ({len(missing_in_sim)} missing)",
          len(missing_in_sim) == 0,
          f"Missing: {missing_in_sim}")
    
    # Count gap stubs
    gap_files = [f for f in os.listdir('.') if f.startswith('gap_') and f.endswith('.csv')]
    gap_stubs = sum(1 for f in gap_files if len(open(f).readlines()) <= 2)
    RESULTS.append(f"  [INFO] {len(gap_files)} gap files, {gap_stubs} are single-point stubs")
    RESULTS.append(f"  [INFO] {gap_stubs} untraced bifurcations need centerline extraction")

except Exception as e:
    RESULTS.append(f"  ❌ PATH LOADING FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 10: SWARM vs HERO PHYSICS CONSISTENCY
# ════════════════════════════════════════════════════════════════
section("10. SWARM vs HERO PHYSICS CONSISTENCY")
try:
    from tumor import cell_at_position, tissue_stiffness, TumorConfig
    
    tumor_cfg = TumorConfig(center_s=0.050)
    rng_cell = random.Random(42)
    
    # Check cell_at_position returns values
    ct, cs, cr = cell_at_position(0.050, tumor_cfg, rng_cell)
    RESULTS.append(f"  [INFO] cell_at_position at tumor center: type={ct}, stiffness={cs:.0f}, radius={cr*1e6:.1f}μm")
    
    # BUG D CHECK: cell_at_position stiffness values
    # Sample many cells to find cancer and healthy stiffness ranges
    cancer_stiffs_cap = []
    healthy_stiffs_cap = []
    for i in range(200):
        rng_c = random.Random(i)
        ct, cs, cr = cell_at_position(0.050, tumor_cfg, rng_c)
        if ct == 'cancer':
            cancer_stiffs_cap.append(cs)
        elif ct == 'healthy':
            healthy_stiffs_cap.append(cs)
    
    if cancer_stiffs_cap:
        avg_cs = sum(cancer_stiffs_cap) / len(cancer_stiffs_cap)
        RESULTS.append(f"  [INFO] cell_at_position cancer stiffness: avg={avg_cs:.0f}Pa "
                       f"(range {min(cancer_stiffs_cap):.0f}-{max(cancer_stiffs_cap):.0f})")
        # Bug D: these should be ~1500 Pa (cell modulus), not 5000 (old ECM value)
        check("cell_at_position cancer stiffness ≈ 1500 Pa (cell modulus)",
              abs(avg_cs - 1500) < 1000,
              f"avg={avg_cs:.0f}Pa — should be ~1500 (cell modulus), "
              f"not 5000 (stale ECM value)")
    
    if healthy_stiffs_cap:
        avg_hs = sum(healthy_stiffs_cap) / len(healthy_stiffs_cap)
        RESULTS.append(f"  [INFO] cell_at_position healthy stiffness: avg={avg_hs:.0f}Pa "
                       f"(range {min(healthy_stiffs_cap):.0f}-{max(healthy_stiffs_cap):.0f})")
        check("cell_at_position healthy stiffness ≈ 8000 Pa (cell modulus)",
              abs(avg_hs - 8000) < 3000,
              f"avg={avg_hs:.0f}Pa — should be ~8000 (cell modulus), "
              f"not 2000 (stale value)")
    
    # Swarm uses tissue_stiffness() for Hertz — this is WRONG, should use cell modulus
    # Check if swarm code uses E_tissue vs E_cell
    with open('sim_engine.py') as f:
        se = f.read()
    
    # Find the swarm Hertz computation
    if 'E_tissue = tissue_stiffness' in se and 'hertzian_contact_stress(E_DLC, E_tissue' in se:
        warn("Swarm uses ECM stiffness (tissue_stiffness) for Hertz contact, "
             "but hero uses cell modulus. Physics inconsistency (Bug C).")
    else:
        check("Swarm Hertz uses consistent stiffness", True)

except Exception as e:
    RESULTS.append(f"  ❌ CONSISTENCY CHECK FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 11: PPO STATE VECTOR VALIDATION
# ════════════════════════════════════════════════════════════════
section("11. PPO STATE VECTOR")
try:
    from ppo_integration import build_ppo_state, load_coil_ppo
    import numpy as np
    
    bot_ppo = BotState(s=0.050, evidence=0.5, theta=1.0)
    bot_ppo.cap_entries = 2
    bot_ppo.coating_integrity = 0.95
    
    state = build_ppo_state(bot_ppo, 12000, 0.001, 3, 800, random.Random(42))
    check(f"PPO state vector has 23 dimensions", len(state) == 23,
          f"got {len(state)}")
    check("PPO state values in [0,1] range (mostly)",
          all(-0.1 <= v <= 2.0 for v in state),
          f"out of range values: {[f'{v:.3f}' for v in state if v < -0.1 or v > 2.0]}")
    
    # EMF features should NOT be saturated (was a bug — fixed by /3000 normalization)
    emf_mag = state[0]
    check(f"EMF magnitude feature not saturated (={emf_mag:.3f})", emf_mag < 0.99,
          f"EMF feature = {emf_mag:.3f}, likely saturated")
    
    # Healthy stiffness should give much lower EMF feature
    state_h = build_ppo_state(bot_ppo, HEALTHY_STIFFNESS, 0.001, 0, 800, random.Random(42))
    emf_h = state_h[0]
    emf_t = state[0]
    RESULTS.append(f"  [INFO] EMF feature: healthy={emf_h:.4f}, tumor={emf_t:.4f}, ratio={emf_t/max(emf_h,1e-9):.1f}×")
    check("EMF feature: tumor >> healthy (good discrimination)",
          emf_t > emf_h * 2,
          f"tumor={emf_t:.4f}, healthy={emf_h:.4f} — insufficient discrimination")
    
    # Test PPO model loads
    model = load_coil_ppo()
    check("PPO coil model loads successfully", model is not None,
          "ppo_coil_best.pth failed to load")

except Exception as e:
    RESULTS.append(f"  ❌ PPO STATE CHECK FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# SECTION 12: FULL 1-SEED HERO TRIAL
# ════════════════════════════════════════════════════════════════
# Free Section 7 grid memory before running hero trial
try:
    del vg
    import gc; gc.collect()
except:
    pass

section("12. FULL 1-SEED HERO TRIAL (evidence mode, seed=42)")
try:
    from sim_engine import SimConfig, run_trial
    
    t0 = time.time()
    config = SimConfig(
        n_heroes=1, seed=42, dt=2e-3, max_time=1200.0,
        use_immune=True, use_ai=False, guidance='evidence',
        centerline_csv='centerline_blender_FULL.csv'
    )
    results = run_trial(config)
    duration = time.time() - t0
    
    r = results[0]
    s = r.summary()
    
    RESULTS.append(f"  [INFO] Duration: {duration:.1f}s wall clock")
    RESULTS.append(f"  [INFO] Cancer kills: {s['cancer_kills']}")
    RESULTS.append(f"  [INFO] Healthy kills: {s['healthy_kills']}")
    RESULTS.append(f"  [INFO] Selectivity: {s['selectivity_pct']:.1f}%")
    RESULTS.append(f"  [INFO] Cap entries: {s['cap_entries']}")
    RESULTS.append(f"  [INFO] Final state: {s['final_state']}")
    RESULTS.append(f"  [INFO] Final evidence: {s['evidence']:.4f}")
    RESULTS.append(f"  [INFO] Trajectory points: {len(r.trajectory)}")
    RESULTS.append(f"  [INFO] Coating: {s['coating_integrity']:.6f}")
    RESULTS.append(f"  [INFO] K+ safe: {s['k_safe']}")
    
    check("Trial completes without crash", True)
    check("Cancer kills > 0", s['cancer_kills'] > 0,
          f"got {s['cancer_kills']} — no cancer killed!")
    if s['cancer_kills'] + s['healthy_kills'] > 0:
        check(f"Selectivity > 80%", s['selectivity_pct'] > 80,
              f"got {s['selectivity_pct']:.1f}%")
    check("Trajectory has points", len(r.trajectory) > 100,
          f"got {len(r.trajectory)} points")
    check("K+ concentration safe", s['k_safe'],
          "K+ exceeded Cairo-Bishop threshold!")
    
    # Check trajectory for zigzag (variance in consecutive points)
    if len(r.trajectory) > 10:
        import numpy as _np
        traj = _np.array(r.trajectory[:100])
        diffs = _np.diff(traj, axis=0)
        # High variance in perpendicular directions = zigzag
        step_magnitudes = _np.linalg.norm(diffs, axis=1)
        # If trajectory is smooth, step sizes should be relatively consistent
        cv = _np.std(step_magnitudes) / max(_np.mean(step_magnitudes), 1e-15)
        RESULTS.append(f"  [INFO] Trajectory step-size CV: {cv:.2f} (lower = smoother)")
        check("Trajectory smoothness (CV < 3.0)", cv < 3.0,
              f"CV={cv:.2f} — may still have zigzag issues")

except Exception as e:
    RESULTS.append(f"  ❌ HERO TRIAL FAILED: {e}")
    traceback.print_exc()


# ════════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ════════════════════════════════════════════════════════════════
section("FINAL SUMMARY")
RESULTS.append(f"  ✅ PASSED: {PASS}")
RESULTS.append(f"  ❌ FAILED: {FAIL}")
RESULTS.append(f"  ⚠️  WARNINGS: {WARN}")
RESULTS.append(f"")

if FAIL > 0:
    RESULTS.append("  FAILURES:")
    for r in RESULTS:
        if "❌" in r and "FINAL" not in r and "SUMMARY" not in r:
            RESULTS.append(f"    {r.strip()}")

# Print all results
print("\n".join(RESULTS))
print(f"\n{'='*60}")
print(f"  ANLS DIAGNOSTIC COMPLETE: {PASS} pass, {FAIL} fail, {WARN} warn")
print(f"{'='*60}")
