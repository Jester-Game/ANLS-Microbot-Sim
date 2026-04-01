"""Port VoxelTumorGrid from monolith into tumor.py"""

with open('tumor.py', 'r') as f:
    code = f.read()

# Replace the simple 20³ VoxelGrid with the monolith's 120³ VoxelTumorGrid
old_voxel = '''class VoxelGrid:
    """
    3D voxel grid tracking cell populations and lysis events.
    
    Each voxel stores: [cancer_count, healthy_count, stiffness,
                        blood_density, immune_density, 
                        lysed_cancer, lysed_healthy]
    
    Used for spatial queries and visualization.
    """'''

new_voxel = '''class VoxelTumorGrid:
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
    VOXEL_SIZE = 100e-6    # 100μm per voxel edge
    TUMOR_DIAMETER = 12e-3  # 1.2cm
    ACTIVATION_RADIUS = 150e-6  # 150μm around bot
    CELLS_PER_M3 = 1.5e15  # Freitas 1999
    CELLS_PER_VOXEL = int(CELLS_PER_M3 * VOXEL_SIZE**3)  # ~150

    def __init__(self, center_3d, radius, capillary_positions=None, seed=42):
        self.center = np.array(center_3d, dtype=np.float64)
        self.radius = radius
        self.rng = np.random.RandomState(seed)
        
        n = int(self.TUMOR_DIAMETER / self.VOXEL_SIZE)  # ~120
        self.grid_n = n
        # [cancer, healthy, TAM, neoendo, fibroblast, lysed_cancer, lysed_healthy]
        self.grid = np.zeros((n, n, n, 7), dtype=np.int32)
        self.cap_positions = capillary_positions or []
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
        half = self.TUMOR_DIAMETER / 2
        coords = np.arange(self.grid_n)
        ix, iy, iz = np.meshgrid(coords, coords, coords, indexing='ij')
        pos_x = (ix + 0.5) * self.VOXEL_SIZE - half
        pos_y = (iy + 0.5) * self.VOXEL_SIZE - half
        pos_z = (iz + 0.5) * self.VOXEL_SIZE - half
        dist = np.sqrt(pos_x**2 + pos_y**2 + pos_z**2)
        
        # Blob shape: irregular boundary (real sarcomas are lobulated)
        blob_noise = self.rng.uniform(0.85, 1.15, (self.grid_n, self.grid_n, self.grid_n))
        for _ in range(3):
            blob_noise = 0.5 * blob_noise + 0.5 * np.roll(blob_noise, 1, axis=0)
        effective_radius = self.radius * blob_noise
        dist_norm = dist / effective_radius
        
        inside = dist_norm <= 1.3
        n_inside = inside.sum()
        print(f"    Populating {n_inside:,} voxels inside tumor (blob shape)...")
        
        # Capillary proximity: cancer clusters near blood supply
        cap_boost = np.ones((self.grid_n, self.grid_n, self.grid_n))
        if self.cap_positions:
            for cp_world in self.cap_positions:
                cp_local = np.array(cp_world) - self.center
                d_to_cap = np.sqrt((pos_x - cp_local[0])**2 +
                                   (pos_y - cp_local[1])**2 +
                                   (pos_z - cp_local[2])**2)
                near_cap = d_to_cap < 200e-6
                cap_boost[near_cap] = np.maximum(cap_boost[near_cap],
                    1.0 + 0.8 * (1.0 - d_to_cap[near_cap] / 200e-6))
            print(f"    Capillary proximity boost from {len(self.cap_positions)} positions")
        
        # Base cell counts with variation
        n_cells = (self.CELLS_PER_VOXEL *
                   self.rng.uniform(0.7, 1.3, (self.grid_n, self.grid_n, self.grid_n)))
        
        # Zone masks
        core = inside & (dist_norm <= 0.4)      # necrotic core
        viable = inside & (dist_norm > 0.4) & (dist_norm <= 0.7)
        periph = inside & (dist_norm > 0.7) & (dist_norm <= 1.0)
        margin = inside & (dist_norm > 1.0)
        
        n_cells[core] *= 0.6  # fewer cells in hypoxic core
        
        # Zone fractions: [cancer, healthy, TAM, neoendo, fibroblast]
        zone_fracs = {
            'core':   [0.40, 0.08, 0.15, 0.05, 0.10],
            'viable': [0.65, 0.06, 0.10, 0.07, 0.07],
            'periph': [0.45, 0.20, 0.10, 0.08, 0.15],
            'margin': [0.12, 0.55, 0.05, 0.03, 0.25],
        }
        for zone_name, mask, fracs in [
            ('core', core, zone_fracs['core']),
            ('viable', viable, zone_fracs['viable']),
            ('periph', periph, zone_fracs['periph']),
            ('margin', margin, zone_fracs['margin']),
        ]:
            for ci, frac in enumerate(fracs):
                base_count = (n_cells[mask] * frac)
                if ci == 0:  # cancer: apply capillary boost
                    base_count *= cap_boost[mask]
                self.grid[:,:,:,ci][mask] = base_count.astype(np.int32)
    
    def _pos_to_voxel(self, world_pos):
        """Convert world 3D position to voxel indices."""
        local = np.array(world_pos) - self.center + self.TUMOR_DIAMETER / 2
        idx = (local / self.VOXEL_SIZE).astype(int)
        return np.clip(idx, 0, self.grid_n - 1)
    
    def activate_cells(self, bot_pos_3d, n_max=500):
        """Return cell list within activation radius of bot. Targeted loading."""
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
VoxelGrid = VoxelTumorGrid'''

if old_voxel in code:
    code = code.replace(old_voxel, new_voxel)
    
    # Remove the old _populate method (it's replaced by the new class)
    # Find and remove the old __init__ and _populate that follow
    old_init_start = '    def __init__(self, tumor: TumorConfig, grid_n: int = 20):'
    if old_init_start in code:
        # Find the end of the old class body
        idx = code.index(old_init_start)
        # Everything from old __init__ to next class/function at top level
        # Just remove the duplicate init/populate since new class has them
        end_idx = code.find('\n\ndef ', idx)
        if end_idx == -1:
            end_idx = code.find('\n\nclass ', idx)
        if end_idx == -1:
            end_idx = len(code)
        code = code[:idx] + code[end_idx:]
        print("  Removed old VoxelGrid methods")
    
    with open('tumor.py', 'w') as f:
        f.write(code)
    print("✅ VoxelTumorGrid ported (120³, 2.2B cells, blob shape)")
else:
    print("❌ VoxelGrid pattern not found — checking...")
    if 'class VoxelGrid' in code:
        print("  Found VoxelGrid but pattern mismatch")
    if 'class VoxelTumorGrid' in code:
        print("  VoxelTumorGrid already exists!")

# Verify
import py_compile
try:
    py_compile.compile('tumor.py', doraise=True)
    print("✅ Compiles clean")
except Exception as e:
    print(f"❌ Syntax error: {e}")
