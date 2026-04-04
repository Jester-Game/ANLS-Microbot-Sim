"""Export all cell models as OBJ with modifiers applied for physics computation."""
import bpy, os

OUT = os.path.expanduser("~/Downloads/ANLS_Rebuild/exported_models")
os.makedirs(OUT, exist_ok=True)

models = [
    "Microbot_Asy",
    "CancerCell_Template_1",
    "HealthyCell_Template_1",
    "Platelet",
    "Macrophage 2 Bake w modifiers.001",
    "WBlood_cells.001",
    "WBlood_cells.002",
    "WBlood_cells.003",
    "WBlood_cells.004",
    "Main Blood",
]

print("=== EXPORTING MODELS AS OBJ ===")
for name in models:
    obj = bpy.data.objects.get(name)
    if not obj:
        print(f"  ❌ {name}: NOT FOUND")
        continue
    
    # Deselect all, select only this object
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    
    # Make sure it's visible
    obj.hide_set(False)
    obj.hide_viewport = False
    
    safe_name = name.replace(' ', '_').replace('.', '_')
    path = os.path.join(OUT, f"{safe_name}.obj")
    
    bpy.ops.wm.obj_export(
        filepath=path,
        export_selected_objects=True,
        apply_modifiers=True,
        export_normals=True,
        forward_axis='NEGATIVE_Z',
        up_axis='Y',
    )
    
    v = len(obj.data.vertices)
    d = obj.dimensions
    print(f"  ✅ {name}: {v}v, dims=({d.x*1e6:.1f}, {d.y*1e6:.1f}, {d.z*1e6:.1f})μm → {path}")

print("\nDone. Check ~/Downloads/ANLS_Rebuild/exported_models/")
