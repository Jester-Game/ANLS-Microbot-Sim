"""Open the baked Phase-1 scene on a chosen camera.

Data-assignment only: no bpy.ops, no imports, no scene construction. That matters because this runs
at GUI --python startup, where the context is restricted and operators like wm.obj_import fail
(that exact failure is what left the scene empty before). Everything here is already in the .blend.

Usage: blender anls_phase1_full.blend --python open_phase1.py -- [cam 1-4]
"""
import bpy, sys

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CAM = int(A[0]) if A and A[0].isdigit() else 3

NAMES = {1: "Cam1_Overview", 2: "Cam2_InLumenFollow", 3: "Cam3_HeroFollow", 4: "Cam4_TopDownMap"}


def apply():
    sc = bpy.context.scene
    n = CAM if CAM in NAMES else 3
    sc.camera = bpy.data.objects[NAMES[n]]
    hero = (n == 3)
    close = n in (2, 3)
    for k in ("RBCcloud", "WBCcloud", "PLTcloud"):
        o = bpy.data.objects.get(k)
        if o: o.hide_viewport = o.hide_render = not hero
    for k, on in (("Swarm", not close), ("SwarmTrueScale", close), ("Artery", not hero)):
        o = bpy.data.objects.get(k)
        if o: o.hide_viewport = o.hide_render = not on
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.clip_start, sp.clip_end = 1e-6, 100.0
                    sp.shading.type = "RENDERED"
                    sp.region_3d.view_perspective = "CAMERA"
    sc.frame_set(sc.frame_start)
    print(f"[open] camera -> {n} {NAMES[n]}  |  press SPACEBAR to play "
          f"({sc.frame_start}-{sc.frame_end} @ {sc.render.fps}fps)", flush=True)
    return None


bpy.app.timers.register(apply, first_interval=0.5)
