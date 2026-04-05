"""
Blender script: particle systems + camera path + bot animation
Run: blender --python blender_particles_camera.py
"""
import bpy
import math
import random
from mathutils import Vector

print("=" * 60)
print("  ANLS — Particle Systems + Camera + Bot Animation")
print("=" * 60)

# ═══ 1. PARTICLE TEMPLATES ═══
print("\n[1] Creating particle templates...")

# RBC — biconcave disk (torus approximation)
bpy.ops.mesh.primitive_torus_add(
    major_radius=3.5e-6, minor_radius=1.2e-6,
    major_segments=16, minor_segments=8,
    location=(0.1, 0.1, 0.1))
rbc = bpy.context.object
rbc.name = "RBC_Template"
rbc.scale = (1, 1, 0.4)  # flatten to disk
rbc_mat = bpy.data.materials.new("RBC_Mat")
rbc_mat.diffuse_color = (0.8, 0.1, 0.05, 0.9)
rbc.data.materials.append(rbc_mat)
rbc.hide_viewport = True
rbc.hide_render = True
print("  RBC template: 7μm biconcave disk")

# WBC — sphere
bpy.ops.mesh.primitive_uv_sphere_add(
    radius=6e-6, segments=12, ring_count=8,
    location=(0.1, 0.1, 0.12))
wbc = bpy.context.object
wbc.name = "WBC_Template"
wbc_mat = bpy.data.materials.new("WBC_Mat")
wbc_mat.diffuse_color = (0.95, 0.95, 0.9, 0.8)
wbc.data.materials.append(wbc_mat)
wbc.hide_viewport = True
wbc.hide_render = True
print("  WBC template: 12μm sphere")

# Platelet — small sphere
bpy.ops.mesh.primitive_uv_sphere_add(
    radius=1.25e-6, segments=8, ring_count=6,
    location=(0.1, 0.1, 0.14))
plt_obj = bpy.context.object
plt_obj.name = "Platelet_Template"
plt_mat = bpy.data.materials.new("PLT_Mat")
plt_mat.diffuse_color = (0.95, 0.9, 0.7, 0.7)
plt_obj.data.materials.append(plt_mat)
plt_obj.hide_viewport = True
plt_obj.hide_render = True
print("  Platelet template: 2.5μm sphere")

# Microbot — use existing if available
bot_template = bpy.data.objects.get("Microbot_Asy")
if bot_template:
    print("  Microbot template: existing mesh")
else:
    bpy.ops.mesh.primitive_cylinder_add(
        radius=1.5e-6, depth=20e-6,
        location=(0.1, 0.1, 0.16))
    bot_template = bpy.context.object
    bot_template.name = "Microbot_Template"
    bot_mat = bpy.data.materials.new("Bot_Mat")
    bot_mat.diffuse_color = (0.7, 0.7, 0.8, 1.0)
    bot_mat.metallic = 0.9
    bot_template.data.materials.append(bot_mat)
    bot_template.hide_viewport = True
    bot_template.hide_render = True
    print("  Microbot template: cylinder proxy")

# ═══ 2. PARTICLE SYSTEMS ON ARTERY ═══
print("\n[2] Adding particle systems...")

# Find artery mesh
artery = bpy.data.objects.get("Ulnar_Artery")
if not artery:
    for obj in bpy.data.objects:
        if 'artery' in obj.name.lower() or 'ulnar' in obj.name.lower():
            artery = obj
            break

if artery:
    # RBC particle system
    rbc_ps = artery.modifiers.new("RBC_Particles", type='PARTICLE_SYSTEM')
    rbc_ps_settings = rbc_ps.particle_system.settings
    rbc_ps_settings.count = 500
    rbc_ps_settings.frame_start = 1
    rbc_ps_settings.frame_end = 1
    rbc_ps_settings.lifetime = 1000
    rbc_ps_settings.emit_from = 'VOLUME'
    rbc_ps_settings.render_type = 'OBJECT'
    rbc_ps_settings.instance_object = rbc
    rbc_ps_settings.particle_size = 1.0
    rbc_ps_settings.physics_type = 'NO'
    print(f"  RBC particles: 500 on {artery.name}")
    
    # WBC particle system
    wbc_ps = artery.modifiers.new("WBC_Particles", type='PARTICLE_SYSTEM')
    wbc_ps_settings = wbc_ps.particle_system.settings
    wbc_ps_settings.count = 20
    wbc_ps_settings.frame_start = 1
    wbc_ps_settings.frame_end = 1
    wbc_ps_settings.lifetime = 1000
    wbc_ps_settings.emit_from = 'VOLUME'
    wbc_ps_settings.render_type = 'OBJECT'
    wbc_ps_settings.instance_object = wbc
    wbc_ps_settings.particle_size = 1.0
    wbc_ps_settings.physics_type = 'NO'
    print(f"  WBC particles: 20 on {artery.name}")
    
    # Platelet particle system
    plt_ps = artery.modifiers.new("PLT_Particles", type='PARTICLE_SYSTEM')
    plt_ps_settings = plt_ps.particle_system.settings
    plt_ps_settings.count = 200
    plt_ps_settings.frame_start = 1
    plt_ps_settings.frame_end = 1
    plt_ps_settings.lifetime = 1000
    plt_ps_settings.emit_from = 'VOLUME'
    plt_ps_settings.render_type = 'OBJECT'
    plt_ps_settings.instance_object = plt_obj
    plt_ps_settings.particle_size = 1.0
    plt_ps_settings.physics_type = 'NO'
    print(f"  Platelet particles: 200 on {artery.name}")
else:
    print("  ⚠️ Artery mesh not found — skipping particles")

# ═══ 3. CAMERA PATH ═══
print("\n[3] Creating camera path...")

# Camera follows artery from injection to tumor
# Use centerline points for path
import csv, os
cl_path = os.path.join(os.path.expanduser("~/Downloads/ANLS_Rebuild"), "centerline_blender_FULL.csv")
cam_pts = []
if os.path.exists(cl_path):
    with open(cl_path) as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if len(row) >= 4:
                s = float(row[0])
                # Sample every 10mm
                if len(cam_pts) == 0 or s - cam_pts[-1][0] > 0.01:
                    cam_pts.append((s, float(row[1]), float(row[2]), float(row[3])))

if cam_pts:
    # Create curve for camera path
    curve = bpy.data.curves.new("CameraPath", 'CURVE')
    curve.dimensions = '3D'
    spline = curve.splines.new('NURBS')
    spline.points.add(len(cam_pts) - 1)
    
    for i, (s, x, y, z) in enumerate(cam_pts):
        # Offset camera above and slightly to side
        spline.points[i].co = (x + 0.002, y, z + 0.003, 1)
    
    cam_path_obj = bpy.data.objects.new("CameraPath", curve)
    bpy.context.collection.objects.link(cam_path_obj)
    
    # Create camera
    cam_data = bpy.data.cameras.new("ANLS_Camera")
    cam_data.lens = 35
    cam_data.clip_start = 0.0001
    cam_data.clip_end = 1.0
    cam_obj = bpy.data.objects.new("ANLS_Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    
    # Add follow path constraint
    follow = cam_obj.constraints.new('FOLLOW_PATH')
    follow.target = cam_path_obj
    follow.use_curve_follow = True
    
    # Track to tumor center
    track = cam_obj.constraints.new('TRACK_TO')
    # Find tumor zone
    tumor_target = bpy.data.objects.get("Zone_Core")
    if tumor_target:
        track.target = tumor_target
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'
    
    # Set camera as active
    bpy.context.scene.camera = cam_obj
    
    # Animation: camera travels path over 300 frames (10 sec at 30fps)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 300
    cam_path_obj.data.path_duration = 300
    
    follow.offset = 0
    follow.keyframe_insert(data_path="offset", frame=1)
    follow.offset = -100
    follow.keyframe_insert(data_path="offset", frame=300)
    
    print(f"  Camera path: {len(cam_pts)} points, 300 frames (10s)")
    print(f"  Tracks Zone_Core (tumor center)")
else:
    print("  ⚠️ Centerline not found — no camera path")

# ═══ 4. BOT ANIMATION (single hero for demo) ═══
print("\n[4] Bot animation placeholder...")
# Bot follows same centerline path but faster
# Will be replaced with actual trajectory data

if bot_template and cam_pts:
    bot_anim = bot_template.copy()
    bot_anim.data = bot_template.data.copy()
    bot_anim.name = "Bot_Hero"
    bot_anim.hide_viewport = False
    bot_anim.hide_render = False
    bpy.context.collection.objects.link(bot_anim)
    
    # Keyframe bot along centerline
    for i, (s, x, y, z) in enumerate(cam_pts[::2]):  # every other point
        frame = int(i * 300 / (len(cam_pts)//2))
        bot_anim.location = (x, y, z)
        bot_anim.keyframe_insert(data_path="location", frame=max(1, frame))
        # Rotate bot (helical spinning)
        bot_anim.rotation_euler = (0, 0, frame * 0.5)
        bot_anim.keyframe_insert(data_path="rotation_euler", frame=max(1, frame))
    
    print(f"  Bot animated: {len(cam_pts)//2} keyframes")

# ═══ 5. SAVE ═══
print("\n[5] Saving...")
bpy.ops.wm.save_mainfile()

print("\n" + "=" * 60)
print("  DONE: Particles + Camera + Bot Animation")
print("  RBC: 500, WBC: 20, Platelets: 200")
print("  Camera: follows artery, tracks tumor")
print("  Bot: animated along centerline")
print("=" * 60)
