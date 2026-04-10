#!/usr/bin/env python3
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
