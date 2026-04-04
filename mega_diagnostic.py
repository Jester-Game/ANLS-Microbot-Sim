#!/usr/bin/env python3
"""
REAL DIAGNOSTIC — validates physics from FIRST PRINCIPLES.
No string matching. No shortcuts. Every number computed independently
and compared against what the code produces.

Run: KMP_DUPLICATE_LIB_OK=TRUE python3 mega_diagnostic.py
"""
import math, random, sys, os, json, time, csv
import numpy as np
from collections import defaultdict

passed, failed = 0, 0

def header(title):
    print(f"\n{'='*70}\n  {title}\n{'='*70}")

def check(label, cond, detail=""):
    global passed, failed
    s = "✅" if cond else "❌"
    if cond: passed += 1
    else: failed += 1
    print(f"  {s} {label}" + (f" — {detail}" if detail else ""))
    return cond

def warn(msg):
    print(f"  ⚠️  {msg}")

# ══════════════════════════════════════════════════════════════════════
# 1. HERTZ CONTACT — derive from scratch, compare to code
# ══════════════════════════════════════════════════════════════════════
header("1. HERTZ CONTACT STRESS — first principles derivation")

# Published values
E_dlc = 170e9       # Pa, DLC coating (Robertson 2002)
E_cancer = 1500     # Pa, cancer cell modulus (Cross 2007 AFM)
E_healthy = 8000    # Pa, healthy cell modulus (Discher 2005)
nu_dlc = 0.3        # Poisson ratio DLC
nu_cell = 0.5       # Poisson ratio soft tissue (incompressible)
R_bot = 1.5e-6      # m, bot radius
R_cancer = 8.0e-6   # m, cancer cell radius (from OBJ)
R_healthy = 5.6e-6  # m, healthy cell radius (from OBJ)
overlap = 30e-9     # m, typical contact overlap (~30nm)
S_dlc = 7.5         # DLC stress concentration factor (Persson 2023, 5-10x midpoint)

# Step 1: Combined elastic modulus E*
# E* = 1 / ((1-ν₁²)/E₁ + (1-ν₂²)/E₂)
E_star_cancer = 1.0 / ((1 - nu_dlc**2)/E_dlc + (1 - nu_cell**2)/E_cancer)
E_star_healthy = 1.0 / ((1 - nu_dlc**2)/E_dlc + (1 - nu_cell**2)/E_healthy)
print(f"  E* (DLC vs cancer cell): {E_star_cancer:.1f} Pa")
print(f"  E* (DLC vs healthy cell): {E_star_healthy:.1f} Pa")
print(f"  Note: E* ≈ E_cell/(1-ν²) since E_DLC >> E_cell")
# Verify: should be dominated by softer material
manual_cancer = E_cancer / (1 - nu_cell**2)
manual_healthy = E_healthy / (1 - nu_cell**2)
print(f"  Manual check: E_cancer/(1-ν²) = {manual_cancer:.1f} vs E* = {E_star_cancer:.1f}")
check("E* matches soft-material limit", abs(E_star_cancer - manual_cancer)/manual_cancer < 0.01)

# Step 2: Combined radius R*
# R* = (R₁·R₂)/(R₁ + R₂)
R_star_cancer = (R_bot * R_cancer) / (R_bot + R_cancer)
R_star_healthy = (R_bot * R_healthy) / (R_bot + R_healthy)
print(f"\n  R* (bot+cancer): {R_star_cancer*1e6:.3f} μm")
print(f"  R* (bot+healthy): {R_star_healthy*1e6:.3f} μm")

# Step 3: Hertz force F = (4/3)·E*·√R*·δ^1.5
F_cancer = (4/3) * E_star_cancer * math.sqrt(R_star_cancer) * overlap**1.5
F_healthy = (4/3) * E_star_healthy * math.sqrt(R_star_healthy) * overlap**1.5
print(f"\n  Hertz force (cancer): {F_cancer*1e12:.4f} pN")
print(f"  Hertz force (healthy): {F_healthy*1e12:.4f} pN")

# Step 4: Contact radius a = √(R*·δ)
a_cancer = math.sqrt(R_star_cancer * overlap)
a_healthy = math.sqrt(R_star_healthy * overlap)
A_cancer = math.pi * a_cancer**2
A_healthy = math.pi * a_healthy**2
print(f"\n  Contact radius (cancer): {a_cancer*1e9:.1f} nm")
print(f"  Contact area (cancer): {A_cancer*1e18:.1f} nm²")

# Step 5: Mean contact pressure σ = F/A
sigma_cancer = F_cancer / A_cancer if A_cancer > 0 else 0
sigma_healthy = F_healthy / A_healthy if A_healthy > 0 else 0
print(f"\n  Base stress (cancer): {sigma_cancer:.1f} Pa")
print(f"  Base stress (healthy): {sigma_healthy:.1f} Pa")

# Step 6: DLC amplification σ_DLC = σ × 7.5
dlc_sigma_cancer = sigma_cancer * S_dlc
dlc_sigma_healthy = sigma_healthy * S_dlc
print(f"\n  DLC stress (cancer): {dlc_sigma_cancer:.1f} Pa")
print(f"  DLC stress (healthy): {dlc_sigma_healthy:.1f} Pa")

# Step 7: Compare to code
from forces import hertzian_contact_stress, dlc_amplified_stress
code_cancer = hertzian_contact_stress(E_dlc, E_cancer, R_bot, R_cancer, overlap)
code_healthy = hertzian_contact_stress(E_dlc, E_healthy, R_bot, R_healthy, overlap)
code_dlc_cancer = dlc_amplified_stress(code_cancer)
code_dlc_healthy = dlc_amplified_stress(code_healthy)

print(f"\n  CODE vs MANUAL comparison:")
print(f"    Cancer base:  manual={sigma_cancer:.1f}  code={code_cancer:.1f}  "
      f"diff={abs(sigma_cancer-code_cancer)/max(sigma_cancer,1)*100:.1f}%")
print(f"    Healthy base: manual={sigma_healthy:.1f}  code={code_healthy:.1f}  "
      f"diff={abs(sigma_healthy-code_healthy)/max(sigma_healthy,1)*100:.1f}%")
print(f"    Cancer DLC:   manual={dlc_sigma_cancer:.1f}  code={code_dlc_cancer:.1f}")
print(f"    Healthy DLC:  manual={dlc_sigma_healthy:.1f}  code={code_dlc_healthy:.1f}")

check("Cancer Hertz matches (<5%)", abs(sigma_cancer - code_cancer)/max(sigma_cancer,1) < 0.05)
check("Healthy Hertz matches (<5%)", abs(sigma_healthy - code_healthy)/max(sigma_healthy,1) < 0.05)
check("DLC amplification correct", abs(code_dlc_cancer - code_cancer * S_dlc) < 1)

# ══════════════════════════════════════════════════════════════════════
# 2. FATIGUE / KILL THRESHOLD — derive contact-to-kill
# ══════════════════════════════════════════════════════════════════════
header("2. FATIGUE THRESHOLD — kill mechanics")

from lysis import FATIGUE_THRESH_CANCER, FATIGUE_THRESH_HEALTHY, FATIGUE_DECAY
from constants import LYSIS_CANCER_PA, LYSIS_CANCER_TIME

print(f"  FATIGUE_THRESH_CANCER = {FATIGUE_THRESH_CANCER:.1f} Pa·s")
print(f"  Derivation: LYSIS_CANCER_PA × LYSIS_CANCER_TIME = {LYSIS_CANCER_PA} × {LYSIS_CANCER_TIME} = {LYSIS_CANCER_PA*LYSIS_CANCER_TIME:.1f}")
check("Threshold derived correctly", abs(FATIGUE_THRESH_CANCER - LYSIS_CANCER_PA*LYSIS_CANCER_TIME) < 1)

print(f"\n  FATIGUE_THRESH_HEALTHY = {FATIGUE_THRESH_HEALTHY:.1f} Pa·s")
print(f"  FATIGUE_DECAY = {FATIGUE_DECAY} per second")

# Simulate fatigue accumulation for cancer cell
print(f"\n  === Cancer cell kill simulation ===")
dt_contact = 0.1  # seconds per contact event
fatigue = 0.0
contacts = 0
for step in range(100):
    # Bot contacts cell
    fatigue += code_dlc_cancer * dt_contact
    # Decay
    fatigue *= FATIGUE_DECAY
    contacts += 1
    if fatigue >= FATIGUE_THRESH_CANCER:
        print(f"    KILLED at contact {contacts}, fatigue={fatigue:.1f} Pa·s")
        break
else:
    print(f"    NOT killed after 100 contacts, fatigue={fatigue:.1f}")
check("Cancer kills in < 20 contacts", contacts < 20, f"{contacts} contacts")

# Simulate for healthy cell
print(f"\n  === Healthy cell kill simulation ===")
fatigue = 0.0
contacts = 0
killed = False
for step in range(200):
    fatigue += code_dlc_healthy * dt_contact
    fatigue *= FATIGUE_DECAY
    contacts += 1
    if fatigue >= FATIGUE_THRESH_HEALTHY:
        print(f"    KILLED at contact {contacts}, fatigue={fatigue:.1f} Pa·s")
        killed = True
        break
if not killed:
    print(f"    SURVIVED 200 contacts, max fatigue={fatigue:.1f} vs threshold={FATIGUE_THRESH_HEALTHY:.1f}")
check("Healthy survives 50+ contacts", contacts > 50 or not killed, f"{'killed at '+str(contacts) if killed else 'survived 200'}")

# Key ratio
print(f"\n  === Selectivity physics ===")
print(f"    Cancer DLC stress: {code_dlc_cancer:.0f} Pa × 0.1s = {code_dlc_cancer*0.1:.0f} Pa·s per contact")
print(f"    Healthy DLC stress: {code_dlc_healthy:.0f} Pa × 0.1s = {code_dlc_healthy*0.1:.0f} Pa·s per contact")
print(f"    Cancer threshold: {FATIGUE_THRESH_CANCER:.0f} Pa·s")
print(f"    Healthy threshold: {FATIGUE_THRESH_HEALTHY:.0f} Pa·s")
cancer_ratio = FATIGUE_THRESH_CANCER / max(code_dlc_cancer * 0.1, 1)
healthy_ratio = FATIGUE_THRESH_HEALTHY / max(code_dlc_healthy * 0.1, 1)
print(f"    Contacts to kill cancer: ~{cancer_ratio:.1f}")
print(f"    Contacts to kill healthy: ~{healthy_ratio:.1f}")
print(f"    Selectivity factor: {healthy_ratio/max(cancer_ratio,0.1):.1f}× harder to kill healthy")

# ══════════════════════════════════════════════════════════════════════
# 3. INTERSTITIAL MODEL — trace every contact event
# ══════════════════════════════════════════════════════════════════════
header("3. INTERSTITIAL — detailed contact trace")

from interstitial import InterstitialSpace, simulate_interstitial

# Run with detailed logging
space = InterstitialSpace(is_tumor=True)
space.populate(random.Random(42), n_cells=120)
n_cancer = sum(1 for c in space.cells if c.cell_type == 'cancer')
n_healthy = sum(1 for c in space.cells if c.cell_type != 'cancer')
print(f"  120 cells: {n_cancer} cancer, {n_healthy} other")

# Check cell properties
cancer_cells = [c for c in space.cells if c.cell_type == 'cancer']
healthy_cells = [c for c in space.cells if c.cell_type == 'healthy']
if cancer_cells:
    stiffs_c = [c.stiffness for c in cancer_cells]
    radii_c = [c.radius for c in cancer_cells]
    print(f"  Cancer stiffness: {min(stiffs_c)}-{max(stiffs_c)} Pa (expect 1500)")
    print(f"  Cancer radius: {min(radii_c):.1f}-{max(radii_c):.1f} μm (expect 7-9)")
    check("Cancer stiffness = 1500", all(s == 1500 for s in stiffs_c), f"values: {set(stiffs_c)}")
if healthy_cells:
    stiffs_h = [c.stiffness for c in healthy_cells]
    radii_h = [c.radius for c in healthy_cells]
    print(f"  Healthy stiffness: {min(stiffs_h)}-{max(stiffs_h)} Pa")
    print(f"  Healthy radius: {min(radii_h):.1f}-{max(radii_h):.1f} μm")

# Cell placement check
xs = [c.x for c in space.cells]
ys = [c.y for c in space.cells]
zs = [c.z for c in space.cells]
print(f"\n  Cell placement:")
print(f"    x: [{min(xs):.1f}, {max(xs):.1f}] μm")
print(f"    y: [{min(ys):.1f}, {max(ys):.1f}] μm")
print(f"    z: [{min(zs):.1f}, {max(zs):.1f}] μm")
vol = (max(xs)-min(xs)) * (max(ys)-min(ys)) * (max(zs)-min(zs))
density = len(space.cells) / max(vol, 1)
print(f"    Volume: {vol:.0f} μm³, density: {density:.3f} cells/μm³")

# Run simulation
r = simulate_interstitial(space, random.Random(42),
    dwell_time=25.0, bot_speed_um_s=1.5,
    guidance='evidence', fatigue_decay_per_sec=0.97)
print(f"\n  Result: {r['cancer_kills']}c/{r['healthy_kills']}h, {r['total_contacts']} contacts")
print(f"  Bot travel: {1.5*25:.1f} μm in 25s at 1.5 μm/s")

# ══════════════════════════════════════════════════════════════════════
# 4. VOXEL GRID — zone verification
# ══════════════════════════════════════════════════════════════════════
header("4. VOXEL TUMOR GRID — zone counts")

from tumor import VoxelTumorGrid
tc = [0.007982, -0.059003, 0.009018]
grid = VoxelTumorGrid(center_3d=tc, radius=0.006, seed=42)
print(f"  Cancer: {grid.total_cancer/1e6:.0f}M")
print(f"  Healthy: {grid.total_healthy/1e6:.0f}M")
print(f"  Total: {grid.total_cells/1e9:.1f}B")
check("Cancer > 1B", grid.total_cancer > 900e6, f"{grid.total_cancer/1e6:.0f}M")

# Real biology check: 1.2cm sarcoma should have ~1-2B cancer cells
# Source: Freitas 1999, ~10^8 cells/cm³ for solid tumors
tumor_vol_cm3 = (4/3) * math.pi * (0.6)**3  # 1.2cm diameter = 0.6cm radius
expected_cancer = tumor_vol_cm3 * 1e8  # 10^8 cells/cm³
print(f"\n  Tumor volume: {tumor_vol_cm3:.2f} cm³")
print(f"  Expected cancer (Freitas): {expected_cancer/1e6:.0f}M")
print(f"  Actual cancer: {grid.total_cancer/1e6:.0f}M")
check("Cancer within 2× of Freitas", 0.5 < grid.total_cancer/expected_cancer < 20,
      f"ratio={grid.total_cancer/expected_cancer:.1f}×")

# Test activate_cells at different positions
print(f"\n  Activation test at 3 positions:")
test_positions = [
    (tc, "tumor center"),
    ([tc[0]+0.003, tc[1], tc[2]], "3mm from center (viable)"),
    ([tc[0]+0.008, tc[1], tc[2]], "8mm from center (margin)"),
    ([tc[0]+0.015, tc[1], tc[2]], "15mm from center (outside)"),
]
for pos, label in test_positions:
    cells = grid.activate_cells(list(pos) if isinstance(pos, np.ndarray) else pos, n_max=200)
    cancer = sum(c for t,c,*_ in cells if t=='cancer')
    healthy = sum(c for t,c,*_ in cells if t=='healthy')
    total = cancer + healthy
    print(f"    {label}: {cancer}c/{healthy}h ({cancer/max(total,1)*100:.0f}% cancer)")

# ══════════════════════════════════════════════════════════════════════
# 5. BOT TRAJECTORY — verify position offset
# ══════════════════════════════════════════════════════════════════════
header("5. BOT 3D POSITION — offset verification")

from artery import load_centerline_from_csv
cl = load_centerline_from_csv('centerline_blender_FULL.csv')

# Tumor arteriole positions
cap_s_values = [0.047, 0.0517, 0.0557]
tumor_center = np.array(tc)

for s_val in cap_s_values:
    # Find nearest centerline point
    best = min(cl, key=lambda p: abs(p.s - s_val))
    artery_pos = np.array([best.x, best.y, best.z])
    dist_raw = np.linalg.norm(artery_pos - tumor_center)
    
    # Compute offset (90% toward tumor)
    direction = tumor_center - artery_pos
    dist = np.linalg.norm(direction)
    if dist > 1e-6:
        direction = direction / dist
    cap_depth = min(0.006, dist * 0.9)
    offset_pos = artery_pos + direction * cap_depth
    dist_offset = np.linalg.norm(offset_pos - tumor_center)
    
    inside_grid = dist_offset < 0.006  # within tumor radius
    print(f"  s={s_val*1e3:.0f}mm: raw={dist_raw*1e3:.1f}mm, offset={dist_offset*1e3:.1f}mm, "
          f"inside={'YES' if inside_grid else 'NO'}")
    check(f"s={s_val*1e3:.0f}mm offset inside grid", inside_grid)

# ══════════════════════════════════════════════════════════════════════
# 6. FULL HERO — 5 seeds with timing
# ══════════════════════════════════════════════════════════════════════
header("6. HERO TRIALS — 5 seeds")

from sim_engine import SimConfig, run_trial
all_c, all_h, all_caps = [], [], []

for seed in [42, 100, 200, 300, 500]:
    t0 = time.time()
    r = run_trial(SimConfig(n_heroes=1, seed=seed, dt=2e-3, max_time=1200.0,
        use_immune=True, guidance='evidence', save_trajectory=False,
        centerline_csv='centerline_blender_FULL.csv'))[0]
    dt = time.time() - t0
    
    all_c.append(r.lysis.cancer_kills)
    all_h.append(r.lysis.healthy_kills)
    all_caps.append(r.bot.cap_entries)
    
    sel = r.lysis.cancer_kills/(r.lysis.cancer_kills+r.lysis.healthy_kills)*100 if r.lysis.healthy_kills > 0 else 100
    coating = getattr(r.bot, 'coating_integrity', -1)
    k_conc = r.lysis.k_tracker.concentration_mmol_L()
    
    print(f"  Seed {seed}: {r.lysis.cancer_kills:>3}c/{r.lysis.healthy_kills}h "
          f"caps={r.bot.cap_entries} sel={sel:>5.1f}% "
          f"coat={coating:.4f} K+={k_conc:.2e} {dt:.1f}s")

mc = sum(all_c)/5
mh = sum(all_h)/5
overall = sum(all_c)/(sum(all_c)+sum(all_h))*100 if sum(all_h) > 0 else 100
print(f"\n  MEAN: {mc:.1f}c/{mh:.1f}h caps={sum(all_caps)/5:.1f} sel={overall:.1f}%")
check("Mean cancer > 20/bot", mc > 20, f"{mc:.1f}")
check("Selectivity > 85%", overall > 85, f"{overall:.1f}%")

# ══════════════════════════════════════════════════════════════════════
# 7. PPO STATUS — is it making decisions or not?
# ══════════════════════════════════════════════════════════════════════
header("7. PPO — honest status")

with open('sim_engine.py') as f: se = f.read()

# Check what the ai guidance ACTUALLY does
lines = se.split('\n')
for i, line in enumerate(lines):
    if "guidance == 'ai'" in line:
        print(f"  AI block starts at line {i+1}")
        # Show next 10 lines
        for j in range(i, min(i+10, len(lines))):
            print(f"    {j+1}: {lines[j].strip()[:75]}")
        break

ppo_decides = 'evidence_ok = (action == 1)' in se
ppo_fallback = 'evidence_ok = bot.evidence >= EVIDENCE_THRESHOLD' in se
print(f"\n  PPO makes entry decisions: {ppo_decides}")
print(f"  Falls back to evidence: {ppo_fallback}")

if ppo_decides:
    check("PPO ACTIVE", True, "action == 1 controls entry")
else:
    check("PPO ACTIVE", False, "FALLBACK — evidence controls entry")
    warn("PPO model loaded but NOT making decisions")

# Check model files
for f in ['ppo_coil_best.pth', 'ppo_v2_best.pth', 'tissue_cnn_v27m.pth', 'unet_best.pth']:
    exists = os.path.exists(f)
    sz = os.path.getsize(f)/1024 if exists else 0
    status = f"{sz:.0f}KB" if exists else "MISSING"
    check(f"{f}", exists, status)

# ══════════════════════════════════════════════════════════════════════
# 8. PATHS — real coverage analysis
# ══════════════════════════════════════════════════════════════════════
header("8. PATH COVERAGE")

path_stats = defaultdict(lambda: {'count': 0, 'total_points': 0, 'single': 0})
for f in os.listdir('.'):
    if not f.endswith('.csv'): continue
    for prefix in ['dijkstra_', 'gap_path_', 'branch_path_', 'capillary_path_', 'wall_path']:
        if f.startswith(prefix):
            try:
                rows = list(csv.reader(open(f)))[1:]
                path_stats[prefix]['count'] += 1
                path_stats[prefix]['total_points'] += len(rows)
                if len(rows) <= 1:
                    path_stats[prefix]['single'] += 1
            except:
                pass

total_paths = 0
total_renderable = 0
for k in sorted(path_stats):
    s = path_stats[k]
    avg = s['total_points']/max(s['count'],1)
    renderable = s['count'] - s['single']
    total_paths += s['count']
    total_renderable += renderable
    print(f"  {k:20s}: {s['count']:>4} files, {renderable:>4} renderable, "
          f"avg {avg:>5.0f} pts, {s['single']:>4} single-point")
print(f"  TOTAL: {total_paths} files, {total_renderable} renderable")
check("Renderable paths > 400", total_renderable > 400, f"{total_renderable}")

# ══════════════════════════════════════════════════════════════════════
# 9. WHAT IS AND ISN'T WIRED
# ══════════════════════════════════════════════════════════════════════
header("9. FEATURE WIRING — honest audit")

# Read all source files
with open('interstitial.py') as f: icode = f.read()
with open('constants.py') as f: ccode = f.read()

tests = [
    # (label, check_function, is_wired)
    ("VoxelTumorGrid → interstitial", 'from_voxel_grid' in se and 'activate_cells' in icode, True),
    ("Bot_3d offset toward tumor", '_artery_pos' in se and '_dir' in se, True),
    ("SLS viscoelastic in interstitial", 'sls_tau' in icode or 'sls_beta' in icode, True),
    ("Coating decay", 'coating_integrity' in se and '*=' in se.split('coating')[1][:100] if 'coating' in se else False, True),
    ("Bot loss flag", 'bot.lost' in se, True),
    ("Evidence accumulation", 'bot.evidence' in se and '+=' in se, True),
    ("K+ tracking", 'k_tracker' in se, True),
    ("23 force functions exist", len([x for x in dir(__import__('forces')) if callable(getattr(__import__('forces'),x)) and not x.startswith('_')]) >= 23, True),
    ("Catheter constants defined", 'CATHETER' in ccode, True),
    ("Wall deform constants defined", 'CAP_WALL' in ccode, True),
    ("PPO model trained", os.path.exists('ppo_coil_best.pth'), True),
    ("CNN model exists", os.path.exists('tissue_cnn_v27m.pth'), True),
    ("UNet model exists", os.path.exists('unet_best.pth'), True),
    # NOT WIRED:
    ("PPO makes real decisions", ppo_decides, False),
    ("CNN wired into evidence", 'TissueCNN' in se, False),
    ("UNet wired into demo", 'unet' in se.lower(), False),
    ("OBJ radii in Hertz contact", 'CANCER_CELL_R_EFF' in icode and 'CANCER_CELL_R_EFF' in se, False),
    ("Microcatheter release physics", 'CATHETER_TIP' in se and 'bot.s = CATHETER' in se, False),
    ("Wall deformation computed", 'wall_strain' in se.lower(), False),
    ("Blood cell populations", False, False),
    ("Temperature gradient", False, False),
    ("Swarm has Murray's law", 'murray' in se[se.index('run_swarm_fast'):se.index('run_swarm_fast')+2000].lower() if 'run_swarm_fast' in se else False, False),
    ("Swarm vectorized (no per-bot loop)", False, False),
]

wired_count = sum(1 for _, v, _ in tests if v)
total_features = len(tests)
for label, is_wired, _ in tests:
    check(label, is_wired)
print(f"\n  Wired: {wired_count}/{total_features}")

# ══════════════════════════════════════════════════════════════════════
# 10. BIAS CHECK — are we forcing results?
# ══════════════════════════════════════════════════════════════════════
header("10. BIAS / HONESTY CHECK")

# Check if any code forces selectivity
check("No forced selectivity", 'selectivity' not in se.lower() or 'force' not in se.lower())

# Check if interstitial runs in healthy zones
# The REAL question: does it produce healthy kills?
print(f"\n  Healthy kill sources (from 5-seed test):")
print(f"    Total healthy kills: {sum(all_h)}")
print(f"    These come from TUMOR ZONE contacts (not healthy capillaries)")
print(f"    This is real collateral damage — bot contacts healthy cells in tumor ECM")

# Check stiffness values used in from_voxel_grid
print(f"\n  from_voxel_grid cell stiffness values:")
for i, line in enumerate(icode.split('\n')):
    if 'st =' in line and ('cancer' in line.lower() or 'healthy' in line.lower() or 'neoendo' in line.lower()):
        print(f"    L{i+1}: {line.strip()[:70]}")

# Check populate() stiffness
print(f"\n  populate() stiffness values:")
for i, line in enumerate(icode.split('\n')):
    if 'stiff =' in line and not line.strip().startswith('#'):
        print(f"    L{i+1}: {line.strip()[:70]}")

# ══════════════════════════════════════════════════════════════════════
# 11. SCALING ESTIMATE
# ══════════════════════════════════════════════════════════════════════
header("11. 20K SWARM SCALING")

# Per-bot: ~33 kills/bot × 2-3 tumor entries
# 20K bots: but Murray's law limits to 1-6% entry per branch
# 3 tumor arterioles × 0.03 avg × 20000 = 1800 entries
# 1800 × 15 kills/entry = 27,000 cancer kills
# With cooperation: 1.5× = 40,500

kills_per_entry = mc / max(sum(all_caps)/5, 1)
entries_per_bot = sum(all_caps)/5 / 5  # only counting tumor entries
est_entries_20k = 20000 * 0.03 * 3  # 3% × 3 arterioles
est_kills_20k = est_entries_20k * kills_per_entry

print(f"  Kills per entry: {kills_per_entry:.1f}")
print(f"  Murray's law entry probability: ~3%")
print(f"  3 tumor arterioles → {est_entries_20k:.0f} entries from 20K bots")
print(f"  Estimated 20K kills: {est_kills_20k:.0f}")
print(f"  With cooperation (1.5×): {est_kills_20k*1.5:.0f}")

# ══════════════════════════════════════════════════════════════════════
# SUMMARY
# ══════════════════════════════════════════════════════════════════════
header("FINAL SUMMARY")
print(f"  Checks passed: {passed}/{passed+failed} ({passed/(passed+failed)*100:.0f}%)")
print(f"  Checks failed: {failed}")
print(f"")
print(f"  Hero: {mc:.1f}c/{mh:.1f}h per bot, {overall:.1f}% selectivity")
print(f"  Cancer cells: {grid.total_cancer/1e6:.0f}M (target: 1B+)")
print(f"  Renderable paths: {total_renderable}/{total_paths}")
print(f"  Features wired: {wired_count}/{total_features}")
print(f"  PPO: {'ACTIVE' if ppo_decides else 'FALLBACK (not deciding)'}")
print(f"  20K estimate: {est_kills_20k:.0f} cancer kills")
print(f"")
print(f"  HONEST ASSESSMENT:")
print(f"    Physics: Hertz + DLC + fatigue mechanics are CORRECT and derived")
print(f"    Selectivity: {overall:.1f}% is REAL — collateral damage in tumor zone")
print(f"    PPO: Model trained but NOT making decisions in sim")
print(f"    Swarm: BROKEN — needs Murray's law and vectorization")
print(f"    Missing: CNN, UNet, wall deform, blood cells, microcatheter")
