"""Open each .blend passed after -- and report what's actually inside it
(mesh objects, face counts, collections). Read-only inspection. Run headless."""
import bpy, sys

paths = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for path in paths:
    print("\n============================================================", flush=True)
    print("SCENE:", path, flush=True)
    try:
        bpy.ops.wm.open_mainfile(filepath=path)
    except Exception as e:
        print("  OPEN FAILED:", e, flush=True); continue
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    tot_f = sum(len(o.data.polygons) for o in meshes)
    print(f"  objects total={len(bpy.data.objects)}  mesh={len(meshes)}  total_faces={tot_f:,}", flush=True)
    cols = [c.name for c in bpy.data.collections]
    print(f"  collections ({len(cols)}): {', '.join(cols[:25])}", flush=True)
    # biggest / most interesting objects
    meshes.sort(key=lambda o: len(o.data.polygons), reverse=True)
    print("  top mesh objects by face count:", flush=True)
    for o in meshes[:20]:
        d = o.dimensions
        print(f"    {o.name[:34]:34s} f={len(o.data.polygons):>8,}  dim=({d.x:.2g},{d.y:.2g},{d.z:.2g})", flush=True)
    # names that match the cast Sid asked about
    KW = ("ulnar","artery","arter","vessel","macrophage","rbc","erythro","platelet",
          "cancer","tumou","tumor","healthy","nk","car","lympho","dendrit","neutro",
          "monocy","eosino","basoph","wbc","clot","fibrin","bot","microbot","coil")
    hits = sorted({o.name for o in bpy.data.objects if any(k in o.name.lower() for k in KW)})
    print(f"  name matches ({len(hits)}): {', '.join(hits[:40])}", flush=True)
