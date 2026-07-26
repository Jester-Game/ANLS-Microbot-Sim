"""Render an animation from the baked Phase-1 scene, with the correct visibility per camera.

Usage: blender -b anls_phase1_full.blend --python render_scene.py -- <cam 1-4> <outdir> [step]
"""
import bpy, sys, os

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["1", "/tmp/out"]
CAM = int(A[0]); OUTDIR = A[1]
STEP = int(A[2]) if len(A) > 2 else 1

NAMES = {1: "Cam1_Overview", 2: "Cam2_InLumenFollow", 3: "Cam3_HeroFollow", 4: "Cam4_TopDownMap"}
sc = bpy.context.scene
sc.camera = bpy.data.objects[NAMES[CAM]]

hero = (CAM == 3)
close = CAM in (2, 3)
for k in ("RBCcloud", "WBCcloud", "PLTcloud"):
    o = bpy.data.objects[k]; o.hide_render = o.hide_viewport = not hero
for k, on in (("Swarm", not close), ("SwarmTrueScale", close), ("Artery", not hero)):
    o = bpy.data.objects[k]; o.hide_render = o.hide_viewport = not on

os.makedirs(OUTDIR, exist_ok=True)
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUTDIR + "/f_"
sc.frame_step = STEP
print(f"[render] cam{CAM} {NAMES[CAM]} frames {sc.frame_start}..{sc.frame_end} step {STEP} -> {OUTDIR}",
      flush=True)
bpy.ops.render.render(animation=True)
print(f"[render] DONE cam{CAM}", flush=True)
