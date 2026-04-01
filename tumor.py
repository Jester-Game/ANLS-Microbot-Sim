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
    center_r_offset: float = 3.6e-3  # tumor center offset from artery wall (60% of 6mm radius)
    center_theta: float = 0.0  # angular position of tumor center
    radius: float = TUMOR_RADIUS
    stiffness_core: float = TUMOR_STIFFNESS   # 12 kPa
    stiffness_healthy: float = HEALTHY_STIFFNESS  # 500 Pa
    n_cancer_cells: int = 80000
    n_healthy_cells: int = 30000
    # Cell properties
    cancer_cell_radius: float = 7.5e-6    # ~15μm diameter
    healthy_cell_radius: float = 5.0e-6   # ~10μm diameter
    cancer_cell_stiffness: float = 5000.0  # Pa (E_CANCER from monolith)
    healthy_cell_stiffness: float = 2000.0  # Pa (E_HEALTHY from monolith)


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
    """Check if position s is within tumor boundary."""
    return abs(s - tumor.center_s) < tumor.radius


def cell_at_position(s: float, tumor: TumorConfig, rng) -> Tuple[str, float, float]:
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
        'cancer':   (8.5e-6,  5000.0),    # R=8.5um, E=5kPa
        'healthy':  (6.0e-6,  2000.0),    # R=6um, E=2kPa
    }
    
    if not is_in_tumor(s, tumor):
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


class VoxelGrid:
    """
    3D voxel grid tracking cell populations and lysis events.
    
    Each voxel stores: [cancer_count, healthy_count, stiffness,
                        blood_density, immune_density, 
                        lysed_cancer, lysed_healthy]
    
    Used for spatial queries and visualization.
    """
    def __init__(self, tumor: TumorConfig, grid_n: int = 20):
        self.tumor = tumor
        self.grid_n = grid_n
        self.grid = np.zeros((grid_n, grid_n, grid_n, 7))
        self.total_cancer = 0
        self.total_healthy = 0
        self.lysed_cancer = 0
        self.lysed_healthy = 0
        self._populate(tumor)
    
    def _populate(self, tumor: TumorConfig):
        """Fill grid with cell populations based on tumor geometry."""
        n = self.grid_n
        for ix in range(n):
            for iy in range(n):
                for iz in range(n):
                    # Map voxel to distance from tumor center
                    fx = (ix - n/2) / (n/2) * tumor.radius * 1.5
                    fy = (iy - n/2) / (n/2) * tumor.radius * 1.5
                    fz = (iz - n/2) / (n/2) * tumor.radius * 1.5
                    dist = math.sqrt(fx**2 + fy**2 + fz**2)
                    
                    if dist < tumor.radius:
                        # Cancer zone
                        density = 1.0 - (dist / tumor.radius) * 0.5
                        self.grid[ix, iy, iz, 0] = int(50 * density)  # cancer
                        self.grid[ix, iy, iz, 1] = int(5 * density)   # healthy
                        self.grid[ix, iy, iz, 2] = tumor.stiffness_core
                    else:
                        self.grid[ix, iy, iz, 1] = 10  # healthy cells
                        self.grid[ix, iy, iz, 2] = tumor.stiffness_healthy
        
        self.total_cancer = int(self.grid[:,:,:,0].sum())
        self.total_healthy = int(self.grid[:,:,:,1].sum())
    
    def record_lysis(self, cell_type: str, count: int = 1):
        """Record a lysis event."""
        if cell_type == 'cancer':
            self.lysed_cancer += count
        elif cell_type == 'healthy':
            self.lysed_healthy += count
    
    def selectivity(self) -> float:
        """
        Cancer selectivity ratio.
        
        selectivity = cancer_kills / (cancer_kills + healthy_kills)
        
        Target: >99.99% (172,176 cancer, 1 healthy from verified runs)
        """
        total = self.lysed_cancer + self.lysed_healthy
        if total == 0:
            return 0.0
        return self.lysed_cancer / total
    
    def stats(self) -> dict:
        return {
            'total_cancer': self.total_cancer,
            'total_healthy': self.total_healthy,
            'lysed_cancer': self.lysed_cancer,
            'lysed_healthy': self.lysed_healthy,
            'selectivity': self.selectivity(),
            'pct_cancer_lysed': self.lysed_cancer / max(self.total_cancer, 1) * 100,
        }
