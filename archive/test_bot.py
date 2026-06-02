"""Tests for bot module."""
import math
import random
import numpy as np
import pytest
from bot import (
    BotState, STATE_TRAVEL, STATE_TUMOR, STATE_CAP, STATE_DONE,
    STATE_NAMES, update_coating, check_immune_capture,
    compute_axial_velocity, update_evidence, step,
)
from artery import CenterlinePoint


def make_test_centerline(n=50, length=0.1, radius=1.25e-3):
    """Simple straight centerline for testing."""
    cl = []
    for i in range(n):
        s = i * length / (n - 1)
        cl.append(CenterlinePoint(
            s=s, x=0, y=0, z=s,
            r=radius,
            T=np.array([0, 0, 1.0]),
            curvature=0.0
        ))
    return cl


def test_initial_state():
    """New bot should start in TRAVEL state"""
    bot = BotState()
    assert bot.state == STATE_TRAVEL
    assert bot.active is True
    assert bot.evidence == 0.0
    assert bot.cancer_kills == 0
    assert bot.coating_integrity == 1.0


def test_state_names():
    """All states should have names"""
    for state_id in [STATE_TRAVEL, STATE_TUMOR, STATE_CAP, STATE_DONE]:
        assert state_id in STATE_NAMES


def test_coating_degrades():
    """Coating should degrade over time"""
    bot = BotState()
    initial = bot.coating_integrity
    update_coating(bot, 1.0)  # 1 second
    assert bot.coating_integrity < initial
    assert bot.coating_integrity > 0.99  # barely changes in 1s


def test_coating_halflife():
    """After 96 hours, coating should be ~50%"""
    bot = BotState()
    update_coating(bot, 345600)  # 96 hours
    assert 0.45 < bot.coating_integrity < 0.55, \
        f"Expected ~50% at half-life, got {bot.coating_integrity*100:.1f}%"


def test_immune_capture_rare():
    """With fresh coating, capture should be very rare"""
    rng = random.Random(42)
    captured = 0
    for _ in range(10000):
        bot = BotState()
        if check_immune_capture(bot, rng):
            captured += 1
    # At 1e-5 encounter × 0.002 dt × 10% capture = 2e-9 per call
    # Over 10K calls: expected ~0
    assert captured < 5, f"Too many captures with fresh coating: {captured}"


def test_evidence_accumulates_in_tumor():
    """Evidence should increase in tumor zone (high stiffness)"""
    bot = BotState()
    update_evidence(bot, 12000, 0.1)  # tumor stiffness, 0.1s
    assert bot.evidence > 0


def test_evidence_decays_outside_tumor():
    """Evidence should decay outside tumor zone"""
    bot = BotState(evidence=0.5)
    update_evidence(bot, 500, 0.1)  # healthy stiffness
    assert bot.evidence < 0.5


def test_axial_velocity_positive():
    """Bot should move downstream (positive velocity)"""
    bot = BotState(pinned=True)
    v = compute_axial_velocity(bot, 100e-6)
    assert v > 0, "Bot should move downstream"


def test_axial_velocity_cap_frozen():
    """In capillary, axial position should be frozen"""
    bot = BotState(in_cap=True)
    v = compute_axial_velocity(bot, 100e-6)
    assert v == 0.0, "Axial velocity should be 0 in capillary"


def test_step_advances_time():
    """A single step should advance time by dt"""
    bot = BotState()
    cl = make_test_centerline()
    rng = random.Random(42)
    step(bot, cl, 100e-6, 500, 100e-6, rng=rng)
    assert bot.time > 0


def test_step_moves_bot():
    """Bot should change position after a step"""
    bot = BotState(s=0.01, r=1.0e-3)
    cl = make_test_centerline()
    rng = random.Random(42)
    s_before = bot.s
    step(bot, cl, 100e-6, 500, 100e-6, rng=rng)
    assert bot.s != s_before, "Bot should move axially"


def test_treatment_timeout():
    """Bot should deactivate after MAX_T_WALL"""
    bot = BotState(time=1199.999)
    cl = make_test_centerline()
    rng = random.Random(42)
    step(bot, cl, 100e-6, 500, 100e-6, dt=0.002, rng=rng)
    assert bot.state == STATE_DONE
    assert bot.active is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
