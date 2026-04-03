import bpy
print("=== ALL OBJECTS WITH TUMOR IN NAME ===")
for obj in bpy.data.objects:
    if 'tumor' in obj.name.lower() or 'Tumor' in obj.name:
        loc = obj.location
        dims = obj.dimensions
        print(f"  {obj.name}: loc=({loc.x:.6f}, {loc.y:.6f}, {loc.z:.6f}) dims=({dims.x*1e3:.1f}, {dims.y*1e3:.1f}, {dims.z*1e3:.1f})mm")

print("\n=== BRANCH COMPONENTS (gray ones) ===")
for obj in bpy.data.objects:
    if 'branch' in obj.name.lower() or 'Branch' in obj.name or 'component' in obj.name.lower():
        print(f"  {obj.name}")

print("\n=== ALL COLLECTIONS ===")
for col in bpy.data.collections:
    n = len(col.objects)
    print(f"  {col.name}: {n} objects")
