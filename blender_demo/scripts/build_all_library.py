"""Bring the remaining assets into the ONE consolidated ASSET_LIBRARY as clean .blends
+ thumbnails. Joins multi-part downloads, imports GLB, normalizes (mesh-data scale)."""
import bpy, mathutils

LIB   = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/ASSET_LIBRARY"
THUMB = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/thumbs"
AS    = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets"
MOD   = "/Users/sid/Downloads/ANLS_Models"

# name, kind, [paths], rgba
JOBS = [
    ("pericyte",         "obj", [f"{AS}/pericyte_joined.obj"],                          (0.65,0.45,0.80,1)),
    ("nkcell",           "obj", [f"{AS}/nkcell_joined.obj"],                            (0.35,0.80,0.45,1)),
    ("cart_tcell",       "obj", [f"{AS}/cart_cell_joined.obj"],                         (0.30,0.75,0.85,1)),
    ("bloodclot",        "obj", [f"{AS}/bloodclot_joined.obj"],                         (0.62,0.15,0.13,1)),
    ("ultrasound_probe", "obj", [f"{AS}/ultrasound_probe.obj"],                         (0.60,0.62,0.68,1)),
    ("lymphocyte",       "obj", [f"{MOD}/05_Lymphocyte/model_0.obj"],                   (0.30,0.70,0.72,1)),
    ("dendritic",        "obj", [f"{MOD}/06_DendriticCell/model_{i}.obj" for i in (0,1,2)],       (0.90,0.55,0.25,1)),
    ("fibroblast",       "obj", [f"{MOD}/08_Fibroblast/model_{i}.obj" for i in range(5)],         (0.80,0.60,0.45,1)),
    ("smooth_muscle",    "obj", [f"{MOD}/09_SmoothMuscle/model_{i}.obj" for i in (0,1)],          (0.80,0.35,0.40,1)),
    ("collagen",         "glb", [f"{MOD}/11_Collagen/source/collagen_smooth.glb"],     (0.90,0.85,0.62,1)),
]

def shoot(ob, rgba, out):
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    ob.location=(0,0,0); bpy.context.view_layer.update()
    ob.data.transform(mathutils.Matrix.Scale(2.2/(max(ob.dimensions) or 1), 4))
    ob.data.update(); bpy.context.view_layer.update()
    m = bpy.data.materials.new("m"); m.use_nodes=True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value=rgba; b.inputs["Roughness"].default_value=0.45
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
    sc.render.image_settings.file_format="PNG"; sc.render.filepath=out
    bpy.ops.render.render(write_still=True)

for name, kind, paths, rgba in JOBS:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        for p in paths:
            if kind == "obj":  bpy.ops.wm.obj_import(filepath=p)
            else:              bpy.ops.import_scene.gltf(filepath=p)
        ms = [o for o in bpy.data.objects if o.type == "MESH"]
        if not ms:
            print(f"{name}: NO MESH imported", flush=True); continue
        for o in bpy.context.selected_objects: o.select_set(False)
        for o in ms: o.select_set(True)
        bpy.context.view_layer.objects.active = ms[0]
        if len(ms) > 1: bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active; ob.name = name
        ob.hide_render = False; ob.hide_viewport = False
        bpy.ops.wm.save_as_mainfile(filepath=f"{LIB}/{name}.blend")
        print(f"{name}: {len(ob.data.polygons)} faces (from {len(paths)} part(s))", flush=True)
        shoot(ob, rgba, f"{THUMB}/{name}.png")
    except Exception as e:
        print(f"{name}: ERROR {e}", flush=True)
print("ALL LIBRARY DONE", flush=True)
