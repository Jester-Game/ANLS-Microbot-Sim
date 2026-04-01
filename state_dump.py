#!/usr/bin/env python3
"""
ANLS State Dump — Run this, paste output to audit chat.
Shows: entry logic, evidence model, kill math, branch data, all in one shot.

cd ~/Downloads/ANLS_Rebuild && python3 state_dump.py
"""
import os

files = ['constants.py', 'sim_engine.py', 'bot.py', 'tumor.py', 'lysis.py', 'forces.py']

print("=" * 70)
print("ANLS STATE DUMP — current code snapshot for audit")
print("=" * 70)

# File sizes
print("\n--- FILE SIZES ---")
for f in files + ['immune.py', 'blood.py', 'artery.py', 'traffic.py', 'ppo_integration.py']:
    if os.path.exists(f):
        lines = sum(1 for _ in open(f))
        print(f"  {f:25s} {lines:5d} lines")
    else:
        print(f"  {f:25s} MISSING")

# Key constants
print("\n--- KEY CONSTANTS ---")
try:
    import constants as c
    pairs = [
        ('BOT_R', c.BOT_R), ('BOT_MASS', c.BOT_MASS), ('R_EFF', getattr(c, 'R_EFF', 'MISSING')),
        ('GAMMA_0', c.GAMMA_0), ('M_SAT', c.M_SAT), ('MAG_MOM', c.MAG_MOM),
        ('F_GRAD', getattr(c, 'F_GRAD', 'MISSING')), ('F_GRAD_0', getattr(c, 'F_GRAD_0', 'MISSING')),
        ('V_CENTER', c.V_CENTER), ('TAU_Y', c.TAU_Y),
        ('TUMOR_STIFFNESS', c.TUMOR_STIFFNESS), ('HEALTHY_STIFFNESS', c.HEALTHY_STIFFNESS),
        ('DLC_AMPLIFICATION', c.DLC_AMPLIFICATION), ('E_DLC', c.E_DLC),
        ('EVIDENCE_THRESHOLD', c.EVIDENCE_THRESHOLD),
        ('LYSIS_CANCER_PA', c.LYSIS_CANCER_PA), ('LYSIS_CANCER_TIME', c.LYSIS_CANCER_TIME),
        ('LYSIS_HEALTHY_PA', c.LYSIS_HEALTHY_PA), ('LYSIS_HEALTHY_TIME', c.LYSIS_HEALTHY_TIME),
        ('FATIGUE_DECAY', getattr(c, 'FATIGUE_DECAY', 'MISSING')),
        ('FILL_FRACTION', getattr(c, 'FILL_FRACTION', 'MISSING')),
        ('SLIP_WALL', getattr(c, 'SLIP_WALL', 'MISSING')),
        ('V_PROP_WALL_FULL', getattr(c, 'V_PROP_WALL_FULL', 'MISSING')),
        ('COMPLIANCE_AMP', c.COMPLIANCE_AMP),
        ('DT', c.DT),
    ]
    for name, val in pairs:
        print(f"  {name:25s} = {val}")
except Exception as e:
    print(f"  ERROR importing constants: {e}")

# SimConfig — check for guidance field
print("\n--- SIMCONFIG FIELDS ---")
try:
    from sim_engine import SimConfig
    sc = SimConfig()
    for attr in sorted(vars(sc)):
        print(f"  {attr:25s} = {getattr(sc, attr)}")
except Exception as e:
    print(f"  ERROR: {e}")

# Entry logic — extract the exact lines
print("\n--- ENTRY LOGIC (sim_engine.py hero loop) ---")
try:
    with open('sim_engine.py') as f:
        lines = f.readlines()
    # Find entry probability section
    in_entry = False
    for i, line in enumerate(lines):
        # Look for evidence threshold or entry_prob or Murray
        if any(kw in line for kw in ['evidence >= ', 'EVIDENCE_THRESHOLD', 'entry_prob', 
                                       'Murray', 'murray', 'flow_frac', 'sigmoid',
                                       'guidance', 'compute_entry', 'p_steer',
                                       'enter = rng', 'enter = ppo']):
            # Print surrounding context
            start = max(0, i - 2)
            end = min(len(lines), i + 8)
            if not in_entry:
                print(f"\n  [around line {i+1}]")
            for j in range(start, end):
                marker = " >> " if j == i else "    "
                print(f"  {marker}{j+1:4d}: {lines[j].rstrip()}")
            in_entry = True
            print()
        else:
            in_entry = False
except Exception as e:
    print(f"  ERROR: {e}")

# Evidence model in bot.py
print("\n--- EVIDENCE MODEL (bot.py) ---")
try:
    with open('bot.py') as f:
        lines = f.readlines()
    for i, line in enumerate(lines):
        if 'def update_evidence' in line or 'E_wall' in line or 'evidence +=' in line:
            start = max(0, i - 1)
            end = min(len(lines), i + 12)
            for j in range(start, end):
                print(f"  {j+1:4d}: {lines[j].rstrip()}")
            print()
except Exception as e:
    print(f"  ERROR: {e}")

# Branch data
print("\n--- BRANCH DATA ---")
try:
    with open('sim_engine.py') as f:
        code = f.read()
    # Find branch_s or cap_positions
    for keyword in ['branch_s', 'branch_r', 'branch_is_tumor', 'cap_positions', 'ARTERIOLE']:
        if keyword in code:
            idx = code.index(keyword)
            snippet = code[max(0, idx-20):idx+200]
            # Just first 100 chars
            print(f"  Found '{keyword}': ...{snippet[:150].strip()}...")
            print()
except:
    pass

# Kill math verification
print("\n--- KILL MATH CHECK ---")
try:
    import math
    E_DLC = c.E_DLC
    E_tumor = c.TUMOR_STIFFNESS
    E_healthy = c.HEALTHY_STIFFNESS
    F_GRAD = getattr(c, 'F_GRAD_0', getattr(c, 'F_GRAD', 1.054e-10))
    BOT_R = c.BOT_R
    DLC = c.DLC_AMPLIFICATION
    
    for label, E_t in [('Tumor 12kPa', E_tumor), ('Healthy 500Pa', E_healthy), ('Healthy 5kPa', 5000)]:
        nu_b, nu_t = 0.3, 0.4
        E_star = 1.0 / ((1-nu_b**2)/E_DLC + (1-nu_t**2)/E_t)
        cell_r = 7.5e-6
        R_star = (BOT_R * cell_r) / (BOT_R + cell_r)
        overlap = (3*F_GRAD / (4*E_star*math.sqrt(R_star)))**(2/3)
        F_h = (4/3)*E_star*math.sqrt(R_star)*overlap**1.5
        sigma = (6*F_h*E_star**2 / (math.pi**3 * R_star**2))**(1/3)
        stress = sigma * DLC
        fatigue = stress * 1.0  # 1s contact
        thresh_c = c.LYSIS_CANCER_PA * c.LYSIS_CANCER_TIME
        thresh_h = c.LYSIS_HEALTHY_PA * c.LYSIS_HEALTHY_TIME
        print(f"  {label}: σ_DLC={stress:.0f}Pa  fatigue={fatigue:.0f}  "
              f"vs cancer={thresh_c:.0f}({'KILL' if fatigue>thresh_c else 'safe'})  "
              f"vs healthy={thresh_h:.0f}({'KILL' if fatigue>thresh_h else 'safe'})")
except Exception as e:
    print(f"  ERROR: {e}")

# Hertz formula check - is it full or simplified?
print("\n--- HERTZ FORMULA IN forces.py ---")
try:
    with open('forces.py') as f:
        code = f.read()
    if 'sigma_max' in code or '6*F' in code or 'pi**3' in code:
        print("  ✅ Full Hertz σ_max formula found")
    elif 'E_star * math.sqrt(overlap / R_star)' in code:
        print("  ⚠️  Still using simplified E*√(δ/R*) — needs full formula")
    else:
        print("  ? Could not determine Hertz formula version")
    
    # Check for correct vdW sign
    if 'abs(F_vdw)' in code or '# toward wall' in code.split('van_der_waals')[0] if 'van_der_waals' in code else False:
        print("  ✅ vdW sign appears corrected")
except:
    pass

# Check what forces are actually CALLED in hero loop
print("\n--- FORCES CALLED IN HERO LOOP ---")
try:
    with open('sim_engine.py') as f:
        code = f.read()
    force_names = [
        'magnetic_torque', 'helical_propulsion', 'magnetic_gradient',
        'stokes_drag', 'casson_viscosity', 'womersley_velocity',
        'fahraeus_lindqvist', 'hertzian_contact', 'dlc_amplified',
        'wall_friction', 'van_der_waals', 'dlvo_electrostatic',
        'glycocalyx', 'brownian_force', 'rbc_train_blocking',
        'blood_cell_collision', 'immune_adhesion', 'gravitational',
        'interstitial_fluid_pressure', 'viscoelastic_stress',
        'cumulative_fatigue', 'lubrication_drag', 'protein_corona',
    ]
    for fn in force_names:
        called = fn in code
        marker = "✅" if called else "❌"
        print(f"  {marker} {fn}")
except:
    pass

print("\n" + "=" * 70)
print("END STATE DUMP")
print("=" * 70)
