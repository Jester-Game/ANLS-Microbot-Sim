"""
Find and trace ALL untraced capillary paths on the artery mesh.
Uses mesh topology to find branch points (degree > 2 vertices),
then traces from each branch opening to all endpoints.
"""
import csv, os, re, numpy as np
import trimesh
from scipy.sparse.csgraph import dijkstra as sp_dijkstra
from scipy.sparse import lil_matrix
from collections import defaultdict

print("=" * 60)
print("  REMAP ALL CAPILLARIES")
print("=" * 60)

# Load mesh
print("\n[1] Loading mesh...")
for p in [
    os.path.expanduser("~/Downloads/ANLS_Mechanical_Lysis/blender/exports/Ulnar_Artery.glb"),
    "Ulnar_Artery.glb",
]:
    if os.path.exists(p):
        mesh = trimesh.load(p)
        if isinstance(mesh, trimesh.Scene):
            mesh = trimesh.util.concatenate(mesh.dump())
        print(f"  Loaded: {len(mesh.vertices)} verts, {len(mesh.faces)} faces")
        break
else:
    print("  Cannot find mesh")
    exit(1)

verts = mesh.vertices

# Build adjacency
print("\n[2] Building graph...")
edges = mesh.edges_unique
lengths = np.linalg.norm(verts[edges[:,0]] - verts[edges[:,1]], axis=1)
n = len(verts)

# Compute vertex degree (number of edges)
degree = np.zeros(n, dtype=int)
for e0, e1 in edges:
    degree[e0] += 1
    degree[e1] += 1

# Branch points: degree > 4 (mesh has triangles, so typical interior vertex has 6)
# Endpoints: degree <= 2 (tip of a vessel)
endpoints = np.where(degree <= 2)[0]
branch_points = np.where(degree > 8)[0]  # high degree = junction
print(f"  Endpoints (degree<=2): {len(endpoints)}")
print(f"  Branch points (degree>8): {len(branch_points)}")

# Build sparse graph
graph = lil_matrix((n, n))
for i, (e0, e1) in enumerate(edges):
    graph[e0, e1] = lengths[i]
    graph[e1, e0] = lengths[i]
graph = graph.tocsr()

# Load existing paths to find what's already traced
print("\n[3] Loading existing traced paths...")
existing_tips = set()
for f in os.listdir('.'):
    if not f.endswith('.csv'): continue
    if f.startswith('dijkstra_') or f.startswith('gap_path_') or f.startswith('branch_path_'):
        try:
            rows = list(csv.reader(open(f)))[1:]
            if rows:
                # Get first and last point
                first = np.array([float(rows[0][1]), float(rows[0][2]), float(rows[0][3])])
                last = np.array([float(rows[-1][1]), float(rows[-1][2]), float(rows[-1][3])])
                # Find nearest vertex for each
                d1 = np.linalg.norm(verts - first, axis=1)
                d2 = np.linalg.norm(verts - last, axis=1)
                existing_tips.add(np.argmin(d1))
                existing_tips.add(np.argmin(d2))
        except:
            pass

print(f"  {len(existing_tips)} vertices already covered by existing paths")

# Find UNtraced endpoints
untraced = []
for ep in endpoints:
    # Check if this endpoint is near any existing path
    if ep in existing_tips:
        continue
    # Check if any existing tip is within 0.1mm
    ep_pos = verts[ep]
    near_existing = False
    for tip in existing_tips:
        if np.linalg.norm(verts[tip] - ep_pos) < 0.0001:  # 0.1mm
            near_existing = True
            break
    if not near_existing:
        untraced.append(ep)

print(f"  Untraced endpoints: {len(untraced)}")

# Load centerline to find nearest artery point for each endpoint
print("\n[4] Loading centerline...")
cl_pts = []
with open('centerline_blender_FULL.csv') as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        cl_pts.append(np.array([float(row[1]), float(row[2]), float(row[3])]))
cl_pts = np.array(cl_pts)

# For each untraced endpoint, find the nearest centerline point
# and trace a path from that point through the mesh
print("\n[5] Tracing new paths...")
new_paths = 0
max_to_trace = 200  # limit for time

for idx, ep in enumerate(untraced[:max_to_trace]):
    ep_pos = verts[ep]
    
    # Find nearest centerline point
    cl_dists = np.linalg.norm(cl_pts - ep_pos, axis=1)
    nearest_cl = np.argmin(cl_dists)
    cl_dist = cl_dists[nearest_cl]
    
    # Only trace if endpoint is within 15mm of artery (it's a real branch)
    if cl_dist > 0.015:
        continue
    
    # Find nearest vertex on mesh to the centerline point
    cl_pos = cl_pts[nearest_cl]
    start_vid = np.argmin(np.linalg.norm(verts - cl_pos, axis=1))
    
    # Dijkstra from centerline vertex to endpoint
    dist_arr, preds = sp_dijkstra(graph, indices=start_vid, return_predecessors=True)
    
    if dist_arr[ep] == np.inf:
        continue  # not connected
    
    # Reconstruct path
    path = []
    cur = ep
    while cur != start_vid and cur >= 0:
        path.append(cur)
        cur = preds[cur]
    if cur != start_vid:
        continue
    path.append(start_vid)
    path.reverse()
    
    if len(path) < 3:
        continue  # too short
    
    # Save
    fname = f"new_cap_path_{idx}.csv"
    with open(fname, 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['step', 'x', 'y', 'z'])
        for i, vid in enumerate(path):
            v = verts[vid]
            w.writerow([i, f"{v[0]:.8f}", f"{v[1]:.8f}", f"{v[2]:.8f}"])
    new_paths += 1
    
    if new_paths % 20 == 0:
        print(f"  Traced {new_paths} new paths...")

print(f"\n  DONE: {new_paths} new capillary paths traced")
print(f"  Saved as new_cap_path_*.csv")
