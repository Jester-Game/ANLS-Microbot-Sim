"""
COMPREHENSIVE DIAGNOSTIC: Why does standalone interstitial give 6.2 kills
but wired sim_engine gives 0.8?
"""
import math, random, sys

# ════════════════════════════════════════
# TEST 1: What does the STANDALONE interstitial produce?
# ════════════════════════════════════════
print("=" * 70)
print("TEST 1: Standalone interstitial.py (original test)")
print("=" * 70)
from interstitial import InterstitialSpace, simulate_interstitial

kills_evidence = []
for seed in range(5):
    space = InterstitialSpace(is_tumor=True)
    space.populate(random.Random(seed), n_cells=80)
    n_cancer = sum(1 for c in space.cells if c.cell_type == 'cancer')
    result = simulate_interstitial(space, random.Random(seed),
        dwell_time=25.0, bot_speed_um_s=1.5,
        guidance='evidence', fatigue_decay_per_sec=0.97)
    kills_evidence.append(result['cancer_kills'])
    print(f"  Seed {seed}: {result['cancer_kills']}c/{result['healthy_kills']}h "
          f"contacts={result['total_contacts']} ({n_cancer} cancer cells)")
print(f"  Mean: {sum(kills_evidence)/len(kills_evidence):.1f} kills")

# ════════════════════════════════════════
# TEST 2: What does from_voxel_grid produce?
# ════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 2: from_voxel_grid cells (as wired in sim_engine)")
print("=" * 70)
from tumor import VoxelTumorGrid
import numpy as np

tc = [0.007982, -0.059003, 0.009018]
grid = VoxelTumorGrid(center_3d=tc, radius=0.006, seed=42)

# Simulate bot positions at cap tips
positions = [
    [-0.0044, -0.062, 0.0071],   # s=47mm tip
    [-0.0017, -0.0586, 0.0054],  # s=52mm tip
    [-0.0002, -0.0551, 0.0044],  # s=56mm tip
]

for pos in positions:
    rng = random.Random(42)
    space = InterstitialSpace.from_voxel_grid(grid, pos, 12000, rng, max_time=25.0)
    n_cancer = sum(1 for c in space.cells if c.cell_type == 'cancer')
    n_healthy = sum(1 for c in space.cells if c.cell_type == 'healthy')
    print(f"  Pos {[round(x,4) for x in pos]}: {len(space.cells)} cells ({n_cancer}c/{n_healthy}h)")
    
    # Check cell placement ranges
    if space.cells:
        xs = [c.x for c in space.cells]
        ys = [c.y for c in space.cells]
        zs = [c.z for c in space.cells]
        print(f"    x: [{min(xs):.1f}, {max(xs):.1f}] y: [{min(ys):.1f}, {max(ys):.1f}] z: [{min(zs):.1f}, {max(zs):.1f}]")
    
    # Run interstitial simulation with these cells
    result = simulate_interstitial(space, random.Random(42),
        dwell_time=25.0, bot_speed_um_s=1.5,
        guidance='evidence', fatigue_decay_per_sec=0.97)
    print(f"    Result: {result['cancer_kills']}c/{result['healthy_kills']}h contacts={result['total_contacts']}")

# ════════════════════════════════════════
# TEST 3: Detailed contact analysis
# ════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 3: Contact mechanics deep dive")
print("=" * 70)

from interstitial import compute_contact_stress
from constants import E_DLC, BOT_R
from lysis import FATIGUE_THRESH_CANCER, FATIGUE_THRESH_HEALTHY

# What stress does a single contact produce?
for stiff_pa, cell_r_um, label in [
    (12000, 8.0, "Cancer in tumor ECM"),
    (5000, 5.6, "Healthy in healthy ECM"),
]:
    stress, dlc_stress, contact_time, fatigue_add = compute_contact_stress(
        BOT_R * 1e6, cell_r_um, stiff_pa, 1.054e-10)
    thresh = FATIGUE_THRESH_CANCER if 'Cancer' in label else FATIGUE_THRESH_HEALTHY
    print(f"  {label}:")
    print(f"    Stress={stress:.0f}Pa, DLC={dlc_stress:.0f}Pa, contact_t={contact_time:.3f}s")
    print(f"    Fatigue per contact: {fatigue_add:.0f} Pa·s (threshold={thresh:.0f})")
    print(f"    Hits to kill: {math.ceil(thresh/max(fatigue_add,1))}")

# ════════════════════════════════════════
# TEST 4: Bot trajectory through cells
# ════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 4: Bot movement trace (first 50 steps)")
print("=" * 70)

space = InterstitialSpace(is_tumor=True)
space.populate(random.Random(42), n_cells=80)
n_cancer = sum(1 for c in space.cells if c.cell_type == 'cancer')
print(f"  {len(space.cells)} cells ({n_cancer} cancer)")

# Manually simulate bot movement
bot_x, bot_y, bot_z = 0.0, 0.0, 5.0  # start near vessel wall
speed = 1.5  # μm/s
dt = 0.1
contacts = 0
for step in range(50):
    t = step * dt
    # Find cells within contact range
    for cell in space.cells:
        dist = math.sqrt((bot_x-cell.x)**2 + (bot_y-cell.y)**2 + (bot_z-cell.z)**2)
        contact_r = 1.5 + cell.radius  # bot radius + cell radius
        if dist < contact_r:
            contacts += 1
            if step < 10 or contacts <= 5:
                print(f"  t={t:.1f}s: CONTACT with {cell.cell_type} at dist={dist:.1f}μm "
                      f"(contact_r={contact_r:.1f}μm)")
    # Move bot (simplified — toward nearest cancer in evidence mode)
    nearest_cancer = None
    min_dist = 999
    for cell in space.cells:
        if cell.cell_type == 'cancer':
            d = math.sqrt((bot_x-cell.x)**2 + (bot_y-cell.y)**2 + (bot_z-cell.z)**2)
            if d < min_dist:
                min_dist = d
                nearest_cancer = cell
    if nearest_cancer:
        dx = nearest_cancer.x - bot_x
        dy = nearest_cancer.y - bot_y
        dz = nearest_cancer.z - bot_z
        d = math.sqrt(dx**2 + dy**2 + dz**2)
        if d > 0:
            bot_x += (dx/d) * speed * dt
            bot_y += (dy/d) * speed * dt
            bot_z += (dz/d) * speed * dt

print(f"  Total contacts in 5s: {contacts}")
print(f"  Bot traveled: {speed * 50 * dt:.1f}μm")

# ════════════════════════════════════════
# TEST 5: Compare random populate vs from_voxel_grid placement
# ════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 5: Cell placement comparison")
print("=" * 70)

# Random populate
space_rand = InterstitialSpace(is_tumor=True)
space_rand.populate(random.Random(42), n_cells=80)
rand_cells = space_rand.cells

# from_voxel_grid
rng = random.Random(42)
space_voxel = InterstitialSpace.from_voxel_grid(grid, positions[1], 12000, rng, max_time=25.0)
vox_cells = space_voxel.cells

for label, cells in [("Random populate", rand_cells), ("from_voxel_grid", vox_cells)]:
    xs = [c.x for c in cells]
    ys = [c.y for c in cells]
    zs = [c.z for c in cells]
    stiffs = [c.stiffness for c in cells]
    radii_c = [c.radius for c in cells if c.cell_type == 'cancer']
    n_c = sum(1 for c in cells if c.cell_type == 'cancer')
    n_h = sum(1 for c in cells if c.cell_type == 'healthy')
    print(f"\n  {label}: {len(cells)} cells ({n_c}c/{n_h}h)")
    print(f"    x: [{min(xs):.1f}, {max(xs):.1f}] range={max(xs)-min(xs):.1f}μm")
    print(f"    y: [{min(ys):.1f}, {max(ys):.1f}] range={max(ys)-min(ys):.1f}μm")
    print(f"    z: [{min(zs):.1f}, {max(zs):.1f}] range={max(zs)-min(zs):.1f}μm")
    print(f"    stiffness: {set(stiffs)}")
    if radii_c:
        print(f"    cancer radii: {min(radii_c):.1f}-{max(radii_c):.1f}μm")

print("\n" + "=" * 70)
print("DIAGNOSIS COMPLETE")
print("=" * 70)
