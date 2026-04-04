import csv, os, re, numpy as np
import trimesh
from scipy.sparse.csgraph import dijkstra as sp_dijkstra
from scipy.sparse import lil_matrix

print("Loading artery mesh...")
for p in [
    os.path.expanduser("~/Downloads/ANLS_Mechanical_Lysis/blender/exports/Ulnar_Artery.glb"),
    "Ulnar_Artery.glb",
]:
    if os.path.exists(p):
        mesh = trimesh.load(p)
        if isinstance(mesh, trimesh.Scene):
            mesh = trimesh.util.concatenate(mesh.dump())
        print(f"Loaded: {len(mesh.vertices)} verts")
        break
else:
    print("Cannot find mesh")
    exit(1)

verts = mesh.vertices
print(f"Building graph from {len(mesh.edges_unique)} edges...")
edges = mesh.edges_unique
lengths = np.linalg.norm(verts[edges[:,0]] - verts[edges[:,1]], axis=1)
n = len(verts)
graph = lil_matrix((n, n))
for i, (e0, e1) in enumerate(edges):
    graph[e0, e1] = lengths[i]
    graph[e1, e0] = lengths[i]
graph = graph.tocsr()

branch_starts = {}
for f in sorted(os.listdir(".")):
    m = re.match(r"branch_path_(\d+)\.csv", f)
    if not m: continue
    bid = int(m.group(1))
    rows = list(csv.reader(open(f)))[1:]
    if rows:
        pos = np.array([float(rows[0][1]), float(rows[0][2]), float(rows[0][3])])
        branch_starts[bid] = np.argmin(np.linalg.norm(verts - pos, axis=1))

dijk_starts = {}
for f in sorted(os.listdir(".")):
    dm = re.match(r"dijkstra_(\d+)_tip(\d+)\.csv", f)
    if not dm: continue
    bid, tip = int(dm.group(1)), int(dm.group(2))
    rows = list(csv.reader(open(f)))[1:]
    if rows:
        pos = np.array([float(rows[0][1]), float(rows[0][2]), float(rows[0][3])])
        vid = np.argmin(np.linalg.norm(verts - pos, axis=1))
        dijk_starts.setdefault(bid, []).append((tip, vid))

print(f"Tracing {len(branch_starts)} branches...")
traced = 0
for bid, sv in sorted(branch_starts.items()):
    if bid not in dijk_starts: continue
    _, preds = sp_dijkstra(graph, indices=sv, return_predecessors=True)
    for tip_id, tv in dijk_starts[bid]:
        path = []
        cur = tv
        while cur != sv and cur >= 0:
            path.append(cur)
            cur = preds[cur]
        if cur == sv:
            path.append(sv)
            path.reverse()
            w = csv.writer(open(f"gap_path_{bid}_to_tip{tip_id}.csv", "w", newline=""))
            w.writerow(["step","x","y","z"])
            for idx, vid in enumerate(path):
                v = verts[vid]
                w.writerow([idx, f"{v[0]:.8f}", f"{v[1]:.8f}", f"{v[2]:.8f}"])
            traced += 1
    print(f"  Branch {bid}: done")
print(f"Total: {traced} gap paths")
