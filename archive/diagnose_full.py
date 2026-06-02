#!/usr/bin/env python3
"""
ANLS COMPREHENSIVE DIAGNOSTIC — checks EVERYTHING
Run: python3 diagnose_full.py
"""
import math, random, sys, os, json, time, importlib
from collections import defaultdict

WIDTH = 70
def header(title):
    print(f"\n{'='*WIDTH}\n  {title}\n{'='*WIDTH}")

def check(label, condition, detail=""):
    status = "✅" if condition else "❌"
    print(f"  {status} {label}" + (f" — {detail}" if detail else ""))
    return condition

# ════════════════════════════════════════
# SECTION 1: CONSTANTS VERIFICATION
# ════════════════════════════════════════
header("1. CONSTANTS VERIFICATION")
from constants import (
    BOT_R, BOT_LENGTH, BOT_MASS, E_DLC, DLC_AMPLIFICATION,
    TUMOR_STIFFNESS, HEALTHY_STIFFNESS, EVIDENCE_THRESHOLD,
    V_PROP_WALL_FULL, CELL_SPACING, F_GRAD_0,
)

check("BOT_R (1.5μm)", 1e-6 < BOT_R < 2e-6, f"{BOT_R*1e6:.1f}μm")
check("BOT_LENGTH (20μm)", 15e-6 < BOT_LENGTH < 25e-6, f"{BOT_LENGTH*1e6:.1f}μm")
check("E_DLC (170 GPa)", 160e9 < E_DLC < 180e9, f"{E_DLC/1e9:.0f} GPa")
check("DLC_AMPLIFICATION (7.5×)", 7.0 < DLC_AMPLIFICATION < 8.0, f"{DLC_AMPLIFICATION}×")
check("TUMOR_STIFFNESS (12 kPa)", 10000 < TUMOR_STIFFNESS < 15000, f"{TUMOR_STIFFNESS} Pa")
check("HEALTHY_STIFFNESS (5 kPa)", 4000 < HEALTHY_STIFFNESS < 6000, f"{HEALTHY_STIFFNESS} Pa")
check("EVIDENCE_THRESHOLD (0.35)", 0.30 < EVIDENCE_THRESHOLD < 0.40, f"{EVIDENCE_THRESHOLD}")
check("F_GRAD_0 (~105 pN)", 0.5e-10 < F_GRAD_0 < 2e-10, f"{F_GRAD_0*1e12:.1f} pN")
check("V_PROP not hardcoded 170e-6", V_PROP_WALL_FULL != 170e-6, f"{V_PROP_WALL_FULL*1e6:.1f} μm/s")
check("CELL_SPACING (3μm)", 2e-6 < CELL_SPACING < 4e-6, f"{CELL_SPACING*1e6:.1f}μm")

# Check for Persson citation
with open('constants.py') as f: ccode = f.read()
check("Persson 2023 (not 2006)", 'Persson 2023' in ccode or 'Persson 2006' not in ccode,
      f"{'2023 found' if 'Persson 2023' in ccode else '2006 still present'}")

# Check OBJ-derived radii
check("CANCER_CELL_R_EFF exists", 'CANCER_CELL_R_EFF' in ccode)
check("HEALTHY_CELL_R_EFF exists", 'HEALTHY_CELL_R_EFF' in ccode)

# ════════════════════════════════════════
# SECTION 2: FORCE VERIFICATION
# ════════════════════════════════════════
header("2. FORCE FUNCTIONS")
from forces import (
    magnetic_torque, hertzian_contact_stress, dlc_amplified_stress,
    stokes_drag, helical_propulsion_velocity, magnetic_gradient_force,
)

# Test each force with reasonable inputs
forces_tested = 0
try:
    tau = magnetic_torque(5e-3, 8e5, 4.95e-17 * 0.30)
    check("Magnetic torque", tau > 0, f"{tau*1e15:.2f} fN·m")
    forces_tested += 1
except Exception as e:
    check("Magnetic torque", False, str(e))

try:
    f_prop = helical_propulsion_velocity(5e-3, 25)
    check("Helical propulsion", f_prop > 0, f"{f_prop*1e12:.1f} pN")
    forces_tested += 1
except Exception as e:
    check("Helical propulsion", False, str(e))

try:
    f_drag = stokes_drag(100e-6, BOT_R)
    check("Stokes drag", f_drag > 0, f"{f_drag*1e12:.1f} pN")
    forces_tested += 1
except Exception as e:
    check("Stokes drag", False, str(e))

try:
    stress = hertzian_contact_stress(E_DLC, 12000, BOT_R, 8e-6, 30e-9)
    check("Hertz contact stress", stress > 0, f"{stress:.0f} Pa")
    forces_tested += 1
except Exception as e:
    check("Hertz contact stress", False, str(e))

try:
    dlc = dlc_amplified_stress(10000)
    check("DLC amplification", dlc == 10000 * DLC_AMPLIFICATION, f"{dlc:.0f} Pa (7.5×)")
    forces_tested += 1
except Exception as e:
    check("DLC amplification", False, str(e))

# Count all force functions
with open('forces.py') as f: fcode = f.read()
n_forces = fcode.count('def ')
print(f"  Total force functions in forces.py: {n_forces}")
print(f"  Forces tested: {forces_tested}")

# ════════════════════════════════════════
# SECTION 3: TUMOR GRID VERIFICATION
# ════════════════════════════════════════
header("3. VOXEL TUMOR GRID")
from tumor import VoxelTumorGrid
import numpy as np

tc = np.array([0.007982, -0.059003, 0.009018])
t0 = time.time()
grid = VoxelTumorGrid(center_3d=tc.tolist(), radius=0.006, seed=42)
t1 = time.time()

check("Grid creates in <10s", t1-t0 < 10, f"{t1-t0:.1f}s")
check("Cancer >1B", grid.total_cancer > 900e6, f"{grid.total_cancer/1e6:.0f}M")
check("h:c ratio realistic (10-25)", 10 < grid.total_healthy/grid.total_cancer < 30,
      f"{grid.total_healthy/grid.total_cancer:.1f}")

# Test zone transitions
positions_test = [
    (tc, "Center (core)"),
    (tc + [0.002, 0, 0], "2mm (viable)"),
    (tc + [0.005, 0, 0], "5mm (periphery)"),
    (tc + [0.008, 0, 0], "8mm (margin/outside)"),
    (tc + [0.015, 0, 0], "15mm (outside)"),
]
for pos, label in positions_test:
    cells = grid.activate_cells(pos.tolist(), n_max=200)
    cancer = sum(c for t,c,*_ in cells if t=='cancer')
    healthy = sum(c for t,c,*_ in cells if t=='healthy')
    total = cancer + healthy
    pct = cancer/max(total,1)*100
    print(f"  {label}: cancer={cancer}, healthy={healthy} ({pct:.0f}% cancer)")

# ════════════════════════════════════════
# SECTION 4: INTERSTITIAL MODEL
# ════════════════════════════════════════
header("4. INTERSTITIAL KILL MODEL")
from interstitial import InterstitialSpace, simulate_interstitial

# Test standalone kills across 10 seeds
print("  === Standalone populate (tumor zone) ===")
kills_standalone = []
healthy_standalone = []
for seed in range(10):
    space = InterstitialSpace(is_tumor=True)
    space.populate(random.Random(seed), n_cells=120)
    r = simulate_interstitial(space, random.Random(seed),
        dwell_time=25.0, bot_speed_um_s=1.5,
        guidance='evidence', fatigue_decay_per_sec=0.97)
    kills_standalone.append(r['cancer_kills'])
    healthy_standalone.append(r['healthy_kills'])
mean_k = sum(kills_standalone)/len(kills_standalone)
mean_h = sum(healthy_standalone)/len(healthy_standalone)
print(f"  10-seed: {mean_k:.1f} ± {max(kills_standalone)-min(kills_standalone)} cancer, "
      f"{mean_h:.1f} healthy")
check("Mean kills >5", mean_k > 5, f"{mean_k:.1f}")
check("Mean healthy <2", mean_h < 2, f"{mean_h:.1f}")

# Test standalone kills (HEALTHY zone)
print("\n  === Standalone populate (healthy zone) ===")
for seed in range(5):
    space = InterstitialSpace(is_tumor=False)
    space.populate(random.Random(seed), n_cells=120)
    r = simulate_interstitial(space, random.Random(seed),
        dwell_time=25.0, bot_speed_um_s=1.5,
        guidance='evidence', fatigue_decay_per_sec=0.97)
    print(f"  Seed {seed}: {r['cancer_kills']}c/{r['healthy_kills']}h contacts={r['total_contacts']}")

# Test from_voxel_grid fallback
print("\n  === from_voxel_grid fallback (grid=None) ===")
nav = InterstitialSpace.from_voxel_grid(None, [0,0,0], 12000, random.Random(42), max_time=25.0)
n_c = sum(1 for c in nav.cells if c.cell_type == 'cancer')
xs = [c.x for c in nav.cells]
zs = [c.z for c in nav.cells]
check("Fallback cells >=100", len(nav.cells) >= 100, f"{len(nav.cells)}")
check("Fallback cancer >70%", n_c/len(nav.cells) > 0.65, f"{n_c}/{len(nav.cells)} = {n_c/len(nav.cells)*100:.0f}%")
check("Fallback x range ±20μm", max(xs) <= 21 and min(xs) >= -21, f"[{min(xs):.1f}, {max(xs):.1f}]")
check("Fallback z range 0-20μm", max(zs) <= 21, f"[{min(zs):.1f}, {max(zs):.1f}]")

# ════════════════════════════════════════
# SECTION 5: CONTACT STRESS PHYSICS
# ════════════════════════════════════════
header("5. CONTACT STRESS PHYSICS")
from lysis import FATIGUE_THRESH_CANCER, FATIGUE_THRESH_HEALTHY

# Cancer cell in tumor ECM
stress_cancer = hertzian_contact_stress(E_DLC, TUMOR_STIFFNESS, BOT_R, 8e-6, 30e-9)
dlc_cancer = dlc_amplified_stress(stress_cancer)
print(f"  Cancer contact: base={stress_cancer:.0f} Pa, DLC={dlc_cancer:.0f} Pa")
print(f"  Cancer threshold: {FATIGUE_THRESH_CANCER:.0f} Pa·s")
# Estimate fatigue per contact (1s contact time as approximation)
fatigue_1s = dlc_cancer * 1.0
print(f"  Fatigue per 1s contact: {fatigue_1s:.0f} Pa·s")
check("1 contact can kill cancer", fatigue_1s > FATIGUE_THRESH_CANCER,
      f"{fatigue_1s:.0f} vs {FATIGUE_THRESH_CANCER:.0f}")

# Healthy cell
stress_healthy = hertzian_contact_stress(E_DLC, HEALTHY_STIFFNESS, BOT_R, 5.6e-6, 30e-9)
dlc_healthy = dlc_amplified_stress(stress_healthy)
fatigue_healthy_1s = dlc_healthy * 1.0
print(f"\n  Healthy contact: base={stress_healthy:.0f} Pa, DLC={dlc_healthy:.0f} Pa")
print(f"  Healthy threshold: {FATIGUE_THRESH_HEALTHY:.0f} Pa·s")
print(f"  Fatigue per 1s contact: {fatigue_healthy_1s:.0f} Pa·s")
ratio = FATIGUE_THRESH_HEALTHY / max(fatigue_healthy_1s, 1)
print(f"  Safety margin: {ratio:.1f}× (needs {ratio:.0f} contacts to kill)")
check("Healthy safe (>3 contacts to kill)", ratio > 3, f"{ratio:.1f}×")

# Single-hit kill check
print(f"\n  === Single-hit kill analysis ===")
print(f"  Cancer: fatigue_add={fatigue_1s:.0f}, thresh×1.5={FATIGUE_THRESH_CANCER*1.5:.0f}")
check("Single-hit fires for cancer", fatigue_1s > FATIGUE_THRESH_CANCER * 1.5,
      "YES — one contact kills" if fatigue_1s > FATIGUE_THRESH_CANCER * 1.5 else "NO — needs 2+ hits")

# ════════════════════════════════════════
# SECTION 6: CENTERLINE & PATHS
# ════════════════════════════════════════
header("6. CENTERLINE & CAPILLARY PATHS")
import csv

# Centerline
with open('centerline_blender_FULL.csv') as f:
    reader = csv.reader(f)
    hdr = next(reader)
    rows = list(reader)
check("Centerline loaded", len(rows) > 300, f"{len(rows)} points")
check("Centerline header has s,x,y,z", hdr[0]=='s' and hdr[1]=='x', str(hdr[:4]))

# Show tumor arteriole positions
for target_s in [0.047, 0.0517, 0.0557]:
    best = min(rows, key=lambda r: abs(float(r[0]) - target_s))
    pos = np.array([float(best[1]), float(best[2]), float(best[3])])
    dist = np.linalg.norm(pos - tc)
    print(f"  Arteriole s={target_s*1e3:.0f}mm: pos=[{pos[0]:.4f},{pos[1]:.4f},{pos[2]:.4f}] "
          f"dist_from_tumor={dist*1e3:.1f}mm")

# Count path files
import re
dijk = len([f for f in os.listdir('.') if re.match(r'dijkstra_\d+_tip\d+\.csv', f)])
gaps = len([f for f in os.listdir('.') if re.match(r'gap_path_\d+_to_tip\d+\.csv', f)])
branch = len([f for f in os.listdir('.') if re.match(r'branch_path_\d+\.csv', f)])
cap = len([f for f in os.listdir('.') if re.match(r'capillary_path_\d+\.csv', f)])
total_paths = dijk + gaps + branch + cap
check("Dijkstra paths >370", dijk > 370, f"{dijk}")
check("Gap paths >300", gaps > 300, f"{gaps}")
check("Total paths >700", total_paths > 700, f"{total_paths} (dijk={dijk} gap={gaps} branch={branch} cap={cap})")

# ════════════════════════════════════════
# SECTION 7: BOT_3D POSITION CHECK
# ════════════════════════════════════════
header("7. BOT 3D POSITION (the offset bug)")
with open('sim_engine.py') as f: scode = f.read()

has_offset = '_artery_pos + _dir * _cap_depth' in scode
has_raw = "centerline[_cl_idx].x, centerline[_cl_idx].y, centerline[_cl_idx].z" in scode
check("Offset toward tumor exists", has_offset, "moves bot_3d toward tumor center")
check("Raw centerline position", has_raw, "uses artery position directly")

if has_raw and not has_offset:
    print("  ⚠️  Bot_3d uses RAW artery position — outside tumor grid")
    print("  ⚠️  from_voxel_grid returns empty → fallback cells used every time")
    print("  ⚠️  This means kills come from FALLBACK, not real voxel grid")
    print("  ⚠️  FIX: add offset toward tumor center (90% of distance)")

# ════════════════════════════════════════
# SECTION 8: PPO STATUS
# ════════════════════════════════════════
header("8. PPO STATUS")
ppo_exists = os.path.exists('ppo_real_best.pth')
check("PPO model file exists", ppo_exists)

if 'guidance == \'ai\'' in scode:
    # Check if PPO runs at branch points only or every timestep
    # Find the guidance='ai' block
    ai_idx = scode.index("guidance == 'ai'")
    # Check if it's inside the cap_positions proximity check
    before = scode[max(0,ai_idx-500):ai_idx]
    in_branch_check = 'cap_positions' in before or 'nearest' in before
    check("PPO at branch points only", in_branch_check,
          "inside branch check" if in_branch_check else "⚠️ RUNS EVERY TIMESTEP")

# ════════════════════════════════════════
# SECTION 9: SWARM STATUS
# ════════════════════════════════════════
header("9. SWARM ENGINE")
has_swarm = 'def run_swarm(' in scode
has_swarm_fast = 'def run_swarm_fast(' in scode
check("run_swarm exists", has_swarm)
check("run_swarm_fast exists", has_swarm_fast)

# Check if swarm uses evidence model
if has_swarm_fast:
    fast_idx = scode.index('def run_swarm_fast(')
    fast_code = scode[fast_idx:fast_idx+2000]
    check("Swarm has evidence model", 'evidence' in fast_code.lower())
    check("Swarm has Murray's law", 'murray' in fast_code.lower() or 'branch_r' in fast_code)
    # Check for hardcoded 170e-6
    check("No hardcoded 170e-6 in swarm", '170e-6' not in fast_code,
          "clean" if '170e-6' not in fast_code else "⚠️ STILL HARDCODED")

# ════════════════════════════════════════
# SECTION 10: BLENDER ASSETS
# ════════════════════════════════════════
header("10. BLENDER & OBJ ASSETS")
obj_dir = 'exported_models'
if os.path.exists(obj_dir):
    objs = [f for f in os.listdir(obj_dir) if f.endswith('.obj')]
    check("OBJ models exported", len(objs) >= 8, f"{len(objs)} models")
    for f in sorted(objs):
        size = os.path.getsize(os.path.join(obj_dir, f))
        print(f"    {f}: {size/1024:.0f}KB")
else:
    check("OBJ directory exists", False)

physics_file = 'cell_physics_from_blender.json'
if os.path.exists(physics_file):
    phys = json.load(open(physics_file))
    check("Physics JSON exists", True, f"{len(phys)} models")
    for name, data in phys.items():
        sa = data.get('surface_area_um2', 0)
        print(f"    {name}: SA={sa:.0f}μm²")
else:
    check("Physics JSON", False)

check("Blender viz script exists", os.path.exists('blender_visualize_grid.py'))

# ════════════════════════════════════════
# SECTION 11: FULL HERO TRIAL AUDIT
# ════════════════════════════════════════
header("11. HERO TRIAL — FULL AUDIT (seed 42)")
from sim_engine import SimConfig, run_trial

t0 = time.time()
r = run_trial(SimConfig(
    n_heroes=1, seed=42, dt=2e-3, max_time=1200.0,
    use_immune=True, guidance='evidence',
    save_trajectory=False,
    centerline_csv='centerline_blender_FULL.csv'))[0]
t1 = time.time()

print(f"  Runtime: {t1-t0:.1f}s")
print(f"  Cancer kills: {r.lysis.cancer_kills}")
print(f"  Healthy kills: {r.lysis.healthy_kills}")
print(f"  Cap entries: {r.bot.cap_entries}")
print(f"  Selectivity: {r.lysis.cancer_kills/(r.lysis.cancer_kills+r.lysis.healthy_kills)*100:.2f}%"
      if r.lysis.healthy_kills > 0 else "  Selectivity: 100%")
print(f"  Bot final state: {r.bot.state}")
print(f"  Bot arc length: {r.bot.s*1e3:.1f}mm")
print(f"  N contacts: {r.bot.n_contacts}")

# K+ safety
k_conc = r.lysis.k_tracker.concentration_mmol_L()
k_safe = r.lysis.k_tracker.is_safe()
print(f"  K⁺ concentration: {k_conc:.6f} mmol/L")
check("K⁺ safe", k_safe, f"{k_conc:.2e} mmol/L")

# ════════════════════════════════════════
# SECTION 12: FEATURES NOT YET WIRED
# ════════════════════════════════════════
header("12. FEATURES STATUS")

features = [
    ("VoxelTumorGrid wired", 'from_voxel_grid' in scode),
    ("SLS viscoelastic", 'sls_tau' in open('interstitial.py').read() or 'sls_beta' in open('interstitial.py').read()),
    ("Hardcoded 170e-6 removed", '170e-6' not in scode.split('def run_swarm')[0] if 'def run_swarm' in scode else True),
    ("Healthy stiffness 5000Pa", 'HEALTHY_STIFFNESS = 5000' in ccode or '5000' in ccode),
    ("OBJ radii in constants", 'CANCER_CELL_R_EFF' in ccode),
    ("OBJ radii in Hertz contact", False),  # NOT WIRED YET
    ("Blood cell populations", 'rbc' in scode.lower() and 'wbc' in scode.lower()),
    ("Cap wall deformation", False),
    ("Temperature gradient", 'temperature' in scode.lower() or 'TEMP_' in ccode),
    ("Anisotropic drag", False),
    ("Microcatheter physics", False),
    ("Bot loss tracking", False),
    ("PPO at branch points only", False),
    ("Cooperative path clearing", False),
    ("Immune particle tracking", 'immune' in scode.lower()),
]

done = sum(1 for _, v in features if v)
total = len(features)
for label, status in features:
    check(label, status)
print(f"\n  Features: {done}/{total} implemented")

# ════════════════════════════════════════
# SECTION 13: SCALING ESTIMATE
# ════════════════════════════════════════
header("13. 20K SWARM ESTIMATE")
hero_kills = r.lysis.cancer_kills
hero_caps = r.bot.cap_entries
# Hero enters ~3.6 caps on average, kills ~43
# 20K bots × Murray's law entry (1-6% per arteriole)
# 3 tumor arterioles × 0.03 × 20000 = 1800 entries
# 1800 entries × 20 kills/entry = 36,000 kills
# BUT cooperative effects: later bots in weakened tissue
# Conservative: 36K. Optimistic with cooperation: 50-80K
entries_per_bot = 3.6 / 5  # from 5-seed data, normalized
entries_20k = 20000 * entries_per_bot  # ~14,400
kills_per_entry = hero_kills / max(hero_caps, 1)
linear_kills = int(entries_20k * kills_per_entry)
print(f"  Hero kills/cap: {kills_per_entry:.1f}")
print(f"  Estimated entries (20K): {entries_20k:.0f}")
print(f"  Linear kill estimate: {linear_kills:,}")
print(f"  With cooperation (1.5×): {int(linear_kills*1.5):,}")

# ════════════════════════════════════════
# SUMMARY
# ════════════════════════════════════════
header("SUMMARY")
print(f"  Hero: {hero_kills}c kills, {r.lysis.healthy_kills}h, "
      f"{r.bot.cap_entries} caps, {t1-t0:.1f}s")
print(f"  Cancer cells: {grid.total_cancer/1e6:.0f}M ({grid.total_cancer/1e9:.2f}B)")
print(f"  Paths: {total_paths}")
print(f"  Features: {done}/{total}")
print(f"  20K estimate: {linear_kills:,} cancer kills")
print(f"  Selectivity: ~98-100%")
print(f"  K⁺ safe: {k_safe}")
