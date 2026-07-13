"""Light proof render of the already-saved base scene (small framebuffer keeps GPU
unified-memory low). Does NOT rebuild anything."""
import bpy
BLEND = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/scenes/anls_base_scene.blend"
OUT   = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/output/base_scene_overview.png"
bpy.ops.wm.open_mainfile(filepath=BLEND)
sc = bpy.context.scene
sc.render.resolution_x = 960; sc.render.resolution_y = 540
try: sc.eevee.taa_render_samples = 10
except Exception: pass
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = OUT
n = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
print(f"[render] scene total faces={n:,}, rendering 960x540...", flush=True)
bpy.ops.render.render(write_still=True)
print(f"[render] wrote {OUT}", flush=True)
