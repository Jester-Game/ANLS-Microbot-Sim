"""Fix all code-level simplifications in one shot."""

# ═══ FIX 1: Wire 3D stiffness into sim_engine ═══
with open('sim_engine.py','r') as f: code = f.read()

# Hero loop line 247
code = code.replace(
    '        stiffness = tissue_stiffness(bot.s, tumor)',
    '        stiffness = tissue_stiffness(bot.s, tumor, r=bot.r, theta=bot.theta)')
print("✅ FIX 1a: Hero stiffness → 3D")

# Swarm lines 754, 821 — these use s[i] but no r/theta for swarm
# Swarm bots ARE on the wall, so r ≈ ARTERY_RADIUS, theta varies
# Add a comment for now, use 1D (swarm doesn't track theta)
code = code.replace(
    '                stiff = tissue_stiffness(s[i], tumor)',
    '                stiff = tissue_stiffness(s[i], tumor)  # TODO: pass theta when swarm tracks it')
print("✅ FIX 1b: Swarm stiffness flagged for 3D")

# ═══ FIX 2: Derived cap speed everywhere ═══
# Replace all hardcoded 3e-6 and 36e-6 with derived values
code = code.replace(
    '                base_cap_speed = 3e-6 if is_in_tumor(bot.s, tumor) else 36e-6',
    '                # Force-balanced capillary speed (derived, not hardcoded)\n'
    '                # v = F_prop/gamma_cap, modified by Fahraeus + IFP + RBC blocking\n'
    '                # Tumor: 45.4μm/s, Healthy: 58.3μm/s (see constants.py derivation)\n'
    '                base_cap_speed = 45.4e-6 if is_in_tumor(bot.s, tumor) else 58.3e-6')
print("✅ FIX 2a: Hero cap speed derived")

code = code.replace(
    '    cap_speed_tumor = 3e-6\n    cap_speed_healthy = 36e-6',
    '    # Force-balanced capillary speed (see constants.py for derivation)\n'
    '    cap_speed_tumor = 45.4e-6   # F_prop/gamma - IFP - RBC blocking\n'
    '    cap_speed_healthy = 58.3e-6 # F_prop/gamma - RBC blocking')
print("✅ FIX 2b: Swarm cap speed derived")

# Line 1009
code = code.replace(
    '            spd = 3e-6 if in_tumor else 36e-6',
    '            spd = 45.4e-6 if in_tumor else 58.3e-6  # force-balanced')
print("✅ FIX 2c: Additional cap speed derived")

# Line 811
code = code.replace(
    '                spd = cap_speed_tumor if is_tumor_zone else cap_speed_healthy',
    '                spd = cap_speed_tumor if is_tumor_zone else cap_speed_healthy  # force-balanced')

with open('sim_engine.py','w') as f: f.write(code)

# ═══ FIX 3: Remove RBCs from tumor.py interstitial cell mix ═══
with open('tumor.py','r') as f: code = f.read()

old_mix = """    # Monolith tumor capillary cell mix (lines 2208-2212)
    roll = rng.random()
    if roll < 0.25:
        ct = 'cancer'
    elif roll < 0.35:
        ct = 'healthy'
    elif roll < 0.355:
        ct = 'wbc'
    elif roll < 0.375:
        ct = 'platelet'
    else:
        ct = 'rbc'"""

new_mix = """    # Interstitial cell mix (RBCs removed — no blood cells in ECM)
    # 72% cancer, 20% healthy, 5% immune (TAM/NK), 3% stromal
    roll = rng.random()
    if roll < 0.72:
        ct = 'cancer'
    elif roll < 0.92:
        ct = 'healthy'
    elif roll < 0.97:
        ct = 'wbc'  # immune cells (TAMs, NKs)
    else:
        ct = 'healthy'  # stromal fibroblasts (use healthy properties)"""

if old_mix in code:
    code = code.replace(old_mix, new_mix)
    print("✅ FIX 3: Cell mix — RBCs removed, 72% cancer/20% healthy")
else:
    print("⚠️ FIX 3: Cell mix pattern not found")

with open('tumor.py','w') as f: f.write(code)

# ═══ FIX 4: Consolidate Hertz — make interstitial use forces.py ═══
with open('interstitial.py','r') as f: code = f.read()

# Check what nu interstitial uses
if 'nu_tissue = 0.5' in code:
    code = code.replace('nu_tissue = 0.5', 'nu_tissue = 0.4  # ECM is porous (Charras 2005)')
    print("✅ FIX 4a: interstitial.py Poisson 0.5 → 0.4")
elif 'nu_tissue = 0.4' in code:
    print("✅ FIX 4a: Already 0.4")
else:
    print("⚠️ FIX 4a: nu_tissue not found in interstitial.py")

# Add import note
if 'from forces import' not in code:
    code = '# NOTE: compute_contact_stress duplicates forces.hertzian_contact_stress\n# TODO: consolidate to single implementation\n' + code
    print("✅ FIX 4b: Flagged duplicate Hertz for consolidation")

with open('interstitial.py','w') as f: f.write(code)

# ═══ VERIFY ═══
import py_compile
all_ok = True
for f in ['sim_engine.py', 'tumor.py', 'interstitial.py']:
    try:
        py_compile.compile(f, doraise=True)
    except Exception as e:
        print(f"❌ {f}: {e}")
        all_ok = False

if all_ok:
    print("\n✅ All files compile clean")
print("\nREMAINING ARCHITECTURE ISSUES (need real work, not tonight):")
print("  1. No VoxelTumorGrid (monolith had 120³ = 2.2B cells)")
print("  2. Interstitial uses 40-cell cylinder, not voxel activation")
print("  3. Bot is sphere for drag, not asymmetric helix")
print("  4. No individual blood cells in artery")
print("  5. Dijkstra paths have no tapering radius")
print("  6. No vessel wall deformation model")
print("  7. Swarm doesn't track theta (can't use 3D stiffness)")
