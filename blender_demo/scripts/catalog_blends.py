"""Catalogue EVERY .blend: list objects/meshes/materials/images/collections WITHOUT
loading geometry (bpy.data.libraries.load reads only the datablock directory, so it's
light + safe even for 300MB files while the GUI is open). Writes BLEND_CATALOG.md.
"""
import bpy, os

OUT = "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/BLEND_CATALOG.md"
BLENDS = [
    "/Users/sid/Downloads/ANLS_Rebuild/ANLS_video.blend",
    "/Users/sid/Downloads/ANLS FINAL NEW FINAL CAP ARTERI ART.blend",
    "/Users/sid/Downloads/ANLS_no_trace.blend",
    "/Users/sid/Downloads/ANLS Draft 1.blend",
    "/Users/sid/Downloads/Platelet.blend",
    "/Users/sid/Cancer-Killer.blend",
    "/Users/sid/Downloads/source/antikoerper.blend",
    "/Users/sid/Downloads/Models-of-human-anatomy-master/Z-Anatomy/Ulnar.blend",
    "/Users/sid/Downloads/ANLS_Rebuild/anls_visualization.blend",
    "/Users/sid/Downloads/ANLS_Rebuild/blender_demo/scenes/anls_assets.blend",
    "/Users/sid/Downloads/Models-of-human-anatomy-master/Z-Anatomy/Startup.blend",
    "/Users/sid/Downloads/Models-of-human-anatomy-master/Z-Biomechanics/Startup.blend",
]
# what we care about harvesting for the ANLS demo
KW = ("ulnar","artery","arter","vessel","capill","macrophage","rbc","erythro","platelet",
      "cancer","tumou","tumor","healthy","nkcell","nk_","car-t","cart","lympho","dendrit",
      "neutro","monocy","eosino","basoph","wbc","blood","clot","fibrin","fibro","pericyte",
      "collagen","smooth","muscle","bot","microbot","coil","probe","ultrasound","antibod",
      "antikoerper","plasma","nucleus")

def scan(path):
    with bpy.data.libraries.load(path, link=False) as (src, _dst):
        return {
            "objects": list(src.objects), "meshes": list(src.meshes),
            "materials": list(src.materials), "images": list(src.images),
            "collections": list(src.collections),
        }

lines = ["# ANLS .blend Catalogue", ""]
for path in BLENDS:
    print("SCAN", path, flush=True)
    lines.append(f"## `{os.path.basename(path)}`")
    lines.append(f"- path: `{path}`")
    if not os.path.exists(path):
        lines.append("- **MISSING**"); lines.append(""); continue
    mb = os.path.getsize(path) / 1048576
    try:
        d = scan(path)
    except Exception as e:
        lines.append(f"- size {mb:.0f}MB | **READ FAILED: {e}**"); lines.append(""); continue
    lines.append(f"- size {mb:.0f}MB | objects {len(d['objects'])} | meshes {len(d['meshes'])} "
                 f"| materials {len(d['materials'])} | images {len(d['images'])} | collections {len(d['collections'])}")
    if d["collections"]:
        lines.append(f"- collections: {', '.join(sorted(d['collections'])[:20])}")
    hits = sorted({o for o in d["objects"] if any(k in o.lower() for k in KW)})
    lines.append(f"- **relevant objects ({len(hits)}):** {', '.join(hits[:60]) if hits else '(none matched)'}")
    if d["images"]:
        lines.append(f"- textures/images ({len(d['images'])}): {', '.join(sorted(d['images'])[:25])}")
    # for small files, list everything so nothing is hidden
    if len(d["objects"]) <= 40:
        lines.append(f"- all objects: {', '.join(sorted(d['objects']))}")
    print(f"   objects={len(d['objects'])} relevant={len(hits)} images={len(d['images'])}", flush=True)
    lines.append("")

with open(OUT, "w") as f:
    f.write("\n".join(lines))
print("WROTE", OUT, flush=True)
