"""Harvest the best version of each hero asset into its own clean, named .blend
(materials + packed textures intact) and render a 512px thumbnail of each.
Read-only on all sources. Continues past any single-asset failure."""
import bpy, os

HERO = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets_hero"
THUMB = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/thumbs"
NT  = "/Users/sid/Downloads/ANLS_no_trace.blend"
AK  = "/Users/sid/Downloads/source/antikoerper.blend"
os.makedirs(HERO, exist_ok=True); os.makedirs(THUMB, exist_ok=True)

# (source, object-name-in-source, clean-asset-name)
MANIFEST = [
    (NT, "Bot_Hero",                          "bot_hero"),
    (NT, "Microbot_Asy",                      "microbot_full"),
    (NT, "RBC_Template",                      "rbc"),
    (NT, "WBC_Template",                      "wbc"),
    (NT, "Platelet_Template",                 "platelet"),
    (NT, "CancerCell_Template_1",             "cancer_cell"),
    (NT, "HealthyCell_Template_1",            "healthy_cell"),
    (NT, "Macrophage 2 Bake w modifiers.001", "macrophage"),
    (NT, "Portable Coil",                     "coil"),
    (AK, "antibody",                          "antibody"),
]

def shoot(primary, out_png):
    for o in bpy.context.selected_objects: o.select_set(False)
    # frame ALL mesh objects (some assets are multi-part)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = primary
    # normalize primary to unit, move group so primary centered
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    maxd = max(primary.dimensions) or 1.0
    s = 2.2 / maxd
    for o in meshes:
        o.scale = (o.scale[0]*s, o.scale[1]*s, o.scale[2]*s)
    bpy.context.view_layer.update()
    primary.location = (0, 0, 0)
    for o in meshes:
        try: bpy.ops.object.shade_smooth()
        except Exception: pass
    sc = bpy.context.scene
    for loc, e in (((-5,-7,6),2600), ((6,-6,3),1300), ((0,-5,-7),700)):
        l = bpy.data.lights.new("L","AREA"); l.energy=e; l.size=8
        ob = bpy.data.objects.new("L", l); ob.location=loc; bpy.context.collection.objects.link(ob)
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
    try: sc.eevee.taa_render_samples=24
    except Exception: pass
    sc.render.resolution_x=512; sc.render.resolution_y=512
    sc.render.image_settings.file_format="PNG"; sc.render.filepath=out_png
    bpy.ops.render.render(write_still=True)

print("NAME | faces | mats | images(textures)")
for src, obj, name in MANIFEST:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        with bpy.data.libraries.load(src, link=False) as (s, d):
            if obj not in s.objects:
                print(f"{name} | MISSING in source ({obj})", flush=True); continue
            d.objects = [obj]
        loaded = [o for o in d.objects if o]
        for o in loaded: bpy.context.scene.collection.objects.link(o)
        prim = next((o for o in loaded if o.type == "MESH"), loaded[0])
        nf = len(prim.data.polygons) if prim.type == "MESH" else 0
        mats = [m.name for m in prim.data.materials] if prim.type=="MESH" and prim.data.materials else []
        imgs = [i.name for i in bpy.data.images if i.name not in ("Render Result","Viewer Node")]
        print(f"{name} | {nf} | {mats} | {imgs}", flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=f"{HERO}/{name}.blend")
        shoot(prim, f"{THUMB}/{name}.png")
    except Exception as e:
        print(f"{name} | ERROR: {e}", flush=True)
print("LIBRARY DONE", flush=True)
