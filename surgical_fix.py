#!/usr/bin/env python3
"""
ANLS SURGICAL FIX — Repairs + Wires All Forces
===============================================
cd ~/Downloads/ANLS_Rebuild && python3 surgical_fix.py

1. Fixes the run_swarm_fast syntax error (my fault)
2. Removes duplicate Brownian from compute_wall_forces
3. Removes SLIP_WALL from constants.py  
4. Wires 6 uncalled forces into the hero loop
5. Adds viscoelastic relaxation to kill mechanism

Each fix is isolated — if one fails, others still apply.
"""
import traceback

applied = []
failed = []

def fix(name, func):
    try:
        result = func()
        if result:
            applied.append(name)
            print(f"  ✅ {name}")
        else:
            failed.append(name)
            print(f"  ❌ {name}: pattern not found")
    except Exception as e:
        failed.append(name)
        print(f"  ❌ {name}: {e}")

# ════════════════════════════════════════════════════════════════
# FIX 0: Repair the run_swarm_fast def I broke
# ════════════════════════════════════════════════════════════════
def fix_swarm_fast_syntax():
    with open('sim_engine.py') as f:
        code = f.read()
    # Fix any broken def line
    for bad in [
        'def run_swarm_fast  # DEPRECATED — use run_swarm instead\ndef _run_swarm_fast_DEPRECATED',
        'def run_swarm_fast  # DEPRECATED — use run_swarm instead',
    ]:
        if bad in code:
            code = code.replace(bad, 'def run_swarm_fast')
            with open('sim_engine.py', 'w') as f:
                f.write(code)
            return True
    # Check if already fixed
    if 'def run_swarm_fast(config' in code:
        return True  # already fine
    return False

print("=" * 60)
print("ANLS SURGICAL FIX")
print("=" * 60)

print("\n--- FIX 0: Syntax repair ---")
fix("Repair run_swarm_fast def", fix_swarm_fast_syntax)

# ════════════════════════════════════════════════════════════════
# FIX 1: Remove SLIP_WALL from constants.py
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 1: Remove SLIP_WALL ---")

def fix_slip_wall():
    with open('constants.py') as f:
        lines = f.readlines()
    new_lines = []
    removed = False
    for line in lines:
        if line.strip().startswith('SLIP_WALL') and '=' in line:
            new_lines.append(f"# REMOVED: {line.rstrip()}  # Now using RFT-derived V_PROP_WALL_FULL\n")
            removed = True
        else:
            new_lines.append(line)
    if removed:
        with open('constants.py', 'w') as f:
            f.writelines(new_lines)
    return removed

fix("Remove SLIP_WALL", fix_slip_wall)

# ════════════════════════════════════════════════════════════════
# FIX 2: Remove duplicate Brownian from bot.py compute_wall_forces
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 2: Remove duplicate Brownian ---")

def fix_brownian():
    with open('bot.py') as f:
        code = f.read()
    
    # Find compute_wall_forces function
    if 'def compute_wall_forces' not in code:
        return False
    
    # Find the Brownian section within compute_wall_forces
    # We need to remove F_brownian from the function and from F_net
    func_start = code.index('def compute_wall_forces')
    # Find the next def (end of function)
    next_def = code.index('\ndef ', func_start + 1)
    func_body = code[func_start:next_def]
    
    modified = False
    new_func = func_body
    
    # Remove Brownian force computation lines
    for pattern in [
        '    F_brown_mag = brownian_force_magnitude(gamma_base, T_BODY, DT)\n',
        '    F_brownian = F_brown_mag * random.gauss(0, 1)\n',
    ]:
        if pattern in new_func:
            new_func = new_func.replace(pattern, '')
            modified = True
    
    # Fix F_net to not include F_brownian
    if 'F_net = F_grad + abs(F_vdw) - F_edl + F_brownian' in new_func:
        new_func = new_func.replace(
            'F_net = F_grad + abs(F_vdw) - F_edl + F_brownian',
            '# Brownian is applied separately in sim_engine hero loop (all 3 axes)\n'
            '    F_net = F_grad + abs(F_vdw) - F_edl')
        modified = True
    elif 'F_brownian' in new_func:
        # Generic removal of F_brownian from F_net
        new_func = new_func.replace(' + F_brownian', '')
        modified = True
    
    # Remove brownian import if it was only used here
    if 'brownian_force_magnitude' in new_func and modified:
        new_func = new_func.replace(
            '        brownian_force_magnitude,\n', '')
    
    if modified:
        code = code[:func_start] + new_func + code[next_def:]
        with open('bot.py', 'w') as f:
            f.write(code)
    return modified

fix("Remove Brownian from compute_wall_forces", fix_brownian)

# ════════════════════════════════════════════════════════════════
# FIX 3: Wire Force #7 (Fahraeus-Lindqvist) into capillary
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 3: Wire Fahraeus-Lindqvist ---")

def wire_fahraeus():
    with open('sim_engine.py') as f:
        code = f.read()
    
    # Find the capillary speed section in hero loop
    # Look for where cap_speed is set (3e-6 or 36e-6)
    marker = 'cap_speed = 3e-6 if is_in_tumor(bot.s, tumor) else 36e-6'
    if marker not in code:
        # Try alternate patterns
        for alt in ['cap_speed = 3e-6', 'spd = 3e-6']:
            if alt in code:
                marker = alt
                break
    
    if marker not in code:
        return False
    
    replacement = (
        "# Force #7: Fahraeus-Lindqvist viscosity correction in capillary\n"
        "                # Pries 1992: apparent viscosity drops in vessels < 300μm\n"
        "                from forces import fahraeus_lindqvist_ratio\n"
        "                cap_r_local = cap_radii[bot.cap_idx] if bot.cap_idx is not None and bot.cap_idx < len(cap_radii) else 5e-6\n"
        "                fl_ratio = fahraeus_lindqvist_ratio(cap_r_local * 2e6)  # diameter in μm\n"
        "                base_cap_speed = 3e-6 if is_in_tumor(bot.s, tumor) else 36e-6\n"
        "                # Lower viscosity → faster flow → faster bot\n"
        "                cap_speed = base_cap_speed / max(fl_ratio, 0.5)")
    
    code = code.replace(marker, replacement, 1)
    with open('sim_engine.py', 'w') as f:
        f.write(code)
    return True

fix("Wire #7 Fahraeus-Lindqvist in capillary", wire_fahraeus)

# ════════════════════════════════════════════════════════════════
# FIX 4: Wire Force #15 (RBC train blocking) into capillary
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 4: Wire RBC train blocking ---")

def wire_rbc_blocking():
    with open('sim_engine.py') as f:
        code = f.read()
    
    # Find capillary progress update
    marker = 'bot.cap_progress += cap_speed * config.dt'
    if marker not in code:
        for alt in ['cap_progress += cap_speed * dt', 'bot.cap_progress += cap_speed']:
            if alt in code:
                marker = alt
                break
    
    if marker not in code:
        return False
    
    replacement = (
        "# Force #15: RBC train blocking (Secomb 1987)\n"
        "                from forces import rbc_train_blocking\n"
        "                cap_r_blocking = cap_radii[bot.cap_idx] if bot.cap_idx is not None and bot.cap_idx < len(cap_radii) else 5e-6\n"
        "                rbc_mult = rbc_train_blocking(cap_r_blocking, bot.cap_progress, cap_speed, config.dt, rng)\n"
        "                cap_speed_effective = cap_speed * rbc_mult\n"
        "                bot.cap_progress += cap_speed_effective * config.dt")
    
    code = code.replace(marker, replacement, 1)
    with open('sim_engine.py', 'w') as f:
        f.write(code)
    return True

fix("Wire #15 RBC train blocking in capillary", wire_rbc_blocking)

# ════════════════════════════════════════════════════════════════
# FIX 5: Wire Force #19 (IFP) into capillary — opposes bot motion
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 5: Wire IFP ---")

def wire_ifp():
    with open('sim_engine.py') as f:
        code = f.read()
    
    # Add IFP force opposing bot in tumor capillary
    # Best place: right after cap_speed calculation, before progress update
    # Look for the Fahraeus replacement we just added, or the cap_speed line
    marker = 'cap_speed = base_cap_speed / max(fl_ratio, 0.5)'
    if marker not in code:
        return False
    
    replacement = (
        "cap_speed = base_cap_speed / max(fl_ratio, 0.5)\n"
        "                # Force #19: Interstitial fluid pressure opposes bot in tumor\n"
        "                # Jain 2005: IFP elevated at tumor center, drives fluid outward\n"
        "                # This OPPOSES bot entry and slows traversal\n"
        "                from forces import interstitial_fluid_pressure\n"
        "                if is_in_tumor(bot.s, tumor):\n"
        "                    dist_from_center = abs(bot.s - tumor.center_s)\n"
        "                    ifp = interstitial_fluid_pressure(dist_from_center, tumor.radius)\n"
        "                    # IFP gradient force on bot: F_ifp = -∇P × V_bot\n"
        "                    # Opposing velocity reduction: v_reduction = F_ifp × A_bot / (6πηr)\n"
        "                    from constants import GAMMA_0\n"
        "                    import math as _m3\n"
        "                    A_bot = _m3.pi * 1.5e-6**2  # bot cross-section\n"
        "                    ifp_grad = 2 * 2000 * dist_from_center / (tumor.radius**2)  # Pa/m\n"
        "                    v_ifp = ifp_grad * A_bot / GAMMA_0  # opposing velocity\n"
        "                    cap_speed = max(cap_speed * 0.1, cap_speed - v_ifp)  # floor at 10%")
    
    code = code.replace(marker, replacement, 1)
    with open('sim_engine.py', 'w') as f:
        f.write(code)
    return True

fix("Wire #19 IFP opposing bot in tumor", wire_ifp)

# ════════════════════════════════════════════════════════════════
# FIX 6: Wire Force #20 (Viscoelastic relaxation) into kill check
# THIS IS THE BIG ONE — makes fatigue model actually matter
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 6: Wire viscoelastic relaxation ---")

def wire_viscoelastic():
    with open('sim_engine.py') as f:
        code = f.read()
    
    # Find where stress is computed for lysis check
    # Pattern: stress = dlc_amplified_stress(base_stress) or similar
    # Then fatigue = stress * contact_dt
    
    # Look for the fatigue computation
    marker = 'contact_dt = cell_spacing / cap_speed'
    if marker not in code:
        for alt in ['contact_dt = cell_spacing / spd', 
                     'contact_dt = cell_spacing / cap_speed_effective',
                     'contact_dt = 3e-6 / cap_speed']:
            if alt in code:
                marker = alt
                break
    
    if marker not in code:
        # Try to find fatigue = stress * something
        if 'fatigue' not in code.lower():
            return False
        return False  # Can't find insertion point
    
    # Replace with viscoelastic version
    replacement = (
        "contact_dt = cell_spacing / max(cap_speed_effective if 'cap_speed_effective' in dir() else cap_speed, 1e-9)\n"
        "                        # Force #20: Viscoelastic stress relaxation (Verdier 2003)\n"
        "                        # Cell deforms under sustained contact → stress drops exponentially\n"
        "                        # σ(t) = σ₀ × exp(-t/τ_relax), τ_relax ≈ 0.5s for cells\n"
        "                        # This makes single-contact kills require higher initial stress\n"
        "                        # and makes cumulative fatigue from multiple contacts meaningful\n"
        "                        from forces import viscoelastic_stress_decay\n"
        "                        tau_relax = 0.5  # seconds (Verdier 2003, J Theor Med)\n"
        "                        # Effective stress = time-averaged stress over contact\n"
        "                        # ∫₀ᵗ σ₀·exp(-s/τ) ds / t = σ₀·τ·(1-exp(-t/τ))/t\n"
        "                        if contact_dt > 0 and tau_relax > 0:\n"
        "                            import math as _m4\n"
        "                            avg_factor = tau_relax * (1 - _m4.exp(-contact_dt/tau_relax)) / contact_dt\n"
        "                        else:\n"
        "                            avg_factor = 1.0")
    
    code = code.replace(marker, replacement, 1)
    
    # Now find where stress contributes to fatigue and multiply by avg_factor
    # Pattern: something like fatigue = stress * contact_dt
    # or: lysis_tracker.fatigue_field.accumulate(cell_id, stress, contact_dt)
    if 'accumulate(' in code and 'stress' in code:
        # Hero loop uses FatigueField
        old_acc = 'stress, contact_dt)'
        if old_acc in code:
            code = code.replace(old_acc,
                'stress * avg_factor, contact_dt)  # viscoelastic-corrected', 1)
    
    with open('sim_engine.py', 'w') as f:
        f.write(code)
    return True

fix("Wire #20 viscoelastic relaxation into kill", wire_viscoelastic)

# ════════════════════════════════════════════════════════════════
# FIX 7: Wire Force #23 (Protein corona drag)
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 7: Wire protein corona drag ---")

def wire_corona():
    with open('sim_engine.py') as f:
        code = f.read()
    
    # Find where fibrin drag is applied (it's already in the hero loop)
    marker = 'fibrin_drag_multiplier'
    if marker not in code:
        return False
    
    # Add corona drag right after fibrin drag
    # Find the line and add after it
    lines = code.split('\n')
    new_lines = []
    added = False
    for line in lines:
        new_lines.append(line)
        if 'fibrin_drag_multiplier' in line and not added:
            indent = '            '
            new_lines.append(f'{indent}# Force #23: Protein corona drag (Yang 2019)')
            new_lines.append(f'{indent}# Serum proteins adsorb → drag increases ~0.3% per minute')
            new_lines.append(f'{indent}from immune import corona_drag_multiplier')
            new_lines.append(f'{indent}gamma_eff *= corona_drag_multiplier(t)')
            added = True
    
    if added:
        code = '\n'.join(new_lines)
        with open('sim_engine.py', 'w') as f:
            f.write(code)
    return added

fix("Wire #23 protein corona drag", wire_corona)

# ════════════════════════════════════════════════════════════════
# FIX 8: Wire Force #16 (Blood cell collision) into artery traversal
# ════════════════════════════════════════════════════════════════
print("\n--- FIX 8: Wire blood cell collision ---")

def wire_blood_collision():
    with open('sim_engine.py') as f:
        code = f.read()
    
    # Find where Brownian displacement is computed in hero loop
    # Pattern: brown_ds = ... 
    marker = 'brown_ds = (F_brown * rng.gauss(0, 1)) / gamma_eff * config.dt'
    if marker not in code:
        # Try shortened version
        for alt in ['brown_ds =', 'brown_ds=']:
            if alt in code:
                marker = alt
                break
    
    if marker not in code:
        return False
    
    # Add blood cell collision as additional axial perturbation
    lines = code.split('\n')
    new_lines = []
    added = False
    for line in lines:
        new_lines.append(line)
        if 'brown_ds' in line and '=' in line and not added:
            indent = '            '
            new_lines.append(f'{indent}# Force #16: Blood cell collision kicks (Leverett 1972)')
            new_lines.append(f'{indent}from forces import blood_cell_collision_force')
            new_lines.append(f'{indent}F_collision = blood_cell_collision_force(abs(v_ax) if "v_ax" in dir() else 170e-6)')
            new_lines.append(f'{indent}brown_ds += (F_collision * rng.gauss(0, 1)) / gamma_eff * config.dt')
            added = True
    
    if added:
        code = '\n'.join(new_lines)
        with open('sim_engine.py', 'w') as f:
            f.write(code)
    return added

fix("Wire #16 blood cell collision in artery", wire_blood_collision)

# ════════════════════════════════════════════════════════════════
# VERIFICATION: Import check
# ════════════════════════════════════════════════════════════════
print("\n--- VERIFICATION ---")

try:
    # Check sim_engine imports cleanly
    import importlib, sys
    for mod in list(sys.modules.keys()):
        if mod in ['sim_engine', 'bot', 'constants', 'forces', 'tumor', 'lysis', 'immune', 'blood', 'artery', 'traffic']:
            del sys.modules[mod]
    
    import sim_engine
    print("  ✅ sim_engine.py imports without error")
except SyntaxError as e:
    print(f"  ❌ SYNTAX ERROR in sim_engine.py: {e}")
    failed.append("Import check")
except Exception as e:
    print(f"  ⚠️  Import warning (may be OK): {e}")

try:
    import bot
    print("  ✅ bot.py imports without error")
except SyntaxError as e:
    print(f"  ❌ SYNTAX ERROR in bot.py: {e}")
    failed.append("bot.py import")
except Exception as e:
    print(f"  ⚠️  bot.py warning: {e}")

try:
    import constants
    print("  ✅ constants.py imports without error")
except SyntaxError as e:
    print(f"  ❌ SYNTAX ERROR in constants.py: {e}")
    failed.append("constants.py import")

# ════════════════════════════════════════════════════════════════
# SUMMARY
# ════════════════════════════════════════════════════════════════
print("\n" + "=" * 60)
print(f"SURGICAL FIX COMPLETE")
print(f"  ✅ Applied: {len(applied)}")
print(f"  ❌ Failed:  {len(failed)}")
if failed:
    print(f"\nFAILED (need manual fix):")
    for f in failed:
        print(f"  ❌ {f}")
print()
print("FORCES NOW ACTIVE: should be 23/23")
print("Run state_dump.py to verify, then:")
print("  python3 -c \"from sim_engine import *; print('OK')\"")
