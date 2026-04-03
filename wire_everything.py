"""Wire VoxelTumorGrid into interstitial + SLS viscoelastic + remove hardcoded."""
import py_compile, re

with open('sim_engine.py','r') as f: code = f.read()

# ═══ 1. Find and replace InterstitialNav creation with from_voxel_grid ═══
# Pattern: wherever InterstitialNav( is called, add voxel_grid option
# First check if there's already a from_voxel_grid call
if 'from_voxel_grid' not in code:
    # Add voxel_grid-aware interstitial creation
    # Find "from interstitial import" and add from_voxel_grid
    code = code.replace(
        'from interstitial import InterstitialNav',
        'from interstitial import InterstitialNav')  # keep as is, from_voxel_grid is classmethod

    # Find where InterstitialNav is instantiated
    # Replace direct instantiation with voxel_grid version
    old_nav_pattern = re.search(r'(\s+)(\w+)\s*=\s*InterstitialNav\(([^)]+)\)', code)
    if old_nav_pattern:
        indent = old_nav_pattern.group(1)
        varname = old_nav_pattern.group(2)
        args = old_nav_pattern.group(3)
        old_line = old_nav_pattern.group(0)
        
        # Build new code that tries voxel_grid first, falls back to random
        new_lines = f"""{indent}# Try VoxelTumorGrid first, fall back to random cells
{indent}if voxel_grid is not None:
{indent}    import numpy as np
{indent}    _bot_3d = [0.005, -0.052 + bot.s, -0.004]  # approximate 3D from arc-length
{indent}    {varname} = InterstitialNav.from_voxel_grid(
{indent}        voxel_grid, _bot_3d, stiffness, rng,
{indent}        max_time=25.0)
{indent}    if len({varname}.cells) == 0:
{indent}        {varname} = InterstitialNav({args})
{indent}        {varname}.populate(rng)
{indent}else:
{indent}    {varname} = InterstitialNav({args})
{indent}    {varname}.populate(rng)"""
        
        code = code.replace(old_line, new_lines)
        # Remove the separate populate call if it follows
        code = code.replace(f'{indent}{varname}.populate(rng)\n{indent}# Try VoxelTumorGrid', 
                           f'{indent}# Try VoxelTumorGrid')
        print("✅ 1. InterstitialNav wired to VoxelTumorGrid")
    else:
        print("⚠️ 1. InterstitialNav pattern not found — manual wire needed")
        # Show what we found
        for i, line in enumerate(code.split('\n')):
            if 'InterstitialNav(' in line:
                print(f'  Line {i+1}: {line.strip()[:80]}')
else:
    print("✅ 1. from_voxel_grid already in sim_engine")

# ═══ 2. Port SLS viscoelastic into interstitial.py ═══
with open('interstitial.py','r') as f: icode = f.read()

# Find the viscoelastic calculation
# Look for tau and avg_factor patterns
sls_done = False
for old_pattern in [
    'avg_factor = tau * (1 - math.exp(-contact_time / tau)) / contact_time',
    'avg_factor = tau',
    'avg_factor = 0.5',
]:
    if old_pattern in icode:
        # Replace with SLS
        new_sls = """# SLS Viscoelastic: σ(t) = σ_0 × (1 - β × (1 - exp(-t/τ)))
        # Fung 1993, τ=0.3s, β=0.4 (retains 60% at steady state)
        sls_tau = 0.3   # tissue relaxation time
        sls_beta = 0.4  # fractional relaxation
        avg_factor = 1.0 - sls_beta * (1.0 - math.exp(-contact_time / sls_tau))"""
        icode = icode.replace(old_pattern, new_sls)
        sls_done = True
        print("✅ 2. SLS viscoelastic ported to interstitial.py")
        break

if not sls_done:
    # Find any line with tau and exp
    for i, line in enumerate(icode.split('\n')):
        if 'avg_factor' in line or ('tau' in line and 'exp' in line):
            print(f"  interstitial.py:{i+1}: {line.strip()[:80]}")

with open('interstitial.py','w') as f: f.write(icode)

# ═══ 3. Move hardcoded cap speeds to constants ═══
# Already partially done — verify no raw 3e-6 or 36e-6 remain
remaining_hardcoded = []
for i, line in enumerate(code.split('\n')):
    s = line.strip()
    if s.startswith('#'): continue
    if '3e-6' in s and 'cap' in s.lower() and '45.4e-6' not in s:
        remaining_hardcoded.append((i+1, s[:80]))
    if '36e-6' in s and '58.3e-6' not in s:
        remaining_hardcoded.append((i+1, s[:80]))
    if '170e-6' in s or '0.170' in s:
        remaining_hardcoded.append((i+1, s[:80]))

if remaining_hardcoded:
    print(f"⚠️ 3. {len(remaining_hardcoded)} hardcoded values remain:")
    for ln, txt in remaining_hardcoded:
        print(f"  Line {ln}: {txt}")
else:
    print("✅ 3. No hardcoded cap/swarm velocities found")

with open('sim_engine.py','w') as f: f.write(code)

# ═══ VERIFY ═══
all_ok = True
for f in ['sim_engine.py','interstitial.py','tumor.py','constants.py','forces.py','bot.py']:
    try:
        py_compile.compile(f, doraise=True)
    except Exception as e:
        print(f"❌ {f}: {e}")
        all_ok = False

print(f"\n{'✅ All compile' if all_ok else '❌ Fix errors'}")
