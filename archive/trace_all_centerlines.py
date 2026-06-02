"""
ANLS Vessel Centerline Tracer — Blender Headless Script
=========================================================
Traces centerlines through ALL untraced vessel branches in the mesh.

For each gap stub (single-point bifurcation), this script:
1. Finds the nearest mesh vertex to the stub coordinate
2. Determines the local vessel direction
3. Marches along the vessel tube by computing cross-section centroids
4. Outputs a multi-point dijkstra CSV

Run headlessly:
  /Applications/Blender.app/Contents/MacOS/Blender \
    '/Users/sid/Downloads/ANLS FINAL NEW FINAL CAP ARTERI ART.blend' \
    --background --python trace_all_centerlines.py

Outputs: dijkstra_traced_<branch>_<tip>.csv files in ANLS_Rebuild/
"""

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
import csv
import os
import sys
import time

OUTPUT_DIR = os.path.expanduser("~/Downloads/ANLS_Rebuild")
MESH_NAME = "Ulnar_Artery"  # The one big mesh with all vessels

# Tracing parameters
STEP_SIZE = 0.00015       # 150μm step between centerline points (meters)
MAX_STEPS = 300           # Max points per centerline (~45mm max length)
SEARCH_RADIUS = 0.0006   # 600μm search radius for cross-section vertices
MIN_CROSS_SECTION = 5     # Minimum vertices in cross-section to continue
MIN_PATH_POINTS = 3       # Minimum points to save a path
DIRECTION_SMOOTHING = 0.7 # Blend factor: 0=pure new direction, 1=pure old direction


def get_mesh_data():
    """Extract world-space vertex positions from the mesh."""
    obj = bpy.data.objects.get(MESH_NAME)
    if obj is None:
        # Try finding by partial match
        for o in bpy.data.objects:
            if 'ulnar' in o.name.lower() or 'artery' in o.name.lower():
                obj = o
                print(f"  Found mesh: {o.name} ({len(o.data.vertices)} verts)")
                break
    
    if obj is None:
        print("ERROR: Could not find artery mesh!")
        print(f"  Available objects: {[o.name for o in bpy.data.objects[:20]]}")
        return None, None
    
    # Get world-space coordinates
    mesh = obj.data
    mat = obj.matrix_world
    verts = np.array([mat @ v.co for v in mesh.vertices])
    
    print(f"  Mesh: {obj.name}, {len(verts)} vertices")
    print(f"  Bounds: x=[{verts[:,0].min():.4f}, {verts[:,0].max():.4f}]")
    print(f"          y=[{verts[:,1].min():.4f}, {verts[:,1].max():.4f}]")
    print(f"          z=[{verts[:,2].min():.4f}, {verts[:,2].max():.4f}]")
    
    return verts, obj


def build_kdtree(verts):
    """Build KD-tree for fast spatial queries."""
    kd = KDTree(len(verts))
    for i, v in enumerate(verts):
        kd.insert(Vector(v), i)
    kd.balance()
    return kd


def find_cross_section(verts, center, direction, radius, kd):
    """
    Find vertices that form a cross-section perpendicular to direction.
    Returns indices of vertices within a thin slice.
    """
    # Find all vertices within search sphere
    nearby = kd.find_range(Vector(center), radius)
    if len(nearby) < MIN_CROSS_SECTION:
        return [], np.array(center)
    
    # Filter to thin slice perpendicular to direction
    direction = direction / np.linalg.norm(direction)
    slice_half = STEP_SIZE * 0.6  # Thin slice thickness
    
    cross_indices = []
    cross_positions = []
    for co, idx, dist in nearby:
        offset = np.array(co) - center
        along = np.dot(offset, direction)
        if abs(along) < slice_half:
            cross_indices.append(idx)
            cross_positions.append(np.array(co))
    
    if len(cross_positions) < MIN_CROSS_SECTION:
        return cross_indices, np.array(center)
    
    centroid = np.mean(cross_positions, axis=0)
    return cross_indices, centroid


def estimate_initial_direction(verts, start_pos, kd, existing_paths):
    """
    Estimate vessel direction at a bifurcation point.
    Uses the direction AWAY from the parent branch centerline.
    """
    # Find nearby vertices to estimate local vessel direction
    nearby = kd.find_range(Vector(start_pos), SEARCH_RADIUS * 2)
    if len(nearby) < 10:
        return None
    
    positions = np.array([np.array(co) for co, idx, dist in nearby])
    
    # PCA: principal direction of nearby vertices = vessel direction
    centered = positions - positions.mean(axis=0)
    try:
        cov = np.cov(centered.T)
        eigenvalues, eigenvectors = np.linalg.eigh(cov)
        # Largest eigenvalue = vessel direction
        primary_dir = eigenvectors[:, np.argmax(eigenvalues)]
    except:
        return None
    
    # Check if we should flip: direction should go AWAY from parent
    # Use the existing dijkstra paths to find parent direction
    if existing_paths:
        # Find closest existing path endpoint
        min_dist = float('inf')
        parent_dir = None
        for path_pts in existing_paths:
            if len(path_pts) < 2:
                continue
            # Check last few points of path
            for pt in path_pts[-3:]:
                d = np.linalg.norm(np.array(pt) - start_pos)
                if d < min_dist:
                    min_dist = d
                    # Parent direction is from second-to-last to last point
                    if len(path_pts) >= 2:
                        parent_dir = np.array(path_pts[-1]) - np.array(path_pts[-2])
        
        if parent_dir is not None and min_dist < SEARCH_RADIUS * 3:
            parent_dir = parent_dir / max(np.linalg.norm(parent_dir), 1e-12)
            # If primary_dir points back toward parent, flip it
            if np.dot(primary_dir, parent_dir) < 0:
                primary_dir = -primary_dir
    
    return primary_dir


def trace_centerline(verts, start_pos, initial_dir, kd):
    """
    Trace a centerline through the vessel starting from start_pos.
    Returns list of 3D points.
    """
    path = [start_pos.copy()]
    pos = start_pos.copy()
    direction = initial_dir.copy()
    direction = direction / np.linalg.norm(direction)
    
    stale_count = 0
    
    for step in range(MAX_STEPS):
        # Step forward
        new_pos = pos + direction * STEP_SIZE
        
        # Find cross-section at new position
        cross_idx, centroid = find_cross_section(
            verts, new_pos, direction, SEARCH_RADIUS, kd)
        
        if len(cross_idx) < MIN_CROSS_SECTION:
            # Try with larger radius
            cross_idx, centroid = find_cross_section(
                verts, new_pos, direction, SEARCH_RADIUS * 1.5, kd)
            if len(cross_idx) < MIN_CROSS_SECTION:
                break  # Vessel ended
        
        # Update direction: from current centroid to new centroid
        new_dir = centroid - pos
        new_dir_norm = np.linalg.norm(new_dir)
        
        if new_dir_norm < STEP_SIZE * 0.1:
            stale_count += 1
            if stale_count > 5:
                break  # Stuck
            continue
        
        stale_count = 0
        new_dir = new_dir / new_dir_norm
        
        # Smooth direction to prevent zigzag
        direction = DIRECTION_SMOOTHING * direction + (1 - DIRECTION_SMOOTHING) * new_dir
        direction = direction / np.linalg.norm(direction)
        
        # Move to centroid
        pos = centroid.copy()
        
        # Check if we've looped back (distance to start decreasing after moving away)
        dist_to_start = np.linalg.norm(pos - start_pos)
        if step > 10 and dist_to_start < STEP_SIZE * 2:
            break  # Looped back
        
        # Check for self-intersection (too close to earlier points)
        if step > 20 and len(path) > 20:
            recent_dists = [np.linalg.norm(pos - np.array(p)) for p in path[-20:-5]]
            if any(d < STEP_SIZE * 0.3 for d in recent_dists):
                break  # Self-intersection
        
        path.append(pos.copy())
    
    return path


def trace_both_directions(verts, start_pos, initial_dir, kd):
    """
    Trace in both directions from a bifurcation point.
    Returns the longer path (or both if they diverge).
    """
    # Forward trace
    path_fwd = trace_centerline(verts, start_pos, initial_dir, kd)
    
    # Backward trace (opposite direction)
    path_bwd = trace_centerline(verts, start_pos, -initial_dir, kd)
    
    # Return the longer one, or combine if both are substantial
    if len(path_fwd) >= MIN_PATH_POINTS and len(path_bwd) >= MIN_PATH_POINTS:
        # Both directions found vessel — return both as separate paths
        return [path_fwd, list(reversed(path_bwd))]
    elif len(path_fwd) >= MIN_PATH_POINTS:
        return [path_fwd]
    elif len(path_bwd) >= MIN_PATH_POINTS:
        return [list(reversed(path_bwd))]
    else:
        return []


def load_existing_paths():
    """Load existing dijkstra paths to help with direction estimation."""
    paths = []
    for fname in os.listdir(OUTPUT_DIR):
        if not fname.startswith('dijkstra_') or not fname.endswith('.csv'):
            continue
        pts = []
        try:
            with open(os.path.join(OUTPUT_DIR, fname)) as f:
                for row in csv.DictReader(f):
                    pts.append([float(row['x']), float(row['y']), float(row['z'])])
        except:
            continue
        if len(pts) >= 2:
            paths.append(pts)
    return paths


def load_gap_stubs():
    """Load all single-point gap stubs."""
    stubs = {}
    for fname in sorted(os.listdir(OUTPUT_DIR)):
        if not fname.startswith('gap_') or not fname.endswith('.csv'):
            continue
        try:
            with open(os.path.join(OUTPUT_DIR, fname)) as f:
                lines = f.readlines()
            if len(lines) <= 2:  # Header + 1 data row = stub
                parts = lines[1].strip().split(',')
                pos = [float(parts[1]), float(parts[2]), float(parts[3])]
                stubs[fname] = np.array(pos)
        except:
            continue
    return stubs


def save_path(path, filename):
    """Save centerline path as CSV."""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['x', 'y', 'z'])
        for pt in path:
            writer.writerow([f'{pt[0]:.8f}', f'{pt[1]:.8f}', f'{pt[2]:.8f}'])
    return filepath


def main():
    t_start = time.time()
    print("=" * 60)
    print("  ANLS Vessel Centerline Tracer")
    print("=" * 60)
    
    # Step 1: Load mesh
    print("\n[1/5] Loading mesh...")
    verts, obj = get_mesh_data()
    if verts is None:
        print("FATAL: No mesh found. Aborting.")
        return
    
    # Step 2: Build KD-tree
    print(f"\n[2/5] Building KD-tree ({len(verts)} vertices)...")
    kd = build_kdtree(verts)
    print(f"  KD-tree built in {time.time()-t_start:.1f}s")
    
    # Step 3: Load existing paths and gap stubs
    print(f"\n[3/5] Loading existing paths and stubs...")
    existing_paths = load_existing_paths()
    stubs = load_gap_stubs()
    print(f"  {len(existing_paths)} existing paths, {len(stubs)} gap stubs to trace")
    
    # Deduplicate stubs by position (many share same start coordinate)
    unique_positions = {}
    for fname, pos in stubs.items():
        key = f"{pos[0]:.6f},{pos[1]:.6f},{pos[2]:.6f}"
        if key not in unique_positions:
            unique_positions[key] = (pos, [])
        unique_positions[key][1].append(fname)
    print(f"  {len(unique_positions)} unique bifurcation positions")
    
    # Step 4: Trace centerlines
    print(f"\n[4/5] Tracing centerlines...")
    total_traced = 0
    total_failed = 0
    total_points = 0
    
    for i, (key, (pos, fnames)) in enumerate(unique_positions.items()):
        # Estimate initial direction
        initial_dir = estimate_initial_direction(verts, pos, kd, existing_paths)
        if initial_dir is None:
            total_failed += 1
            continue
        
        # Trace in both directions
        paths = trace_both_directions(verts, pos, initial_dir, kd)
        
        if not paths:
            total_failed += 1
            continue
        
        # Save paths
        # Use the branch ID from the first stub filename
        base_name = fnames[0].replace('gap_path_', '').replace('.csv', '')
        
        for pi, path in enumerate(paths):
            if len(path) < MIN_PATH_POINTS:
                continue
            out_name = f"dijkstra_traced_{base_name}_d{pi}.csv"
            save_path(path, out_name)
            total_traced += 1
            total_points += len(path)
        
        if (i + 1) % 20 == 0 or i == len(unique_positions) - 1:
            print(f"    Progress: {i+1}/{len(unique_positions)} positions, "
                  f"{total_traced} paths traced, {total_failed} failed")
    
    # Step 5: Summary
    elapsed = time.time() - t_start
    print(f"\n[5/5] Summary")
    print(f"  {'='*50}")
    print(f"  Unique positions:  {len(unique_positions)}")
    print(f"  Paths traced:      {total_traced}")
    print(f"  Failed:            {total_failed}")
    print(f"  Total points:      {total_points}")
    if total_traced > 0:
        print(f"  Avg points/path:   {total_points/total_traced:.1f}")
    print(f"  Time:              {elapsed:.1f}s")
    print(f"  Output dir:        {OUTPUT_DIR}")
    
    # Count total dijkstra files now
    all_dij = [f for f in os.listdir(OUTPUT_DIR) 
               if f.startswith('dijkstra_') and f.endswith('.csv')]
    print(f"\n  Total dijkstra files now: {len(all_dij)}")
    print(f"  {'='*50}")


if __name__ == '__main__':
    main()
