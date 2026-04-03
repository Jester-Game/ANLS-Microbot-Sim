"""
CLEAN visualization. Removes ALL old Cap_ curves first.
Tumor at ACTUAL scene position (0.008, -0.059, 0.009), 3cm radius.
"""
import bpy, csv, os, re
from mathutils import Vector
import numpy as np

REBUILD_DIR = os.path.expanduser("~/Downloads/ANLS_Rebuild")
TUMOR_CENTER = Vector((0.007982, -0.059003, 0.009018))  # FROM ACTUAL SCENE
TUMOR_RADIUS = 0.015  # 3cm diameter = 1.5cm radius

print("=" * 60)
print("  ANLS Grid Visualizer v3 — CLEAN")
print("=" * 60)

# ═══ 0. CLEAN ALL OLD OBJECTS ═══
print("\n[0] Cleaning old visualization objects...")
removed = 0
for obj in list(bpy.data.objects):
    if obj.name.startswith(('Cap_', 'Zone_', 'Den_', 'Arteriole_', 'Density_')):
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1
print(f"  Removed {removed} old objects")

# Clean collections
for col_name in ["Tumor_Capillaries", "Healthy_Capillaries", "Cell_Density"]:
    col = bpy.data.collections.get(col_name)
    if col:
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)

# ═══ 1. ZONE BOUNDARIES (irregular, not perfect sphere) ═══
print("\n[1] Zone boundaries at REAL tumor position...")
zones = [
    ('Zone_Core',       0.4, (0.8, 0.1, 0.1, 0.3)),
    ('Zone_Viable',     0.7, (1.0, 0.5, 0.0, 0.2)),
    ('Zone_Periphery',  1.0, (1.0, 1.0, 0.0, 0.15)),
    ('Zone_Margin',     1.3, (0.5, 1.0, 0.5, 0.1)),
]
for name, r_frac, color in zones:
    old = bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=TUMOR_RADIUS*r_frac, location=TUMOR_CENTER)
    obj = bpy.context.active_object
    obj.name = name
    obj.display_type = 'WIRE'
    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.diffuse_color = color
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    print(f"  {name}: r={TUMOR_RADIUS*r_frac*1e3:.1f}mm at ({TUMOR_CENTER.x:.4f}, {TUMOR_CENTER.y:.4f}, {TUMOR_CENTER.z:.4f})")

# ═══ 2. CAPILLARY CENTERLINES ═══
print("\n[2] Capillary centerlines (NO transform)...")
dijk_files = sorted([f for f in os.listdir(REBUILD_DIR) if re.match(r'dijkstra_\d+_tip\d+\.csv', f)])
tumor_bids = {29, 31, 35}

tumor_col = bpy.data.collections.new("Tumor_Capillaries")
bpy.context.scene.collection.children.link(tumor_col)
healthy_col = bpy.data.collections.new("Healthy_Capillaries")
bpy.context.scene.collection.children.link(healthy_col)

# Materials
mat_tc = bpy.data.materials.new("Mat_TumorCap")
mat_tc.diffuse_color = (1, 0.05, 0.05, 1)
mat_hc = bpy.data.materials.new("Mat_HealthyCap")
mat_hc.diffuse_color = (0.1, 0.4, 1, 1)

n_t, n_h, n_fail = 0, 0, 0
for fname in dijk_files:
    m = re.match(r'dijkstra_(\d+)_tip(\d+)\.csv', fname)
    if not m: continue
    bid = int(m.group(1))
    tip = int(m.group(2))
    is_tumor = bid in tumor_bids

    pts = []
    try:
        with open(os.path.join(REBUILD_DIR, fname)) as fh:
            reader = csv.reader(fh)
            next(reader)
            for row in reader:
                if len(row) >= 4:
                    pts.append(Vector((float(row[1]), float(row[2]), float(row[3]))))
                elif len(row) >= 3:
                    pts.append(Vector((float(row[1]), float(row[2]), 0)))
    except:
        n_fail += 1
        continue

    if len(pts) < 2:
        n_fail += 1
        continue

    cname = f"Cap_{bid}_{tip}"
    cd = bpy.data.curves.new(cname, 'CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = 0.00005 if is_tumor else 0.00003

    sp = cd.splines.new('POLY')
    sp.points.add(len(pts)-1)
    for j, p in enumerate(pts):
        sp.points[j].co = (p.x, p.y, p.z, 1)

    obj = bpy.data.objects.new(cname, cd)
    obj.data.materials.append(mat_tc if is_tumor else mat_hc)

    if is_tumor:
        tumor_col.objects.link(obj)
        n_t += 1
    else:
        healthy_col.objects.link(obj)
        n_h += 1

print(f"  Tumor: {n_t} (red), Healthy: {n_h} (blue), Failed: {n_fail}")

# ═══ 3. SUMMARY ═══
print(f"\n{'='*60}")
print(f"  DONE")
print(f"  Tumor center: ({TUMOR_CENTER.x:.4f}, {TUMOR_CENTER.y:.4f}, {TUMOR_CENTER.z:.4f})")
print(f"  Tumor radius: {TUMOR_RADIUS*1e3:.1f}mm (3cm diameter)")
print(f"  Paths: {n_t} tumor + {n_h} healthy = {n_t+n_h} total")
print(f"{'='*60}")

bpy.ops.wm.save_mainfile()
print("Saved.")
