import csv
import math

# Load centerline
centerline = []
with open('/Users/sid/Downloads/ANLS_Rebuild/centerline_blender_FULL.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        centerline.append({
            's': float(row['s']),
            'x': float(row['x']),
            'y': float(row['y']),
            'z': float(row['z'])
        })

print(f"Loaded {len(centerline)} centerline points")

# Load vessel endpoints
vessels = []
with open('/Users/sid/Downloads/ANLS_Rebuild/vessel_endpoints_523.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        vessels.append({
            'name': row['name'],
            'n_pts': int(row['n_pts']),
            'root_x': float(row['root_x']),
            'root_y': float(row['root_y']),
            'root_z': float(row['root_z']),
            'tip_x': float(row['tip_x']),
            'tip_y': float(row['tip_y']),
            'tip_z': float(row['tip_z']),
            'radius': float(row['radius'])
        })

print(f"Loaded {len(vessels)} vessel endpoints")

# Find nearest centerline point for each root
mapped_rows = []
for v in vessels:
    min_dist = float('inf')
    nearest_s = 0.0
    for cl in centerline:
        dx = v['root_x'] - cl['x']
        dy = v['root_y'] - cl['y']
        dz = v['root_z'] - cl['z']
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        if dist < min_dist:
            min_dist = dist
            nearest_s = cl['s']
            
    mapped_rows.append({
        'name': v['name'],
        'n_pts': v['n_pts'],
        'root_x': v['root_x'],
        'root_y': v['root_y'],
        'root_z': v['root_z'],
        'tip_x': v['tip_x'],
        'tip_y': v['tip_y'],
        'tip_z': v['tip_z'],
        'radius': v['radius'],
        'nearest_s': nearest_s,
        'dist_to_centerline': min_dist
    })

# Write mapped results
fieldnames = ['name', 'n_pts', 'root_x', 'root_y', 'root_z', 'tip_x', 'tip_y', 'tip_z', 'radius', 'nearest_s', 'dist_to_centerline']
with open('/Users/sid/Downloads/ANLS_Rebuild/vessel_endpoints_mapped_523.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(mapped_rows)

print(f"Wrote {len(mapped_rows)} mapped vessel endpoints to vessel_endpoints_mapped_523.csv")
