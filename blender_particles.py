"""
Blender script: Add RBC, WBC, platelet particle systems to vessels.
Run: /Applications/Blender.app/Contents/MacOS/Blender file.blend --python blender_particles.py
"""
import bpy
import math
import random

def create_rbc_template():
    """Create biconcave disk (torus-like RBC shape)."""
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.004, minor_radius=0.0015,
        major_segments=24, minor_segments=12)
    rbc = bpy.context.active_object
    rbc.name = "RBC_Template"
    rbc.scale = (1, 1, 0.4)  # flatten for biconcave shape
    bpy.ops.object.transform_apply(scale=True)
    # Red material
    mat = bpy.data.materials.new("RBC_Red")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.7, 0.05, 0.05, 1)
    bsdf.inputs["Roughness"].default_value = 0.3
    rbc.data.materials.append(mat)
    # Hide template
    rbc.hide_render = True
    rbc.hide_viewport = True
    return rbc

def create_wbc_template():
    """Create WBC sphere."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, segments=16, ring_count=12)
    wbc = bpy.context.active_object
    wbc.name = "WBC_Template"
    mat = bpy.data.materials.new("WBC_White")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.9, 0.9, 0.95, 1)
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Subsurface Weight"].default_value = 0.3
    wbc.data.materials.append(mat)
    wbc.hide_render = True
    wbc.hide_viewport = True
    return wbc

def create_platelet_template():
    """Create small platelet."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0015, segments=8, ring_count=6)
    plt = bpy.context.active_object
    plt.name = "PLT_Template"
    plt.scale = (1, 1, 0.5)
    bpy.ops.object.transform_apply(scale=True)
    mat = bpy.data.materials.new("PLT_Yellow")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.9, 0.85, 0.5, 1)
    plt.data.materials.append(mat)
    plt.hide_render = True
    plt.hide_viewport = True
    return plt

# Find the artery object
artery = None
for obj in bpy.data.objects:
    if 'Ulnar' in obj.name and obj.type == 'MESH':
        artery = obj
        break

if artery is None:
    print("ERROR: Cannot find Ulnar Artery mesh")
else:
    print(f"Found artery: {artery.name}")
    
    # Create templates
    rbc = create_rbc_template()
    wbc = create_wbc_template()
    plt_t = create_platelet_template()
    
    # Add particle system to artery for RBCs
    artery.modifiers.new("RBC_Particles", type='PARTICLE_SYSTEM')
    ps = artery.particle_systems[-1]
    settings = ps.settings
    settings.count = 500  # visible RBCs (representative, not 5M)
    settings.frame_start = 1
    settings.frame_end = 1
    settings.lifetime = 1000
    settings.emit_from = 'VOLUME'
    settings.render_type = 'OBJECT'
    settings.instance_object = rbc
    settings.particle_size = 0.8
    settings.physics_type = 'NO'
    settings.use_rotation_instance = True
    print("  ✅ RBC particle system (500 cells)")
    
    # WBC system
    artery.modifiers.new("WBC_Particles", type='PARTICLE_SYSTEM')
    ps = artery.particle_systems[-1]
    settings = ps.settings
    settings.count = 20
    settings.frame_start = 1
    settings.frame_end = 1
    settings.lifetime = 1000
    settings.emit_from = 'VOLUME'
    settings.render_type = 'OBJECT'
    settings.instance_object = wbc
    settings.particle_size = 1.0
    settings.physics_type = 'NO'
    print("  ✅ WBC particle system (20 cells)")
    
    # Platelet system
    artery.modifiers.new("PLT_Particles", type='PARTICLE_SYSTEM')
    ps = artery.particle_systems[-1]
    settings = ps.settings
    settings.count = 100
    settings.frame_start = 1
    settings.frame_end = 1
    settings.lifetime = 1000
    settings.emit_from = 'VOLUME'
    settings.render_type = 'OBJECT'
    settings.instance_object = plt_t
    settings.particle_size = 0.5
    settings.physics_type = 'NO'
    print("  ✅ Platelet particle system (100 cells)")

# Save
bpy.ops.wm.save_mainfile()
print("\n✅ Particle systems added and saved")
