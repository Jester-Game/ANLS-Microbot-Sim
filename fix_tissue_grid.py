"""Fix VoxelTumorGrid: adaptive size, healthy margin, correct ratios."""
import py_compile

with open('tumor.py','r') as f: code = f.read()

# Replace fixed VOXEL_SIZE and TUMOR_DIAMETER with adaptive
old_constants = '''    VOXEL_SIZE = 100e-6    # 100μm per voxel edge
    TUMOR_DIAMETER = 12e-3  # 1.2cm'''

new_constants = '''    # Adaptive: voxel size scales with tumor + 10mm healthy margin
    # Grid always 120³ for consistent RAM (~48MB)
    GRID_N = 120
    HEALTHY_MARGIN = 10e-3  # 10mm of healthy tissue around tumor'''

if old_constants in code:
    code = code.replace(old_constants, new_constants)
    print("✅ Replaced fixed constants with adaptive")

# Fix __init__ to compute voxel size from tumor radius
old_grid_n = '        n = int(self.TUMOR_DIAMETER / self.VOXEL_SIZE)  # ~120'
new_grid_n = '''        # Adaptive grid: covers tumor + healthy margin
        self.total_diameter = 2 * radius + self.HEALTHY_MARGIN
        self.VOXEL_SIZE = self.total_diameter / self.GRID_N
        self.CELLS_PER_VOXEL = int(self.CELLS_PER_M3 * self.VOXEL_SIZE**3)
        n = self.GRID_N'''

if old_grid_n in code:
    code = code.replace(old_grid_n, new_grid_n)
    print("✅ Adaptive voxel size from tumor radius + margin")

# Fix _populate to fill healthy tissue OUTSIDE tumor too
old_inside = '        inside = dist_norm <= 1.3'
new_inside = '''        inside_tumor = dist_norm <= 1.3  # tumor + infiltrating margin
        inside = np.ones_like(dist_norm, dtype=bool)  # ALL voxels get cells
        # Everything outside tumor gets healthy tissue'''

if old_inside in code:
    code = code.replace(old_inside, new_inside)
    print("✅ All voxels get cells (healthy outside tumor)")

# Fix zone masks to include healthy-only zone outside tumor
old_margin = "        margin = inside & (dist_norm > 1.0)"
new_margin = """        margin = inside_tumor & (dist_norm > 1.0)
        # NEW: healthy tissue zone outside tumor entirely
        healthy_zone = ~inside_tumor"""

if old_margin in code:
    code = code.replace(old_margin, new_margin)
    print("✅ Added healthy_zone outside tumor")

# Add healthy zone population after margin zone
old_zone_loop_end = """        for zone_name, mask, fracs in [
            ('core', core, zone_fracs['core']),
            ('viable', viable, zone_fracs['viable']),
            ('periph', periph, zone_fracs['periph']),
            ('margin', margin, zone_fracs['margin']),
        ]:"""

new_zone_loop_end = """        for zone_name, mask, fracs in [
            ('core', core, zone_fracs['core']),
            ('viable', viable, zone_fracs['viable']),
            ('periph', periph, zone_fracs['periph']),
            ('margin', margin, zone_fracs['margin']),
            ('healthy', healthy_zone, [0.00, 0.85, 0.02, 0.00, 0.13]),  # pure healthy tissue
        ]:"""

if old_zone_loop_end in code:
    code = code.replace(old_zone_loop_end, new_zone_loop_end)
    print("✅ Healthy zone: 85% healthy, 13% fibroblast, 2% immune, 0% cancer")

# Fix n_inside print to use inside_tumor
code = code.replace(
    'n_inside = inside.sum()',
    'n_inside = inside_tumor.sum()')

# Fix blob noise to use inside_tumor for shape
code = code.replace(
    'effective_radius = self.radius * blob_noise',
    'effective_radius = np.maximum(self.radius * blob_noise, self.VOXEL_SIZE)')

# Fix zone masks to use inside_tumor
code = code.replace(
    '        core = inside & (dist_norm <= 0.4)',
    '        core = inside_tumor & (dist_norm <= 0.4)')
code = code.replace(
    '        viable = inside & (dist_norm > 0.4) & (dist_norm <= 0.7)',
    '        viable = inside_tumor & (dist_norm > 0.4) & (dist_norm <= 0.7)')
code = code.replace(
    '        periph = inside & (dist_norm > 0.7) & (dist_norm <= 1.0)',
    '        periph = inside_tumor & (dist_norm > 0.7) & (dist_norm <= 1.0)')

# Fix necrotic core reduction to use inside_tumor
code = code.replace(
    '        n_cells[core] *= 0.6',
    '        n_cells[core] *= 0.6  # necrotic core has fewer cells')

with open('tumor.py','w') as f: f.write(code)

try:
    py_compile.compile('tumor.py', doraise=True)
    print("\n✅ Compiles clean")
except Exception as e:
    print(f"\n❌ {e}")
