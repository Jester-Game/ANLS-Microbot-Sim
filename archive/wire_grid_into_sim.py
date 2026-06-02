"""Wire VoxelTumorGrid into sim_engine.py and interstitial.py"""
import py_compile

# ═══ 1. Wire into sim_engine.py ═══
with open('sim_engine.py','r') as f: code = f.read()

# Add VoxelTumorGrid import
if 'VoxelTumorGrid' not in code:
    code = code.replace(
        'from tumor import TumorConfig, tissue_stiffness, is_in_tumor, cell_at_position',
        'from tumor import TumorConfig, tissue_stiffness, is_in_tumor, cell_at_position, VoxelTumorGrid')
    if 'from tumor import' in code and 'VoxelTumorGrid' not in code:
        code = code.replace('from tumor import', 'from tumor import VoxelTumorGrid,\n    ')
    print("  Added VoxelTumorGrid import")

# Add grid creation in run_trial after tumor config
old_trial = '    tumor = TumorConfig(center_s=config.tumor_s_absolute)'
new_trial = '''    tumor = TumorConfig(center_s=config.tumor_s_absolute)
    # Create 3D VoxelTumorGrid (120³, ~2.2B cells, ~48MB)
    # Tumor center in 3D: offset from artery at tumor arc-length position
    tumor_3d_center = [0.005, -0.052, -0.004]  # approximate from Blender coords
    voxel_grid = VoxelTumorGrid(center_3d=tumor_3d_center, radius=0.006, seed=config.seed)'''

if old_trial in code and 'VoxelTumorGrid(' not in code:
    code = code.replace(old_trial, new_trial)
    print("  Added VoxelTumorGrid creation in run_trial")
elif 'VoxelTumorGrid(' in code:
    print("  VoxelTumorGrid already in run_trial")

# Pass voxel_grid to hero trial
old_hero_call = 'result = run_hero_trial(config, centerline, tumor, hero_seed, cap_positions, cap_radii)'
new_hero_call = 'result = run_hero_trial(config, centerline, tumor, hero_seed, cap_positions, cap_radii, voxel_grid=voxel_grid)'
if old_hero_call in code:
    code = code.replace(old_hero_call, new_hero_call)
    print("  Passing voxel_grid to hero trial")

# Update run_hero_trial signature
old_sig = 'def run_hero_trial(config: SimConfig, centerline: list,'
if old_sig in code:
    # Find the full signature
    sig_start = code.index(old_sig)
    sig_end = code.index(':', sig_start + len(old_sig)) + 1
    old_full = code[sig_start:sig_end]
    if 'voxel_grid' not in old_full:
        new_full = old_full.replace(') -> TrialResult:', ', voxel_grid=None) -> TrialResult:')
        if new_full == old_full:
            new_full = old_full.replace('):', ', voxel_grid=None):')
        code = code.replace(old_full, new_full)
        print("  Added voxel_grid param to run_hero_trial")

# Wire interstitial to use voxel_grid for cell activation
old_interstitial_call = 'Interstitial:'
if old_interstitial_call in code:
    # Find the interstitial section and add voxel_grid lysis recording
    code = code.replace(
        '                    bot.cancer_kills +=',
        '                    if voxel_grid is not None and hasattr(bot, "pos_3d"):\n'
        '                        voxel_grid.record_lysis(bot.pos_3d, "cancer", 1)\n'
        '                    bot.cancer_kills +=')
    print("  Wired voxel_grid.record_lysis into kill recording")

with open('sim_engine.py','w') as f: f.write(code)

# ═══ 2. Verify all files ═══
errors = []
for f in ['sim_engine.py', 'tumor.py', 'interstitial.py', 'constants.py', 'bot.py', 'forces.py']:
    try:
        py_compile.compile(f, doraise=True)
    except Exception as e:
        errors.append(f"{f}: {e}")
        print(f"  ❌ {f}: {e}")

if not errors:
    print("\n✅ All files compile clean")
else:
    print(f"\n❌ {len(errors)} syntax errors")
