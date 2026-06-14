"""Add hero trajectory + trace paths through ALL vessel objects in scene."""
import bpy, csv, os, re
from mathutils import Vector

REBUILD_DIR = os.path.expanduser("~/Downloads/ANLS_Rebuild")

print("=" * 60)
print("  Adding hero trajectory + finding untraced vessels")
print("=" * 60)

# ═══ 1. HERO TRAJECTORY (green) ═══
traj_file = os.path.join(REBUILD_DIR, 'hero_trajectory.csv')
if os.path.exists(traj_file):
    # Remove old trajectory
    for obj in bpy.data.objects:
        if 'HeroTraj' in obj.name:
            bpy.data.objects.remove(obj, do_unlink=True)
    
    pts = []
    with open(traj_file) as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if len(row) >= 4:
                pts.append(Vector((float(row[1]), float(row[2]), float(row[3]))))
    
    if pts:
        # Use every 20th point for smooth curve
        sampled = pts[::20]
        curve = bpy.data.curves.new('HeroTrajectory', 'CURVE')
        curve.dimensions = '3D'
        spline = curve.splines.new('POLY')
        spline.points.add(len(sampled) - 1)
        for i, pt in enumerate(sampled):
            spline.points[i].co = (pt.x, pt.y, pt.z, 1)
        
        obj = bpy.data.objects.new('HeroTrajectory', curve)
        mat = bpy.data.materials.new('Traj_Green')
        mat.diffuse_color = (0.0, 1.0, 0.0, 1.0)
        obj.data.materials.append(mat)
        obj.data.bevel_depth = 0.00015  # very thick
        bpy.context.collection.objects.link(obj)
        print(f"  ✅ Hero trajectory: {len(sampled)} points (BRIGHT GREEN, thick)")

# ═══ 2. COUNT ALL VESSEL OBJECTS ═══
print("\n  All mesh objects in scene:")
vessel_objects = []
for obj in bpy.data.objects:
    if obj.type == 'MESH' and len(obj.data.vertices) > 100:
        # Check if it looks like a vessel (elongated, tube-like)
        dims = obj.dimensions
        name = obj.name
        if any(x in name.lower() for x in ['artery','vein','vessel','capill','branch']):
            vessel_objects.append(obj)
            print(f"    {name}: {len(obj.data.vertices)} verts, dims=({dims.x*1000:.1f}, {dims.y*1000:.1f}, {dims.z*1000:.1f})mm")
        elif dims.x > 0.001 or dims.y > 0.001 or dims.z > 0.001:
            # Large objects might be vessels
            if 'zone' not in name.lower() and 'cell' not in name.lower():
                vessel_objects.append(obj)
                print(f"    {name}: {len(obj.data.vertices)} verts")

print(f"\n  Total vessel-like objects: {len(vessel_objects)}")

# ═══ 3. CHECK WHICH OBJECTS HAVE PATHS ═══
# Load all path CSVs and find which objects they're near
path_csvs = []
for f in os.listdir(REBUILD_DIR):
    if f.endswith('.csv') and any(f.startswith(p) for p in 
        ['dijkstra_','gap_path_','branch_path_','capillary_path_','wall_path']):
        path_csvs.append(f)

print(f"\n  Path CSVs: {len(path_csvs)}")

# ═══ 4. SAVE ═══
bpy.ops.wm.save_mainfile()
print("\n  ✅ Saved")
