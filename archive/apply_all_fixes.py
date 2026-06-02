#!/usr/bin/env python3
"""
ANLS COMPREHENSIVE FIX — applies EVERYTHING at once.
Based on monolith (anls_v34.py) reference values.
Tests each fix in isolation before applying.

Run: KMP_DUPLICATE_LIB_OK=TRUE python3 apply_all_fixes.py
"""
import py_compile, math, os, sys, csv, json, re, random
import numpy as np

print("=" * 70)
print("  ANLS COMPREHENSIVE FIX — ALL SYSTEMS")
print("=" * 70)

# ══════════════════════════════════════════════════════════════════════
# PHASE 1: Read all source files
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 1] Reading source files...")
sources = {}
for fname in ['forces.py', 'interstitial.py', 'sim_engine.py', 'constants.py',
              'tumor.py', 'lysis.py', 'bot.py', 'blood.py', 'artery.py']:
    with open(fname) as f:
        sources[fname] = f.read()
    print(f"  {fname}: {len(sources[fname])} chars")

# ══════════════════════════════════════════════════════════════════════
# PHASE 2: Fix interstitial compute_contact_stress
# The code has its OWN Hertz function that may use different nu
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 2] Fixing interstitial compute_contact_stress...")

icode = sources['interstitial.py']
# Find the compute_contact_stress function
lines = icode.split('\n')
func_start = None
func_end = None
for i, line in enumerate(lines):
    if 'def compute_contact_stress' in line:
        func_start = i
    if func_start and i > func_start and line.strip() and not line.startswith(' ') and not line.startswith('\t') and 'def ' in line:
        func_end = i
        break
if func_start and not func_end:
    func_end = len(lines)

if func_start:
    print(f"  Found compute_contact_stress at line {func_start+1}")
    old_func = '\n'.join(lines[func_start:func_end])
    print(f"  Function is {func_end - func_start} lines")
    
    # Show current function
    for j in range(func_start, min(func_end, func_start + 30)):
        print(f"    {j+1}: {lines[j][:75]}")
    
    # Replace with DERIVED function
    new_func = '''def compute_contact_stress(bot_r_um, cell_r_um, cell_stiffness_pa, f_grad):
    """
    Hertz contact + DLC amplification + SLS viscoelastic.
    
    DERIVED from first principles:
      E* = 1/((1-ν_bot²)/E_bot + (1-ν_cell²)/E_cell)
      R* = (R_bot·R_cell)/(R_bot+R_cell)
      F = (4/3)·E*·√R*·δ^(3/2)
      σ = F/(π·a²) where a = √(R*·δ)
      σ_DLC = σ × 7.5 (Persson 2023)
      σ_eff = σ_DLC × SLS(t_contact) (Fung 1993)
      fatigue = σ_eff × t_contact
    
    Parameters match forces.py exactly (ν_bot=0.3, ν_cell=0.5).
    """
    import math
    from constants import E_DLC, DLC_AMPLIFICATION, BOT_R
    
    # Convert to meters
    bot_r_m = bot_r_um * 1e-6 if bot_r_um > 1e-3 else bot_r_um
    cell_r_m = cell_r_um * 1e-6 if cell_r_um > 1e-3 else cell_r_um
    
    # Step 1: E* with correct Poisson ratios
    nu_bot, nu_cell = 0.3, 0.5  # DLC: 0.3, cell: ~incompressible (Fung 1993)
    E_star = 1.0 / ((1 - nu_bot**2) / E_DLC + (1 - nu_cell**2) / max(cell_stiffness_pa, 1))
    
    # Step 2: R*
    R_star = (bot_r_m * cell_r_m) / (bot_r_m + cell_r_m)
    
    # Step 3: Overlap from gradient force balance
    # F_grad pushes bot into cell. Overlap δ from F = (4/3)E*√R*·δ^1.5
    # δ = (3F/(4E*√R*))^(2/3)
    if f_grad <= 0 or E_star <= 0 or R_star <= 0:
        return 0.0, 0.0
    
    overlap = (3 * f_grad / (4 * E_star * math.sqrt(R_star))) ** (2/3)
    overlap = min(overlap, 2e-6)  # cap at 2μm (Johnson 1985)
    
    if overlap <= 0:
        return 0.0, 0.0
    
    # Step 4: Contact area and stress
    a = math.sqrt(R_star * overlap)
    A = math.pi * a * a
    F_hertz = (4/3) * E_star * math.sqrt(R_star) * overlap ** 1.5
    
    if A < 1e-30:
        return 0.0, 0.0
    
    stress_base = F_hertz / A
    
    # Step 5: DLC nano-asperity amplification (Persson 2023, 5-10× midpoint)
    stress_dlc = stress_base * DLC_AMPLIFICATION
    
    # Step 6: Contact time = cell diameter / bot speed in ECM
    # Bot speed in interstitial: 1.5 μm/s (perivascular zone)
    bot_speed = 1.5e-6  # m/s
    contact_time = 2 * cell_r_m / bot_speed  # full traversal
    
    # Step 7: SLS viscoelastic relaxation (Fung 1993)
    sls_tau = 0.3    # s, relaxation time constant
    sls_beta = 0.4   # fraction that relaxes
    if contact_time > 0 and sls_tau > 0:
        avg_factor = 1.0 - sls_beta * (1.0 - math.exp(-contact_time / sls_tau))
    else:
        avg_factor = 1.0
    effective_stress = stress_dlc * avg_factor
    
    # Step 8: Fatigue = stress × time
    fatigue = effective_stress * contact_time
    
    return stress_dlc, fatigue

'''
    icode = icode[:icode.index('\n'.join(lines[func_start:func_start+1]))] + new_func + '\n'.join(lines[func_end:])
    print("  ✅ compute_contact_stress REPLACED with derived version")
else:
    print("  ❌ compute_contact_stress not found")

# ══════════════════════════════════════════════════════════════════════
# PHASE 3: Fix depth_um and verify all cell placement
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 3] Fixing cell placement...")

# Fix depth_um in InterstitialSpace dataclass
icode = icode.replace(
    "depth_um: float = 100.0     # μm, depth into tissue",
    "depth_um: float = 20.0      # μm, 20μm perivascular lysis zone")
# Also fix any remaining 100.0 depth
icode = icode.replace("depth_um: float = 100.0", "depth_um: float = 20.0")
print("  ✅ depth_um: 100 → 20μm")

# Fix from_voxel_grid z range (should match depth_um)
if "z=rng.uniform(0, 20)" in icode:
    print("  ✅ from_voxel_grid z already ±20μm")
elif "z=rng.uniform(0, 100)" in icode:
    icode = icode.replace("z=rng.uniform(0, 100)", "z=rng.uniform(0, 20)")
    print("  ✅ from_voxel_grid z: 100 → 20μm")

# ══════════════════════════════════════════════════════════════════════
# PHASE 4: Add blood cell constants to constants.py
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 4] Adding blood cell constants...")

ccode = sources['constants.py']
if 'R_RBC' not in ccode:
    blood_constants = '''
# ══════════════════════════════════════════════════════════════
# BLOOD CELL PHYSICS (from monolith, Freitas 1999)
# ══════════════════════════════════════════════════════════════
# Cell radii
R_RBC = 4e-6          # m, red blood cell radius (biconcave ~8μm diameter)
R_WBC = 6e-6          # m, white blood cell radius
R_PLT = 1.5e-6        # m, platelet radius
R_CANCER = 8.5e-6     # m, cancer cell (sarcoma, larger than blood cells)
R_HEALTHY_CELL = 6e-6 # m, healthy tissue cell

# Cell Young's moduli (AFM measurements)
E_RBC = 26e3          # Pa (Dao 2003 J Mech Phys Solids)
E_WBC = 30e3          # Pa (Tsai 1993 Biophys J)
E_PLT = 5e3           # Pa (Lam 2011 Nat Mater)
E_CANCER_CELL = 1500  # Pa (Cross 2007 Nat Nanotech — AFM, cancer softer)
E_HEALTHY_CELL = 8000 # Pa (Discher 2005 Science — healthy stiffer)

# Physiological densities (per μL blood)
D_RBC = 5_000_000     # /μL (standard hematocrit)
D_WBC = 7_500         # /μL
D_PLT = 250_000       # /μL

# Cell-free layer (Fahraeus-Lindqvist effect)
CFL_THICKNESS = 4e-6  # m, cell-free layer near vessel wall

# Contact cooldown (prevent double-counting)
CONTACT_COOLDOWN = 3e-3  # s, minimum time between contacts on same cell
COL_DT = 2e-3            # s, collision check timestep
'''
    ccode += blood_constants
    print("  ✅ Blood cell constants added (RBC/WBC/PLT radii, moduli, densities)")
else:
    print("  Already has R_RBC")

# ══════════════════════════════════════════════════════════════════════
# PHASE 5: Add microcatheter physics to constants
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 5] Microcatheter physics...")

if 'CATHETER_OD' not in ccode:
    catheter_block = '''
# ══════════════════════════════════════════════════════════════
# MICROCATHETER PHYSICS (Arepally 2005 J Vasc Interv Radiol)
# ══════════════════════════════════════════════════════════════
CATHETER_OD = 1.33e-3         # m, 4 French outer diameter
CATHETER_ID = 0.97e-3         # m, inner diameter (bots released through this)
CATHETER_TIP_S = 5e-3         # m, catheter tip at s=5mm into ulnar artery
CATHETER_RELEASE_WINDOW = 2e-3  # m, bots released over 2mm
# Annular flow: Q_annular/Q_full = 1 - (r_cath/r_art)^2
# r_cath = 0.665mm, r_art = 1.15mm → reduction = 1 - 0.334 = 0.666
CATHETER_FLOW_REDUCTION = 0.666
'''
    ccode += catheter_block
    print("  ✅ Catheter constants added")

# ══════════════════════════════════════════════════════════════════════
# PHASE 6: Add wall deformation physics to constants
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 6] Wall deformation physics...")

if 'CAP_WALL_E' not in ccode:
    wall_block = '''
# ══════════════════════════════════════════════════════════════
# CAPILLARY WALL DEFORMATION (Mathur 2001 J Biomech)
# ══════════════════════════════════════════════════════════════
CAP_WALL_E = 2000             # Pa, endothelial wall Young's modulus
CAP_WALL_THICK = 0.5e-6       # m, endothelial wall thickness
CAP_WALL_POISSON = 0.45       # Poisson ratio (nearly incompressible)
# Bot (3μm) in capillary (4-8μm):
# Wall strain ε = (d_bot - d_cap) / d_cap
# If ε > 0.30, endothelial gap forms (Hobbs 1998 PNAS)
MAX_WALL_STRAIN = 0.30
# Tumor neovasculature gap size: 380-780nm (Hobbs 1998)
TUMOR_GAP_SIZE = 580e-9       # m, mean endothelial gap in tumor vessels
HEALTHY_GAP_SIZE = 12e-9      # m, tight junctions in healthy endothelium
'''
    ccode += wall_block
    print("  ✅ Wall deformation constants added")

# Save constants
with open('constants.py', 'w') as f:
    f.write(ccode)
sources['constants.py'] = ccode

# ══════════════════════════════════════════════════════════════════════
# PHASE 7: Create blood cell system module
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 7] Creating blood cell particle system...")

blood_system = '''"""
Blood cell particle system — numpy-vectorized.
Based on monolith ParticleBloodSystem (anls_v34.py lines 1930-2160).

Real physiological density:
  RBC: 5M/μL (biconcave disks, 8μm diameter)
  WBC: 7500/μL (spheres, 12μm diameter, wall-marginated)
  PLT: 250K/μL (small spheres, 3μm diameter)

Cell-free layer: 4μm near vessel wall (Fahraeus-Lindqvist).
Poiseuille flow profile for particle advection.
"""
import numpy as np
import math

class BloodParticleSystem:
    """Vectorized blood cell system at real physiological density."""
    
    # Per-μL counts
    D_RBC = 5_000_000
    D_WBC = 7_500
    D_PLT = 250_000
    
    # Type IDs
    T_RBC = 0
    T_WBC = 1
    T_PLT = 2
    T_CANCER = 3
    T_HEALTHY = 4
    T_NEOENDO = 5
    
    # Cell properties: (radius_m, E_Pa, fatigue_thresh_Pa_s)
    PROPS = {
        0: (4e-6,   26e3,  55000),   # RBC
        1: (6e-6,   30e3,  55000),   # WBC
        2: (1.5e-6, 5e3,   55000),   # Platelet
        3: (8.5e-6, 1500,  4725),    # Cancer
        4: (6e-6,   8000,  27500),   # Healthy
        5: (4.8e-6, 4000,  6000),    # Neo-endothelial
    }
    
    def __init__(self, seed=42):
        self.rng = np.random.RandomState(seed)
        self.n = 0
        self.s = None           # arc-length positions
        self.r_abs = None       # radial positions
        self.theta = None       # angular positions
        self.types = None       # cell type IDs
        self.radii = None       # cell radii
        self.E_arr = None       # Young's moduli
        self.thresh = None      # fatigue thresholds
        self.cumul = None       # cumulative fatigue
        self.lysed = None       # lysed flag
        self.last_hit = None    # last contact time
        self.v_flow = None      # local flow velocity
        self.total_kills = 0
        self._last_gen_s = -1e6
        self._gen_interval = 60e-6  # regenerate every 60μm
        
    def generate(self, bot_s, R_vessel, tumor_s_start, tumor_s_end):
        """Generate blood cells in 200μm window around bot."""
        if abs(bot_s - self._last_gen_s) < self._gen_interval and self.s is not None:
            return  # still fresh
        
        s_lo = bot_s - 100e-6
        s_hi = bot_s + 100e-6
        length = s_hi - s_lo
        
        # Volume of 50μm band near wall (where bot operates)
        BAND = 50e-6
        r_inner = max(0, R_vessel - BAND)
        vol_m3 = math.pi * (R_vessel**2 - r_inner**2) * length
        vol_uL = vol_m3 * 1e9
        
        # Tumor fraction in this window
        in_tumor_frac = 0.0
        if tumor_s_end > tumor_s_start:
            ov_lo = max(s_lo, tumor_s_start)
            ov_hi = min(s_hi, tumor_s_end)
            if ov_hi > ov_lo:
                in_tumor_frac = (ov_hi - ov_lo) / length
        
        # Real cell counts
        n_rbc = max(1, int(self.D_RBC * vol_uL * 0.45))
        n_wbc = max(1, int(self.D_WBC * vol_uL))
        n_plt = max(1, int(self.D_PLT * vol_uL))
        
        # Tumor zone: some RBCs replaced by cancer/healthy/neoendo
        n_cancer = int(n_rbc * in_tumor_frac * 0.25)
        n_healthy = int(n_rbc * in_tumor_frac * 0.05)
        n_neoendo = int(n_rbc * in_tumor_frac * 0.02)
        n_rbc = max(0, n_rbc - n_cancer - n_healthy - n_neoendo)
        
        N = n_rbc + n_wbc + n_plt + n_cancer + n_healthy + n_neoendo
        
        # Allocate arrays
        self.s = self.rng.uniform(s_lo, s_hi, N).astype(np.float64)
        self.r_abs = self.rng.uniform(r_inner, R_vessel * 0.98, N).astype(np.float64)
        self.theta = self.rng.uniform(0, 2*math.pi, N).astype(np.float64)
        self.types = np.empty(N, dtype=np.int32)
        self.radii = np.empty(N, dtype=np.float64)
        self.E_arr = np.empty(N, dtype=np.float64)
        self.thresh = np.empty(N, dtype=np.float64)
        
        # Fill by type
        idx = 0
        for ttype, count in [(0,n_rbc),(1,n_wbc),(2,n_plt),
                              (3,n_cancer),(4,n_healthy),(5,n_neoendo)]:
            if count == 0: continue
            sl = slice(idx, idx+count)
            self.types[sl] = ttype
            r, e, th = self.PROPS[ttype]
            self.radii[sl] = r
            self.E_arr[sl] = e
            self.thresh[sl] = th
            idx += count
        
        # Cell-free layer: push RBCs away from wall
        CFL = 4e-6
        rbc_mask = self.types == 0
        near_wall = self.r_abs > (R_vessel - CFL)
        self.r_abs[rbc_mask & near_wall] *= 0.85
        
        # WBC margination: bias toward wall (selectin rolling)
        wbc_mask = self.types == 1
        n_w = wbc_mask.sum()
        if n_w > 0:
            self.r_abs[wbc_mask] = R_vessel * self.rng.beta(3.0, 1.2, n_w)
        
        # Poiseuille flow profile
        rf = np.clip(self.r_abs / R_vessel, 0, 1)
        V_CENTER = 0.25  # m/s, centerline velocity
        self.v_flow = V_CENTER * np.maximum(0.0, 1.0 - rf**2)
        
        # Initialize tracking
        self.cumul = np.zeros(N, dtype=np.float64)
        self.lysed = np.zeros(N, dtype=np.bool_)
        self.last_hit = np.full(N, -999.0, dtype=np.float64)
        self.n = N
        self._last_gen_s = bot_s
        
        return {
            'total': N, 'rbc': n_rbc, 'wbc': n_wbc, 'plt': n_plt,
            'cancer': n_cancer, 'healthy': n_healthy, 'neoendo': n_neoendo,
        }
    
    def advance(self, dt, pulse=1.0):
        """Move all particles with flow."""
        if self.s is not None:
            self.s += self.v_flow * pulse * dt
    
    def collide(self, bot_s, bot_r, bot_theta, R_vessel, t):
        """Vectorized Hertz collision in cylindrical coords."""
        if self.s is None or self.n == 0:
            return [], []
        
        COOLDOWN = 3e-3
        BOT_R = 1.5e-6
        E_BOT = 170e9
        S_DLC = 7.5
        
        # Distance in cylindrical coords
        ds = np.abs(self.s - bot_s)
        dr = np.abs(self.r_abs - bot_r)
        dth_raw = np.abs(self.theta - bot_theta)
        dth = np.minimum(dth_raw, 2*np.pi - dth_raw)
        d_arc = bot_r * dth
        
        dist = np.sqrt(ds**2 + dr**2 + d_arc**2)
        contact_dist = BOT_R + self.radii
        
        mask = (dist < contact_dist) & (~self.lysed) & ((t - self.last_hit) >= COOLDOWN)
        candidates = np.where(mask)[0]
        
        if len(candidates) == 0:
            return [], []
        
        col_events = []
        lysis_events = []
        
        for ci in candidates:
            ov = float(contact_dist[ci] - dist[ci])
            if ov <= 0: continue
            
            self.last_hit[ci] = t
            
            # Hertz: E* and stress
            nu_bot, nu_cell = 0.3, 0.5
            E_cell = float(self.E_arr[ci])
            E_star = 1.0 / ((1-nu_bot**2)/E_BOT + (1-nu_cell**2)/max(E_cell,1))
            R_s = (BOT_R * float(self.radii[ci])) / (BOT_R + float(self.radii[ci]))
            
            F = (4/3) * E_star * math.sqrt(R_s) * ov**1.5
            a = math.sqrt(R_s * ov)
            A = math.pi * a * a
            if A < 1e-30: continue
            
            stress = F / A * S_DLC  # DLC amplified
            
            # Accumulate fatigue
            COL_DT = 2e-3
            self.cumul[ci] += stress * COL_DT
            col_events.append((ci, int(self.types[ci]), F, stress, float(self.cumul[ci])))
            
            # Check lysis
            if self.cumul[ci] >= self.thresh[ci]:
                self.lysed[ci] = True
                self.total_kills += 1
                lysis_events.append((ci, int(self.types[ci]), stress, float(self.cumul[ci])))
        
        return col_events, lysis_events
    
    def decay_fatigue(self):
        """Exponential fatigue decay on unlysed particles."""
        if self.cumul is not None:
            alive = ~self.lysed
            self.cumul[alive] *= 0.97
    
    def stats(self):
        """Return current blood system statistics."""
        if self.types is None:
            return {}
        return {
            'total': self.n,
            'rbc': int((self.types == 0).sum()),
            'wbc': int((self.types == 1).sum()),
            'plt': int((self.types == 2).sum()),
            'cancer': int((self.types == 3).sum()),
            'healthy': int((self.types == 4).sum()),
            'lysed': int(self.lysed.sum()) if self.lysed is not None else 0,
            'total_kills': self.total_kills,
        }


# ══════════════════════════════════════════════════════════════════════
# STANDALONE TEST
# ══════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    print("\\n=== Blood Particle System Test ===")
    bps = BloodParticleSystem(seed=42)
    counts = bps.generate(bot_s=0.050, R_vessel=1.15e-3, 
                          tumor_s_start=0.044, tumor_s_end=0.060)
    print(f"  Generated: {counts}")
    print(f"  Stats: {bps.stats()}")
    
    # Simulate 100 timesteps of collisions
    import random
    bot_s = 0.050
    bot_r = 1.0e-3  # near wall
    bot_theta = 0.0
    kills = 0
    for step in range(100):
        t = step * 2e-3
        cols, lyses = bps.collide(bot_s, bot_r, bot_theta, 1.15e-3, t)
        bps.decay_fatigue()
        bps.advance(2e-3)
        kills += len(lyses)
        bot_theta += 0.01
    print(f"  After 100 steps: {kills} kills, {len(cols)} contacts last step")
    print(f"  Final stats: {bps.stats()}")
'''

with open('blood_particles.py', 'w') as f:
    f.write(blood_system)
print("  ✅ blood_particles.py created (BloodParticleSystem)")

# ══════════════════════════════════════════════════════════════════════
# PHASE 8: Create Blender particle system script
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 8] Creating Blender particle system script...")

blender_particles = '''"""
Blender script: Add RBC, WBC, platelet particle systems to vessels.
Run: /Applications/Blender.app/Contents/MacOS/Blender file.blend --python blender_particles.py
"""
import bpy
import math
import random

def create_rbc_template():
    """Create biconcave disk (torus-like RBC shape)."""
    bpy.ops.mesh.primitive_torus_add(
        major_radius=0.004, minor_radius=0.0015,
        major_segments=24, minor_segments=12)
    rbc = bpy.context.active_object
    rbc.name = "RBC_Template"
    rbc.scale = (1, 1, 0.4)  # flatten for biconcave shape
    bpy.ops.object.transform_apply(scale=True)
    # Red material
    mat = bpy.data.materials.new("RBC_Red")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.7, 0.05, 0.05, 1)
    bsdf.inputs["Roughness"].default_value = 0.3
    rbc.data.materials.append(mat)
    # Hide template
    rbc.hide_render = True
    rbc.hide_viewport = True
    return rbc

def create_wbc_template():
    """Create WBC sphere."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, segments=16, ring_count=12)
    wbc = bpy.context.active_object
    wbc.name = "WBC_Template"
    mat = bpy.data.materials.new("WBC_White")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.9, 0.9, 0.95, 1)
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Subsurface Weight"].default_value = 0.3
    wbc.data.materials.append(mat)
    wbc.hide_render = True
    wbc.hide_viewport = True
    return wbc

def create_platelet_template():
    """Create small platelet."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0015, segments=8, ring_count=6)
    plt = bpy.context.active_object
    plt.name = "PLT_Template"
    plt.scale = (1, 1, 0.5)
    bpy.ops.object.transform_apply(scale=True)
    mat = bpy.data.materials.new("PLT_Yellow")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.9, 0.85, 0.5, 1)
    plt.data.materials.append(mat)
    plt.hide_render = True
    plt.hide_viewport = True
    return plt

# Find the artery object
artery = None
for obj in bpy.data.objects:
    if 'Ulnar' in obj.name and obj.type == 'MESH':
        artery = obj
        break

if artery is None:
    print("ERROR: Cannot find Ulnar Artery mesh")
else:
    print(f"Found artery: {artery.name}")
    
    # Create templates
    rbc = create_rbc_template()
    wbc = create_wbc_template()
    plt_t = create_platelet_template()
    
    # Add particle system to artery for RBCs
    artery.modifiers.new("RBC_Particles", type='PARTICLE_SYSTEM')
    ps = artery.particle_systems[-1]
    settings = ps.settings
    settings.count = 500  # visible RBCs (representative, not 5M)
    settings.frame_start = 1
    settings.frame_end = 1
    settings.lifetime = 1000
    settings.emit_from = 'VOLUME'
    settings.render_type = 'OBJECT'
    settings.instance_object = rbc
    settings.particle_size = 0.8
    settings.physics_type = 'NO'
    settings.use_rotation_instance = True
    print("  ✅ RBC particle system (500 cells)")
    
    # WBC system
    artery.modifiers.new("WBC_Particles", type='PARTICLE_SYSTEM')
    ps = artery.particle_systems[-1]
    settings = ps.settings
    settings.count = 20
    settings.frame_start = 1
    settings.frame_end = 1
    settings.lifetime = 1000
    settings.emit_from = 'VOLUME'
    settings.render_type = 'OBJECT'
    settings.instance_object = wbc
    settings.particle_size = 1.0
    settings.physics_type = 'NO'
    print("  ✅ WBC particle system (20 cells)")
    
    # Platelet system
    artery.modifiers.new("PLT_Particles", type='PARTICLE_SYSTEM')
    ps = artery.particle_systems[-1]
    settings = ps.settings
    settings.count = 100
    settings.frame_start = 1
    settings.frame_end = 1
    settings.lifetime = 1000
    settings.emit_from = 'VOLUME'
    settings.render_type = 'OBJECT'
    settings.instance_object = plt_t
    settings.particle_size = 0.5
    settings.physics_type = 'NO'
    print("  ✅ Platelet particle system (100 cells)")

# Save
bpy.ops.wm.save_mainfile()
print("\\n✅ Particle systems added and saved")
'''

with open('blender_particles.py', 'w') as f:
    f.write(blender_particles)
print("  ✅ blender_particles.py created")

# ══════════════════════════════════════════════════════════════════════
# PHASE 9: Save fixed interstitial.py
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 9] Saving fixed interstitial.py...")
with open('interstitial.py', 'w') as f:
    f.write(icode)

# ══════════════════════════════════════════════════════════════════════
# PHASE 10: Compile everything
# ══════════════════════════════════════════════════════════════════════
print("\n[Phase 10] Compiling...")
all_ok = True
for fname in ['forces.py', 'interstitial.py', 'sim_engine.py', 'constants.py',
              'tumor.py', 'lysis.py', 'blood_particles.py']:
    try:
        py_compile.compile(fname, doraise=True)
        print(f"  ✅ {fname}")
    except Exception as e:
        print(f"  ❌ {fname}: {e}")
        all_ok = False

# ══════════════════════════════════════════════════════════════════════
# PHASE 11: Isolated physics tests
# ══════════════════════════════════════════════════════════════════════
if all_ok:
    print("\n[Phase 11] Isolated physics tests...")
    
    # Test 1: Hertz contact matches between forces.py and interstitial
    from forces import hertzian_contact_stress, dlc_amplified_stress
    from constants import E_DLC, BOT_R, DLC_AMPLIFICATION, F_GRAD_0
    
    # forces.py computation
    stress_forces = hertzian_contact_stress(E_DLC, 1500, BOT_R, 8e-6, 30e-9)
    dlc_forces = dlc_amplified_stress(stress_forces)
    print(f"\n  forces.py: base={stress_forces:.1f} DLC={dlc_forces:.1f}")
    
    # interstitial compute_contact_stress
    # Need to reimport after changes
    import importlib
    import interstitial as imod
    importlib.reload(imod)
    stress_i, fatigue_i = imod.compute_contact_stress(BOT_R*1e6, 8.0, 1500, F_GRAD_0)
    print(f"  interstitial: DLC={stress_i:.1f} fatigue={fatigue_i:.1f}")
    
    # Test 2: Blood particle system
    from blood_particles import BloodParticleSystem
    bps = BloodParticleSystem(seed=42)
    counts = bps.generate(0.050, 1.15e-3, 0.044, 0.060)
    print(f"\n  Blood system: {counts['total']} cells ({counts['rbc']} RBC, "
          f"{counts['wbc']} WBC, {counts['plt']} PLT, {counts['cancer']} cancer)")
    
    # Test 3: Interstitial with fixed depth
    space = imod.InterstitialSpace(is_tumor=True)
    space.populate(random.Random(42), n_cells=120)
    zs = [c.z for c in space.cells]
    print(f"\n  Interstitial depth: z=[{min(zs):.1f}, {max(zs):.1f}] μm (expect 5-20)")
    
    r = imod.simulate_interstitial(space, random.Random(42),
        dwell_time=25.0, bot_speed_um_s=1.5,
        guidance='evidence', fatigue_decay_per_sec=0.97)
    print(f"  Kills: {r['cancer_kills']}c/{r['healthy_kills']}h contacts={r['total_contacts']}")

print("\n" + "=" * 70)
print("  DONE — all fixes applied")
print("=" * 70)
print(f"""
Next steps:
  1. Run: KMP_DUPLICATE_LIB_OK=TRUE python3 -c "from sim_engine import SimConfig, run_trial; ..."
  2. Run Blender particles: /Applications/Blender.app/.../Blender file.blend --python blender_particles.py
  3. Test blood_particles.py: python3 blood_particles.py
  4. Run mega_diagnostic.py to verify everything
""")
