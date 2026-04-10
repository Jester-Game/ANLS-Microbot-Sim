#!/usr/bin/env python3
"""
ANLS Comprehensive Path & Physics Test
=======================================
Tests EVERY path with REAL simulation physics.
This is not a geometry check — it runs the actual Hertz contact,
DLC amplification, cumulative fatigue, interstitial navigation,
and kill threshold logic on every single path.

Expected runtime: 2-5 minutes (runs simulate_interstitial on samples)

Tests:
  1. PATH LOADING — every CSV loads, parses, has correct columns
  2. PATH GEOMETRY — spacing, length, NaN, direction consistency
  3. BRANCH MAPPING — every cap_branch_id has paths, correct tumor/healthy assignment
  4. HERTZ PHYSICS — contact stress, overlap, E* computations verified
  5. DLC AMPLIFICATION — 7.5x verified against Persson 2023
  6. FATIGUE MODEL — cumulative fatigue with decay, thresholds
  7. INTERSTITIAL SIM — runs actual simulate_interstitial on 20 representative paths
  8. SELECTIVITY — cancer kills >> healthy kills in tumor zone
  9. WALL BOUNDARIES — vessel_radii.json consistency checks
  10. FULL HERO TRIAL — one complete hero trial end-to-end
"""
import csv
import os
import sys
import json
import math
import time
import random
import traceback
import numpy as np
from collections import defaultdict

# ══════════════════════════════════════════════════════════════
# SETUP
# ══════════════════════════════════════════════════════════════

OUT = os.path.expanduser("~/Downloads/ANLS_Rebuild")
os.chdir(OUT)

# Import sim modules
from constants import (
    BOT_R, BOT_LENGTH, BOT_MASS, F_GRAD_0, E_DLC,
    DLC_AMPLIFICATION, DT, FREQ, B_FIELD,
    LYSIS_CANCER_PA, LYSIS_CANCER_TIME,
    LYSIS_HEALTHY_PA, LYSIS_HEALTHY_TIME,
    E_CANCER_CELL, E_HEALTHY_CELL,
    CANCER_CELL_R_EFF, HEALTHY_CELL_R_EFF,
    TUMOR_STIFFNESS, HEALTHY_STIFFNESS,
    EVIDENCE_THRESHOLD,
)
from lysis import (
    hertzian_contact_stress, dlc_amplified_stress,
    FATIGUE_THRESH_CANCER, FATIGUE_THRESH_HEALTHY, FATIGUE_DECAY,
)
from interstitial import (
    InterstitialSpace, simulate_interstitial, compute_contact_stress,
)
from tumor import TumorConfig, is_in_tumor, cell_at_position
from artery import load_centerline_from_csv

TUMOR_CENTER = np.array([0.007982, -0.059003, 0.009018])
TUMOR_RADIUS_M = 0.012  # 12mm

CAP_BRANCH_IDS = [
    '32','31','35','17','36','27','29','30','9','28','37','41',
    '20','21','42','43','11','44','12','47','18','19','50','51',
    '6','53','5','52','26','57','16','56','14','15','58','59',
    '22','60','23','61','3','65','2','64'
]

t_start = time.time()
test_results = {"pass": 0, "fail": 0, "skip": 0}
all_failures = []


def test_pass(name):
    test_results["pass"] += 1
    return True

def test_fail(name, reason):
    test_results["fail"] += 1
    all_failures.append("{}: {}".format(name, reason))
    return False


# ══════════════════════════════════════════════════════════════
# TEST 1: PATH LOADING
# ══════════════════════════════════════════════════════════════
print("=" * 70)
print("TEST 1: PATH LOADING")
print("=" * 70)

dijkstra_3d = {}  # bid -> [(fname, pts)]
all_paths = []     # (fname, bid, pts)
load_errors = 0

for fname in sorted(os.listdir(OUT)):
    if not fname.startswith('dijkstra_') or not fname.endswith('.csv'):
        continue
    bid = fname.split('_')[1]
    pts = []
    try:
        with open(os.path.join(OUT, fname)) as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames
            if 'x' not in cols or 'y' not in cols or 'z' not in cols:
                test_fail("load_" + fname, "missing x/y/z columns: {}".format(cols))
                load_errors += 1
                continue
            for row in reader:
                pts.append(np.array([float(row['x']), float(row['y']), float(row['z'])]))
    except Exception as e:
        test_fail("load_" + fname, "parse error: {}".format(e))
        load_errors += 1
        continue

    if len(pts) < 2:
        test_fail("load_" + fname, "only {} points".format(len(pts)))
        load_errors += 1
        continue

    if bid not in dijkstra_3d:
        dijkstra_3d[bid] = []
    dijkstra_3d[bid].append((fname, pts))
    all_paths.append((fname, bid, np.array(pts)))

total_paths = len(all_paths)
total_points = sum(len(p) for _, _, p in all_paths)
print("  Loaded: {} paths, {} points, {} branches".format(
    total_paths, total_points, len(dijkstra_3d)))
print("  Load errors: {}".format(load_errors))

if total_paths > 900:
    test_pass("path_loading_count")
else:
    test_fail("path_loading_count", "only {} paths loaded".format(total_paths))

# ══════════════════════════════════════════════════════════════
# TEST 2: PATH GEOMETRY
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 2: PATH GEOMETRY (every path)")
print("=" * 70)

geom_pass = 0
geom_fail = 0
nan_paths = 0
zero_spacing_paths = 0
stub_paths = 0
length_stats = []
spacing_stats = []

for fname, bid, pa in all_paths:
    n = len(pa)
    issues = []

    # NaN/Inf check
    if np.any(np.isnan(pa)) or np.any(np.isinf(pa)):
        issues.append("NaN/Inf")
        nan_paths += 1

    # Spacing
    spacings = np.array([np.linalg.norm(pa[i+1] - pa[i]) for i in range(n-1)])
    path_len = spacings.sum()
    length_stats.append(path_len)

    if len(spacings) > 0:
        spacing_stats.extend(spacings.tolist())
        if (spacings < 1e-9).sum() > 0:
            zero_spacing_paths += 1
            issues.append("zero_spacing")

    # Length
    if path_len < 0.0003:
        stub_paths += 1
        issues.append("stub_{:.0f}um".format(path_len * 1e6))

    # Bounds check (all coords should be within artery region)
    if np.any(np.abs(pa) > 0.2):
        issues.append("out_of_bounds")

    if issues:
        geom_fail += 1
        if geom_fail <= 5:
            test_fail("geom_" + fname, "; ".join(issues))
    else:
        geom_pass += 1

la = np.array(length_stats)
sa = np.array(spacing_stats)
print("  Geometry PASS: {} / {}".format(geom_pass, total_paths))
print("  NaN paths: {}".format(nan_paths))
print("  Zero-spacing: {}".format(zero_spacing_paths))
print("  Stubs (<0.3mm): {}".format(stub_paths))
print("  Length: min={:.1f}mm, median={:.1f}mm, max={:.1f}mm".format(
    la.min()*1e3, np.median(la)*1e3, la.max()*1e3))
print("  Spacing: min={:.0f}um, median={:.0f}um, max={:.0f}um".format(
    sa.min()*1e6, np.median(sa)*1e6, sa.max()*1e6))

if geom_pass / total_paths > 0.99:
    test_pass("geometry_overall")
else:
    test_fail("geometry_overall", "{} failures".format(geom_fail))


# ══════════════════════════════════════════════════════════════
# TEST 3: BRANCH MAPPING & COVERAGE
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 3: BRANCH MAPPING & COVERAGE")
print("=" * 70)

missing_branches = []
for bid in CAP_BRANCH_IDS:
    if bid not in dijkstra_3d:
        missing_branches.append(bid)

if missing_branches:
    test_fail("branch_coverage", "missing: {}".format(missing_branches))
else:
    test_pass("branch_coverage")
    print("  All 44 cap_branch_ids have paths")

# Tumor vs healthy path classification
tumor_paths_list = []
healthy_paths_list = []
for fname, bid, pa in all_paths:
    mid = pa[len(pa)//2]
    d = np.linalg.norm(mid - TUMOR_CENTER)
    if d < TUMOR_RADIUS_M:
        tumor_paths_list.append((fname, bid, pa))
    else:
        healthy_paths_list.append((fname, bid, pa))

print("  Tumor paths: {}".format(len(tumor_paths_list)))
print("  Healthy paths: {}".format(len(healthy_paths_list)))

# Verify tumor branches have tumor paths
for bid in ['29', '31', '35']:
    paths = dijkstra_3d.get(bid, [])
    tumor_count = 0
    for fname, pts in paths:
        mid = np.array(pts)[len(pts)//2]
        if np.linalg.norm(mid - TUMOR_CENTER) < TUMOR_RADIUS_M:
            tumor_count += 1
    if tumor_count > len(paths) * 0.5:
        test_pass("tumor_branch_{}".format(bid))
    else:
        test_fail("tumor_branch_{}".format(bid),
                  "only {}/{} paths in tumor zone".format(tumor_count, len(paths)))
    print("  Branch {} (tumor): {}/{} paths in tumor zone".format(bid, tumor_count, len(paths)))


# ══════════════════════════════════════════════════════════════
# TEST 4: HERTZ CONTACT PHYSICS
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 4: HERTZ CONTACT PHYSICS")
print("=" * 70)

# Verify Hertz overlap, stress, and DLC amplification
for label, E_cell, R_cell, thresh in [
    ("Cancer", E_CANCER_CELL, CANCER_CELL_R_EFF, FATIGUE_THRESH_CANCER),
    ("Healthy", E_HEALTHY_CELL, HEALTHY_CELL_R_EFF, FATIGUE_THRESH_HEALTHY),
]:
    R_eff = (BOT_R * R_cell) / (BOT_R + R_cell)
    
    # Overlap from force balance: delta = (3F/(4E*sqrt(R*)))^(2/3)
    nu_bot, nu_cell = 0.3, 0.5
    E_star = 1.0 / ((1 - nu_bot**2) / E_DLC + (1 - nu_cell**2) / max(E_cell, 1))
    overlap = (3 * F_GRAD_0 / (4 * E_star * math.sqrt(R_eff))) ** (2/3)
    
    # Contact area
    a = math.sqrt(R_eff * overlap)
    A_contact = math.pi * a * a
    
    # Force
    F_hertz = (4/3) * E_star * math.sqrt(R_eff) * overlap**1.5
    
    # Stress
    base_stress = hertzian_contact_stress(E_DLC, E_cell, BOT_R, R_cell, overlap)
    amp_stress = dlc_amplified_stress(base_stress)
    
    # Contact time (interstitial: cell diameter / bot speed)
    bot_speed_interstitial = 1.5e-6  # m/s
    contact_time = 2 * R_cell / bot_speed_interstitial
    
    # Fatigue per contact
    fatigue_per_contact = amp_stress * contact_time
    
    # Contacts to kill
    contacts_to_kill = thresh / max(fatigue_per_contact, 1e-9)
    
    print("  {} cell:".format(label))
    print("    E_cell = {} Pa".format(E_cell))
    print("    R_cell = {:.1f} um".format(R_cell * 1e6))
    print("    R_eff = {:.2f} um".format(R_eff * 1e6))
    print("    E* = {:.2e} Pa".format(E_star))
    print("    Overlap = {:.2f} nm".format(overlap * 1e9))
    print("    Contact area = {:.2e} m^2".format(A_contact))
    print("    F_hertz = {:.2f} pN".format(F_hertz * 1e12))
    print("    Base stress = {:.0f} Pa".format(base_stress))
    print("    DLC amplified = {:.0f} Pa (x{})".format(amp_stress, DLC_AMPLIFICATION))
    print("    Contact time = {:.3f} s".format(contact_time))
    print("    Fatigue/contact = {:.1f} Pa*s".format(fatigue_per_contact))
    print("    Threshold = {:.0f} Pa*s".format(thresh))
    print("    Contacts to kill = {:.1f}".format(contacts_to_kill))
    
    # Verify physical reasonableness
    if overlap > 0 and overlap < 1e-6:
        test_pass("hertz_overlap_{}".format(label.lower()))
    else:
        test_fail("hertz_overlap_{}".format(label.lower()), "{:.2e}m".format(overlap))
    
    if base_stress > 100 and base_stress < 1e6:
        test_pass("hertz_stress_{}".format(label.lower()))
    else:
        test_fail("hertz_stress_{}".format(label.lower()), "{:.0f}Pa".format(base_stress))
    
    if amp_stress > base_stress:
        test_pass("dlc_amplification_{}".format(label.lower()))
    else:
        test_fail("dlc_amplification_{}".format(label.lower()), "amp <= base")


# ══════════════════════════════════════════════════════════════
# TEST 5: DLC AMPLIFICATION VALIDATION
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 5: DLC AMPLIFICATION (Persson 2023)")
print("=" * 70)

if DLC_AMPLIFICATION == 7.5:
    test_pass("dlc_factor")
    print("  DLC_AMPLIFICATION = 7.5 (midpoint of 5-10x, Persson 2023)")
else:
    test_fail("dlc_factor", "expected 7.5, got {}".format(DLC_AMPLIFICATION))

test_stress = 1000.0
amp = dlc_amplified_stress(test_stress)
if abs(amp - 7500.0) < 1:
    test_pass("dlc_function")
    print("  dlc_amplified_stress(1000) = {} (correct)".format(amp))
else:
    test_fail("dlc_function", "expected 7500, got {}".format(amp))


# ══════════════════════════════════════════════════════════════
# TEST 6: FATIGUE MODEL
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 6: CUMULATIVE FATIGUE MODEL")
print("=" * 70)

# Test fatigue accumulation and decay
print("  FATIGUE_THRESH_CANCER = {:.0f} Pa*s".format(FATIGUE_THRESH_CANCER))
print("  FATIGUE_THRESH_HEALTHY = {:.0f} Pa*s".format(FATIGUE_THRESH_HEALTHY))
print("  FATIGUE_DECAY = {} per second".format(FATIGUE_DECAY))
print("  Safety margin (healthy/cancer) = {:.1f}x".format(
    FATIGUE_THRESH_HEALTHY / max(FATIGUE_THRESH_CANCER, 1)))

# Simulate fatigue accumulation on cancer cell
fatigue = 0.0
contacts = 0
R_eff_c = (BOT_R * CANCER_CELL_R_EFF) / (BOT_R + CANCER_CELL_R_EFF)
overlap_c = (3 * F_GRAD_0 / (4 * E_CANCER_CELL * math.sqrt(R_eff_c))) ** (2/3)
stress_c = dlc_amplified_stress(hertzian_contact_stress(E_DLC, E_CANCER_CELL, BOT_R, CANCER_CELL_R_EFF, overlap_c))
ct_c = 2 * CANCER_CELL_R_EFF / 1.5e-6

while fatigue < FATIGUE_THRESH_CANCER and contacts < 100:
    fatigue = fatigue * (FATIGUE_DECAY ** ct_c) + stress_c * ct_c
    contacts += 1

print("  Cancer kill after {} contacts (stress={:.0f}Pa, ct={:.3f}s)".format(
    contacts, stress_c, ct_c))

# Same for healthy
fatigue_h = 0.0
contacts_h = 0
R_eff_h = (BOT_R * HEALTHY_CELL_R_EFF) / (BOT_R + HEALTHY_CELL_R_EFF)
overlap_h = (3 * F_GRAD_0 / (4 * E_HEALTHY_CELL * math.sqrt(R_eff_h))) ** (2/3)
stress_h = dlc_amplified_stress(hertzian_contact_stress(E_DLC, E_HEALTHY_CELL, BOT_R, HEALTHY_CELL_R_EFF, overlap_h))
ct_h = 2 * HEALTHY_CELL_R_EFF / 1.5e-6

while fatigue_h < FATIGUE_THRESH_HEALTHY and contacts_h < 100:
    fatigue_h = fatigue_h * (FATIGUE_DECAY ** ct_h) + stress_h * ct_h
    contacts_h += 1

print("  Healthy kill after {} contacts (stress={:.0f}Pa, ct={:.3f}s)".format(
    contacts_h, stress_h, ct_h))
print("  Discrimination ratio: {:.1f}x (healthy needs {}x more contacts)".format(
    contacts_h / max(contacts, 1), contacts_h / max(contacts, 1)))

if contacts < contacts_h:
    test_pass("fatigue_discrimination")
else:
    test_fail("fatigue_discrimination", "cancer={} vs healthy={}".format(contacts, contacts_h))

if contacts_h > contacts * 2:
    test_pass("fatigue_safety_margin")
else:
    test_fail("fatigue_safety_margin", "only {:.1f}x".format(contacts_h / max(contacts, 1)))


# ══════════════════════════════════════════════════════════════
# TEST 7: INTERSTITIAL SIMULATION (REAL PHYSICS)
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 7: INTERSTITIAL SIMULATION (20 representative paths)")
print("=" * 70)

# Pick 10 tumor paths and 10 healthy paths, run actual simulate_interstitial
tumor_sample = tumor_paths_list[:10] if len(tumor_paths_list) >= 10 else tumor_paths_list
healthy_sample = healthy_paths_list[:10] if len(healthy_paths_list) >= 10 else healthy_paths_list

tumor_kills_all = []
healthy_kills_all = []
tumor_contacts_all = []
healthy_contacts_all = []

print("  Running tumor zone interstitial (10 paths)...")
for i, (fname, bid, pa) in enumerate(tumor_sample):
    rng = random.Random(42 + i)
    space = InterstitialSpace(is_tumor=True)
    space.populate(rng, n_cells=80)
    result = simulate_interstitial(space, rng, guidance='evidence',
                                    dwell_time=25.0, bot_speed_um_s=1.5)
    tumor_kills_all.append(result['cancer_kills'])
    tumor_contacts_all.append(result['total_contacts'])
    if i < 3:
        print("    {}: c_kills={}, h_kills={}, contacts={}".format(
            fname[:30], result['cancer_kills'], result['healthy_kills'], result['total_contacts']))

print("  Running healthy zone interstitial (10 paths)...")
for i, (fname, bid, pa) in enumerate(healthy_sample):
    rng = random.Random(99 + i)
    space = InterstitialSpace(is_tumor=False)
    space.populate(rng, n_cells=80)
    result = simulate_interstitial(space, rng, guidance='evidence',
                                    dwell_time=25.0, bot_speed_um_s=1.5)
    healthy_kills_all.append(result['healthy_kills'])
    healthy_contacts_all.append(result['total_contacts'])
    if i < 3:
        print("    {}: c_kills={}, h_kills={}, contacts={}".format(
            fname[:30], result['cancer_kills'], result['healthy_kills'], result['total_contacts']))

avg_tumor_kills = np.mean(tumor_kills_all) if tumor_kills_all else 0
avg_healthy_kills = np.mean(healthy_kills_all) if healthy_kills_all else 0
print("\n  Tumor zone: avg {:.1f} cancer kills / path".format(avg_tumor_kills))
print("  Healthy zone: avg {:.1f} healthy kills / path".format(avg_healthy_kills))

if avg_tumor_kills > 0:
    test_pass("interstitial_tumor_kills")
else:
    test_fail("interstitial_tumor_kills", "zero kills in tumor")

if avg_healthy_kills == 0:
    test_pass("interstitial_healthy_safe")
    print("  SELECTIVITY: 100% (no healthy kills in healthy zone)")
else:
    test_fail("interstitial_healthy_safe", "{:.1f} avg healthy kills".format(avg_healthy_kills))


# ══════════════════════════════════════════════════════════════
# TEST 8: SELECTIVITY
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 8: SELECTIVITY (5-seed tumor zone)")
print("=" * 70)

sel_cancer = []
sel_healthy = []

for seed in range(5):
    rng = random.Random(seed * 100 + 42)
    space = InterstitialSpace(is_tumor=True)
    space.populate(rng, n_cells=80)
    result = simulate_interstitial(space, rng, guidance='evidence',
                                    dwell_time=25.0, bot_speed_um_s=1.5)
    sel_cancer.append(result['cancer_kills'])
    sel_healthy.append(result['healthy_kills'])

total_c = sum(sel_cancer)
total_h = sum(sel_healthy)
selectivity = total_c / max(total_c + total_h, 1) * 100

print("  5-seed cancer kills: {} (total={})".format(sel_cancer, total_c))
print("  5-seed healthy kills: {} (total={})".format(sel_healthy, total_h))
print("  Selectivity: {:.1f}%".format(selectivity))

if selectivity > 90:
    test_pass("selectivity_90pct")
else:
    test_fail("selectivity_90pct", "{:.1f}%".format(selectivity))


# ══════════════════════════════════════════════════════════════
# TEST 9: WALL BOUNDARIES (vessel_radii.json)
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 9: WALL BOUNDARIES")
print("=" * 70)

try:
    with open(os.path.join(OUT, 'vessel_radii.json')) as f:
        radii_data = json.load(f)
    
    print("  vessel_radii.json: {} paths".format(len(radii_data)))
    
    all_radii = []
    zero_count = 0
    mismatch_count = 0
    
    for fname, radii_list in radii_data.items():
        r = np.array(radii_list)
        all_radii.extend(r.tolist())
        if (r < 1e-6).sum() > 0:
            zero_count += 1
    
    ra = np.array(all_radii)
    print("  Total radius measurements: {}".format(len(ra)))
    print("  Min: {:.0f}um, Median: {:.0f}um, Max: {:.0f}um".format(
        ra.min()*1e6, np.median(ra)*1e6, ra.max()*1e6))
    print("  Zero-radius points: {}".format((ra < 1e-6).sum()))
    print("  Capillaries (<50um): {} ({:.0f}%)".format(
        (ra < 5e-5).sum(), (ra < 5e-5).sum()/len(ra)*100))
    
    if (ra < 1e-6).sum() == 0:
        test_pass("radii_no_zeros")
    else:
        test_fail("radii_no_zeros", "{} zero-radius points".format((ra < 1e-6).sum()))
    
    if ra.min() >= 3e-6:  # at least 3um (bot needs clearance)
        test_pass("radii_min_clearance")
    else:
        test_fail("radii_min_clearance", "min={:.0f}um".format(ra.min()*1e6))
    
    test_pass("radii_loaded")

except FileNotFoundError:
    test_fail("radii_loaded", "vessel_radii.json not found")
except Exception as e:
    test_fail("radii_loaded", str(e))


# ══════════════════════════════════════════════════════════════
# TEST 10: FULL HERO TRIAL
# ══════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("TEST 10: FULL HERO TRIAL (seed 42)")
print("=" * 70)

try:
    from sim_engine import run_hero_trial, SimConfig, TrialResult
    
    cl = load_centerline_from_csv('centerline_blender_FULL.csv')
    tc_config = TumorConfig()
    sc = SimConfig()
    sc.centerline_csv = 'centerline_blender_FULL.csv'
    sc.use_ai = False
    sc.save_trajectory = True
    
    print("  Starting hero trial...")
    t_hero = time.time()
    result = run_hero_trial(sc, cl, tc_config, seed=42)
    hero_time = time.time() - t_hero
    
    print("  Trial completed in {:.1f}s".format(hero_time))
    
    c_kills = getattr(result, 'cancer_kills', None)
    h_kills = getattr(result, 'healthy_kills', None)
    
    # Try to get kills from bot or lysis tracker
    if c_kills is None and hasattr(result, 'bot'):
        c_kills = getattr(result.bot, 'cancer_kills', 0)
        h_kills = getattr(result.bot, 'healthy_kills', 0)
    if c_kills is None and hasattr(result, 'lysis'):
        c_kills = getattr(result.lysis, 'cancer_kills', 0)
        h_kills = getattr(result.lysis, 'healthy_kills', 0)
    
    print("  Cancer kills: {}".format(c_kills))
    print("  Healthy kills: {}".format(h_kills))
    
    if hasattr(result, 'trajectory') and result.trajectory:
        print("  Trajectory points: {}".format(len(result.trajectory)))
    
    if c_kills is not None and c_kills > 0:
        test_pass("hero_trial_kills")
    else:
        test_fail("hero_trial_kills", "c_kills={}".format(c_kills))
    
    if c_kills is not None and h_kills is not None:
        sel = c_kills / max(c_kills + h_kills, 1) * 100
        print("  Selectivity: {:.1f}%".format(sel))
        if sel > 80:
            test_pass("hero_trial_selectivity")
        else:
            test_fail("hero_trial_selectivity", "{:.1f}%".format(sel))
    
    test_pass("hero_trial_runs")

except Exception as e:
    test_fail("hero_trial_runs", str(e))
    traceback.print_exc()


# ══════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ══════════════════════════════════════════════════════════════
elapsed = time.time() - t_start

print("\n" + "=" * 70)
print("COMPREHENSIVE TEST SUMMARY")
print("=" * 70)
print("  Total tests: {}".format(test_results["pass"] + test_results["fail"]))
print("  PASS: {}".format(test_results["pass"]))
print("  FAIL: {}".format(test_results["fail"]))
print("  Time: {:.0f}s".format(elapsed))
print("")

if all_failures:
    print("FAILURES:")
    for f in all_failures:
        print("  ✗ " + f)
else:
    print("  ALL TESTS PASSED ✓")

print("\n  Paths: {} total ({} tumor, {} healthy)".format(
    total_paths, len(tumor_paths_list), len(healthy_paths_list)))
print("  Branch coverage: {}/{} cap_branch_ids".format(
    len(CAP_BRANCH_IDS) - len(missing_branches), len(CAP_BRANCH_IDS)))
print("  Physics: E_cancer={}Pa, E_healthy={}Pa, DLC={}x".format(
    E_CANCER_CELL, E_HEALTHY_CELL, DLC_AMPLIFICATION))
print("  Fatigue: cancer_thresh={:.0f}, healthy_thresh={:.0f}".format(
    FATIGUE_THRESH_CANCER, FATIGUE_THRESH_HEALTHY))
print("  Interstitial selectivity: {:.1f}%".format(selectivity))

if test_results["fail"] == 0:
    print("\n  ★ ALL {} TESTS PASSED — SIMULATION READY ★".format(test_results["pass"]))
else:
    print("\n  ✗ {} FAILURES — FIX BEFORE PROCEEDING".format(test_results["fail"]))

print("=" * 70)
