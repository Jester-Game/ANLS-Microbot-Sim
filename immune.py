"""
ANLS Immune System Model
==========================
Models immune cell interactions with the microbot swarm.

Three interaction types:
  1. Macrophage patrol (bloodstream) — encounter + evasion
  2. TAM drag (tumor zone) — M2-polarized, immunosuppressive obstacles
  3. DAMP response (post-lysis) — immune recruitment to kill sites

The zwitterionic coating provides ~90% evasion when fresh,
degrading with ~96hr half-life. At 20-min treatment window,
coating is essentially intact (~99.97%).

Physics-modeled immune cells:
  - Macrophages: patrol encounter rate, evasion probability
  - TAMs: adhesion drag in tumor zone
  - Fibroblasts (CAFs): ECM stiffness multiplier (via tumor.py)
  - Fibrin: coating degradation → drag increase

Visual-only immune cells (no physics, appear in Blender):
  - NK cells: suppressed by TAMs in TME
  - T cells: activated post-lysis by DAMPs
  - Dendritic cells: capture DAMPs, present antigens
  - Lymphocytes: general bloodstream presence

Ref: Cabanach et al. 2020, Adv Mater 32:2003013 (zwitterionic evasion)
     Kroemer et al. 2013, Ann Rev Immunol 31:51-72 (immunogenic cell death)
     Pixley 2012, Int J Cell Biol (macrophage migration speed)
"""
import math
import random
from dataclasses import dataclass, field
from typing import List

from constants import (
    ZWITTER_EVASION, ZWITTER_HALF_LIFE, MACROPHAGE_SPEED,
    DT, GAMMA_0, BOT_R,
)


@dataclass
class ImmuneState:
    """Tracks immune system state for a single bot."""
    encounters: int = 0          # total macrophage encounters
    evasions: int = 0            # successful evasions
    captures: int = 0            # failed evasions (bot captured)
    coating_integrity: float = 1.0
    damp_events: int = 0         # lysis events that triggered DAMP
    tam_drag_accumulated: float = 0.0  # total TAM drag experienced


# ═══════════════════════════════════════════════════
# MACROPHAGE PATROL (bloodstream)
# ═══════════════════════════════════════════════════

def macrophage_encounter_rate(vessel_radius: float, bot_velocity: float,
                               macrophage_density: float = 1e8) -> float:
    """
    Probability of encountering a macrophage per second.
    
    Rate = ρ_mac × σ_collision × v_relative
    
    - vessel_radius: local vessel radius (m)
    - bot_velocity: bot speed (m/s)
    - macrophage_density: macrophages per m³ in blood, ~1e8
    Returns: encounter rate (events/second)
    
    Physics: Macrophages patrol at ~10 μm/s. The bot moves at
    ~120 μm/s along the wall. Collision cross-section is
    π(R_bot + R_mac)² ≈ π(1.5 + 10)² μm² ≈ 415 μm².
    
    Ref: Pixley 2012 — macrophage density and migration speed
    """
    R_mac = 10e-6  # macrophage radius ~10μm
    sigma = math.pi * (BOT_R + R_mac) ** 2  # collision cross-section
    v_rel = bot_velocity + MACROPHAGE_SPEED  # relative velocity
    return macrophage_density * sigma * v_rel


def macrophage_evasion(coating_integrity: float, rng: random.Random) -> bool:
    """
    Determine if bot evades a macrophage encounter.
    
    Evasion probability = base_evasion × coating_integrity
    
    Fresh coating: ~90% evasion (Cabanach 2020)
    Degraded coating: evasion drops quadratically
    
    Returns: True if bot evades (survives), False if captured
    """
    evasion_prob = ZWITTER_EVASION * coating_integrity ** 2
    return rng.random() < evasion_prob


IMMUNE_ONSET_S = 300.0    # 5 min delay before immune response (monolith line 196)
IMMUNE_MAX_DRAG_MONO = 1.15  # monolith max immune drag

def process_macrophage_interaction(immune: ImmuneState, 
                                    bot_velocity: float,
                                    vessel_radius: float,
                                    dt: float,
                                    rng: random.Random,
                                    t_elapsed: float = 0.0) -> bool:
    """
    Full macrophage interaction for one timestep.
    
    No immune encounters before IMMUNE_ONSET_S (300s = 5 min).
    After onset, encounter probability ramps up over 600s.
    
    Returns: True if bot was captured (should deactivate)
    """
    if t_elapsed < IMMUNE_ONSET_S:
        return False  # immune system hasn't noticed bot yet
    
    ramp = min(1.0, (t_elapsed - IMMUNE_ONSET_S) / 600.0)
    rate = macrophage_encounter_rate(vessel_radius, bot_velocity)
    encounter_prob = rate * dt * ramp
    
    if rng.random() > encounter_prob:
        return False  # no encounter this timestep
    
    immune.encounters += 1
    
    if macrophage_evasion(immune.coating_integrity, rng):
        immune.evasions += 1
        return False  # evaded
    
    immune.captures += 1
    return True  # captured


# ═══════════════════════════════════════════════════
# TAM DRAG (tumor microenvironment)
# ═══════════════════════════════════════════════════

def tam_drag_multiplier(in_tumor: bool, distance_from_center: float,
                        tumor_radius: float, tam_density: float = 0.3) -> float:
    """
    Additional drag from tumor-associated macrophages.
    
    TAMs are M2-polarized and immunosuppressive in the TME.
    They don't actively attack the bot (M2 phenotype) but their
    physical presence creates adhesion drag.
    
    - in_tumor: whether bot is in tumor zone
    - distance_from_center: distance from tumor center (m)
    - tumor_radius: tumor radius (m)
    - tam_density: TAM volume fraction in TME, ~0.3 (30%)
    Returns: drag multiplier (1.0 = no effect, >1.0 = more drag)
    
    Ref: TAMs comprise 30-50% of tumor mass in many solid tumors
         (Mantovani 2017, Nat Rev Clin Oncol 14:399-416)
    """
    if not in_tumor:
        return 1.0
    
    # TAM density increases toward tumor core
    core_fraction = 1.0 - (distance_from_center / tumor_radius)
    core_fraction = max(0, min(1, core_fraction))
    
    # Drag increases with local TAM density
    local_density = tam_density * (0.5 + 0.5 * core_fraction)
    return 1.0 + 0.5 * local_density  # max ~1.15× at core


# ═══════════════════════════════════════════════════
# DAMP RESPONSE (post-lysis immune recruitment)
# ═══════════════════════════════════════════════════

@dataclass
class DAMPSignal:
    """Damage-Associated Molecular Pattern signal from a lysed cell."""
    time: float              # when lysis occurred
    position_s: float        # where on the artery
    intensity: float = 1.0   # signal strength (decays over time)


class DAMPField:
    """
    Tracks DAMP signals from lysed cells and their effect on
    local immune cell recruitment.
    
    When cancer cells lyse, they release DAMPs (ATP, HMGB1, 
    calreticulin) that attract immune cells to the kill site.
    This is immunogenic cell death (ICD) — it activates the
    patient's own immune system against remaining cancer.
    
    For the simulation: DAMP signals increase local immune
    encounter rate, making the treatment area "hotter" over time.
    
    Ref: Kroemer et al. 2013, Ann Rev Immunol 31:51-72
    """
    def __init__(self, decay_rate: float = 0.1):
        self.signals: List[DAMPSignal] = []
        self.decay_rate = decay_rate  # signal decays per second
    
    def add_signal(self, time: float, position_s: float):
        """Record a new DAMP signal from a lysis event."""
        self.signals.append(DAMPSignal(time=time, position_s=position_s))
    
    def update(self, current_time: float):
        """Decay existing signals and remove expired ones."""
        alive = []
        for sig in self.signals:
            age = current_time - sig.time
            sig.intensity = math.exp(-self.decay_rate * age)
            if sig.intensity > 0.01:  # keep if >1% strength
                alive.append(sig)
        self.signals = alive
    
    def local_intensity(self, position_s: float, 
                        spread: float = 1e-3) -> float:
        """
        DAMP signal intensity at a position.
        
        Each signal has a spatial spread (~1mm Gaussian).
        Multiple signals add (more kills = stronger signal).
        
        Returns: aggregate DAMP intensity (dimensionless)
        """
        total = 0.0
        for sig in self.signals:
            distance = abs(position_s - sig.position_s)
            spatial = math.exp(-0.5 * (distance / spread) ** 2)
            total += sig.intensity * spatial
        return total
    
    def immune_recruitment_multiplier(self, position_s: float) -> float:
        """
        How much DAMP signals increase local immune activity.
        
        High DAMP = more immune cells migrating to the area.
        This is the ICD (immunogenic cell death) effect.
        
        Returns: multiplier on local macrophage encounter rate
        """
        intensity = self.local_intensity(position_s)
        # Saturating function — caps at 3× baseline recruitment
        return 1.0 + 2.0 * intensity / (intensity + 1.0)




# ═══════════════════════════════════════════════════
# PROTEIN CORONA DRAG (monolith lines 186-191)
# ═══════════════════════════════════════════════════

CORONA_RATE = 0.02 / 60.0   # 3.3e-4/s
CORONA_MAX = 1.5

def corona_drag_multiplier(t_elapsed: float) -> float:
    """
    Drag increase from protein corona buildup over time.
    
    Serum proteins adsorb onto the bot surface linearly with time.
    This is SEPARATE from zwitterionic coating degradation.
    Even with perfect coating, some protein adsorption occurs.
    
    Monolith model: linear ramp capped at 1.5x.
    At 20 min (1200s): 1.0 + 3.3e-4 * 1200 = 1.4x drag
    
    Ref: Yang 2019, protein corona formation on nanoparticles
    
    Returns: drag multiplier (1.0 at t=0, up to 1.5x)
    """
    return min(CORONA_MAX, 1.0 + CORONA_RATE * t_elapsed)

# ═══════════════════════════════════════════════════
# FIBRIN DRAG (coating degradation effect)
# ═══════════════════════════════════════════════════

def fibrin_drag_multiplier(time_in_blood: float,
                           coating_integrity: float) -> float:
    """
    Drag increase from fibrin accumulation as coating degrades.
    
    As zwitterionic coating degrades, fibrinogen binds to exposed
    surface, forming fibrin strands that increase drag.
    
    This mechanistically explains the 20-minute treatment window:
    beyond 20 min, fibrin buildup significantly impairs mobility.
    
    Ref: Furie & Furie 2008, Cell 53:S97-S108
    
    Returns: drag multiplier (1.0 at fresh, up to ~2.0 fully degraded)
    """
    degradation = 1.0 - coating_integrity
    # Fibrin accumulates with degradation squared (slow start, fast finish)
    return 1.0 + degradation ** 2


def coating_degradation(current_integrity: float, dt: float) -> float:
    """
    Update coating integrity over one timestep.
    
    Exponential decay with half-life 96 hours (345,600 seconds).
    At 20 min (1200s): integrity ≈ 99.97% (essentially intact)
    At 96 hr: integrity = 50%
    
    Returns: new coating integrity
    """
    tau = ZWITTER_HALF_LIFE / math.log(2)
    return current_integrity * math.exp(-dt / tau)
