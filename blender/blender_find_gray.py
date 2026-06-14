import bpy

print("=== ALL MESH OBJECTS (looking for uncolored capillaries) ===")
for obj in bpy.data.objects:
    if obj.type != 'MESH': continue
    v = len(obj.data.vertices)
    if v < 10: continue  # skip tiny markers
    loc = obj.location
    dims = obj.dimensions
    n_mats = len(obj.data.materials)
    mat_names = [m.name if m else 'None' for m in obj.data.materials]
    # Skip our density markers and zone spheres
    if obj.name.startswith('Den_') or obj.name.startswith('Zone_') or obj.name.startswith('Arteriole_'):
        continue
    if obj.name.startswith('Cap_'):
        continue  # our curves
    print(f"  {obj.name}: {v}v, mats={mat_names[:2]}, dims=({dims.x*1e3:.1f},{dims.y*1e3:.1f},{dims.z*1e3:.1f})mm")

print("\n=== ALL CURVE OBJECTS ===")
for obj in bpy.data.objects:
    if obj.type == 'CURVE':
        if not obj.name.startswith('Cap_'):
            print(f"  {obj.name}: type=CURVE")
