"""v5: Fix ALL issues. Clean ALL curves. 1.2cm SMOOTH blob. Healthy zones. Missing paths."""
import bpy, csv, os, re, math
from mathutils import Vector, noise
import bmesh

REBUILD_DIR = os.path.expanduser("~/Downloads/ANLS_Rebuild")
TUMOR_CENTER = Vector((0.007982, -0.059003, 0.009018))
TUMOR_RADIUS = 0.006  # 6mm radius = 1.2cm DIAMETER

print("=" * 60)
print("  ANLS v5 — FINAL FIX")
print("=" * 60)

# ═══ 0. NUCLEAR CLEAN — remove ALL curves and ALL old viz objects ═══
print("\n[0] Nuclear clean...")
removed = 0
for obj in list(bpy.data.objects):
    # Remove ALL curve objects (from any previous run)
    if obj.type == 'CURVE':
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1
    # Remove all our marker objects
    elif obj.name.startswith(('Cap_','Zone_','Den_','Arteriole_','Branch_','WallPath','dijkstra_','branch_path','capillary_path','wall_path','Density_')):
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1
# Clean collections
for cn in ["Tumor_Capillaries","Healthy_Capillaries","All_Paths","Cell_Density","Healthy_Tissue"]:
    c = bpy.data.collections.get(cn)
    if c:
        for o in list(c.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
print(f"  Removed {removed} objects (ALL curves + markers)")

# ═══ 1. SMOOTH BLOB ZONES using Blender noise ═══
print("\n[1] Smooth blob zones (Perlin noise, NOT random vertex)...")
zones = [
    ('Zone_Core',       0.4,  (0.8, 0.1, 0.1, 0.25)),
    ('Zone_Viable',     0.7,  (1.0, 0.5, 0.0, 0.18)),
    ('Zone_Periphery',  1.0,  (1.0, 1.0, 0.0, 0.12)),
    ('Zone_Margin',     1.3,  (0.5, 1.0, 0.5, 0.08)),
]
for name, r_frac, color in zones:
    old = bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=TUMOR_RADIUS*r_frac, location=TUMOR_CENTER)
    obj = bpy.context.active_object
    obj.name = name
    obj.display_type = 'WIRE'
    
    # Smooth blob deformation using PERLIN noise (not random per-vertex)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        # Perlin noise based on vertex position — smooth and organic
        world_pos = obj.matrix_world @ v.co
        n = noise.noise(world_pos * 150)  # scale factor for feature size
        # Deform along normal direction by ±15%
        v.co += v.co.normalized() * n * TUMOR_RADIUS * r_frac * 0.15
    bm.to_mesh(obj.data)
    bm.free()
    
    # Smooth the mesh
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)
    
    mat = bpy.data.materials.new(f"Mat_{name}")
    mat.diffuse_color = color
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    print(f"  {name}: r={TUMOR_RADIUS*r_frac*1e3:.1f}mm, smooth blob")

# ═══ 2. ALL CAPILLARY PATHS — every single CSV ═══
print("\n[2] Loading ALL path CSVs...")
path_col = bpy.data.collections.new("All_Paths")
bpy.context.scene.collection.children.link(path_col)

tumor_bids = {29, 31, 35}

# Materials
mat_tumor = bpy.data.materials.new("Mat_TumorPath_v5")
mat_tumor.diffuse_color = (1, 0.05, 0.05, 1)
mat_healthy_path = bpy.data.materials.new("Mat_HealthyPath_v5")
mat_healthy_path.diffuse_color = (0.1, 0.4, 1, 1)
mat_branch = bpy.data.materials.new("Mat_BranchPath_v5")
mat_branch.diffuse_color = (1, 0.6, 0, 1)

# Find ALL CSV files with path data (step,x,y,z format)
all_csvs = []
for f in sorted(os.listdir(REBUILD_DIR)):
    if not f.endswith('.csv'): continue
    if f.startswith('dijkstra_') or f.startswith('branch_path_') or f.startswith('capillary_path_') or f.startswith('wall_path') or f.startswith('gap_path_'):
        all_csvs.append(f)

print(f"  Found {len(all_csvs)} path CSVs")

n_loaded = 0
for fname in all_csvs:
    pts = []
    try:
        with open(os.path.join(REBUILD_DIR, fname)) as fh:
            reader = csv.reader(fh)
            header = next(reader)
            if 'x' not in header and 'X' not in header:
                continue
            for row in reader:
                if len(row) >= 4:
                    pts.append(Vector((float(row[1]), float(row[2]), float(row[3]))))
    except:
        continue
    if len(pts) < 2:
        continue

    # Determine type and color
    m_dijk = re.match(r'dijkstra_(\d+)_tip', fname)
    m_branch = re.match(r'branch_path_(\d+)', fname)
    m_gap = re.match(r'gap_path_(\d+)_to_tip', fname)
    
    if m_dijk:
        bid = int(m_dijk.group(1))
        is_tumor = bid in tumor_bids
        mat = mat_tumor if is_tumor else mat_healthy_path
        bevel = 0.00004 if is_tumor else 0.00002
    elif m_gap:
        bid = int(m_gap.group(1))
        is_tumor = bid in tumor_bids
        mat = mat_tumor if is_tumor else mat_healthy_path
        bevel = 0.00003
    elif m_branch:
        bid = int(m_branch.group(1))
        is_tumor = bid in tumor_bids
        mat = mat_tumor if is_tumor else mat_branch
        bevel = 0.00006
    else:
        mat = mat_branch
        bevel = 0.00004

    cname = fname.replace('.csv','')
    cd = bpy.data.curves.new(cname, 'CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = bevel
    sp = cd.splines.new('POLY')
    sp.points.add(len(pts)-1)
    for j, p in enumerate(pts):
        sp.points[j].co = (p.x, p.y, p.z, 1)

    obj = bpy.data.objects.new(cname, cd)
    obj.data.materials.append(mat)
    path_col.objects.link(obj)
    n_loaded += 1

    # ═══ HERO TRAJECTORY ═══
    traj_file = os.path.join(REBUILD_DIR, 'hero_trajectory.csv')
    if os.path.exists(traj_file):
        traj_pts = []
        with open(traj_file) as fh:
            reader = csv.reader(fh)
            next(reader)
            for row in reader:
                if len(row) >= 4:
                    traj_pts.append(Vector((float(row[1]), float(row[2]), float(row[3]))))
        if len(traj_pts) > 10:
            # Sample every 100th point for visibility
            sampled = traj_pts[::100]
            curve = bpy.data.curves.new('HeroTrajectory', 'CURVE')
            curve.dimensions = '3D'
            spline = curve.splines.new('NURBS')
            spline.points.add(len(sampled) - 1)
            for i, pt in enumerate(sampled):
                spline.points[i].co = (pt.x, pt.y, pt.z, 1)
            obj = bpy.data.objects.new('HeroTrajectory', curve)
            mat_traj = bpy.data.materials.new('Trajectory_Mat')
            mat_traj.diffuse_color = (0.0, 1.0, 0.0, 1.0)  # bright green
            obj.data.materials.append(mat_traj)
            obj.data.bevel_depth = 0.00008  # thick line
            bpy.context.collection.objects.link(obj)
            print(f'  Hero trajectory: {len(sampled)} points (green)')

print(f"  Loaded: {n_loaded} paths")

# ═══ 3. HEALTHY TISSUE ZONES on non-tumor capillaries ═══
print("\n[3] Healthy tissue zones...")
healthy_col = bpy.data.collections.new("Healthy_Tissue")
bpy.context.scene.collection.children.link(healthy_col)

mat_healthy_zone = bpy.data.materials.new("Mat_HealthyZone")
mat_healthy_zone.diffuse_color = (0.3, 0.7, 1.0, 0.06)

# Place healthy tissue spheres at non-tumor arteriole positions
# These are approximate positions along the artery
healthy_arteriole_s = [0.0661, 0.0797, 0.0968, 0.1158, 0.1258, 0.149, 0.1496, 0.1646]

# Get approximate 3D positions from centerline
centerline_pts = {}
try:
    with open(os.path.join(REBUILD_DIR, 'centerline_blender_FULL.csv')) as fh:
        reader = csv.reader(fh)
        next(reader)
        for row in reader:
            s = float(row[0])
            centerline_pts[round(s, 4)] = Vector((float(row[1]), float(row[2]), float(row[3])))
except:
    pass

for i, s_pos in enumerate(healthy_arteriole_s):
    # Find closest centerline point
    best_s = min(centerline_pts.keys(), key=lambda k: abs(k - s_pos)) if centerline_pts else None
    if best_s:
        pos = centerline_pts[best_s]
    else:
        continue
    
    name = f"HealthyZone_{i}"
    # Healthy tissue sphere — bigger than tumor (represents normal tissue around each arteriole)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.008, location=pos)
    obj = bpy.context.active_object
    obj.name = name
    obj.display_type = 'WIRE'
    
    # Smooth deformation
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        world_pos = obj.matrix_world @ v.co
        n = noise.noise(world_pos * 100 + Vector((i*10, 0, 0)))
        v.co += v.co.normalized() * 0.008 * n * 0.12
    bm.to_mesh(obj.data)
    bm.free()
    
    obj.data.materials.clear()
    obj.data.materials.append(mat_healthy_zone)
    healthy_col.objects.link(obj)
    if obj.name in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.unlink(obj)

print(f"  {len(healthy_arteriole_s)} healthy tissue zones (light blue wireframe)")

print(f"\n{'='*60}")
print(f"  Tumor: 1.2cm diameter smooth blob")
print(f"  {n_loaded} paths (red=tumor, blue=healthy, orange=branch)")
print(f"  {len(healthy_arteriole_s)} healthy tissue zones")
print(f"  ALL old curves removed")
print(f"{'='*60}")
bpy.ops.wm.save_mainfile()
