"""
ANLS Lysis Model — Cumulative Fatigue
======================================
Kill mechanism: stress x time accumulates across contacts,
decays by 0.97 per step between contacts.
"""
import math
from dataclasses import dataclass, field
from typing import List, Optional, Dict

from constants import (
    BOT_R, DT,
    LYSIS_CANCER_PA, LYSIS_CANCER_TIME,
    LYSIS_HEALTHY_PA, LYSIS_HEALTHY_TIME,
    K_PER_CELL, K_DANGER_MMOL_L, RENAL_CLEARANCE,
    DLC_AMPLIFICATION,
)
from forces import hertzian_contact_stress, dlc_amplified_stress

FATIGUE_THRESH_CANCER = LYSIS_CANCER_PA * LYSIS_CANCER_TIME
FATIGUE_THRESH_HEALTHY = LYSIS_HEALTHY_PA * LYSIS_HEALTHY_TIME
FATIGUE_THRESH_BLOOD = FATIGUE_THRESH_HEALTHY * 2
FATIGUE_THRESH_NEOENDO = 30e3 * 0.2
FATIGUE_DECAY = 0.97

FATIGUE_THRESHOLDS = {
    "cancer": FATIGUE_THRESH_CANCER,
    "healthy": FATIGUE_THRESH_HEALTHY,
    "rbc": FATIGUE_THRESH_BLOOD,
    "wbc": FATIGUE_THRESH_BLOOD,
    "platelet": FATIGUE_THRESH_BLOOD,
    "neoendo": FATIGUE_THRESH_NEOENDO,
}


@dataclass
class LysisEvent:
    time: float
    position_s: float
    cell_type: str
    stress_pa: float
    cumulative_fatigue: float = 0.0
    bot_id: int = 0


@dataclass
class CellFatigue:
    cell_type: str
    threshold: float
    cumulative: float = 0.0
    lysed: bool = False
    n_contacts: int = 0


class FatigueField:
    def __init__(self):
        self.cells: Dict[int, CellFatigue] = {}
        self.next_id: int = 0

    def get_or_create(self, cell_type: str) -> int:
        cell_id = self.next_id
        self.next_id += 1
        threshold = FATIGUE_THRESHOLDS.get(cell_type, FATIGUE_THRESH_HEALTHY)
        self.cells[cell_id] = CellFatigue(cell_type=cell_type, threshold=threshold)
        return cell_id

    def accumulate(self, cell_id: int, stress_dlc: float, dt: float) -> bool:
        if cell_id not in self.cells:
            return False
        cell = self.cells[cell_id]
        if cell.lysed:
            return False
        cell.cumulative += stress_dlc * dt
        cell.n_contacts += 1
        if cell.cumulative >= cell.threshold:
            cell.lysed = True
            return True
        return False

    def decay_all(self):
        for cell in self.cells.values():
            if not cell.lysed:
                cell.cumulative *= FATIGUE_DECAY

    def stats(self) -> dict:
        lysed = [c for c in self.cells.values() if c.lysed]
        return {
            "total_cells_contacted": len(self.cells),
            "cancer_kills": sum(1 for c in lysed if c.cell_type == "cancer"),
            "healthy_kills": sum(1 for c in lysed if c.cell_type == "healthy"),
            "blood_kills": sum(1 for c in lysed if c.cell_type in ("rbc", "wbc", "platelet")),
            "total_kills": len(lysed),
        }


# DEPRECATED: check_lysis replaced by FatigueField — not called from sim_engine
def check_lysis(stress, contact_time, cell_type):
    if cell_type == "cancer":
        return stress >= LYSIS_CANCER_PA and contact_time >= LYSIS_CANCER_TIME
    elif cell_type == "healthy":
        return stress >= LYSIS_HEALTHY_PA and contact_time >= LYSIS_HEALTHY_TIME
    return False


@dataclass
class KPotassiumTracker:
    total_released_mol: float = 0.0
    total_cleared_mol: float = 0.0
    blood_volume_L: float = 5.0

    def release(self, n_cells: int):
        self.total_released_mol += n_cells * K_PER_CELL

    def clear(self, dt: float):
        self.total_cleared_mol += RENAL_CLEARANCE * (dt / 60.0)

    def concentration_mmol_L(self) -> float:
        net_mol = max(0, self.total_released_mol - self.total_cleared_mol)
        return (net_mol / self.blood_volume_L) * 1000

    def safety_ratio(self) -> float:
        conc = self.concentration_mmol_L()
        if conc <= 1e-20:
            return float("inf")
        return K_DANGER_MMOL_L / conc

    def is_safe(self) -> bool:
        return self.concentration_mmol_L() < K_DANGER_MMOL_L


def compute_contact_stress(E_cell, R_cell, overlap):
    from constants import E_DLC
    base = hertzian_contact_stress(E_DLC, E_cell, BOT_R, R_cell, overlap)
    return dlc_amplified_stress(base, DLC_AMPLIFICATION)


def capillary_squeeze_contact(bot_radius, cap_radius, max_overlap=3e-6):
    cell_r = 7.5e-6
    sum_radii = bot_radius + cell_r
    if sum_radii <= cap_radius:
        return 0.0
    return min(sum_radii - cap_radius, max_overlap)  # monolith line 2559: cap at 3um


def contact_probability(squeeze_ratio):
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
    cancer_kills: int = 0
    healthy_kills: int = 0
    events: list = field(default_factory=list)
    k_tracker: KPotassiumTracker = field(default_factory=KPotassiumTracker)
    fatigue_field: FatigueField = field(default_factory=FatigueField)

    def record_kill(self, event: LysisEvent):
        self.events.append(event)
        if event.cell_type == "cancer":
            self.cancer_kills += 1
        else:
            self.healthy_kills += 1
        self.k_tracker.release(1)

    def selectivity(self) -> float:
        total = self.cancer_kills + self.healthy_kills
        if total == 0:
            return 0.0
        return self.cancer_kills / total * 100

    def summary(self) -> dict:
        return {
            "cancer_kills": self.cancer_kills,
            "healthy_kills": self.healthy_kills,
            "selectivity_pct": self.selectivity(),
            "k_concentration_mmol_L": self.k_tracker.concentration_mmol_L(),
            "k_safety_ratio": self.k_tracker.safety_ratio(),
            "k_safe": self.k_tracker.is_safe(),
            "fatigue_stats": self.fatigue_field.stats(),
        }
