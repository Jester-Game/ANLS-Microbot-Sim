"""Replace the 6-face 'Portable Coil' stub with the REAL joined Helmholtz coil.
Bulletproof normalize (scale mesh data). Metallic material. Save + thumbnail."""
import bpy, mathutils

OBJ   = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets/helmholtz_coil_joined.obj"
HERO  = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets_hero/coil.blend"
THUMB = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/thumbs/coil.png"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=OBJ)
ms = [o for o in bpy.context.selected_objects if o.type == "MESH"]
for o in bpy.context.selected_objects: o.select_set(False)
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active; ob.name = "HelmholtzCoil"
print("coil faces:", len(ob.data.polygons), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=HERO)

# normalize (mesh-data scale) + metallic material + shot
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
ob.location = (0,0,0); bpy.context.view_layer.update()
ob.data.transform(mathutils.Matrix.Scale(2.2/(max(ob.dimensions) or 1), 4))
ob.data.update(); bpy.context.view_layer.update()
m = bpy.data.materials.new("Coil"); m.use_nodes=True
b = m.node_tree.nodes.get("Principled BSDF")
b.inputs["Base Color"].default_value=(0.72,0.55,0.30,1); b.inputs["Metallic"].default_value=0.9
b.inputs["Roughness"].default_value=0.3
ob.data.materials.clear(); ob.data.materials.append(m)
try: bpy.ops.object.shade_smooth()
except Exception: pass
sc = bpy.context.scene
for loc, e in (((-5,-7,6),2600), ((6,-6,3),1300), ((0,-5,-7),700)):
    l = bpy.data.lights.new("L","AREA"); l.energy=e; l.size=8
    o = bpy.data.objects.new("L", l); o.location=loc; bpy.context.collection.objects.link(o)
w = bpy.data.worlds.new("W"); w.use_nodes=True
w.node_tree.nodes["Background"].inputs[0].default_value=(0.02,0.02,0.025,1); sc.world=w
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd)
cam.location=(3,-6,3); bpy.context.collection.objects.link(cam)
tg = bpy.data.objects.new("T", None); bpy.context.collection.objects.link(tg)
cn = cam.constraints.new("TRACK_TO"); cn.target=tg; cn.track_axis="TRACK_NEGATIVE_Z"; cn.up_axis="UP_Y"
sc.camera = cam
for eng in ("BLENDER_EEVEE_NEXT","BLENDER_EEVEE"):
    try: sc.render.engine=eng; break
    except TypeError: continue
sc.render.resolution_x=512; sc.render.resolution_y=512
sc.render.image_settings.file_format="PNG"; sc.render.filepath=THUMB
bpy.ops.render.render(write_still=True)
print("coil hero done", flush=True)
