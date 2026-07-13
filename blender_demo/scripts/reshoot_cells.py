"""Re-shoot the micron-scale cell templates by scaling MESH DATA (vertices) to unit
size, which is immune to the extreme object-scale ratio that left them off-camera.
Clay material so the shape reads clearly. Overwrites their thumbnails."""
import bpy, mathutils

HERO  = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets_hero"
THUMB = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/thumbs"
CLAY  = {"rbc": (0.72, 0.10, 0.10, 1), "wbc": (0.90, 0.90, 0.94, 1), "platelet": (0.93, 0.78, 0.30, 1)}

for name, rgba in CLAY.items():
    bpy.ops.wm.open_mainfile(filepath=f"{HERO}/{name}.blend")
    ob = max((o for o in bpy.data.objects if o.type=="MESH"), key=lambda o: len(o.data.polygons))
    # these are particle-source templates: un-hide so the asset is actually usable/visible
    ob.hide_render = False; ob.hide_viewport = False
    bpy.ops.wm.save_mainfile()   # persist the un-hide into the asset blend
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)   # bake to mesh
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    ob.location = (0,0,0); bpy.context.view_layer.update()
    factor = 2.2 / (max(ob.dimensions) or 1)
    ob.data.transform(mathutils.Matrix.Scale(factor, 4))   # <-- scale the VERTICES
    ob.data.update(); bpy.context.view_layer.update()
    print(f"{name}: unit dims=", tuple(f"{d:.2f}" for d in ob.dimensions), flush=True)
    m = bpy.data.materials.new(name); m.use_nodes=True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = rgba; b.inputs["Roughness"].default_value = 0.4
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
    sc.render.image_settings.file_format="PNG"; sc.render.filepath=f"{THUMB}/{name}.png"
    bpy.ops.render.render(write_still=True)
    print(f"{name}: reshot OK", flush=True)
print("CELLS DONE", flush=True)
