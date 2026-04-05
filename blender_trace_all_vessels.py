"""Trace paths through EVERY vessel segment in the mesh.
Finds bifurcation points, traces between them."""
import bpy, bmesh, csv, os
from mathutils import Vector
from collections import defaultdict
import heapq

REBUILD_DIR = os.path.expanduser("~/Downloads/ANLS_Rebuild")

print("=" * 60)
print("  TRACE ALL VESSEL SEGMENTS")
print("=" * 60)

artery = bpy.data.objects.get("Ulnar_Artery")
if not artery:
    print("❌ Ulnar_Artery not found")
    exit()

# Get mesh data
bm = bmesh.new()
bm.from_mesh(artery.data)
bm.verts.ensure_lookup_table()
bm.edges.ensure_lookup_table()

n_verts = len(bm.verts)
print(f"  Mesh: {n_verts} verts, {len(bm.edges)} edges")

# Find bifurcation points (vertices where 3+ distinct edge directions meet)
# On a tube mesh, most vertices have ~6 edges (triangulated tube)
# At bifurcations, vertices connect to MORE edges from different tubes
print("\n[1] Finding bifurcation points...")

# Compute vertex valence (number of connected edges)
valence = {}
for v in bm.verts:
    valence[v.index] = len(v.link_edges)

# High-valence vertices are at junctions
# Normal tube vertex: ~6 edges (triangulated cylinder)
# Bifurcation vertex: 8-12+ edges (where tubes merge)
bifurcations = [v.index for v in bm.verts if len(v.link_edges) > 7]
print(f"  Bifurcation vertices (degree>10): {len(bifurcations)}")

# Cluster nearby bifurcation vertices (they form rings at junctions)
# Use simple distance clustering
clusters = []
used = set()
for bi in bifurcations:
    if bi in used:
        continue
    cluster = [bi]
    used.add(bi)
    pos = bm.verts[bi].co
    for bj in bifurcations:
        if bj in used:
            continue
        if (bm.verts[bj].co - pos).length < 0.001:  # 0.5mm
            cluster.append(bj)
            used.add(bj)
    clusters.append(cluster)

print(f"  Bifurcation clusters: {len(clusters)}")

# For each cluster, find the center position
bif_centers = []
for cluster in clusters:
    center = Vector((0, 0, 0))
    for vi in cluster:
        center += bm.verts[vi].co
    center /= len(cluster)
    bif_centers.append(center)

# Find existing traced path endpoints
existing_endpoints = set()
for f in os.listdir(REBUILD_DIR):
    if not f.endswith('.csv'):
        continue
    if any(f.startswith(p) for p in ['dijkstra_', 'gap_path_', 'branch_path_']):
        try:
            with open(os.path.join(REBUILD_DIR, f)) as fh:
                rows = list(csv.reader(fh))[1:]
                if len(rows) >= 2:
                    # Get first and last point
                    for row in [rows[0], rows[-1]]:
                        pt = Vector((float(row[1]), float(row[2]), float(row[3])))
                        existing_endpoints.add((round(pt.x, 5), round(pt.y, 5), round(pt.z, 5)))
        except:
            pass

print(f"  Existing path endpoints: {len(existing_endpoints)}")

# Check which bifurcation centers are near existing paths
untraced_bifs = []
for i, center in enumerate(bif_centers):
    key = (round(center.x, 5), round(center.y, 5), round(center.z, 5))
    near = False
    for ep in existing_endpoints:
        if abs(center.x - ep[0]) < 0.001 and abs(center.y - ep[1]) < 0.001 and abs(center.z - ep[2]) < 0.001:
            near = True
            break
    if not near:
        untraced_bifs.append((i, center))

print(f"  Untraced bifurcation points: {len(untraced_bifs)}")

# For each untraced bifurcation, find nearest traced point and create a path
print(f"\n[2] Creating paths for untraced bifurcations...")

# Use BFS on mesh edges from each untraced bif to find the nearest traced endpoint
new_paths = 0
for idx, (bif_idx, bif_center) in enumerate(untraced_bifs[:500]):  # limit
    # Find nearest vertex to bif_center
    min_d = 999
    start_v = None
    for v in bm.verts:
        d = (v.co - bif_center).length
        if d < min_d:
            min_d = d
            start_v = v.index
    
    if start_v is None:
        continue
    
    # BFS from this vertex, collecting path until we hit a high-valence vertex
    # or reach 500 steps (end of vessel)
    visited = {start_v}
    queue = [(start_v, [start_v])]
    best_path = None
    
    while queue and len(queue[0][1]) < 500:
        current, path = queue.pop(0)
        v = bm.verts[current]
        
        for edge in v.link_edges:
            other = edge.other_vert(v)
            if other.index in visited:
                continue
            visited.add(other.index)
            new_path = path + [other.index]
            
            # Stop at another high-valence vertex (found end of segment)
            if len(other.link_edges) > 7 and len(new_path) > 10:
                best_path = new_path
                queue = []  # stop BFS
                break
            
            # Stop at low-valence vertex (endpoint/tip)
            if len(other.link_edges) <= 3 and len(new_path) > 5:
                best_path = new_path
                queue = []
                break
            
            queue.append((other.index, new_path))
    
    if best_path and len(best_path) > 5:
        # Subsample for reasonable CSV size
        step = max(1, len(best_path) // 50)
        sampled = best_path[::step]
        
        fname = f"auto_cap_{new_paths}.csv"
        with open(os.path.join(REBUILD_DIR, fname), 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['step', 'x', 'y', 'z'])
            for i, vi in enumerate(sampled):
                v = bm.verts[vi].co
                w.writerow([i, f"{v.x:.8f}", f"{v.y:.8f}", f"{v.z:.8f}"])
        new_paths += 1

print(f"  New paths traced: {new_paths}")

# Create Blender curves for new paths
print(f"\n[3] Visualizing new paths...")
mat_new = bpy.data.materials.new("NewPath_Mat")
mat_new.diffuse_color = (1.0, 0.5, 0.0, 1.0)  # orange

for f in os.listdir(REBUILD_DIR):
    if not f.startswith('auto_cap_'):
        continue
    pts = []
    with open(os.path.join(REBUILD_DIR, f)) as fh:
        reader = csv.reader(fh)
        next(reader)
        for row in reader:
            pts.append(Vector((float(row[1]), float(row[2]), float(row[3]))))
    
    if len(pts) < 3:
        continue
    
    curve = bpy.data.curves.new(f.replace('.csv', ''), 'CURVE')
    curve.dimensions = '3D'
    spline = curve.splines.new('POLY')
    spline.points.add(len(pts) - 1)
    for i, pt in enumerate(pts):
        spline.points[i].co = (pt.x, pt.y, pt.z, 1)
    
    obj = bpy.data.objects.new(f.replace('.csv', ''), curve)
    obj.data.materials.append(mat_new)
    obj.data.bevel_depth = 0.00005
    bpy.context.collection.objects.link(obj)

bm.free()
bpy.ops.wm.save_mainfile()

print(f"\n{'=' * 60}")
print(f"  DONE: {new_paths} new vessel paths (orange)")
print(f"  Total paths now: 401 + {new_paths} = {401 + new_paths}")
print(f"{'=' * 60}")
