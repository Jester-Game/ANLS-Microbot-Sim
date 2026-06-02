"""
ANLS Tumor Model
=================
Tumor environment: stiffness field, cell populations, voxel grid,
and tissue property queries.

The tumor is a 1.2cm forearm sarcoma modeled as a sphere with
radially varying stiffness. Cancer cells are soft (~500 Pa) embedded
in stiff ECM (~12 kPa from collagen crosslinking). Healthy tissue
surrounding the tumor is ~500 Pa.

Ref: Paszek et al. 2005, Cancer Cell 8:241-254


Kill mechanism: Bot traverses capillary lumen. DLC nano-asperities
(100nm) protrude through tumor endothelial fenestrations (200nm–1.2μm,
J. Pers. Med. 2021;11:124). Bot does NOT exit through fenestrations —
the 3μm bot diameter exceeds fenestration pore size. Contact stress is
transmitted through the fenestration to perivascular cells embedded in
stiff tumor ECM (12 kPa). Healthy endothelium has smaller/fewer
fenestrations and softer ECM (500 Pa), producing insufficient stress.
"""
import math
from dataclasses import dataclass
from typing import Tuple
import numpy as np

from constants import (
    TUMOR_RADIUS, TUMOR_STIFFNESS, HEALTHY_STIFFNESS, ECM_RATIO,
    LYSIS_CANCER_PA, LYSIS_HEALTHY_PA, K_PER_CELL,
)


@dataclass
class TumorConfig:
    """Configuration for the tumor environment."""
    center_s: float = 0.0      # arc-length position of tumor center on artery
    center_r_offset: float = 2.0e-3  # tumor center 2mm from wall — tumor wraps around artery
    center_theta: float = 0.0  # angular position of tumor center
    radius: float = TUMOR_RADIUS
    stiffness_core: float = TUMOR_STIFFNESS   # 12 kPa
    stiffness_healthy: float = HEALTHY_STIFFNESS  # 5000 Pa (Discher 2005, forearm muscle ECM)
    n_cancer_cells: int = 80000
    n_healthy_cells: int = 30000
    # Cell properties — NOTE: these fields are NOT used in the production kill path.
    # interstitial.py hardcodes the correct values directly (1500 Pa cancer, 8000 Pa healthy).
    # These exist for reference only. Do not read these fields for physics calculations.
    cancer_cell_radius: float = 7.5e-6      # ~15μm diameter
    healthy_cell_radius: float = 5.0e-6     # ~10μm diameter
    cancer_cell_stiffness: float = 1500.0   # Pa — Cross 2007 Nat Nanotech (AFM, cancer softer)
    healthy_cell_stiffness: float = 8000.0  # Pa — Discher 2005 Science (healthy stiffer)


def tissue_stiffness(s: float, tumor: TumorConfig, r: float = None, theta: float = None) -> float:
    """
    Local tissue stiffness at position (s, r, θ) in cylindrical coords.
    
    The tumor is a 3D SPHERE centered at (center_s, center_r, center_theta)
    sitting OUTSIDE the artery wall. Stiffness depends on 3D Euclidean 
    distance from tumor center, NOT just arc-length.
    
    When r/theta not provided, falls back to 1D (arc-length only).
    This preserves backward compatibility while enabling 3D queries.
    
    The key insight: cancer CELLS are soft (500 Pa), but the
    tumor TISSUE is stiff (12 kPa) due to dense collagen
    crosslinking in the ECM by cancer-associated fibroblasts.
    
    Returns: local stiffness (Pa)
    """
    if r is not None and theta is not None:
        # 3D distance from tumor center
        # Tumor sits outside artery wall at (center_s, artery_r + offset, center_theta)
        # Convert both positions to approximate Cartesian
        # Bot position:
        bx = r * math.cos(theta)
        bz = r * math.sin(theta)
        by = s
        # Tumor center position (outside artery wall):
        # tumor.center_r_offset = how far outside the wall the tumor center is
        offset = getattr(tumor, 'center_r_offset', tumor.radius * 0.6)  # 60% of radius outside wall
        artery_r = 1.25e-3  # from constants
        tumor_r = artery_r + offset
        tumor_theta = getattr(tumor, 'center_theta', 0.0)
        tx = tumor_r * math.cos(tumor_theta)
        tz = tumor_r * math.sin(tumor_theta)
        ty = tumor.center_s
        
        distance = math.sqrt((bx-tx)**2 + (by-ty)**2 + (bz-tz)**2)
    else:
        # Backward-compatible 1D: arc-length distance only
        distance = abs(s - tumor.center_s)
    
    if distance > tumor.radius * 1.5:
        return tumor.stiffness_healthy
    
    # Sigmoid transition at tumor boundary
    # Sharp transition over ~1mm at tumor edge
    x = (distance - tumor.radius) / (0.001)  # 1mm transition width
    fraction = 1.0 / (1.0 + math.exp(x * 5))  # sigmoid
    
    return tumor.stiffness_healthy + fraction * (tumor.stiffness_core - tumor.stiffness_healthy)


def is_in_tumor(s: float, tumor: TumorConfig) -> bool:
    """
    Check if arc-length position s is within the tumor stiffness zone.
    Uses the tumor.center_s which should be the 3D-projected arc-length
    (53.7mm from Blender mesh), NOT the legacy 50mm config value.
    The stiffness zone extends ±radius×1.5 from center_s along the artery.
    """
    return abs(s - tumor.center_s) < tumor.radius * 1.5


def cell_at_position(s: float, tumor: TumorConfig, rng, force_healthy: bool = False) -> Tuple[str, float, float]:
    """
    Determine what cell type the bot contacts at position s.
    
    Cell mix in tumor capillaries (from monolith lines 2208-2212):
      25% cancer, 10% healthy, 0.5% WBC, 2% platelet, 62.5% RBC
    
    Returns: (cell_type, cell_stiffness, cell_radius)
    """
    # Cell properties from monolith lines 215-219
    CELLS = {
        'rbc':      (4.0e-6,  26000.0),   # R=4um, E=26kPa
        'wbc':      (6.0e-6,  30000.0),   # R=6um, E=30kPa
        'platelet': (1.5e-6,  5000.0),    # R=1.5um, E=5kPa
        'cancer':   (8.0e-6,  1500.0),    # R=8.0um (OBJ), E=1.5kPa cell modulus (Cross 2007)
        'healthy':  (5.6e-6,  8000.0),    # R=5.6um (OBJ), E=8kPa cell modulus (Discher 2005)
    }
    
    if force_healthy or not is_in_tumor(s, tumor):
        return ('healthy', 2000.0, 6.0e-6)
    
    # Interstitial cell mix (post-fenestration exit into tumor ECM)
    # NO RBCs or platelets — those are intravascular only
    # Mix: 72% cancer, 20% healthy, 5% immune (macrophage/NK), 3% fibroblast
    # Ref: Tumor microenvironment composition (Hanahan & Weinberg 2011)
    roll = rng.random()
    if roll < 0.72:
        ct = 'cancer'
    elif roll < 0.92:
        ct = 'healthy'
    elif roll < 0.97:
        ct = 'wbc'  # tumor-infiltrating immune cells
    else:
        ct = 'healthy'  # fibroblasts (use healthy stiffness)
    
    r, E = CELLS[ct]
    # Add variation (monolith uses uniform noise)
    if ct == 'cancer':
        E *= rng.uniform(0.7, 1.3)
    elif ct == 'healthy':
        E *= rng.uniform(0.5, 1.1)
    
    return (ct, E, r)


class VoxelTumorGrid:
    """
    Represents ~2.2 billion cells in a 1.2cm tumor as density voxels.
    Ported from monolith anls_v34.py (lines 1064-1245).
    
    120³ grid = 1,728,000 voxels, ~48 MB RAM.
    Only materializes cells within activation_radius of bot position.
    
    Cell types per voxel: [cancer, healthy, TAM, neoendo, fibroblast, lysed_cancer, lysed_healthy]
    Density varies by zone: core (hypoxic), viable (cancer-dense), 
    periphery (mixed), margin (healthy-dominant).
    
    Ref: Freitas 1999 Nanomedicine (cell density ~1.5e15/m³)
         Thomlinson & Gray 1955 (perivascular niche <200μm from vessel)
    """
    # Adaptive: voxel size scales with tumor + 10mm healthy margin
    # Grid always 120³ for consistent RAM (~48MB)
    GRID_N = 120
    HEALTHY_MARGIN = 10e-3  # 10mm of healthy tissue around tumor
    ACTIVATION_RADIUS = 150e-6  # 150μm around bot
    CELLS_PER_M3 = 2.5e15  # increased for ~1B cancer target  # Freitas 1999
    CELLS_PER_VOXEL = 150  # default, recomputed in __init__ for adaptive grid

    def __init__(self, center_3d, radius, capillary_positions=None, seed=42,
                 cell_density=None, zone_fractions=None, blob_noise_range=(0.70, 1.30)):
        self.center = np.array(center_3d, dtype=np.float64)
        self.radius = radius
        self.rng = np.random.RandomState(seed)
        
        # Adaptive grid: covers tumor + healthy margin
        self.total_diameter = 2 * radius + self.HEALTHY_MARGIN
        self.VOXEL_SIZE = self.total_diameter / self.GRID_N
        self.CELLS_PER_VOXEL = int(self.CELLS_PER_M3 * self.VOXEL_SIZE**3)
        n = self.GRID_N
        self.grid_n = n
        # [cancer, healthy, TAM, neoendo, fibroblast, lysed_cancer, lysed_healthy]
        self.grid = np.zeros((n, n, n, 7), dtype=np.int32)
        self.cap_positions = capillary_positions or []
        self.blob_range = blob_noise_range
        if cell_density is not None:
            self.CELLS_PER_M3 = cell_density
            self.CELLS_PER_VOXEL = int(cell_density * self.VOXEL_SIZE**3)
        self.custom_zone_fracs = zone_fractions
        self._populate()
        
        self.total_cancer = int(self.grid[:,:,:,0].sum())
        self.total_healthy = int(self.grid[:,:,:,1].sum())
        self.total_cells = int(self.grid[:,:,:,:5].sum())
        self.lysed_cancer = 0
        self.lysed_healthy = 0
        
        ram_mb = self.grid.nbytes / 1e6
        print(f"  VoxelTumorGrid: {self.grid_n}³ voxels, {ram_mb:.1f} MB")
        print(f"    Total: {self.total_cells:,} cells "
              f"({self.total_cancer:,} cancer, {self.total_healthy:,} healthy)")
    
    def _populate(self):
        """Fill grid with cell counts based on zone + capillary proximity.
        Blob geometry with irregular boundary, zone-based density,
        capillary-clustered cancer cells. Vectorized (~5s for 120³)."""
        half = self.total_diameter / 2
        coords = np.arange(self.grid_n)
        ix, iy, iz = np.meshgrid(coords, coords, coords, indexing='ij')
        pos_x = (ix + 0.5) * self.VOXEL_SIZE - half
        pos_y = (iy + 0.5) * self.VOXEL_SIZE - half
        pos_z = (iz + 0.5) * self.VOXEL_SIZE - half
        dist = np.sqrt(pos_x**2 + pos_y**2 + pos_z**2)
        
        # Blob shape: irregular boundary (real sarcomas are lobulated)
        blob_noise = self.rng.uniform(self.blob_range[0], self.blob_range[1], (self.grid_n, self.grid_n, self.grid_n))
        for _ in range(3):
            blob_noise = 0.5 * blob_noise + 0.5 * np.roll(blob_noise, 1, axis=0)
        effective_radius = np.maximum(self.radius * blob_noise, self.VOXEL_SIZE)
        dist_norm = dist / effective_radius
        
        inside_tumor = dist_norm <= 1.3  # tumor + infiltrating margin
        inside = np.ones_like(dist_norm, dtype=bool)  # ALL voxels get cells
        # Everything outside tumor gets healthy tissue
        n_inside = inside_tumor.sum()
        print(f"    Populating {n_inside:,} voxels inside tumor (blob shape)...")
        
        # Capillary proximity: cancer clusters near blood supply (Angiotropism)
        # Ref: Lugassy et al. (Pericytic mimicry) - cells cluster within 20μm of vessel
        cap_boost = np.ones((self.grid_n, self.grid_n, self.grid_n))
        if self.cap_positions:
            for cp_world in self.cap_positions:
                cp_local = np.array(cp_world) - self.center
                d_to_cap = np.sqrt((pos_x - cp_local[0])**2 +
                                   (pos_y - cp_local[1])**2 +
                                   (pos_z - cp_local[2])**2)
                # 4x boost within 20μm (angiotropic niche)
                near_cap = d_to_cap < 20e-6
                cap_boost[near_cap] = np.maximum(cap_boost[near_cap], 4.0)
            print(f"    Angiotropism: 4x boost within 20μm from {len(self.cap_positions)} vessel termini")
        
        # Base cell counts with variation
        n_cells = (self.CELLS_PER_VOXEL *
                   self.rng.uniform(0.7, 1.3, (self.grid_n, self.grid_n, self.grid_n)))
        
        # Zone masks
        core = inside_tumor & (dist_norm <= 0.4)      # necrotic core
        viable = inside_tumor & (dist_norm > 0.4) & (dist_norm <= 0.7)
        periph = inside_tumor & (dist_norm > 0.7) & (dist_norm <= 1.0)
        margin = inside_tumor & (dist_norm > 1.0)
        # NEW: healthy tissue zone outside tumor entirely
        healthy_zone = ~inside_tumor
        
        n_cells[core] *= 0.6  # necrotic core has fewer cells  # fewer cells in hypoxic core
        
        # Zone fractions: [cancer, healthy, TAM, neoendo, fibroblast]
        # Zone fractions: [cancer, healthy, TAM, neoendo, fibroblast]
        # Realistic: ~2-3:1 healthy:cancer overall (sarcoma histology)
        # Cancer concentrated in viable zone, healthy throughout
        # Fractions: [cancer, healthy, TAM, neoendo, fibroblast] — must sum to 1.0
        zone_fracs = {
            'core':   [0.25, 0.15, 0.20, 0.03, 0.07],  # sum=0.70 (30% void = necrosis)
            'viable': [0.70, 0.08, 0.08, 0.06, 0.08],  # sum=1.00 (was 0.95 — fixed)
            'periph': [0.45, 0.20, 0.10, 0.05, 0.10],  # sum=0.90 (10% void = ECM gaps)
            'margin': [0.05, 0.65, 0.05, 0.02, 0.20],  # sum=0.97 (3% void)
        }
        for zone_name, mask, fracs in [
            ('core', core, zone_fracs['core']),
            ('viable', viable, zone_fracs['viable']),
            ('periph', periph, zone_fracs['periph']),
            ('margin', margin, zone_fracs['margin']),
            ('healthy', healthy_zone, [0.00, 0.85, 0.02, 0.00, 0.13]),  # pure healthy tissue
        ]:
            for ci, frac in enumerate(fracs):
                base_count = (n_cells[mask] * frac)
                if ci == 0:  # cancer: apply capillary boost
                    base_count *= cap_boost[mask]
                self.grid[:,:,:,ci][mask] = base_count.astype(np.int32)
    
    def _pos_to_voxel(self, world_pos):
        """Convert world 3D position to voxel indices."""
        local = np.array(world_pos) - self.center + self.total_diameter / 2
        idx = (local / self.VOXEL_SIZE).astype(int)
        return np.clip(idx, 0, self.grid_n - 1)
    
    def activate_cells(self, bot_pos_3d, n_max=500):
        """Return cell list within activation radius of bot. Targeted loading."""
        # Return empty if outside tumor
        dist = np.linalg.norm(np.array(bot_pos_3d) - self.center)
        if dist > self.radius * 1.5:
            return []
        vox = self._pos_to_voxel(bot_pos_3d)
        r_vox = max(1, int(self.ACTIVATION_RADIUS / self.VOXEL_SIZE))
        cells = []
        
        for dx in range(-r_vox, r_vox + 1):
            for dy in range(-r_vox, r_vox + 1):
                for dz in range(-r_vox, r_vox + 1):
                    jx = vox[0]+dx; jy = vox[1]+dy; jz = vox[2]+dz
                    if not (0 <= jx < self.grid_n and 0 <= jy < self.grid_n
                            and 0 <= jz < self.grid_n):
                        continue
                    counts = self.grid[jx, jy, jz]
                    alive_cancer = counts[0] - counts[5]
                    alive_healthy = counts[1] - counts[6]
                    if alive_cancer > 0:
                        cells.append(('cancer', alive_cancer, jx, jy, jz))
                    if alive_healthy > 0:
                        cells.append(('healthy', alive_healthy, jx, jy, jz))
                    if counts[3] > 0:  # neoendo
                        cells.append(('neoendo', int(counts[3]), jx, jy, jz))
        
        if len(cells) > n_max:
            cells = sorted(cells, key=lambda c: c[1], reverse=True)[:n_max]
        return cells
    
    def record_lysis(self, bot_pos_3d, cell_type='cancer', count=1):
        """Record lysis event in voxel grid."""
        vox = self._pos_to_voxel(bot_pos_3d)
        jx, jy, jz = vox
        if cell_type == 'cancer':
            self.grid[jx, jy, jz, 5] = min(self.grid[jx, jy, jz, 5] + count,
                                             self.grid[jx, jy, jz, 0])
            self.lysed_cancer += count
        elif cell_type == 'healthy':
            self.grid[jx, jy, jz, 6] = min(self.grid[jx, jy, jz, 6] + count,
                                             self.grid[jx, jy, jz, 1])
            self.lysed_healthy += count
    
    def stats(self):
        return {
            'total_cells': self.total_cells,
            'total_cancer': self.total_cancer,
            'total_healthy': self.total_healthy,
            'lysed_cancer': self.lysed_cancer,
            'lysed_healthy': self.lysed_healthy,
            'pct_cancer_lysed': self.lysed_cancer / max(self.total_cancer, 1) * 100,
            'grid_voxels': self.grid_n**3,
            'ram_mb': self.grid.nbytes / 1e6,
        }


# Keep old VoxelGrid as alias for backward compatibility
VoxelGrid = VoxelTumorGrid
