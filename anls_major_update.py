#!/usr/bin/env python3
"""
ANLS Major Update: Fenestration, Endothelial Gaps, Particle Systems
====================================================================
This script applies multiple updates in sequence:

1. FENESTRATION GATING — tumor vs healthy capillary classification
   - Tumor neovasculature: 380-780nm endothelial gaps (Hobbs 1998)
   - Healthy endothelium: 2nm tight junctions, blocks interstitial entry
   - Bot can only exit into tissue through tumor caps

2. ENDOTHELIAL GAP MODEL — frequency and size
   - Tumor caps: P(gap) = 0.85 (leaky neovasculature, Hashizume 2000)
   - Healthy caps: P(gap) = 0.02 (rare transcellular transport)
   - Gap size: tumor 380-780nm (bot diameter 3μm >> gap, needs strain)

3. CAP CLASSIFICATION DATA — maps every path to tumor/healthy
   - Uses distance from tumor center (12mm threshold)
   - Exports cap_classification.json for Blender coloring

4. PARTICLE SYSTEM DATA — generates placement data for Blender
   - RBC: 5000 particles along artery centerline
   - WBC: 100 particles (monocytes/neutrophils)
   - PLT: 1000 particles near vessel walls
   - Macrophages: 50 near tumor zone
   - TAMs: 30 inside tumor

5. HEALTHY ZONE BOUNDARIES — continuous regions for Blender
   - Identifies healthy arteriole trees
   - Generates boundary point clouds for visualization

Run this ONCE to generate all data files.
Then apply sim_engine patch separately.
"""

import csv
import os
import json
import math
import random
import numpy as np
from collections import defaultdict

OUT = os.path.expanduser("~/Downloads/ANLS_Rebuild")
os.chdir(OUT)

TUMOR_CENTER_3D = np.array([0.007982, -0.059003, 0.009018])
TUMOR_RADIUS_M = 0.012  # 12mm for path classification
TUMOR_RADIUS_INNER = 0.006  # 6mm for cell placement

cap_branch_ids = [
    '32','31','35','17','36','27','29','30','9','28','37','41',
    '20','21','42','43','11','44','12','47','18','19','50','51',
    '6','53','5','52','26','57','16','56','14','15','58','59',
    '22','60','23','61','3','65','2','64',
]
cap_positions = [
    0.047, 0.0517, 0.0517, 0.0517, 0.0557,
    0.0661, 0.0661, 0.0661, 0.0797, 0.0797,
    0.0797, 0.0968, 0.0968, 0.0968, 0.1158,
    0.1158, 0.1158, 0.1158, 0.1258, 0.1258,
    0.1258, 0.149, 0.149, 0.1496, 0.1646,
    0.1646, 0.1646, 0.1793, 0.1793, 0.1793,
    0.192, 0.192, 0.192,
]
cap_is_tumor = [True]*5 + [False]*28


# ══════════════════════════════════════════════════════════════════════
# SECTION 1: LOAD ALL PATHS
# ══════════════════════════════════════════════════════════════════════
print("=" * 70)
print("LOADING PATHS AND DATA")
print("=" * 70)

dijkstra_3d = {}
path_metadata = {}  # fname -> {bid, pts, midpoint, d_tumor, is_tumor, path_len}

for fname in sorted(os.listdir(OUT)):
    if not fname.startswith('dijkstra_') or not fname.endswith('.csv'):
        continue
    bid = fname.split('_')[1]
    pts = []
    try:
        with open(os.path.join(OUT, fname)) as f:
            for row in csv.DictReader(f):
                pts.append(np.array([float(row['x']), float(row['y']), float(row['z'])]))
    except:
        continue
    if len(pts) < 2:
        continue

    pa = np.array(pts)
    mid = pa[len(pa)//2]
    d_tumor = np.linalg.norm(mid - TUMOR_CENTER_3D)
    is_tumor = d_tumor < TUMOR_RADIUS_M
    path_len = sum(np.linalg.norm(pa[i+1]-pa[i]) for i in range(len(pa)-1))

    if bid not in dijkstra_3d:
        dijkstra_3d[bid] = []
    dijkstra_3d[bid].append(pts)

    path_metadata[fname] = {
        'bid': bid,
        'n_points': len(pts),
        'midpoint': mid.tolist(),
        'd_tumor_mm': round(d_tumor * 1e3, 1),
        'is_tumor': is_tumor,
        'path_len_mm': round(path_len * 1e3, 1),
    }

total_paths = sum(len(v) for v in dijkstra_3d.values())
tumor_paths = sum(1 for v in path_metadata.values() if v['is_tumor'])
healthy_paths = total_paths - tumor_paths

print("  Paths: {} ({} tumor, {} healthy)".format(total_paths, tumor_paths, healthy_paths))
print("  Branches: {}".format(len(dijkstra_3d)))

# Load centerline
cl_pts = []
with open('centerline_blender_FULL.csv') as f:
    for row in csv.DictReader(f):
        cl_pts.append({
            's': float(row['s']),
            'x': float(row['x']), 'y': float(row['y']), 'z': float(row['z']),
            'r': float(row['r']),
            'tx': float(row['tx']), 'ty': float(row['ty']), 'tz': float(row['tz']),
        })
print("  Centerline: {} points, {:.1f}mm".format(len(cl_pts), cl_pts[-1]['s']*1e3))


# ══════════════════════════════════════════════════════════════════════
# SECTION 2: CAPILLARY CLASSIFICATION
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SECTION 2: CAPILLARY CLASSIFICATION")
print("=" * 70)

cap_classification = {}

# Classify each branch ID
for bid in sorted(dijkstra_3d.keys()):
    paths = dijkstra_3d[bid]
    tumor_count = 0
    healthy_count = 0
    total_pts_in_bid = 0
    all_midpoints = []

    for pts in paths:
        pa = np.array(pts)
        mid = pa[len(pa)//2]
        d = np.linalg.norm(mid - TUMOR_CENTER_3D)
        all_midpoints.append(mid)
        if d < TUMOR_RADIUS_M:
            tumor_count += 1
        else:
            healthy_count += 1
        total_pts_in_bid += len(pts)

    is_tumor_branch = tumor_count > healthy_count
    avg_midpoint = np.mean(all_midpoints, axis=0)
    avg_d_tumor = np.linalg.norm(avg_midpoint - TUMOR_CENTER_3D)

    cap_classification[bid] = {
        'is_tumor': is_tumor_branch,
        'n_paths': len(paths),
        'tumor_paths': tumor_count,
        'healthy_paths': healthy_count,
        'total_points': total_pts_in_bid,
        'avg_d_tumor_mm': round(avg_d_tumor * 1e3, 1),
        'avg_midpoint': avg_midpoint.tolist(),
    }

# Summary
tumor_bids = [b for b, v in cap_classification.items() if v['is_tumor']]
healthy_bids = [b for b, v in cap_classification.items() if not v['is_tumor']]
print("  Tumor branches: {} ({})".format(len(tumor_bids), ", ".join(sorted(tumor_bids, key=lambda x: int(x) if x.isdigit() else 999))))
print("  Healthy branches: {}".format(len(healthy_bids)))

# Save
with open('cap_classification.json', 'w') as f:
    json.dump(cap_classification, f, indent=2)
print("  Saved cap_classification.json")


# ══════════════════════════════════════════════════════════════════════
# SECTION 3: FENESTRATION & ENDOTHELIAL GAP MODEL
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SECTION 3: FENESTRATION & ENDOTHELIAL GAP MODEL")
print("=" * 70)

# Published values
# Hobbs 1998: tumor neovasculature pore size 380-780nm
# Hashizume 2000: >60% of tumor vessels have gaps >1um
# McDonald 2003: tumor vessels have 10-50x more fenestrations
# Healthy endothelium: tight junctions ~2nm (Mehta 2006)

fenestration_model = {
    'tumor': {
        'gap_probability': 0.85,  # P(fenestration present) per vessel segment
        'gap_size_nm_min': 380,   # nm (Hobbs 1998)
        'gap_size_nm_max': 780,   # nm (Hobbs 1998)
        'gap_density_per_um2': 0.5,  # gaps per um^2 vessel wall
        'citation': 'Hobbs 1998 PNAS, Hashizume 2000 Cancer Res',
        'bot_can_exit': True,
        'exit_mechanism': 'endothelial_gap + wall_strain',
        'notes': 'Bot (3um diameter) >> gap (380-780nm), but gradient force + wall strain widens gap',
    },
    'healthy': {
        'gap_probability': 0.02,  # tight junctions block most
        'gap_size_nm_min': 1,     # nm (tight junction)
        'gap_size_nm_max': 5,     # nm
        'gap_density_per_um2': 0.001,
        'citation': 'Mehta 2006 Physiol Rev',
        'bot_can_exit': False,
        'exit_mechanism': 'blocked_by_tight_junctions',
        'notes': 'Healthy endothelium blocks bot exit. Bot returns to artery.',
    },
}

# For each cap_branch_id, assign fenestration properties
cap_fenestration = {}
for i, bid in enumerate(cap_branch_ids):
    is_tumor = cap_is_tumor[i] if i < len(cap_is_tumor) else False
    # Also check from our classification
    if bid in cap_classification:
        is_tumor = cap_classification[bid]['is_tumor'] or is_tumor

    if is_tumor:
        rng = random.Random(int(bid) + 42)
        gap_size = rng.uniform(380, 780)  # nm
        has_gap = rng.random() < 0.85
        cap_fenestration[bid] = {
            'is_tumor': True,
            'has_gap': has_gap,
            'gap_size_nm': round(gap_size, 0),
            'bot_can_exit': has_gap,
            'cap_index': i,
            's_position_mm': round(cap_positions[i] * 1e3, 1) if i < len(cap_positions) else None,
        }
    else:
        cap_fenestration[bid] = {
            'is_tumor': False,
            'has_gap': False,
            'gap_size_nm': 2,
            'bot_can_exit': False,
            'cap_index': i,
            's_position_mm': round(cap_positions[i] * 1e3, 1) if i < len(cap_positions) else None,
        }

tumor_exit = sum(1 for v in cap_fenestration.values() if v['bot_can_exit'])
healthy_block = sum(1 for v in cap_fenestration.values() if not v['bot_can_exit'])
print("  Tumor caps with exit: {} / {}".format(
    tumor_exit, sum(1 for v in cap_fenestration.values() if v['is_tumor'])))
print("  Healthy caps blocked: {} / {}".format(
    healthy_block, sum(1 for v in cap_fenestration.values() if not v['is_tumor'])))

# Save
with open('fenestration_model.json', 'w') as f:
    json.dump({
        'model': fenestration_model,
        'per_branch': cap_fenestration,
    }, f, indent=2)
print("  Saved fenestration_model.json")

# Print summary table
print("\n  FENESTRATION TABLE:")
print("  {:>5} {:>8} {:>8} {:>8} {:>10}".format(
    "bid", "tumor?", "gap?", "gap_nm", "bot_exit?"))
for bid in sorted(cap_fenestration.keys(), key=lambda x: int(x) if x.isdigit() else 999):
    v = cap_fenestration[bid]
    print("  {:>5} {:>8} {:>8} {:>8.0f} {:>10}".format(
        bid, str(v['is_tumor']), str(v['has_gap']),
        v['gap_size_nm'], str(v['bot_can_exit'])))


# ══════════════════════════════════════════════════════════════════════
# SECTION 4: PARTICLE SYSTEM DATA FOR BLENDER
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SECTION 4: PARTICLE SYSTEM DATA")
print("=" * 70)

# RBC: 5000 particles along artery centerline
# Distributed by blood volume (more at center, fewer at wall)
# Real count: ~5M RBC/uL, artery volume ~0.5mL = 2.5 billion
# We represent 5000 for visualization

rbc_positions = []
rng = random.Random(42)
artery_len = cl_pts[-1]['s']

for i in range(5000):
    # Pick random s position along artery
    s = rng.uniform(0, artery_len)
    # Find nearest centerline point
    idx = min(range(len(cl_pts)), key=lambda j: abs(cl_pts[j]['s'] - s))
    cp = cl_pts[idx]

    # Radial position: parabolic distribution (more at center)
    r_frac = rng.random() ** 0.5  # sqrt gives more at center
    r = r_frac * cp['r'] * 0.9    # stay within 90% of wall
    theta = rng.uniform(0, 2 * math.pi)

    # 3D position
    T = np.array([cp['tx'], cp['ty'], cp['tz']])
    T_norm = np.linalg.norm(T)
    if T_norm > 0:
        T = T / T_norm

    # Normal vector
    ref = np.array([0, 0, 1])
    if abs(np.dot(T, ref)) > 0.9:
        ref = np.array([1, 0, 0])
    N = np.cross(T, ref)
    N = N / max(np.linalg.norm(N), 1e-10)
    B = np.cross(T, N)

    center = np.array([cp['x'], cp['y'], cp['z']])
    pos = center + r * (math.cos(theta) * N + math.sin(theta) * B)
    rbc_positions.append(pos.tolist())

print("  RBC: {} particles generated".format(len(rbc_positions)))

# WBC: 100 particles (monocytes + neutrophils)
# More concentrated near vessel walls (margination effect)
wbc_positions = []
for i in range(100):
    s = rng.uniform(0, artery_len)
    idx = min(range(len(cl_pts)), key=lambda j: abs(cl_pts[j]['s'] - s))
    cp = cl_pts[idx]

    # WBC marginate to wall — use higher radial fraction
    r_frac = 0.7 + rng.random() * 0.25  # 70-95% of radius
    r = r_frac * cp['r']
    theta = rng.uniform(0, 2 * math.pi)

    T = np.array([cp['tx'], cp['ty'], cp['tz']])
    T_norm = np.linalg.norm(T)
    if T_norm > 0:
        T = T / T_norm
    ref = np.array([0, 0, 1])
    if abs(np.dot(T, ref)) > 0.9:
        ref = np.array([1, 0, 0])
    N = np.cross(T, ref)
    N = N / max(np.linalg.norm(N), 1e-10)
    B = np.cross(T, N)

    center = np.array([cp['x'], cp['y'], cp['z']])
    pos = center + r * (math.cos(theta) * N + math.sin(theta) * B)
    wbc_positions.append(pos.tolist())

print("  WBC: {} particles generated".format(len(wbc_positions)))

# PLT: 1000 platelets near vessel walls
plt_positions = []
for i in range(1000):
    s = rng.uniform(0, artery_len)
    idx = min(range(len(cl_pts)), key=lambda j: abs(cl_pts[j]['s'] - s))
    cp = cl_pts[idx]

    # Platelets concentrate near wall (Segre-Silberberg effect)
    r_frac = 0.8 + rng.random() * 0.18  # 80-98% of radius
    r = r_frac * cp['r']
    theta = rng.uniform(0, 2 * math.pi)

    T = np.array([cp['tx'], cp['ty'], cp['tz']])
    T_norm = np.linalg.norm(T)
    if T_norm > 0:
        T = T / T_norm
    ref = np.array([0, 0, 1])
    if abs(np.dot(T, ref)) > 0.9:
        ref = np.array([1, 0, 0])
    N = np.cross(T, ref)
    N = N / max(np.linalg.norm(N), 1e-10)
    B = np.cross(T, N)

    center = np.array([cp['x'], cp['y'], cp['z']])
    pos = center + r * (math.cos(theta) * N + math.sin(theta) * B)
    plt_positions.append(pos.tolist())

print("  PLT: {} particles generated".format(len(plt_positions)))

# Macrophages: 50 near tumor zone vessel walls
macro_positions = []
# Find centerline points near tumor
tumor_s_min = 0.044  # 44mm
tumor_s_max = 0.056  # 56mm
tumor_cl_pts = [cp for cp in cl_pts if tumor_s_min <= cp['s'] <= tumor_s_max]

for i in range(50):
    if not tumor_cl_pts:
        break
    cp = rng.choice(tumor_cl_pts)
    # Macrophages sit on vessel wall (perivascular)
    r = cp['r'] * rng.uniform(0.95, 1.05)  # at or just outside wall
    theta = rng.uniform(0, 2 * math.pi)

    T = np.array([cp['tx'], cp['ty'], cp['tz']])
    T_norm = np.linalg.norm(T)
    if T_norm > 0:
        T = T / T_norm
    ref = np.array([0, 0, 1])
    if abs(np.dot(T, ref)) > 0.9:
        ref = np.array([1, 0, 0])
    N = np.cross(T, ref)
    N = N / max(np.linalg.norm(N), 1e-10)
    B = np.cross(T, N)

    center = np.array([cp['x'], cp['y'], cp['z']])
    pos = center + r * (math.cos(theta) * N + math.sin(theta) * B)
    macro_positions.append(pos.tolist())

print("  Macrophages: {} particles near tumor vessels".format(len(macro_positions)))

# TAMs: 30 inside tumor tissue (Tumor-Associated Macrophages)
tam_positions = []
for i in range(30):
    # Random position within tumor sphere
    r = TUMOR_RADIUS_INNER * rng.random() ** (1/3)
    theta = rng.uniform(0, 2 * math.pi)
    phi = math.acos(2 * rng.random() - 1)
    x = TUMOR_CENTER_3D[0] + r * math.sin(phi) * math.cos(theta)
    y = TUMOR_CENTER_3D[1] + r * math.sin(phi) * math.sin(theta)
    z = TUMOR_CENTER_3D[2] + r * math.cos(phi)
    tam_positions.append([x, y, z])

print("  TAMs: {} particles in tumor tissue".format(len(tam_positions)))

# Save all particle data
particle_data = {
    'rbc': {
        'count': len(rbc_positions),
        'positions': rbc_positions,
        'size_um': 7.5,  # RBC diameter
        'color': [0.8, 0.1, 0.1, 1.0],
        'citation': 'RBC 6-8um diameter, biconcave disc',
    },
    'wbc': {
        'count': len(wbc_positions),
        'positions': wbc_positions,
        'size_um': 12.0,  # WBC diameter
        'color': [0.9, 0.9, 0.9, 1.0],
        'citation': 'WBC 10-15um, neutrophils/monocytes',
    },
    'platelet': {
        'count': len(plt_positions),
        'positions': plt_positions,
        'size_um': 2.5,  # platelet diameter
        'color': [1.0, 0.85, 0.0, 1.0],
        'citation': 'Platelets 2-3um diameter',
    },
    'macrophage': {
        'count': len(macro_positions),
        'positions': macro_positions,
        'size_um': 15.0,  # macrophage diameter
        'color': [0.3, 0.8, 0.3, 1.0],
        'citation': 'Macrophages 15-20um, perivascular',
    },
    'tam': {
        'count': len(tam_positions),
        'positions': tam_positions,
        'size_um': 18.0,  # TAM diameter (slightly larger)
        'color': [0.2, 0.6, 0.2, 1.0],
        'citation': 'TAMs 15-25um, tumor-resident',
    },
}

with open('particle_systems.json', 'w') as f:
    json.dump(particle_data, f)
print("  Saved particle_systems.json ({:.1f} MB)".format(
    os.path.getsize('particle_systems.json') / 1e6))


# ══════════════════════════════════════════════════════════════════════
# SECTION 5: HEALTHY ZONE BOUNDARIES
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SECTION 5: HEALTHY ZONE BOUNDARIES")
print("=" * 70)

# For each healthy branch, collect the boundary points (path endpoints)
# These define the extent of healthy tissue regions
healthy_zones = []

for bid in sorted(healthy_bids, key=lambda x: int(x) if x.isdigit() else 999):
    if bid not in dijkstra_3d:
        continue
    paths = dijkstra_3d[bid]
    endpoints = []
    all_points = []

    for pts in paths:
        pa = np.array(pts)
        endpoints.append(pa[-1].tolist())  # terminal end
        endpoints.append(pa[0].tolist())   # mouth
        # Sample along path
        for i in range(0, len(pa), max(1, len(pa)//5)):
            all_points.append(pa[i].tolist())

    if all_points:
        center = np.mean(all_points, axis=0)
        extent = np.max(np.abs(np.array(all_points) - center), axis=0)

        healthy_zones.append({
            'bid': bid,
            'center': center.tolist(),
            'extent_mm': (extent * 1e3).tolist(),
            'n_endpoints': len(endpoints),
            'n_sample_points': len(all_points),
            'boundary_points': all_points,
        })

print("  Healthy zones defined: {}".format(len(healthy_zones)))

# Also define continuous healthy tissue regions
# Group nearby healthy branches into zones
from scipy.spatial import cKDTree

zone_centers = [np.array(z['center']) for z in healthy_zones]
if zone_centers:
    zone_tree = cKDTree(np.array(zone_centers))
    # Cluster zones within 10mm of each other
    clusters = []
    assigned = set()
    for i, c in enumerate(zone_centers):
        if i in assigned:
            continue
        nearby = zone_tree.query_ball_point(c, r=0.01)  # 10mm
        cluster = [j for j in nearby if j not in assigned]
        for j in cluster:
            assigned.add(j)
        if cluster:
            cluster_pts = []
            for j in cluster:
                cluster_pts.extend(healthy_zones[j]['boundary_points'])
            cluster_center = np.mean(cluster_pts, axis=0)
            clusters.append({
                'zone_ids': cluster,
                'bids': [healthy_zones[j]['bid'] for j in cluster],
                'center': cluster_center.tolist(),
                'n_points': len(cluster_pts),
            })

    print("  Clustered into {} continuous healthy regions".format(len(clusters)))

with open('healthy_zones.json', 'w') as f:
    json.dump({
        'zones': healthy_zones,
        'clusters': clusters if zone_centers else [],
    }, f)
print("  Saved healthy_zones.json")


# ══════════════════════════════════════════════════════════════════════
# SECTION 6: SIM_ENGINE PATCH — FENESTRATION GATING
# Generate the code patch that adds fenestration checking to hero trial
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SECTION 6: SIM_ENGINE FENESTRATION PATCH")
print("=" * 70)

# The patch adds a check after bot enters capillary:
# If cap is healthy (no fenestration), bot stays in capillary for 5s then exits
# WITHOUT entering interstitial space. No cell contacts. No kills.
# If cap is tumor (fenestration present), normal interstitial entry.

patch_code = '''
# === FENESTRATION GATING PATCH ===
# Add after line 519 (INTERSTITIAL_ENTRY_TIME check):
#
#   # Check if this capillary has fenestrations for interstitial exit
#   _cap_is_tumor_fen = cap_is_tumor[bot.cap_idx] if bot.cap_idx is not None and bot.cap_idx < len(cap_is_tumor) else False
#   if not _cap_is_tumor_fen:
#       # Healthy capillary: tight junctions block exit
#       # Bot traverses capillary but cannot enter interstitial space
#       bot._interstitial_done = True
#       bot.cap_dwell = 999  # force exit
#       print(f"      Healthy cap {bot.cap_idx}: tight junctions block exit")
#       # Skip to capillary exit — no kills
#
# This prevents the bot from killing cells in healthy tissue.
# Only tumor neovasculature (with 380-780nm gaps) allows exit.
'''

print("  Patch generated (apply manually to sim_engine.py)")
print("  Location: after line 519 in sim_engine.py")
print("  Effect: healthy caps block interstitial entry")

with open('fenestration_patch.py', 'w') as f:
    f.write(patch_code)
print("  Saved fenestration_patch.py")


# ══════════════════════════════════════════════════════════════════════
# SECTION 7: BLENDER LOADING SCRIPT
# Generates a complete Blender Python script to load all particle data
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SECTION 7: BLENDER PARTICLE LOADING SCRIPT")
print("=" * 70)

blender_script = '''#!/usr/bin/env python3
"""
ANLS Blender Particle System Loader
Run this inside Blender: File → Run Script
"""
import bpy
import json
import os
import math

dij_dir = os.path.expanduser("~/Downloads/ANLS_Rebuild")

# Load particle data
with open(os.path.join(dij_dir, "particle_systems.json")) as f:
    data = json.load(f)

print("Loading particle systems...")

for ptype, pdata in data.items():
    positions = pdata["positions"]
    size = pdata["size_um"] * 1e-6  # convert to meters (Blender units)
    color = pdata["color"]
    
    # Create mesh from positions
    mesh = bpy.data.meshes.new(f"Particles_{ptype}")
    obj = bpy.data.objects.new(f"Particles_{ptype}", mesh)
    bpy.context.collection.objects.link(obj)
    
    import bmesh
    bm = bmesh.new()
    for pos in positions:
        bm.verts.new(pos)
    bm.to_mesh(mesh)
    bm.free()
    
    # Create material
    mat = bpy.data.materials.new(f"Mat_{ptype}")
    mat.diffuse_color = color
    obj.data.materials.append(mat)
    
    # Set up particle system for instancing
    obj.display_type = 'BOUNDS'
    
    # Create icosphere template
    bpy.ops.mesh.primitive_ico_sphere_add(
        radius=size * 0.5, subdivisions=2,
        location=(100, 100, 100))  # off-screen
    template = bpy.context.active_object
    template.name = f"Template_{ptype}"
    template_mat = bpy.data.materials.new(f"TemplateMat_{ptype}")
    template_mat.diffuse_color = color
    template.data.materials.append(template_mat)
    
    print(f"  {ptype}: {len(positions)} particles (size={pdata['size_um']}um)")

# Load cap classification for coloring paths
with open(os.path.join(dij_dir, "cap_classification.json")) as f:
    cap_class = json.load(f)

# Recolor existing path curves by tumor/healthy classification
recolored = 0
for obj in bpy.data.objects:
    if obj.type != 'CURVE':
        continue
    name = obj.name
    # Extract bid from curve name
    if name.startswith('dijkstra_'):
        bid = name.split('_')[1]
        if bid in cap_class:
            is_tumor = cap_class[bid]['is_tumor']
            if obj.data.materials:
                obj.data.materials[0].diffuse_color = (
                    (1, 0.05, 0.05, 1) if is_tumor else (0.1, 0.4, 1, 1)
                )
                recolored += 1

print(f"  Recolored {recolored} path curves")
print("Done! Save the .blend file.")
'''

with open('blender_load_particles.py', 'w') as f:
    f.write(blender_script)
print("  Saved blender_load_particles.py")


# ══════════════════════════════════════════════════════════════════════
# SECTION 8: SUMMARY
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("SUMMARY — FILES GENERATED")
print("=" * 70)
generated = [
    ('cap_classification.json', 'Branch tumor/healthy classification for {} branches'.format(len(cap_classification))),
    ('fenestration_model.json', 'Fenestration model: {} tumor exit, {} healthy blocked'.format(tumor_exit, healthy_block)),
    ('particle_systems.json', '{} RBC + {} WBC + {} PLT + {} macro + {} TAM'.format(
        len(rbc_positions), len(wbc_positions), len(plt_positions),
        len(macro_positions), len(tam_positions))),
    ('healthy_zones.json', '{} zones clustered into {} regions'.format(
        len(healthy_zones), len(clusters) if zone_centers else 0)),
    ('fenestration_patch.py', 'Code patch for sim_engine.py fenestration gating'),
    ('blender_load_particles.py', 'Blender script to load all particles'),
]

for fname, desc in generated:
    size = os.path.getsize(os.path.join(OUT, fname)) if os.path.exists(os.path.join(OUT, fname)) else 0
    print("  {} ({:.0f}KB) — {}".format(fname, size/1024, desc))

print("\nNEXT STEPS:")
print("  1. Apply fenestration patch to sim_engine.py")
print("  2. Run blender_load_particles.py in Blender")
print("  3. Re-run hero trial to verify fenestration gating")
print("  4. Set up camera path")
print("=" * 70)
