import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath="/Users/sid/Downloads/ANLS_Rebuild/blender_demo/assets_hero/rbc.blend")
ob = max((o for o in bpy.data.objects if o.type=="MESH"), key=lambda o: len(o.data.polygons))
print("PRE  scale=", tuple(round(s,4) for s in ob.scale), "loc=", tuple(round(l,5) for l in ob.location),
      "dims=", tuple(f"{d:.3g}" for d in ob.dimensions), flush=True)
# correct normalization: BAKE transforms, then size from true mesh
for o in bpy.context.selected_objects: o.select_set(False)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
ob.location = (0,0,0); bpy.context.view_layer.update()
factor = 2.2 / (max(ob.dimensions) or 1)
ob.scale = (factor, factor, factor); bpy.context.view_layer.update()
mw = ob.matrix_world
cs = [mw @ Vector(c) for c in ob.bound_box]
mn = Vector((min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs)))
mx = Vector((max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs)))
print("POST dims=", tuple(f"{d:.3g}" for d in ob.dimensions),
      "world bbox min=", tuple(f"{v:.2f}" for v in mn), "max=", tuple(f"{v:.2f}" for v in mx), flush=True)
