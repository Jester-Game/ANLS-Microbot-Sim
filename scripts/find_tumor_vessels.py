import csv

tumor_vessels = []
with open('/Users/sid/Downloads/ANLS_Rebuild/vessel_endpoints_mapped_523.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        # nearest_s is in meters, so multiply by 1000 to convert to mm
        s_mm = float(row['nearest_s']) * 1000.0
        if 40.0 <= s_mm <= 90.0:
            tumor_vessels.append({
                'name': row['name'],
                's_mm': s_mm,
                'radius_mm': float(row['radius']) * 1000.0 if row['radius'] else None
            })

print(f"=== TUMOR ZONE VESSELS (40mm to 90mm) ===")
print(f"Total vessels found: {len(tumor_vessels)}\n")

# Group by s-position for nice presentation
by_s = {}
for tv in tumor_vessels:
    by_s.setdefault(tv['s_mm'], []).append(tv)

for s in sorted(by_s.keys()):
    v_list = by_s[s]
    print(f"At s = {s:.2f} mm (contains {len(v_list)} vessels):")
    for v in v_list[:10]:
        radius_str = f"{v['radius_mm']:.4f} mm" if v['radius_mm'] is not None else "unknown"
        print(f"  - {v['name']} (radius: {radius_str})")
    if len(v_list) > 10:
        print(f"  ... and {len(v_list) - 10} more")
    print()
