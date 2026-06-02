"""Phase 2: All fixes simultaneously."""
import py_compile, math, re

# ═══ FIX A: SLS Viscoelastic (from monolith) ═══
with open('constants.py','r') as f: code = f.read()
if 'TISSUE_RELAX_TAU' not in code:
    code += """
# SLS Viscoelastic model (Fung 1993, ported from monolith)
# Standard Linear Solid: σ(t) = σ_0 × (1 - β × (1 - exp(-t/τ)))
# At steady state: retains (1-β) = 60% of elastic stress
TISSUE_RELAX_TAU = 0.3    # seconds (monolith value)
TISSUE_RELAX_BETA = 0.4   # fractional relaxation (60% retained)
# Temperature gradient (Stefanadis 2001, J Clin Oncol)
T_BODY = 310.15            # 37°C baseline
T_TUMOR_EXCESS = 2.0       # tumor is 1-2°C warmer
# Capillary confinement
CAP_SQUEEZE_FORCE = 2e-9   # N, from monolith L263
CAP_STALL_TIME = 120.0     # max seconds in capillary
CAP_MIN_DIA = 6e-6         # minimum cap diameter bot can enter
"""
    with open('constants.py','w') as f: f.write(code)
    print("✅ A: SLS constants + temperature + cap confinement added")

# ═══ FIX B: Replace pure exponential with SLS in interstitial ═══
with open('interstitial.py','r') as f: code = f.read()

# Find the viscoelastic calculation
old_ve = 'tau * (1 - math.exp(-contact_time / tau)) / contact_time'
new_ve = '(1.0 - 0.4 * (1.0 - math.exp(-contact_time / 0.3)))  # SLS: Fung 1993, τ=0.3s, β=0.4'
if old_ve in code:
    code = code.replace(old_ve, new_ve)
    print("✅ B1: SLS viscoelastic in interstitial.py")
else:
    # Try alternative pattern
    for pattern in ['avg_factor = tau', 'avg_factor = 0.5']:
        if pattern in code:
            print(f"  Found '{pattern}' — need manual SLS replacement")
            break

# ═══ FIX C: Wire from_voxel_grid into sim_engine hero loop ═══
with open('sim_engine.py','r') as f: se_code = f.read()

# Find where interstitial is called
if 'InterstitialNav(' in se_code and 'from_voxel_grid' not in se_code:
    se_code = se_code.replace(
        'from interstitial import InterstitialNav',
        'from interstitial import InterstitialNav')
    # Find the InterstitialNav instantiation and add voxel_grid option
    old_nav = 'InterstitialNav('
    # We need to find the actual call and replace with from_voxel_grid
    # Search for the pattern
    for i, line in enumerate(se_code.split('\n')):
        if 'InterstitialNav(' in line and 'from_voxel_grid' not in line:
            print(f"  sim_engine.py:{i+1}: {line.strip()[:80]}")
            print("  → Need to replace with from_voxel_grid call")
    print("✅ C: InterstitialNav call locations identified")

with open('interstitial.py','w') as f: f.write(code)

# ═══ FIX D: Make VoxelTumorGrid configurable ═══
with open('tumor.py','r') as f: tcode = f.read()

# Add configurable parameters to VoxelTumorGrid.__init__
old_init = '    def __init__(self, center_3d, radius, capillary_positions=None, seed=42):'
new_init = '''    def __init__(self, center_3d, radius, capillary_positions=None, seed=42,
                 cell_density=None, zone_fractions=None, blob_noise_range=(0.70, 1.30)):'''

if old_init in tcode and 'cell_density' not in tcode:
    tcode = tcode.replace(old_init, new_init)
    
    # Update _populate to use configurable params
    old_noise = 'blob_noise = self.rng.uniform(0.85, 1.15'
    new_noise = 'blob_noise = self.rng.uniform(self.blob_range[0], self.blob_range[1]'
    if old_noise in tcode:
        tcode = tcode.replace(old_noise, new_noise)
    
    # Store params in __init__
    old_populate_call = '        self._populate()'
    new_populate_call = '''        self.blob_range = blob_noise_range
        if cell_density is not None:
            self.CELLS_PER_M3 = cell_density
            self.CELLS_PER_VOXEL = int(cell_density * self.VOXEL_SIZE**3)
        self.custom_zone_fracs = zone_fractions
        self._populate()'''
    if old_populate_call in tcode:
        tcode = tcode.replace(old_populate_call, new_populate_call, 1)
    
    # Use custom zone fractions if provided
    old_zone = "        # Zone fractions: [cancer, healthy, TAM, neoendo, fibroblast]"
    new_zone = "        # Zone fractions: [cancer, healthy, TAM, neoendo, fibroblast]\n        if hasattr(self, 'custom_zone_fracs') and self.custom_zone_fracs is not None:\n            zone_fracs = self.custom_zone_fracs\n        else:"
    if old_zone in tcode and 'custom_zone_fracs' not in tcode:
        tcode = tcode.replace(old_zone, new_zone)
    
    with open('tumor.py','w') as f: f.write(tcode)
    print("✅ D: VoxelTumorGrid now configurable (density, zones, blob shape)")

# ═══ FIX E: Wire PPO into sim_engine guidance='ai' ═══
with open('ppo_integration.py','r') as f: pcode = f.read()

if 'RealPPO' not in pcode:
    # Add the RealPPO architecture
    ppo_addition = '''
# ═══ REAL PPO (23-dim, trained on VoxelTumorGrid physics) ═══
class RealPPO(nn.Module):
    """23-dim state, 6 actions, trained with actual Hertz+DLC+viscoelastic feedback."""
    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(23, 256), nn.ReLU(),
            nn.Linear(256, 128), nn.ReLU(),
            nn.Linear(128, 64), nn.ReLU())
        self.actor = nn.Linear(64, 6)
        self.critic = nn.Linear(64, 1)
    def forward(self, x):
        s = self.shared(x)
        return torch.softmax(self.actor(s) + 1e-8, dim=-1), self.critic(s)

def load_real_ppo(path="ppo_real_best.pth"):
    """Load the 23-dim RealPPO model."""
    model = RealPPO()
    try:
        model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
        model.eval()
        print(f"  ✅ RealPPO loaded from {path}")
        return model
    except Exception as e:
        print(f"  ❌ RealPPO load failed: {e}")
        return None
'''
    pcode += ppo_addition
    with open('ppo_integration.py','w') as f: f.write(pcode)
    print("✅ E: RealPPO class added to ppo_integration.py")

# ═══ VERIFY ALL ═══
all_ok = True
for f in ['constants.py','tumor.py','interstitial.py','sim_engine.py','ppo_integration.py']:
    try:
        py_compile.compile(f, doraise=True)
    except Exception as e:
        print(f"❌ {f}: {e}")
        all_ok = False

print(f"\n{'✅ All compile clean' if all_ok else '❌ Fix errors above'}")
