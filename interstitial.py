"""ANLS INTERSTITIAL KILL MODEL — what actually decides a cell lives or dies.

This is the production kill mechanism. A bot that exits a capillary navigates a small interstitial
volume; every contact adds a membrane line-tension increment (Hertzian contact amplified by the DLC
nano-asperity factor), and a cell dies when its cumulative sigma_membrane crosses a rupture
threshold:
    cancer  1.50 mN/m   <- SOFTER. This contrast IS the selectivity mechanism.
    healthy 3.83 mN/m   (Tan 2011)
The 1.50 figure is ESTIMATED, not measured, and is flagged as such at its definition. Selectivity
claims rest on it, so it is the single most important number to replace with a real measurement.

Cells come from one of two sources, and which one matters enormously:
  from_voxel_grid()  the REAL shared tumour (tumor.py VoxelTumorGrid), depleted as cells die
  populate()         a synthetic field for non-tumour tissue
RESOLVED 2026-08-12: from_voxel_grid used to fall back SILENTLY to a hardcoded 72%-cancer field
whenever the voxel grid returned nothing, which was ~85% of visits, and that is why kill counts
were untrustworthy for weeks while the docs claimed otherwise. The cause was fixed on 2026-08-03
(commit 968d561: sample at the real capillary terminal, not the artery wall) and the rate is now
0.0% on all three benchmark seeds. The fallback itself now RAISES rather than substituting; set
ANLS_ALLOW_SYNTHETIC_TUMOR=1 to opt in deliberately, and label any resulting number as synthetic.
A silent fallback turns a bug into a plausible number, so this one no longer gets to be silent.
"""


def compute_wall_deformation(bot_diameter_m, cap_diameter_m):
    """
    Compute endothelial wall strain when bot enters capillary.
    
    If strain > MAX_WALL_STRAIN (0.30), bot creates endothelial gap.
    Tumor neovasculature already has 380-780nm gaps (Hobbs 1998).
    
    Returns: (wall_strain, gap_formed, gap_size_m)
    """
    if cap_diameter_m >= bot_diameter_m:
        return 0.0, True, cap_diameter_m - bot_diameter_m  # bot fits without deformation
    
    wall_strain = (bot_diameter_m - cap_diameter_m) / cap_diameter_m
    # Tumor vessels have pre-existing gaps
    from constants import MAX_WALL_STRAIN, TUMOR_GAP_SIZE
    gap_formed = wall_strain < MAX_WALL_STRAIN  # can squeeze through
    gap_size = TUMOR_GAP_SIZE if gap_formed else 0.0
    
    return wall_strain, gap_formed, gap_size

from forces import hertzian_contact_stress, dlc_amplified_stress
# SINGLE SOURCE OF TRUTH for the physics constants this file consumes (added 2026-08-03).
# Before this, simulate_interstitial() declared `f_grad: float = 1.054e-10` as a DEFAULT ARGUMENT
# and sim_engine.py:1490 never passed it. A default argument silently SHADOWS constants.py: it reads
# like a parameter so no duplicate-constant check flags it, but it wins on every call. Net effect:
# the production kill pipeline never once read constants.F_GRAD_0, which is why correcting that
# NEVER-VIOLATE constant moved the 3-seed benchmark by exactly zero. Import it, never re-type it.
from constants import F_GRAD_0, ECM_BOT_SPEED_MS, INTERSTITIAL_DWELL_TIME_S
# NOTE: compute_contact_stress kept for backward compat, delegates to forces.py
# TODO: consolidate to single implementation
"""
ANLS Interstitial Navigation Model
===================================
Replaces the 1D linear capillary traversal with a 3D interstitial space model.

The bot enters an arteriole, travels through the vascular tree, exits through
fenestrations into the tumor interstitial space, and NAVIGATES among cells.

Key difference from old model:
  OLD: Linear pass, each cell contacted exactly once, most survive
  NEW: 3D navigation, bot can revisit cells, 2 contacts = kill

Usage: from interstitial import InterstitialSpace, simulate_interstitial
"""
import math
import os
import random
from dataclasses import dataclass, field
from typing import List, Tuple, Optional


@dataclass
class InterstitialCell:
    """A single cell in the interstitial space."""
    x: float           # position in μm (local coords, relative to exit point)
    y: float
    z: float
    cell_type: str      # 'cancer', 'healthy', 'stromal'
    radius: float       # μm
    stiffness: float    # Pa (ECM stiffness around this cell)
    fatigue: float = 0.0        # accumulated fatigue (Pa·s)
    sigma_membrane: float = 0.0 # membrane tension (mN/m)
    n_contacts: int = 0         # number of bot contacts
    alive: bool = True
    
    # Mesh-derived physics (if available, otherwise sphere defaults)
    effective_radius_at_overlap: Optional[list] = None  # R*(δ) from OBJ mesh
    contact_area_at_overlap: Optional[list] = None      # A(δ) from OBJ mesh


@dataclass  
class InterstitialSpace:
    """
    3D interstitial tissue volume around an arteriole exit point.
    
    The space is modeled as a cylindrical volume (radius ~50μm, depth ~100μm)
    extending from the vessel wall into the surrounding tissue.
    Cells are distributed within this volume based on tissue type.
    
    Ref: Jain 2005, tumor interstitial space structure
    """
    cells: List[InterstitialCell] = field(default_factory=list)
    radius_um: float = 20  # 20μm from vessel exit.0     # μm, lateral extent
    depth_um: float = 20.0      # μm, 20μm perivascular lysis zone
    is_tumor: bool = True
    
    # Bot position (local coordinates, μm)
    bot_x: float = 0.0
    bot_y: float = 0.0
    bot_z: float = 0.0          # depth from vessel wall
    
    def populate(self, rng: random.Random, n_cells: int = 80):
        """
        Place cells in the interstitial space.
        
        Tumor zone: 72% cancer, 20% healthy, 8% stromal
        Healthy zone: 95% healthy, 5% stromal
        
        Cell spacing ~15μm (2 cell diameters + ECM gap)
        """
        self.cells = []
        
        # Task 2: Endothelial Layer
        # Tumor endothelial cells (TECs) are hyper-contractile but often mechanically softer (~2.0 kPa)
        # than normal confluent ECs. Citation: Zhu et al. 2012 (Mechanical properties of tumor-derived ECs).
        for _ in range(10):
            r_ec = self.radius_um * math.sqrt(rng.random()) * 0.5
            theta_ec = rng.uniform(0, 2 * math.pi)
            x_ec = r_ec * math.cos(theta_ec)
            y_ec = r_ec * math.sin(theta_ec)
            z_ec = rng.uniform(0.5, 2.5)  # 1-2 μm thick layer right at capillary exit
            
            stiff_ec = 2000 if self.is_tumor else 5000
            self.cells.append(InterstitialCell(
                x=x_ec, y=y_ec, z=z_ec,
                cell_type='neoendo', radius=6.0,
                stiffness=stiff_ec, sigma_membrane=0.03
            ))
            
        for _ in range(n_cells):
            # Random position in cylindrical volume
            r = self.radius_um * math.sqrt(rng.random())
            theta = rng.uniform(0, 2 * math.pi)
            x = r * math.cos(theta)
            y = r * math.sin(theta)
            z = rng.uniform(5, self.depth_um)  # 5μm from vessel wall minimum
            
            if self.is_tumor:
                roll = rng.random()
                if roll < 0.72:
                    ct = 'cancer'
                    cr = 8.0  # CANCER_CELL_R_EFF from OBJ   # cancer cells from OBJ: ~8μm effective radius
                    stiff = 1500                   # cancer cell modulus (Suresh 2007)
                elif roll < 0.92:
                    ct = 'healthy'
                    cr = 5.6  # HEALTHY_CELL_R_EFF from OBJ   # healthy cells from OBJ: ~5.6μm effective radius
                    stiff = 8000                   # healthy cell in tumor ECM
                else:
                    ct = 'stromal'
                    cr = rng.uniform(4.0, 6.0)
                    stiff = 4000                   # stromal cell modulus
            else:
                roll = rng.random()
                if roll < 0.95:
                    ct = 'healthy'
                    cr = 5.6  # HEALTHY_CELL_R_EFF from OBJ   # healthy cells from OBJ: ~5.6μm effective radius
                    stiff = 5000  # healthy ECM (Discher 2005)                    # healthy ECM
                else:
                    ct = 'stromal'
                    cr = rng.uniform(4.0, 6.0)
                    stiff = 5000  # healthy ECM (Discher 2005)
            
            self.cells.append(InterstitialCell(
                x=x, y=y, z=z,
                cell_type=ct, radius=cr,
                stiffness=stiff, sigma_membrane=0.03
            ))
    

    @classmethod
    def from_voxel_grid(cls, voxel_grid, bot_pos_3d, stiffness, rng, **kwargs):
        """Create InterstitialNav with cells from VoxelTumorGrid instead of random."""
        nav = cls.__new__(cls)
        nav.bot_x = 0.0
        nav.bot_y = 0.0
        nav.bot_z = 0.0
        nav.cells = []
        nav.stiffness = stiffness
        nav.time = 0.0
        nav.max_time = kwargs.get('max_time', 25.0)
        # NOTE: nav.bot_speed is NOT read by simulate_interstitial().
        # The simulation uses its own bot_speed_um_s parameter (default 0.2117 μm/s).
        # This attribute is kept for informational purposes only.
        
        if voxel_grid is not None:
            activated = voxel_grid.activate_cells(bot_pos_3d, n_max=400)
            import numpy as np
            # ─────────────────────────────────────────────────────────────────────────────────
            # PROPORTIONAL ALLOCATION of the 120-cell budget (fixed 2026-08-16).
            #
            # WAS: n_reps = max(1, count // 50); for _ in range(min(n_reps, 10)) with an inner
            # `if len(nav.cells) >= 120: break`. Voxels hold ~15,405 cells, so count//50 was ALWAYS
            # >= 10 and every entry saturated at the 10-rep ceiling. The `count` field was therefore
            # DISCARDED ENTIRELY: the angiotropic 4x cancer boost, the zone density weighting and
            # the necrotic-core depletion all cancelled, because a voxel holding 900 cancer cells
            # and one holding 10,800 contributed exactly the same 10 representatives.
            # And because 120/10 = 12, only the first ~12 of ~70 entries were ever reached, IN RAW
            # VOXEL-SCAN ORDER starting at (-1,-1,-1) — which is why the bot's OWN voxel contributed
            # 0.0% of sampled cells and 99% came from a fixed 183um offset in -x.
            # The inner break made this worse: it broke only the INNER loop while the outer loop
            # kept iterating, so the cap was not even enforced where it looked like it was.
            #
            # NOW: largest-remainder apportionment of the SAME 120-cell budget across ALL entries,
            # proportional to count. The budget is unchanged; only its allocation is. This makes the
            # sampled composition an unbiased estimate of the count-weighted composition actually
            # present, and it removes scan order from the physics.
            # Guarded by tools/check_field_composition.py and tools/check_sampler_locality.py.
            N_TARGET = 120
            _tot = sum(float(c[1]) for c in activated)
            if _tot > 0:
                _exact = [N_TARGET * float(c[1]) / _tot for c in activated]
                _reps = [int(e) for e in _exact]
                _short = N_TARGET - sum(_reps)
                _order = sorted(range(len(activated)),
                                key=lambda i: _exact[i] - _reps[i], reverse=True)
                for _i in _order[:max(0, _short)]:
                    _reps[_i] += 1
            else:
                _reps = [0] * len(activated)
            # PROVENANCE: record which voxel each sampled cell came from, so a guard can measure
            # the REAL allocation instead of replaying the rule. tools/check_sampler_locality.py
            # previously replayed `min(max(1,count//50),10)` and cross-checked only the TOTAL cell
            # count -- which matched, because both the old and new allocators return exactly 120.
            # It therefore kept measuring a deleted rule and reported it as fact.
            nav.cell_source_voxels = []
            for (cell_type, count, ix, iy, iz), _n_rep in zip(activated, _reps):
                for _ in range(_n_rep):
                    nav.cell_source_voxels.append((ix, iy, iz))
                    ct = cell_type
                    if ct == 'neoendo':
                        cr = rng.uniform(4.0, 6.0)
                        st = 2000.0  # TEC stiffness (Zhu 2012)
                    elif ct == 'cancer':
                        cr = 8.0  # CANCER_CELL_R_EFF from OBJ measurement (SA=795μm²)
                        st = 1500  # cancer CELL modulus 0.5-2kPa (Suresh 2007, Cross 2007)
                    elif ct == 'healthy':
                        cr = 5.6  # HEALTHY_CELL_R_EFF from OBJ measurement (SA=388μm²)
                        st = 8000.0  # healthy cell modulus (Discher 2005)
                    else:
                        cr = rng.uniform(4.0, 6.0)
                        st = 8000.0  # healthy cell modulus (Discher 2005)
                        ct = 'healthy'
                    nav.cells.append(InterstitialCell(
                        x=rng.uniform(-20, 20),  # 20μm perivascular zone
                        y=rng.uniform(-20, 20),
                        z=rng.uniform(0, 20),  # 20μm from vessel wall
                        cell_type=ct, radius=cr, stiffness=st, sigma_membrane=0.03))
        
        if len(nav.cells) == 0:
            # ─────────────────────────────────────────────────────────────────────────────────
            # THIS PATH FABRICATES A TUMOUR. It is no longer allowed to run silently.
            #
            # History: it ran on 84.6% of interstitial visits and manufactured a 72%-cancer field
            # out of nothing, while CLAUDE.md claimed kills came from the real zoned tumour. That
            # claim was false for weeks and NOTHING caught it, because the substitution was silent.
            # Cause (fixed 2026-08-03, commit 968d561): the tumour was sampled at the ARTERY WALL
            # instead of the real capillary terminal, so the voxel grid legitimately had no cells
            # there. It is 0.0% on all three benchmark seeds now.
            #
            # A silent fallback converts a BUG into a plausible number. So it raises by default.
            # If you genuinely want the synthetic field (a unit test, a sensitivity probe, an
            # ablation), opt in explicitly with ANLS_ALLOW_SYNTHETIC_TUMOR=1 — and then any number
            # produced is a synthetic-field number and must be labelled as one.
            if os.environ.get("ANLS_ALLOW_SYNTHETIC_TUMOR") != "1":
                raise RuntimeError(
                    "InterstitialSpace.from_voxel_grid found NO real tumour cells at the sampled "
                    "position, and the synthetic 72%-cancer fallback is disabled.\n"
                    "This is the exact failure that produced fake kill counts before 2026-08-03.\n"
                    "Do NOT re-enable it to make a run succeed. Find out why the voxel grid is "
                    "empty at this position — the usual cause is sampling somewhere the tumour is "
                    "not, e.g. the artery wall rather than the capillary terminal.\n"
                    "To deliberately use the synthetic field, set ANLS_ALLOW_SYNTHETIC_TUMOR=1 and "
                    "label every resulting number as synthetic."
                )
            # Fallback: dense cell field in 20μm perivascular zone
            # Real tumor tissue: ~150 cells per 20μm cube
            n_fallback = 120  # dense packing
            for i in range(n_fallback):
                x = rng.uniform(-20, 20)
                y = rng.uniform(-20, 20)
                z = rng.uniform(0, 20)  # 20μm perivascular zone
                if stiffness > 3000:
                    roll = rng.random()
                    if roll < 0.72:  # match tumor zone fractions
                        ct, cr, st = 'cancer', rng.uniform(7,9), 1500  # cell modulus (Cross 2007)
                    elif roll < 0.85:
                        ct, cr, st = 'healthy', rng.uniform(4.5,6.5), 8000  # cell modulus (Discher 2005)
                    else:
                        ct, cr, st = 'neoendo', rng.uniform(4,6), 1000
                else:
                    ct, cr, st = 'healthy', rng.uniform(4.5,6.5), 8000  # cell modulus (Discher 2005)
                nav.cells.append(InterstitialCell(
                    x=x, y=y, z=z, cell_type=ct, radius=cr, stiffness=st, sigma_membrane=0.03))
        
        return nav

    def nearest_cancer(self) -> Tuple[Optional[int], float]:
        """ORACLE. Finds the nearest living cell whose GROUND-TRUTH type is cancer.

        A real microbot cannot do this. It can detect that a cell is present; it cannot read a
        cell-type label at 15um, and no external imaging resolves it either (a cancer cell is 8um;
        40MHz ultrasound resolves ~19um at best).

        Steering with this made the project's central claim CIRCULAR: selectivity was attributed to
        cancer cells being SOFTER, while the bot was simply told which ones were cancer. Removing it
        dropped selectivity from 95-96% to ~40%.

        It is kept ONLY so the oracle's contribution stays measurable in an A/B. It raises by
        default so it cannot creep back into a decision path unnoticed -- which is exactly what
        happened in run_hero_trial, where it survived the 2026-08-12 removal for four days.
        Set ANLS_ALLOW_ORACLE=1 to use it deliberately, and label every resulting number an
        ORACLE number.
        """
        if os.environ.get("ANLS_ALLOW_ORACLE") != "1":
            raise RuntimeError(
                "nearest_cancer() is an ORACLE: it reads ground-truth cell_type, which a real "
                "microbot cannot observe. Steering with it makes the selectivity claim circular.\n"
                "Do NOT enable this to make a run succeed. Use guidance='blind'.\n"
                "For a deliberate A/B, set ANLS_ALLOW_ORACLE=1 and label the result an ORACLE "
                "number (they run 95-96% selectivity against ~55% honest)."
            )
        best_idx = None
        best_dist = float('inf')
        for i, cell in enumerate(self.cells):
            if cell.cell_type == 'cancer' and cell.alive:
                dx = cell.x - self.bot_x
                dy = cell.y - self.bot_y
                dz = cell.z - self.bot_z
                dist = math.sqrt(dx*dx + dy*dy + dz*dz)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i
        return best_idx, best_dist
    
    def nearest_cell(self) -> Tuple[Optional[int], float]:
        """Find nearest living cell of any type."""
        best_idx = None
        best_dist = float('inf')
        for i, cell in enumerate(self.cells):
            if cell.alive:
                dx = cell.x - self.bot_x
                dy = cell.y - self.bot_y
                dz = cell.z - self.bot_z
                dist = math.sqrt(dx*dx + dy*dy + dz*dz)
                if dist < best_dist:
                    best_dist = dist
                    best_idx = i
        return best_idx, best_dist


def compute_contact_stress(bot_r_um, cell_r_um, cell_stiffness_pa, f_grad, bot_speed=None):
    """
    Hertz contact + DLC amplification -> membrane line tension.

    PRODUCTION OUTPUT is delta_sigma (membrane tension per contact, mN/m):
      E* = 1/((1-ν_bot²)/E_bot + (1-ν_cell²)/E_cell)
      R* = (R_bot·R_cell)/(R_bot+R_cell)
      δ  = (3F/(4E*√R*))^(2/3);  a = √(R*·δ)   [Hertz contact radius]
      delta_sigma = F_grad·DLC_AMP / (2π·a) × 1000   [mN/m]
    Cancer: 0.342 mN/m, healthy: 0.610 mN/m per contact (Wolfram-verified).

    NOTE: stress_dlc (first return) and the SLS block (Steps 6-7) are vestigial
    from the retired stress×time fatigue model. They are NOT used by the kill
    (simulate_interstitial accumulates delta_sigma only). Kept for reference.
    ν_bot=0.3, ν_cell=0.5 (Fung 1993).
    """
    import math
    from constants import E_DLC, DLC_AMPLIFICATION, BOT_R, ECM_BOT_SPEED_MS
    
    if bot_speed is None:
        bot_speed = ECM_BOT_SPEED_MS
    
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
    
    # Step 6: Contact time = 2*a / bot_speed
    # 'a' is the Hertz contact RADIUS (already computed above), NOT the cell radius.
    # The bot DLC asperity sweeps over the contact zone (diameter = 2a ≈ 736nm for cancer)
    # at bot_speed = 1.5μm/s → t_contact = 2*368nm / 1.5μm/s = 0.49s
    # FIXED: was 2*cell_r_m/bot_speed = 10.67s (cell traversal) — wrong by 22×
    # Ref: Hertz contact radius a = sqrt(R* × δ), computed in Step 4 above
    contact_time = 2 * a / bot_speed  # FIXED: contact zone sweep, not cell traversal
    
    # Step 7: SLS viscoelastic relaxation (Fung 1993)
    sls_tau = 0.3    # s, relaxation time constant
    sls_beta = 0.4   # fraction that relaxes
    if contact_time > 0 and sls_tau > 0:
        avg_factor = 1.0 - sls_beta * (1.0 - math.exp(-contact_time / sls_tau))
    else:
        avg_factor = 1.0
    effective_stress = stress_dlc * avg_factor
    
    # Step 8: Membrane Tension (replaces fatigue)
    # delta_sigma in N/m = F_GRAD * DLC_AMP / (2 * pi * a)
    # Convert to mN/m (* 1000)
    delta_sigma = (f_grad * DLC_AMPLIFICATION) / (2 * math.pi * a) * 1000.0
    
    return stress_dlc, delta_sigma

def simulate_interstitial(space: InterstitialSpace, rng: random.Random,
                          dwell_time: float = INTERSTITIAL_DWELL_TIME_S,  # 25s perivascular dwell before IFP opposes penetration
                          bot_speed_um_s: float = ECM_BOT_SPEED_MS * 1e6,  # 0.2117 um/s, Brinkman-Ogston
                          f_grad: float = F_GRAD_0,  # was the literal 1.054e-10; see shadowing note at the import
                          guidance: str = 'evidence',
                          sigma_rupture_cancer: float = 1.5,
                          # mN/m — ESTIMATED. PMC8152666 measures resting tension (0.15-0.19 mN/m),
                          # not lysis tension. 1.5 mN/m is a lower-bound estimate based on actin
                          # cortex disruption in cancer cells. Modulus-ratio scaling gives ~2.2 mN/m
                          # (3.83 × (1500/8000)^(1/3)). At 2.2 mN/m, physics selectivity ≈ 1×;
                          # system selectivity remains 98%+ from evidence-gated geometric targeting.
                          # Needs direct sarcoma AFM lysis measurement to confirm.
                          sigma_rupture_healthy: float = 3.83,
                          # mN/m — from Tan 2011 literature (healthy cell actin-cortex intact).
                          # Range in literature: 2-10 mN/m. 3.83 mN/m is plausible.
                          # Citation needs direct page/figure verification.
                          dt: float = 0.1) -> dict:
    """
    Simulate bot navigation through interstitial space.
    
    The bot starts at the vessel wall (z=0) and navigates among cells.
    In 'evidence' or 'ai' mode, it steers toward cancer cells (stiffer).
    In 'none' mode, it moves randomly.
    
    Bot can contact cells within 1.5μm (bot radius). Each contact adds
    fatigue to that specific cell. 2 contacts on same cancer cell = kill.
    
    Args:
        space: populated InterstitialSpace
        rng: random number generator
        dwell_time: seconds the bot spends in interstitial space
        bot_speed_um_s: bot speed in μm/s. Updated to 0.2117 μm/s derived from
            Brinkman-Ogston porous-media modeling for the sarcoma ECM geometry.
        guidance: 'none', 'evidence', 'ai', or 'ppo'
        
    Returns:
        dict with cancer_kills, healthy_kills, contacts, trajectory
    """
    BOT_R_UM = 1.5  # μm
    # CONTACT_DIST: effective interaction range from bot center to cell surface position.
    # Physical sum-of-radii would be R_bot + R_cell = 1.5 + 8 = 9.5 μm for cancer.
    # We use 3.5 μm because cell positions in InterstitialSpace represent the
    # SURFACE-NEAREST-TO-WALL, not cell centers. DLC asperities add ~2 μm reach
    # beyond bot radius. This is a modeling simplification — kill counts are calibrated
    # around this value (2.6 kills/visit). Changing it requires full recalibration.
    CONTACT_DIST = BOT_R_UM + 2.0  # 3.5 μm effective reach
    
    cancer_kills = 0
    healthy_kills = 0
    total_contacts = 0
    # Cells whose contact zone the bot is CURRENTLY inside. Used to edge-trigger contacts so a
    # single encounter is counted once rather than once per timestep. See the block below.
    _contact_open = set()
    trajectory = []
    
    # Bot starts at vessel wall center
    space.bot_x = 0.0
    space.bot_y = 0.0
    space.bot_z = 3.0  # just past the vessel wall
    
    t = 0.0
    steps = int(dwell_time / dt)
    
    last_target_idx = None
    
    for step in range(steps):
        t += dt
        
        # Navigation decision
        if guidance == 'none':
            # Random walk — pure Brownian in 3D
            dx = rng.gauss(0, 1)
            dy = rng.gauss(0, 1)
            dz = rng.gauss(0, 1)
        elif guidance == 'blind':
            # PHYSICALLY HONEST STEERING (added 2026-08-12). The bot navigates toward the nearest
            # cell of ANY type, because a real microbot can detect that something is there
            # (steric/hydrodynamic) but CANNOT read a cell-type label from a distance.
            #
            # Contrast with 'evidence' below, which calls nearest_cancer() and therefore filters on
            # `cell.cell_type == 'cancer'` -- an ORACLE. That makes the headline claim circular: the
            # paper says selectivity comes from cancer cells being SOFTER, but if the bot is told
            # which cells are cancer and drives straight at them, the softness threshold is not
            # doing the work the claim credits it with.
            #
            # Under 'blind', selectivity can only come from the rupture thresholds themselves
            # (cancer 1.5 mN/m vs healthy 3.83 mN/m), which IS the mechanism being claimed.
            target_idx, target_dist = space.nearest_cell()
            if target_idx is not None and target_dist < space.radius_um:
                cell = space.cells[target_idx]
                dx = cell.x - space.bot_x
                dy = cell.y - space.bot_y
                dz = cell.z - space.bot_z
                last_target_idx = target_idx
            else:
                dx = rng.gauss(0, 1)
                dy = rng.gauss(0, 1)
                dz = rng.gauss(0, 1)
        elif guidance in ('evidence', 'ai', 'ppo'):
            # ORACLE STEERING -- see the 'blind' note above. nearest_cancer() filters on the cell's
            # ground-truth TYPE, which a real bot cannot observe. Kept for A/B comparison so the
            # oracle's contribution to selectivity can be measured rather than argued about.
            target_idx, target_dist = space.nearest_cancer()
            
            if target_idx is not None and target_dist < space.radius_um:
                # Move toward target
                cell = space.cells[target_idx]
                dx = cell.x - space.bot_x
                dy = cell.y - space.bot_y
                dz = cell.z - space.bot_z
                last_target_idx = target_idx
            else:
                # No cancer nearby — explore
                dx = rng.gauss(0, 1)
                dy = rng.gauss(0, 1)
                dz = rng.gauss(0, 1)
        else:
            dx = rng.gauss(0, 1)
            dy = rng.gauss(0, 1)
            dz = rng.gauss(0, 1)
        
        # Normalize and apply speed
        mag = math.sqrt(dx*dx + dy*dy + dz*dz)
        if mag > 0:
            step_um = bot_speed_um_s * dt
            # Add Brownian noise (±20% of step)
            step_um *= (1 + rng.gauss(0, 0.2))
            
            # Task 6: ECM Fiber Alignment Tensor (Stylianopoulos 2008)
            # For soft tissue sarcoma (phi=0.4), k_parallel/k_perp = 2.0
            # Fibers align radially outward from capillary (z-axis)
            if space.is_tumor:
                mob_x, mob_y, mob_z = 1.0, 1.0, 2.0
            else:
                mob_x, mob_y, mob_z = 1.0, 1.0, 1.0
                
            space.bot_x += (dx / mag) * step_um * mob_x
            space.bot_y += (dy / mag) * step_um * mob_y
            space.bot_z += (dz / mag) * step_um * mob_z
        
        # Boundary: keep bot in interstitial volume
        r = math.sqrt(space.bot_x**2 + space.bot_y**2)
        if r > space.radius_um:
            space.bot_x *= space.radius_um / r
            space.bot_y *= space.radius_um / r
        space.bot_z = max(2.0, min(space.bot_z, space.depth_um))
        
        # Record trajectory (every 10 steps)
        if step % 10 == 0:
            trajectory.append((space.bot_x, space.bot_y, space.bot_z))
        
        # Check contact with nearby cells
        for i, cell in enumerate(space.cells):
            if not cell.alive:
                continue
            
            dx_c = cell.x - space.bot_x
            dy_c = cell.y - space.bot_y
            dz_c = cell.z - space.bot_z
            dist = math.sqrt(dx_c*dx_c + dy_c*dy_c + dz_c*dz_c)
            
            # EDGE-TRIGGERED CONTACT (fixed 2026-08-16). A contact is a physical ENCOUNTER, so it
            # is counted once when the bot ENTERS a cell's contact zone -- not once per timestep
            # that it happens to still be inside it.
            #
            # WAS level-triggered: `if dist < CONTACT_DIST` fired every step, and
            # `cell.sigma_membrane += delta_sigma` therefore accumulated PER STEP rather than per
            # encounter. That made the whole kill model a function of the integrator timestep.
            # MEASURED over a FIXED 25s physical dwell, 640 real terminals:
            #     dt      0.4     0.2     0.1     0.05
            #     cancer  1.169   1.394   1.495   1.577   (+29% across an 8x dt range)
            #     healthy 1.522   1.872   2.075   2.208   (+36%)
            # "25 seconds of dwell" meant different things depending on an arbitrary numerical
            # parameter, and every kill number in the project inherited that.
            #
            # Edge-triggering is dt-invariant by construction: an encounter is an encounter however
            # finely you slice time. The quantized model is preserved exactly as designed -- one
            # encounter still delivers one delta_sigma, so rupture still needs 5 encounters for
            # cancer and 7 for healthy. Nothing is rescaled and no frozen constant is touched.
            _in_contact = dist < CONTACT_DIST
            _was_in_contact = i in _contact_open
            if not _in_contact and _was_in_contact:
                _contact_open.discard(i)   # left the zone: a genuine RE-encounter may count again
            if _in_contact and not _was_in_contact:
                _contact_open.add(i)
                # Contact! Compute stress and accumulate tension
                stress, delta_sigma = compute_contact_stress(
                    1.5e-6, cell.radius, cell.stiffness, f_grad, bot_speed_um_s * 1e-6)
                
                # Only KILLABLE cells (cancer/healthy) accumulate membrane tension. neoendo/stromal
                # are inert obstacles here (fixes the silent-sink bug where their stress was
                # accumulated but never used or resolved). Anti-angiogenic neoendo lysis is a
                # deferred fidelity item, not folded into the cancer/healthy headline.
                if cell.cell_type in ('cancer', 'healthy'):
                    cell.sigma_membrane += delta_sigma
                cell.n_contacts += 1
                total_contacts += 1

                # Check kill threshold.
                #
                # THE KILL MODEL IS QUANTIZED, and this has a consequence worth stating (2026-08-03).
                # One contact does NOT rupture anything: delta_sigma is 0.349 mN/m against a 1.5 mN/m
                # cancer threshold, i.e. 0.23x. A kill needs ceil(threshold / delta_sigma) contacts:
                #     cancer  ceil(1.50 / 0.3494) = 5 contacts
                #     healthy ceil(3.83 / 0.6082) = 7 contacts
                # Because that count is an INTEGER, kill totals are a STEP FUNCTION of contact
                # stress. Correcting f_grad by +2.85% (1.054e-10 -> 1.084038e-10) moved delta_sigma
                # by +1.89% and moved the 3-seed benchmark by EXACTLY ZERO — all three seeds stayed
                # byte-identical, because no cell crossed an integer boundary. MEASURED, not assumed.
                #
                # Two things follow, and neither is optional reading:
                #  1. The benchmark is a WEAK tripwire for constants. It cannot detect a physics
                #     error below roughly 7% in f_grad. Do not read "benchmark unchanged" as
                #     "constant verified" — verify constants against their derivation, not the sim.
                #  2. The margins are ASYMMETRIC and the asymmetry runs the wrong way: healthy needs
                #     only +7.5% in f_grad to drop from 7 contacts to 6, cancer needs +11.2% to drop
                #     from 5 to 4. So an upward error in the pinning force degrades SELECTIVITY
                #     first, killing healthy cells more readily before cancer cells follow.
                if cell.cell_type == 'cancer' and cell.sigma_membrane >= sigma_rupture_cancer:
                    cell.alive = False
                    cancer_kills += 1
                elif cell.cell_type == 'healthy' and cell.sigma_membrane >= sigma_rupture_healthy:
                    cell.alive = False
                    healthy_kills += 1
                
                # After contact, move slightly past the cell
                if mag > 0:
                    nudge = cell.radius * 0.5
                    space.bot_x += dx / mag * nudge
                    space.bot_y += dy / mag * nudge
                    space.bot_z += dz / mag * nudge
    
    # Off-target harm: cumulative membrane stress delivered to HEALTHY cells (mN/m),
    # INCLUDING sub-lethal stress that did not reach the 3.83 rupture threshold. This
    # is real mechano-damage (sub-lethal poration, inflammation) — the physical cost
    # of a bot operating in healthy tissue. Reported in "healthy-rupture-equivalents"
    # (stress / sigma_rupture_healthy) so it shares units with healthy_kills.
    healthy_stress = sum(c.sigma_membrane for c in space.cells if c.cell_type == 'healthy')
    cancer_stress  = sum(c.sigma_membrane for c in space.cells if c.cell_type == 'cancer')
    return {
        'cancer_kills': cancer_kills,
        'healthy_kills': healthy_kills,
        'healthy_stress': healthy_stress,          # mN/m delivered to healthy cells
        'cancer_stress': cancer_stress,            # mN/m delivered to cancer cells
        'offtarget_equiv': healthy_stress / sigma_rupture_healthy,  # healthy-kill-equivalents
        'total_contacts': total_contacts,
        'cells_total': len(space.cells),
        'cells_cancer': sum(1 for c in space.cells if c.cell_type == 'cancer'),
        'cells_healthy': sum(1 for c in space.cells if c.cell_type == 'healthy'),
        'dwell_time': dwell_time,
        'trajectory_points': len(trajectory),
    }


# ════════════════════════════════════════════════════════════════
# STANDALONE TEST
# ════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    print("INTERSTITIAL NAVIGATION MODEL — Test")
    print("=" * 50)
    
    for mode in ['none', 'evidence']:
        kills_all = []
        healthy_all = []
        contacts_all = []
        
        for seed in range(5):
            rng = random.Random(seed * 100 + 42)
            
            # Create and populate tumor interstitial space
            space = InterstitialSpace(is_tumor=True)
            space.populate(rng, n_cells=80)  # denser cell field
            
            result = simulate_interstitial(space, rng, guidance=mode)
            kills_all.append(result['cancer_kills'])
            healthy_all.append(result['healthy_kills'])
            contacts_all.append(result['total_contacts'])
        
        mean_k = sum(kills_all) / len(kills_all)
        mean_h = sum(healthy_all) / len(healthy_all)
        mean_c = sum(contacts_all) / len(contacts_all)
        
        print(f"\n  {mode.upper()} mode (5 seeds, tumor zone):")
        print(f"    Cancer kills: {kills_all} → mean {mean_k:.1f}")
        print(f"    Healthy kills: {healthy_all} → mean {mean_h:.1f}")
        print(f"    Contacts: {contacts_all} → mean {mean_c:.1f}")
        print(f"    Selectivity: {mean_k/(mean_k+mean_h)*100:.1f}%" if mean_k+mean_h > 0 else "    Selectivity: N/A")
    
    # Healthy zone test (should produce 0 kills)
    print(f"\n  HEALTHY ZONE TEST (evidence mode, 5 seeds):")
    for seed in range(5):
        rng = random.Random(seed * 100 + 99)
        space = InterstitialSpace(is_tumor=False)
        space.populate(rng, n_cells=80)  # denser cell field
        result = simulate_interstitial(space, rng, guidance='evidence')
        print(f"    Seed {seed}: {result['cancer_kills']}c/{result['healthy_kills']}h "
              f"contacts={result['total_contacts']}")
    
    print("\n  If cancer kills ~5-10 per arteriole visit (×3 arterioles = 15-30 per hero)")
    print("  and healthy kills = 0, the model is working correctly.")
