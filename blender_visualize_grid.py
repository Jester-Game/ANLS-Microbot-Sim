"""v4: ALL paths, 1.2cm blob, correct position"""
import bpy, csv, os, re, math, random
from mathutils import Vector

REBUILD_DIR = os.path.expanduser("~/Downloads/ANLS_Rebuild")
TUMOR_CENTER = Vector((0.007982, -0.059003, 0.009018))
TUMOR_RADIUS = 0.006  # 1.2cm diameter

print("=" * 60)
print("  ANLS v4 — ALL PATHS + BLOB")
print("=" * 60)

# ═══ 0. CLEAN ═══
removed = 0
for obj in list(bpy.data.objects):
    if obj.name.startswith(('Cap_','Zone_','Den_','Arteriole_','Branch_','WallPath')):
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1
for cn in ["Tumor_Capillaries","Healthy_Capillaries","All_Paths"]:
    c = bpy.data.collections.get(cn)
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
print(f"  Cleaned {removed} old objects")

# ═══ 1. BLOB ZONES (not spheres) ═══
print("\n[1] Blob zone boundaries...")
random.seed(42)
for name, r_frac, color in [
    ('Zone_Core', 0.4, (0.8,0.1,0.1,0.3)),
    ('Zone_Viable', 0.7, (1.0,0.5,0.0,0.2)),
    ('Zone_Periphery', 1.0, (1.0,1.0,0.0,0.15)),
    ('Zone_Margin', 1.3, (0.5,1.0,0.5,0.1)),
]:
    old = bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=TUMOR_RADIUS*r_frac, location=TUMOR_CENTER)
    obj = bpy.context.active_object
    obj.name = name
    obj.display_type = 'WIRE'
    # Deform to blob shape
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        noise = random.uniform(0.85, 1.15)
        v.co *= noise
    bm.to_mesh(obj.data)
    bm.free()
    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.diffuse_color = color
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    print(f"  {name}: r={TUMOR_RADIUS*r_frac*1e3:.1f}mm (blob)")

# ═══ 2. ALL PATHS ═══
print("\n[2] ALL path files...")
path_col = bpy.data.collections.new("All_Paths")
bpy.context.scene.collection.children.link(path_col)

tumor_bids = {29, 31, 35}
mat_tumor = bpy.data.materials.new("Mat_TumorPath")
mat_tumor.diffuse_color = (1, 0.05, 0.05, 1)
mat_healthy = bpy.data.materials.new("Mat_HealthyPath")
mat_healthy.diffuse_color = (0.1, 0.4, 1, 1)
mat_branch = bpy.data.materials.new("Mat_BranchPath")
mat_branch.diffuse_color = (1, 0.6, 0, 1)  # orange for branch stems
mat_wall = bpy.data.materials.new("Mat_WallPath")
mat_wall.diffuse_color = (0.8, 0.8, 0.8, 1)

# Gather ALL path CSVs
all_paths = []
for f in sorted(os.listdir(REBUILD_DIR)):
    if not f.endswith('.csv'): continue
    m_dijk = re.match(r'dijkstra_(\d+)_tip(\d+)\.csv', f)
    m_branch = re.match(r'branch_path_(\d+)\.csv', f)
    m_cap = re.match(r'capillary_path_(\d+)\.csv', f)
    m_wall = f.startswith('wall_path')
    
    if m_dijk:
        bid = int(m_dijk.group(1))
        is_tumor = bid in tumor_bids
        all_paths.append((f, 'tumor' if is_tumor else 'healthy', 0.00004 if is_tumor else 0.00002))
    elif m_branch:
        bid = int(m_branch.group(1))
        is_tumor = bid in tumor_bids
        all_paths.append((f, 'branch_tumor' if is_tumor else 'branch', 0.00006))
    elif m_cap:
        all_paths.append((f, 'branch_tumor', 0.00005))
    elif m_wall:
        all_paths.append((f, 'wall', 0.00003))

n_loaded = 0
n_fail = 0
for fname, ptype, bevel in all_paths:
    pts = []
    try:
        with open(os.path.join(REBUILD_DIR, fname)) as fh:
            reader = csv.reader(fh)
            next(reader)
            for row in reader:
                if len(row) >= 4:
                    pts.append(Vector((float(row[1]), float(row[2]), float(row[3]))))
    except:
        n_fail += 1
        continue
    if len(pts) < 2:
        n_fail += 1
        continue

    cname = fname.replace('.csv','')
    cd = bpy.data.curves.new(cname, 'CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = bevel
    sp = cd.splines.new('POLY')
    sp.points.add(len(pts)-1)
    for j, p in enumerate(pts):
        sp.points[j].co = (p.x, p.y, p.z, 1)

    obj = bpy.data.objects.new(cname, cd)
    if 'tumor' in ptype:
        obj.data.materials.append(mat_tumor)
    elif ptype == 'branch':
        obj.data.materials.append(mat_branch)
    elif ptype == 'wall':
        obj.data.materials.append(mat_wall)
    else:
        obj.data.materials.append(mat_healthy)

    path_col.objects.link(obj)
    n_loaded += 1

print(f"  Loaded: {n_loaded}, Failed: {n_fail}")
print(f"  Total: {len(all_paths)} path files found")

print(f"\n{'='*60}")
print(f"  Tumor: 1.2cm blob at ({TUMOR_CENTER.x:.4f}, {TUMOR_CENTER.y:.4f}, {TUMOR_CENTER.z:.4f})")
print(f"  {n_loaded} paths colored (red=tumor, blue=healthy, orange=branch stems)")
print(f"{'='*60}")
bpy.ops.wm.save_mainfile()
