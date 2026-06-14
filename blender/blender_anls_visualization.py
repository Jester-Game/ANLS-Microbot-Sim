"""
ANLS Blender Visualization v2 — correct scale + real arteriole tubes.

Fixes from v1:
  - scale_length=1.0 (1 unit = 1 meter). Tumor = 6mm radius = 1.2cm diameter. ✓
  - Dijkstra arteriole tubes drawn from actual vessel skeletonization data
  - Ulnar_Artery_current.glb imported as real mesh (optional, toggle below)
  - Tumor-feeding colored_components GLBs imported for real vessel geometry

Run inside Blender: Text Editor → Run Script
Or headless: blender --background --python blender_anls_visualization.py
"""

import bpy, csv, math, os, glob
import numpy as np

SCRIPT_DIR     = os.path.dirname(os.path.abspath(__file__))
# Data lives in the repo root (parent of blender/)
DATA_DIR       = os.path.dirname(SCRIPT_DIR)
CENTERLINE_CSV = os.path.join(DATA_DIR, "centerline_blender_FULL.csv")
MOUTHS_CSV     = os.path.join(DATA_DIR, "arteriole_mouths_blender.csv")
TRAJ_CSV       = os.path.join(DATA_DIR, "hero_trajectory_seed42.csv")
COMP_DIR       = os.path.join(DATA_DIR, "colored_components")
FULL_MESH      = os.path.join(DATA_DIR, "Ulnar_Artery_current.glb")

# ── TOGGLE THESE based on RAM / detail needed ────────────────────────────
IMPORT_FULL_MESH     = False   # 352MB — set True for full vessel mesh
IMPORT_TUMOR_COMPS   = False   # OFF — full GLBs contain entire vessel tree including
                                # branches 10mm+ from artery = floating geometry
IMPORT_HEALTHY_COMPS = False   # OFF
DRAW_DIJKSTRA_TUMOR  = True    # Skeletor paths filtered to artery-connected only
DRAW_DIJKSTRA_HEALTHY= False   # OFF — too many paths
DRAW_HERO_TRAJ       = True    # hero bot trajectory

TUMOR_VESSEL_IDS   = {'31', '35', '29', '33', '34'}
HEALTHY_SHOW_IDS   = {'9', '37'}  # not used when IMPORT_HEALTHY_COMPS=False

# ── Physics values ─────────────────────────────────────────────────────
TUMOR_CENTER  = (0.007982, -0.059003, 0.009018)   # meters (from Blender mesh)
TUMOR_RADIUS  = 0.006                               # 6mm → 1.2cm diameter
TUMOR_S_MM    = 53.7                               # arc-length at closest CL point
EVIDENCE_S_START = 0.0477  # m
EVIDENCE_S_END   = 0.0597  # m
TUMOR_BUFFER  = 0.012      # 12mm 3D distance threshold


def setup_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    # CRITICAL: scale_length=1.0 means 1 Blender unit = 1 meter
    # All CSV coordinates are in meters. Tumor radius 0.006m = 6mm = 1.2cm. ✓
    bpy.context.scene.unit_settings.system       = 'METRIC'
    bpy.context.scene.unit_settings.scale_length = 1.0
    bpy.context.scene.unit_settings.length_unit  = 'MILLIMETERS'


def make_mat(name, rgba, alpha_mode='OPAQUE'):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = False
    mat.diffuse_color = rgba
    if alpha_mode == 'BLEND':
        mat.blend_method = 'BLEND'
    return mat


def load_centerline(filepath):
    pts = []
    with open(filepath) as f:
        for row in csv.DictReader(f):
            pts.append({'s': float(row['s']), 'x': float(row['x']),
                        'y': float(row['y']), 'z': float(row['z'])})
    return sorted(pts, key=lambda p: p['s'])


def draw_centerline(cl_pts):
    """Artery centerline as a poly-curve with 1.25mm bevel radius."""
    cd = bpy.data.curves.new('Artery_CL', type='CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = 0.00125   # 1.25mm — anatomically correct artery radius
    cd.bevel_resolution = 6
    cd.fill_mode = 'FULL'
    sp = cd.splines.new('POLY')
    sp.points.add(len(cl_pts) - 1)
    for i, pt in enumerate(cl_pts):
        sp.points[i].co = (pt['x'], pt['y'], pt['z'], 1.0)
    obj = bpy.data.objects.new('Artery', cd)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_mat('Artery_Mat', (0.7, 0.05, 0.05, 0.8)))
    print(f"  Artery centerline: {len(cl_pts)} pts, "
          f"length={cl_pts[-1]['s']*1000:.0f}mm")
    return obj


def draw_evidence_zone(cl_pts):
    """Yellow tube overlaid on evidence accumulation region."""
    zone = [p for p in cl_pts if EVIDENCE_S_START <= p['s'] <= EVIDENCE_S_END]
    if not zone:
        return
    cd = bpy.data.curves.new('EvidenceZone', type='CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = 0.0018   # slightly larger than artery for visibility
    cd.bevel_resolution = 6
    sp = cd.splines.new('POLY')
    sp.points.add(len(zone) - 1)
    for i, pt in enumerate(zone):
        sp.points[i].co = (pt['x'], pt['y'], pt['z'], 1.0)
    obj = bpy.data.objects.new('Evidence_Zone', cd)
    bpy.context.collection.objects.link(obj)
    mat = make_mat('Ev_Mat', (1.0, 0.85, 0.0, 0.6), 'BLEND')
    obj.data.materials.append(mat)
    print(f"  Evidence zone: s={EVIDENCE_S_START*1000:.1f}–{EVIDENCE_S_END*1000:.1f}mm")


def draw_tumor():
    """Tumor sphere — 6mm radius = 12mm diameter = 1.2cm. ✓"""
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=TUMOR_RADIUS,   # 0.006m = 6mm
        location=TUMOR_CENTER,
        segments=24, ring_count=16)
    obj = bpy.context.active_object
    obj.name = 'Tumor_1.2cm'
    mat = make_mat('Tumor_Mat', (0.85, 0.25, 0.0, 0.35), 'BLEND')
    obj.data.materials.append(mat)
    print(f"  Tumor: r={TUMOR_RADIUS*1000:.0f}mm, diameter={TUMOR_RADIUS*2*1000:.0f}mm = "
          f"{TUMOR_RADIUS*2*100:.1f}cm ✓")
    return obj


def draw_dijkstra_arterioles(cl_pts):
    """
    Draw Skeletor dijkstra centerline paths — only paths whose START POINT
    is within 5mm of the artery centerline. This filters out the 167 'floating'
    paths that start at internal skeleton nodes deep inside vessel branches.
    Those exist because Skeletor traces from every skeleton node, not just mouths.
    """
    if not DRAW_DIJKSTRA_TUMOR and not DRAW_DIJKSTRA_HEALTHY:
        print("  Dijkstra tubes: disabled")
        return

    cl_arr = np.array([[p['x'], p['y'], p['z']] for p in cl_pts])
    ARTERY_ATTACH_THRESH = 0.005   # 5mm — only draw paths connected to the artery

    tumor_mat   = make_mat('DijkTumor',   (0.0, 0.85, 0.35, 1.0))
    healthy_mat = make_mat('DijkHealthy', (0.3, 0.3, 0.3, 0.4))
    n_drawn = 0; n_skipped = 0

    for csv_path in sorted(glob.glob(os.path.join(DATA_DIR, "dijkstra_*.csv"))):
        parts = os.path.basename(csv_path).replace('.csv','').split('_')
        vid = parts[1] if len(parts) > 1 else 'unknown'
        is_tumor = vid in TUMOR_VESSEL_IDS

        if is_tumor and not DRAW_DIJKSTRA_TUMOR: continue
        if not is_tumor and not DRAW_DIJKSTRA_HEALTHY: continue
        if 'grey' in vid or 'auto' in vid: continue

        with open(csv_path) as f:
            rows = list(csv.DictReader(f))
        if len(rows) < 3: continue

        pts = [(float(r['x']), float(r['y']), float(r['z'])) for r in rows]

        # Filter: only draw if start point is within 5mm of artery centerline
        # Use explicit loop — avoid numpy axis kwarg issues in Blender's Python
        sx, sy, sz = pts[0]
        d_artery = min(
            math.sqrt((p['x']-sx)**2 + (p['y']-sy)**2 + (p['z']-sz)**2)
            for p in cl_pts
        )
        if d_artery > ARTERY_ATTACH_THRESH:
            n_skipped += 1
            continue

        cd = bpy.data.curves.new(f'Dijk_{vid}', type='CURVE')
        cd.dimensions = '3D'
        cd.bevel_depth = 0.00020 if is_tumor else 0.00012
        cd.bevel_resolution = 2
        sp = cd.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for i, (x, y, z) in enumerate(pts):
            sp.points[i].co = (x, y, z, 1.0)
        obj = bpy.data.objects.new(f'Dijk_{vid}', cd)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(tumor_mat if is_tumor else healthy_mat)
        n_drawn += 1

    print(f"  Dijkstra: {n_drawn} paths drawn, {n_skipped} floating paths filtered out")


def import_tumor_components():
    """Import colored_components GLBs for tumor-feeding vessels (real mesh geometry)."""
    if not IMPORT_TUMOR_COMPS or not os.path.isdir(COMP_DIR):
        return

    tumor_mat = make_mat('TumorVessel', (0.0, 0.85, 0.35, 1.0))   # bright green
    imported = 0

    for vid in sorted(TUMOR_VESSEL_IDS):
        glb_path = os.path.join(COMP_DIR, f"comp_{vid}.glb")
        if not os.path.exists(glb_path):
            print(f"  Missing: comp_{vid}.glb"); continue
        bpy.ops.import_scene.gltf(filepath=glb_path)
        for obj in bpy.context.selected_objects:
            obj.name = f"TumorVessel_{vid}"
            if obj.type == 'MESH':
                obj.data.materials.clear()
                obj.data.materials.append(tumor_mat)
        imported += 1
        print(f"  Tumor vessel {vid} imported ({os.path.getsize(glb_path)/1e6:.1f}MB)")

    print(f"  {imported} tumor vessel meshes — real geometry from Blender mesh ✓")


def import_healthy_components():
    """Import a few healthy vessel GLBs (just downstream of tumor for context)."""
    if not IMPORT_HEALTHY_COMPS or not os.path.isdir(COMP_DIR):
        return

    healthy_mat = make_mat('HealthyVessel', (0.6, 0.15, 0.15, 0.7))  # muted red
    imported = 0

    for vid in sorted(HEALTHY_SHOW_IDS):
        glb_path = os.path.join(COMP_DIR, f"comp_{vid}.glb")
        if not os.path.exists(glb_path):
            continue
        bpy.ops.import_scene.gltf(filepath=glb_path)
        for obj in bpy.context.selected_objects:
            obj.name = f"HealthyVessel_{vid}"
            if obj.type == 'MESH':
                obj.data.materials.clear()
                obj.data.materials.append(healthy_mat)
        imported += 1
        print(f"  Healthy vessel {vid} imported ({os.path.getsize(glb_path)/1e6:.1f}MB)")

    print(f"  {imported} healthy vessel meshes shown (first group downstream of tumor)")


def import_full_mesh():
    """Import the full 352MB GLB mesh. Toggle IMPORT_FULL_MESH=True."""
    if not IMPORT_FULL_MESH:
        return
    if not os.path.exists(FULL_MESH):
        print(f"  Full mesh not found: {FULL_MESH}")
        return
    print(f"  Importing full mesh ({os.path.getsize(FULL_MESH)/1e6:.0f}MB)...")
    bpy.ops.import_scene.gltf(filepath=FULL_MESH)
    print("  Full mesh imported")


def draw_arteriole_mouths(cl_pts):
    """Small spheres at arteriole mouth positions."""
    if not os.path.exists(MOUTHS_CSV):
        return
    tumor_mat   = make_mat('MouthTumor',   (0.0, 0.9, 0.1, 1.0))
    healthy_mat = make_mat('MouthHealthy', (0.5, 0.5, 0.5, 0.7))
    catheter_mat= make_mat('CathTip',      (0.0, 0.4, 1.0, 1.0))
    tc = np.array(TUMOR_CENTER)
    n_t = 0; n_h = 0

    with open(MOUTHS_CSV) as f:
        for row in csv.DictReader(f):
            pos = np.array([float(row['mouth_x']),
                            float(row['mouth_y']),
                            float(row['mouth_z'])])
            is_t = np.linalg.norm(pos - tc) <= TUMOR_BUFFER
            bpy.ops.mesh.primitive_uv_sphere_add(
                radius=0.00060,   # 0.6mm marker — visible at scene scale
                location=tuple(pos), segments=8, ring_count=4)
            obj = bpy.context.active_object
            obj.name = f"Cap_{'T' if is_t else 'H'}_{row['id']}"
            obj.data.materials.append(tumor_mat if is_t else healthy_mat)
            if is_t: n_t += 1
            else: n_h += 1

    # Catheter tip at s≈5mm
    if cl_pts:
        tip = min(cl_pts, key=lambda p: abs(p['s'] - 0.005))
        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=0.00100, location=(tip['x'], tip['y'], tip['z']),
            segments=8, ring_count=4)
        obj = bpy.context.active_object
        obj.name = "Catheter_Tip"
        obj.data.materials.append(catheter_mat)
        print(f"  Catheter tip at s={tip['s']*1000:.1f}mm")

    print(f"  Caps: {n_t} tumor (green), {n_h} healthy (grey)")


def draw_hero_trajectory(cl_pts):
    if not DRAW_HERO_TRAJ or not os.path.exists(TRAJ_CSV):
        print("  Hero trajectory: CSV not found")
        return
    cl_s = [p['s'] for p in cl_pts]
    def interp(s_val):
        idx = min(range(len(cl_s)), key=lambda i: abs(cl_s[i] - s_val))
        return (cl_pts[idx]['x'], cl_pts[idx]['y'], cl_pts[idx]['z'])

    pts_s = []
    with open(TRAJ_CSV) as f:
        for i, row in enumerate(csv.DictReader(f)):
            if i % 50 == 0:
                try:
                    pts_s.append(float(row.get('s', row.get('s_pos', 0))))
                except:
                    pass
    if not pts_s:
        return

    cd = bpy.data.curves.new('HeroTraj', type='CURVE')
    cd.dimensions = '3D'
    cd.bevel_depth = 0.00020   # 0.2mm — thin yellow line
    sp = cd.splines.new('POLY')
    sp.points.add(len(pts_s) - 1)
    for i, s in enumerate(pts_s):
        x, y, z = interp(s)
        sp.points[i].co = (x, y, z, 1.0)
    obj = bpy.data.objects.new('HeroTrajectory', cd)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(make_mat('TrajMat', (1.0, 1.0, 0.1, 1.0)))
    print(f"  Hero trajectory: {len(pts_s)} sampled points")


def setup_camera():
    """Camera looking at the tumor zone."""
    bpy.ops.object.light_add(type='SUN', location=(0.05, 0.0, 0.15))
    bpy.context.active_object.data.energy = 4.0
    bpy.ops.object.camera_add(
        location=(0.04, -0.035, 0.025),
        rotation=(math.radians(65), 0, math.radians(20)))
    cam = bpy.context.active_object
    cam.name = "ANLS_Camera"
    bpy.context.scene.camera = cam


def main():
    print("\n=== ANLS Visualization v2 ===")
    print(f"Scale: 1 Blender unit = 1 metre")
    print(f"Tumor: {TUMOR_RADIUS*1000:.0f}mm radius = {TUMOR_RADIUS*2*100:.1f}cm diameter")
    setup_scene()

    if not os.path.exists(CENTERLINE_CSV):
        print(f"ERROR: {CENTERLINE_CSV} not found"); return

    print("Loading centerline...")
    cl = load_centerline(CENTERLINE_CSV)
    print(f"  {len(cl)} pts, s: 0–{cl[-1]['s']*1000:.0f}mm")

    print("Drawing artery + evidence zone...")
    draw_centerline(cl)
    draw_evidence_zone(cl)

    print("Drawing tumor (1.2cm diameter)...")
    draw_tumor()

    print("Drawing dijkstra centerline tubes (Skeletor output)...")
    draw_dijkstra_arterioles(cl)

    print("Drawing arteriole mouth markers...")
    draw_arteriole_mouths(cl)

    print("Importing tumor vessel meshes (real geometry)...")
    import_tumor_components()

    print("Importing healthy vessel meshes (first downstream group)...")
    import_healthy_components()

    print("Importing full mesh (disabled by default)...")
    import_full_mesh()

    print("Drawing hero trajectory...")
    draw_hero_trajectory(cl)

    setup_camera()

    out = os.path.join(SCRIPT_DIR, "anls_visualization.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"\nSaved: {out}")
    print("\nLegend:")
    print("  Red tube       = ulnar artery (1.25mm radius)")
    print("  Gold section   = evidence zone (stiffness-elevated, 47.7-59.7mm)")
    print("  Orange sphere  = 1.2cm sarcoma (12mm diameter)")
    print("  Green tubes    = tumor-feeding arterioles (dijkstra skeleton)")
    print("  Grey tubes     = healthy downstream arterioles")
    print("  Green spheres  = tumor-cap mouths (within 12mm of tumor)")
    print("  Blue sphere    = catheter injection point (s=5mm)")
    print("  Yellow line    = hero bot trajectory (seed=42)")

main()
