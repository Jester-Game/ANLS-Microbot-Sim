"""
ANLS Blender Visualization — lightweight, RAM-efficient.

Run inside Blender's Text Editor → Run Script.
Or: blender --background --python blender_anls_visualization.py

What it draws:
  - Artery centerline as a smooth poly-spline curve (no mesh)
  - Tumor sphere at Blender 3D center [0.008, -0.059, 0.009], radius 6mm
  - Evidence accumulation zone (arc-length 47.7–59.7mm) highlighted on artery
  - Arteriole caps: GREEN = tumor-feeding, GREY = healthy
  - Catheter tip marker at s=5mm
  - Optional: hero trajectory if CSV exists

Memory: ~50MB total (vs 1.5GB if you import the full mesh).
All coordinates are in METRES (Blender scene scale = 1.0).
"""

import bpy, csv, math, os
import numpy as np

# ── Configuration ───────────────────────────────────────────────────────
SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
CENTERLINE_CSV = os.path.join(SCRIPT_DIR, "centerline_blender_FULL.csv")
MOUTHS_CSV     = os.path.join(SCRIPT_DIR, "arteriole_mouths_blender.csv")
TRAJ_CSV       = os.path.join(SCRIPT_DIR, "hero_trajectory_seed42.csv")

TUMOR_CENTER  = (0.007982, -0.059003, 0.009018)   # Blender world coords (m)
TUMOR_RADIUS  = 0.006                               # 6mm
TUMOR_S_MM    = 53.7                               # arc-length of closest CL point

EVIDENCE_S_START = 0.0477  # m — stiffness zone start (tumor_s - radius*1.5)
EVIDENCE_S_END   = 0.0597  # m — stiffness zone end   (tumor_s + radius*1.5)

TUMOR_BUFFER_M = 0.012     # 12mm — 3D distance threshold for tumor cap


# ── Helper: clear and set up scene ─────────────────────────────────────
def setup_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    bpy.context.scene.unit_settings.system      = 'METRIC'
    bpy.context.scene.unit_settings.length_unit = 'MILLIMETERS'
    bpy.context.scene.unit_settings.scale_length = 0.001  # 1 unit = 1mm


# ── Helper: create material ─────────────────────────────────────────────
def make_mat(name, color_rgba):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = False
    mat.diffuse_color = color_rgba
    return mat


# ── Load centerline ─────────────────────────────────────────────────────
def load_centerline(filepath):
    pts = []
    with open(filepath) as f:
        for row in csv.DictReader(f):
            pts.append({
                's': float(row['s']),
                'x': float(row['x']),
                'y': float(row['y']),
                'z': float(row['z']),
                'r': float(row.get('r', 1.25e-3)),
            })
    return sorted(pts, key=lambda p: p['s'])


# ── Draw artery centerline as curve ────────────────────────────────────
def draw_centerline(cl_pts):
    """Lightweight poly spline — one vertex per centerline point."""
    curve_data = bpy.data.curves.new('Artery_Centerline', type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = 1  # no subdivision needed for poly
    curve_data.bevel_depth  = 0.0008  # 0.8mm radius for display (artery ~1.25mm)
    curve_data.bevel_resolution = 4

    spline = curve_data.splines.new('POLY')
    spline.points.add(len(cl_pts) - 1)
    for i, pt in enumerate(cl_pts):
        spline.points[i].co = (pt['x'], pt['y'], pt['z'], 1.0)

    obj = bpy.data.objects.new('Artery', curve_data)
    bpy.context.collection.objects.link(obj)

    mat = make_mat('Artery_Mat', (0.8, 0.1, 0.1, 0.6))  # red, semi-transparent
    obj.data.materials.append(mat)
    print(f"  Artery: {len(cl_pts)} centerline points")
    return obj


# ── Draw evidence zone on artery ───────────────────────────────────────
def draw_evidence_zone(cl_pts):
    """Highlight the s=47.7–59.7mm stiffness zone where evidence accumulates."""
    zone_pts = [p for p in cl_pts
                if EVIDENCE_S_START <= p['s'] <= EVIDENCE_S_END]
    if not zone_pts:
        print("  Warning: no centerline points in evidence zone")
        return

    curve_data = bpy.data.curves.new('Evidence_Zone', type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = 0.0016  # wider than artery to overlay
    curve_data.bevel_resolution = 4

    spline = curve_data.splines.new('POLY')
    spline.points.add(len(zone_pts) - 1)
    for i, pt in enumerate(zone_pts):
        spline.points[i].co = (pt['x'], pt['y'], pt['z'], 1.0)

    obj = bpy.data.objects.new('Evidence_Zone', curve_data)
    bpy.context.collection.objects.link(obj)

    mat = make_mat('Evidence_Mat', (1.0, 0.85, 0.0, 0.5))  # yellow
    obj.data.materials.append(mat)
    print(f"  Evidence zone: {len(zone_pts)} pts, "
          f"s={EVIDENCE_S_START*1000:.1f}–{EVIDENCE_S_END*1000:.1f}mm")
    return obj


# ── Draw tumor sphere ────────────────────────────────────────────────────
def draw_tumor():
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=TUMOR_RADIUS,
        location=TUMOR_CENTER,
        segments=16, ring_count=8   # low-poly for RAM
    )
    obj = bpy.context.active_object
    obj.name = 'Tumor_Sphere'

    mat = make_mat('Tumor_Mat', (0.9, 0.3, 0.0, 0.3))  # orange, transparent
    obj.data.materials.append(mat)

    # Enable transparency in viewport
    mat.blend_method = 'BLEND'
    print(f"  Tumor sphere: center={TUMOR_CENTER}, r={TUMOR_RADIUS*1000:.0f}mm")
    return obj


# ── Load and draw arteriole mouths ──────────────────────────────────────
def draw_arteriole_mouths(cl_pts):
    """Green sphere = tumor-feeding cap, grey sphere = healthy cap."""
    if not os.path.exists(MOUTHS_CSV):
        print("  arteriole_mouths_blender.csv not found — skipping caps")
        return

    # Build 3D distance lookup
    cl_arr = np.array([[p['x'], p['y'], p['z']] for p in cl_pts])
    tc     = np.array(TUMOR_CENTER)

    tumor_mat  = make_mat('Cap_Tumor',   (0.0, 0.9, 0.2, 1.0))  # bright green
    healthy_mat= make_mat('Cap_Healthy', (0.5, 0.5, 0.5, 0.8))  # grey
    catheter_mat = make_mat('Catheter_Tip', (0.0, 0.5, 1.0, 1.0))  # blue

    n_tumor = 0; n_healthy = 0
    with open(MOUTHS_CSV) as f:
        for row in csv.DictReader(f):
            pos  = np.array([float(row['mouth_x']),
                             float(row['mouth_y']),
                             float(row['mouth_z'])])
            d3d  = float(np.linalg.norm(pos - tc))
            is_t = d3d <= TUMOR_BUFFER_M

            bpy.ops.mesh.primitive_uv_sphere_add(
                radius=0.0008,          # 0.8mm sphere — small marker
                location=tuple(pos),
                segments=8, ring_count=4   # very low poly
            )
            obj = bpy.context.active_object
            obj.name = f"Cap_{'TUMOR' if is_t else 'healthy'}_{row['id']}"
            obj.data.materials.append(tumor_mat if is_t else healthy_mat)

            if is_t: n_tumor += 1
            else:    n_healthy += 1

    print(f"  Arteriole caps: {n_tumor} TUMOR (green), {n_healthy} healthy (grey)")

    # Catheter tip marker at s≈5mm
    if cl_pts:
        tip_pts = [p for p in cl_pts if abs(p['s'] - 0.005) < 0.002]
        if tip_pts:
            tp = tip_pts[0]
            bpy.ops.mesh.primitive_uv_sphere_add(
                radius=0.001, location=(tp['x'], tp['y'], tp['z']),
                segments=8, ring_count=4
            )
            obj = bpy.context.active_object
            obj.name = "Catheter_Tip"
            obj.data.materials.append(catheter_mat)
            print(f"  Catheter tip marker at s={tp['s']*1000:.1f}mm")


# ── Draw hero trajectory (optional, only if CSV exists) ─────────────────
def draw_hero_trajectory():
    if not os.path.exists(TRAJ_CSV):
        print("  hero_trajectory_seed42.csv not found — skipping trajectory")
        return

    # Read every 50th row to keep memory low
    pts = []
    with open(TRAJ_CSV) as f:
        for i, row in enumerate(csv.DictReader(f)):
            if i % 50 == 0:
                try:
                    s = float(row.get('s', row.get('s_pos', 0)))
                    pts.append(s)
                except:
                    pass

    if not pts:
        print("  Hero trajectory: no readable rows")
        return

    print(f"  Hero trajectory: {len(pts)} sampled points from CSV")

    # Map arc-lengths to 3D using centerline (loaded separately here)
    cl_pts = load_centerline(CENTERLINE_CSV)
    cl_s   = [p['s'] for p in cl_pts]

    def interp_pos(s_val):
        idx = min(range(len(cl_s)), key=lambda i: abs(cl_s[i] - s_val))
        return (cl_pts[idx]['x'], cl_pts[idx]['y'], cl_pts[idx]['z'])

    curve_data = bpy.data.curves.new('Hero_Trajectory', type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = 0.0003  # thin line

    spline = curve_data.splines.new('POLY')
    spline.points.add(len(pts) - 1)
    for i, s in enumerate(pts):
        x, y, z = interp_pos(s)
        spline.points[i].co = (x, y, z, 1.0)

    obj = bpy.data.objects.new('Hero_Trajectory', curve_data)
    bpy.context.collection.objects.link(obj)

    mat = make_mat('Traj_Mat', (1.0, 1.0, 0.0, 1.0))  # yellow
    obj.data.materials.append(mat)
    print(f"  Trajectory drawn ({len(pts)} pts)")


# ── Add basic lighting + camera ────────────────────────────────────────
def setup_lighting_and_camera():
    # Sun light
    bpy.ops.object.light_add(type='SUN', location=(0.05, 0.05, 0.1))
    sun = bpy.context.active_object
    sun.data.energy = 3.0

    # Camera looking at tumor zone (s≈53.7mm)
    bpy.ops.object.camera_add(
        location=(0.025, -0.04, 0.03),
        rotation=(math.radians(70), 0, math.radians(30))
    )
    cam = bpy.context.active_object
    cam.name = "ANLS_Camera"
    bpy.context.scene.camera = cam


# ── Main ───────────────────────────────────────────────────────────────
def main():
    print("\n=== ANLS Blender Visualization ===")
    setup_scene()

    if not os.path.exists(CENTERLINE_CSV):
        print(f"ERROR: {CENTERLINE_CSV} not found")
        return

    print("Loading centerline...")
    cl_pts = load_centerline(CENTERLINE_CSV)
    print(f"  {len(cl_pts)} centerline points, "
          f"s: 0 – {cl_pts[-1]['s']*1000:.0f}mm")

    print("Drawing artery...")
    draw_centerline(cl_pts)
    draw_evidence_zone(cl_pts)

    print("Drawing tumor...")
    draw_tumor()

    print("Drawing arteriole caps...")
    draw_arteriole_mouths(cl_pts)

    print("Drawing hero trajectory (if available)...")
    draw_hero_trajectory()

    setup_lighting_and_camera()

    # Save
    out_path = os.path.join(SCRIPT_DIR, "anls_visualization.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_path)
    print(f"\nSaved: {out_path}")
    print("=== Done ===")
    print("Green caps = tumor-feeding  |  Grey = healthy")
    print("Yellow zone = evidence accumulation region")
    print("Orange sphere = tumor")


main()
