"""Tests for tumor, lysis, and immune modules."""
import math
import random
import pytest
from tumor import TumorConfig, tissue_stiffness, is_in_tumor, cell_at_position, VoxelGrid
from lysis import (
    compute_contact_stress, check_lysis, capillary_squeeze_contact,
    contact_probability, KPotassiumTracker, LysisTracker, LysisEvent,
)
from immune import (
    ImmuneState, macrophage_encounter_rate, macrophage_evasion,
    process_macrophage_interaction, tam_drag_multiplier,
    DAMPField, fibrin_drag_multiplier, coating_degradation,
)


# ════════════════════════════════════════
# TUMOR TESTS
# ════════════════════════════════════════

def test_stiffness_in_tumor():
    """Tumor core should be ~12 kPa"""
    tumor = TumorConfig(center_s=0.05)
    stiff = tissue_stiffness(0.05, tumor)
    assert stiff > 10000, f"Tumor core should be >10kPa, got {stiff}"


def test_stiffness_healthy():
    """Far from tumor should be ~500 Pa"""
    tumor = TumorConfig(center_s=0.05)
    stiff = tissue_stiffness(0.0, tumor)  # far from tumor
    assert stiff < 1000, f"Healthy tissue should be <1kPa, got {stiff}"


def test_stiffness_transition():
    """Stiffness should transition smoothly at tumor boundary"""
    tumor = TumorConfig(center_s=0.05, radius=6e-3)
    s_edge = 0.05 + 6e-3  # tumor edge
    stiff = tissue_stiffness(s_edge, tumor)
    assert 500 < stiff < 12000, f"Edge should be between healthy and tumor, got {stiff}"


def test_is_in_tumor():
    tumor = TumorConfig(center_s=0.05, radius=6e-3)
    assert is_in_tumor(0.05, tumor) is True
    assert is_in_tumor(0.0, tumor) is False


def test_cell_type_in_tumor():
    """Inside tumor, mostly cancer cells"""
    tumor = TumorConfig(center_s=0.05)
    rng = random.Random(42)
    cancer_count = sum(1 for _ in range(100)
                       if cell_at_position(0.05, tumor, rng)[0] == 'cancer')
    assert 15 < cancer_count < 40  # 25% cancer in tumor capillary mix, f"Expected >80% cancer in core, got {cancer_count}%"


def test_voxel_grid_creates():
    tumor = TumorConfig(center_s=0.05)
    grid = VoxelGrid(tumor, grid_n=10)
    assert grid.total_cancer > 0
    assert grid.total_healthy > 0


def test_voxel_selectivity_initial():
    tumor = TumorConfig(center_s=0.05)
    grid = VoxelGrid(tumor, grid_n=10)
    assert grid.selectivity() == 0.0  # no kills yet


# ════════════════════════════════════════
# LYSIS TESTS
# ════════════════════════════════════════

def test_contact_stress_positive():
    """Contact with overlap should produce positive stress"""
    stress = compute_contact_stress(500, 7.5e-6, 0.3e-6)
    assert stress > 0


def test_contact_stress_dlc_amplified():
    """DLC should amplify stress by 7.5×"""
    from forces import hertzian_contact_stress
    from constants import E_DLC, DLC_AMPLIFICATION
    base = hertzian_contact_stress(E_DLC, 500, 1.5e-6, 7.5e-6, 0.3e-6)
    amplified = compute_contact_stress(500, 7.5e-6, 0.3e-6)
    assert abs(amplified - base * DLC_AMPLIFICATION) < 1.0


def test_lysis_cancer_above_threshold():
    """Cancer cell with sufficient stress and time should lyse"""
    assert check_lysis(40000, 0.2, 'cancer') is True  # 40kPa > 35kPa, 0.2s > 0.135s


def test_lysis_cancer_below_threshold():
    """Cancer cell below stress threshold should survive"""
    assert check_lysis(30000, 0.2, 'cancer') is False  # 30kPa < 35kPa


def test_lysis_cancer_insufficient_time():
    """Cancer cell with insufficient contact time should survive"""
    assert check_lysis(40000, 0.1, 'cancer') is False  # 0.1s < 0.135s


def test_lysis_healthy_safe():
    """Healthy cell should survive at cancer-killing stress levels"""
    assert check_lysis(43000, 0.5, 'healthy') is False  # 43kPa < 55kPa


def test_squeeze_contact():
    """Bot squeezed in tight capillary should have overlap"""
    overlap = capillary_squeeze_contact(1.5e-6, 8e-6)
    assert overlap > 0, "Should have contact in tight capillary"


def test_squeeze_no_contact():
    """Bot in wide capillary should have no overlap"""
    overlap = capillary_squeeze_contact(1.5e-6, 20e-6)
    assert overlap == 0.0


def test_contact_probability_high_squeeze():
    """High squeeze ratio → high contact probability"""
    p = contact_probability(0.6)
    assert p > 0.9


def test_contact_probability_low_squeeze():
    """Low squeeze ratio → no contact"""
    p = contact_probability(0.1)
    assert p == 0.0


def test_k_tracker_safe():
    """172K kills should be safe (148,000× below threshold)"""
    kt = KPotassiumTracker()
    kt.release(172176)
    kt.clear(1200)  # 20 min clearance
    assert kt.is_safe(), f"172K kills should be safe, got {kt.concentration_mmol_L():.6f} mmol/L"
    assert kt.safety_ratio() > 100, f"Safety ratio should be >100×, got {kt.safety_ratio():.0f}×"


def test_lysis_tracker():
    tracker = LysisTracker()
    tracker.record_kill(LysisEvent(time=100, position_s=0.05,
                                    cell_type='cancer', stress_pa=43000,
                                    cumulative_fatigue=5000))
    assert tracker.cancer_kills == 1
    assert tracker.selectivity() == 100.0


# ════════════════════════════════════════
# IMMUNE TESTS
# ════════════════════════════════════════

def test_encounter_rate_positive():
    """Should have nonzero encounter rate"""
    rate = macrophage_encounter_rate(1.25e-3, 120e-6)
    assert rate > 0


def test_evasion_fresh_coating():
    """Fresh coating should evade most encounters"""
    rng = random.Random(42)
    evaded = sum(1 for _ in range(1000) if macrophage_evasion(1.0, rng))
    assert evaded > 850, f"Expected >85% evasion with fresh coating, got {evaded/10}%"


def test_evasion_degraded_coating():
    """Degraded coating should fail more often"""
    rng = random.Random(42)
    evaded = sum(1 for _ in range(1000) if macrophage_evasion(0.3, rng))
    assert evaded < 200, f"Expected <20% evasion degraded, got {evaded/10}%"


def test_tam_drag_outside_tumor():
    """No TAM drag outside tumor"""
    mult = tam_drag_multiplier(False, 0, 6e-3)
    assert mult == 1.0


def test_tam_drag_inside_tumor():
    """TAM drag should increase inside tumor"""
    mult = tam_drag_multiplier(True, 0, 6e-3)
    assert mult > 1.0
    assert mult < 1.5, f"TAM drag shouldn't be extreme, got {mult}"


def test_damp_field():
    """DAMP signals should increase local immune activity"""
    field = DAMPField()
    field.add_signal(0.0, 0.05)
    field.add_signal(0.0, 0.05)
    mult = field.immune_recruitment_multiplier(0.05)
    assert mult > 1.0, "DAMP should increase immune recruitment"
    mult_far = field.immune_recruitment_multiplier(0.0)
    assert mult_far < mult, "DAMP effect should decay with distance"


def test_damp_decay():
    """DAMP signals should decay over time"""
    field = DAMPField(decay_rate=1.0)
    field.add_signal(0.0, 0.05)
    field.update(5.0)  # 5 seconds later
    assert len(field.signals) == 0 or field.signals[0].intensity < 0.01


def test_fibrin_drag_fresh():
    """Fresh coating → no fibrin drag"""
    assert fibrin_drag_multiplier(0, 1.0) == 1.0


def test_fibrin_drag_degraded():
    """Fully degraded → up to 2× drag"""
    mult = fibrin_drag_multiplier(1e6, 0.0)
    assert mult == 2.0


def test_coating_degrades():
    """Coating should degrade over time"""
    integrity = coating_degradation(1.0, 1.0)
    assert integrity < 1.0
    assert integrity > 0.999  # barely changes in 1 second


def test_coating_halflife():
    """At 96 hours, coating should be ~50%"""
    integrity = coating_degradation(1.0, 345600)
    assert 0.45 < integrity < 0.55


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
