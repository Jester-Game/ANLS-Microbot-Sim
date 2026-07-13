"""Read-only: open each .blend after -- and print transforms of the key objects
(coil placeholder, artery, probe, camera, bot, macrophage) so we know where the cube
placeholder sits relative to the artery."""
import bpy, sys
paths = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
KEYS = ("portable coil", "coil", "ulnar", "artery", "microbot", "bot_hero",
        "macrophage", "probe", "ultrasound", "scanner", "cube", "camera", "tumor", "cathet")
for path in paths:
    print("\n==== SCENE:", path, flush=True)
    try:
        bpy.ops.wm.open_mainfile(filepath=path)
    except Exception as e:
        print("  open failed:", e, flush=True); continue
    for o in bpy.data.objects:
        nl = o.name.lower()
        if any(k in nl for k in KEYS):
            L = o.location; D = o.dimensions
            print(f"  {o.name[:32]:32s} type={o.type:6s} "
                  f"loc=({L.x:+.4f},{L.y:+.4f},{L.z:+.4f}) dim=({D.x:.4f},{D.y:.4f},{D.z:.4f})", flush=True)
