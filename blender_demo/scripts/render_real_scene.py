"""Read-only beauty render of Sid's edited base scene (opaque real artery, so no
transparency blowup). Opens his .blend, renders, does NOT save it back."""
import bpy
BLEND = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/scenes/anls_base_scene.blend"
OUT   = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/real_scene_overview.png"
bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
    try: sc.render.engine = eng; break
    except TypeError: continue
try: sc.eevee.taa_render_samples = 32
except Exception: pass
sc.render.resolution_x = 1600; sc.render.resolution_y = 900
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT
n = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
print(f"[render] total faces={n:,}, rendering 1600x900 opaque...", flush=True)
bpy.ops.render.render(write_still=True)
print(f"[render] wrote {OUT}", flush=True)
