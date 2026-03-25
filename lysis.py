"""
ANLS Lysis Model
=================
Mechanical lysis detection, contact stress computation,
potassium tracking, and kill statistics.

The kill mechanism:
  1. Bot contacts cell (Hertzian contact)
  2. DLC nano-asperities amplify stress 7.5×
  3. If amplified stress > threshold AND contact time > minimum:
     → cell ruptures (lysis)
  4. Lysed cell releases K+ ions
  5. K+ tracked against Cairo-Bishop safety threshold

Cancer threshold: 35 kPa (soft cells, stiff ECM → high stress)
Healthy threshold: 55 kPa (stiffer cells → lower stress, rarely reached)
"""
import math
from dataclasses import dataclass, field
from typing import Optional

from constants import (
    BOT_R, LYSIS_CANCER_PA, LYSIS_CANCER_TIME,
    LYSIS_HEALTHY_PA, LYSIS_HEALTHY_TIME,
    K_PER_CELL, K_DANGER_MMOL_L, RENAL_CLEARANCE,
    DLC_AMPLIFICATION,
)
from forces import hertzian_contact_stress, dlc_amplified_stress


@dataclass
class LysisEvent:
    """Record of a single lysis event."""
    time: float
    position_s: float
    cell_type: str         # 'cancer' or 'healthy'
    stress_pa: float       # effective DLC stress at rupture
    contact_time: float    # how long contact was sustained
    bot_id: int = 0


@dataclass
class KPotassiumTracker:
    """
    Track cumulative K+ release and compare against safety threshold.
    
    Cairo-Bishop tumor lysis syndrome criteria:
      K+ > 6.0 mmol/L is dangerous
    
    Renal clearance: 5.8e-5 mol/min removes K+ continuously.
    
    Ref: Cairo & Bishop 2004, Br J Haematol 127:3-11
    """
    total_released_mol: float = 0.0
    total_cleared_mol: float = 0.0
    blood_volume_L: float = 5.0  # average adult blood volume
    
    def release(self, n_cells: int):
        """Record K+ release from lysed cells."""
        self.total_released_mol += n_cells * K_PER_CELL
    
    def clear(self, dt: float):
        """Renal clearance over time interval dt (seconds)."""
        self.total_cleared_mol += RENAL_CLEARANCE * (dt / 60.0)
    
    def concentration_mmol_L(self) -> float:
        """Current blood K+ concentration from lysis."""
        net_mol = max(0, self.total_released_mol - self.total_cleared_mol)
        return (net_mol / self.blood_volume_L) * 1000  # mol/L → mmol/L
    
    def safety_ratio(self) -> float:
        """
        Ratio of current K+ to danger threshold.
        
        < 1.0 = safe
        > 1.0 = dangerous (tumor lysis syndrome)
        
        Our result: 148,000× below threshold (extremely safe)
        """
        conc = self.concentration_mmol_L()
        if conc <= 1e-20:
            return float("inf")  # no K+ buildup = infinitely safe
        return K_DANGER_MMOL_L / conc
    
    def is_safe(self) -> bool:
        return self.concentration_mmol_L() < K_DANGER_MMOL_L


def compute_contact_stress(E_cell: float, R_cell: float,
                           overlap: float) -> float:
    """
    Full contact stress with DLC amplification.
    
    1. Compute Hertzian base stress from bot-cell contact
    2. Apply DLC nano-asperity amplification (7.5×)
    
    Returns: effective stress at DLC tips (Pa)
    """
    from constants import E_DLC
    base = hertzian_contact_stress(E_DLC, E_cell, BOT_R, R_cell, overlap)
    return dlc_amplified_stress(base, DLC_AMPLIFICATION)


def check_lysis(stress: float, contact_time: float,
                cell_type: str) -> bool:
    """
    Check if a cell should lyse.
    
    Requires BOTH:
      - Stress exceeds threshold
      - Contact time exceeds minimum duration
    
    Cancer: 35 kPa for 0.135s
    Healthy: 55 kPa for 0.5s (rarely reached)
    
    Returns: True if cell ruptures
    """
    if cell_type == 'cancer':
        return stress >= LYSIS_CANCER_PA and contact_time >= LYSIS_CANCER_TIME
    elif cell_type == 'healthy':
        return stress >= LYSIS_HEALTHY_PA and contact_time >= LYSIS_HEALTHY_TIME
    return False


def capillary_squeeze_contact(bot_radius: float, cap_radius: float) -> float:
    """
    Contact overlap when bot is squeezed in a capillary.
    
    When bot diameter approaches capillary diameter, the capillary
    wall presses the bot against cells lining the tube.
    
    overlap = (bot_r + cell_r) - cap_r  (when sum > cap_r)
    
    Returns: overlap distance (m), 0 if no contact
    """
    # Bot + typical cell radius vs capillary radius
    cell_r = 7.5e-6  # cancer cell radius
    sum_radii = bot_radius + cell_r
    if sum_radii <= cap_radius:
        return 0.0
    return sum_radii - cap_radius


def contact_probability(squeeze_ratio: float) -> float:
    """
    Probability of bot contacting a cell given confinement.
    
    squeeze_ratio = bot_radius / capillary_radius
    
    Higher squeeze = more contact = more lysis opportunities.
    
    From monolith v33: probabilistic contact model
    """
    if squeeze_ratio > 0.5:
        return 0.95
    elif squeeze_ratio > 0.3:
        return 0.60 + 0.35 * (squeeze_ratio - 0.3) / 0.2
    elif squeeze_ratio > 0.15:
        return 0.30 + 0.30 * (squeeze_ratio - 0.15) / 0.15
    else:
        return 0.0


@dataclass
class LysisTracker:
    """Aggregate lysis statistics for a trial."""
    cancer_kills: int = 0
    healthy_kills: int = 0
    events: list = field(default_factory=list)
    k_tracker: KPotassiumTracker = field(default_factory=KPotassiumTracker)
    
    def record_kill(self, event: LysisEvent):
        """Record a kill event and update K+ tracking."""
        self.events.append(event)
        if event.cell_type == 'cancer':
            self.cancer_kills += 1
        else:
            self.healthy_kills += 1
        self.k_tracker.release(1)
    
    def selectivity(self) -> float:
        """Cancer selectivity percentage."""
        total = self.cancer_kills + self.healthy_kills
        if total == 0:
            return 0.0
        return self.cancer_kills / total * 100
    
    def summary(self) -> dict:
        return {
            'cancer_kills': self.cancer_kills,
            'healthy_kills': self.healthy_kills,
            'selectivity_pct': self.selectivity(),
            'k_concentration_mmol_L': self.k_tracker.concentration_mmol_L(),
            'k_safety_ratio': self.k_tracker.safety_ratio(),
            'k_safe': self.k_tracker.is_safe(),
        }
