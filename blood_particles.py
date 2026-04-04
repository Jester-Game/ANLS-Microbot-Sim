"""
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
    print("\n=== Blood Particle System Test ===")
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
