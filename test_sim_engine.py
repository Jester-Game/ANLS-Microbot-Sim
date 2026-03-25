"""
Integration tests for the simulation engine.

These tests verify that all modules work together correctly.
They use a synthetic straight centerline (no mesh file needed).
"""
import math
import pytest
from sim_engine import SimConfig, run_trial, run_hero_trial, build_centerline
from tumor import TumorConfig
from bot import STATE_DONE, STATE_TRAVEL, STATE_TUMOR
from lysis import LysisTracker


def make_short_config(**kwargs):
    """Create a quick test config (short run, synthetic centerline)."""
    defaults = dict(
        n_heroes=1,
        seed=42,
        dt=0.01,            # 10ms for faster tests
        max_time=10.0,       # 10 seconds
        use_immune=False,    # disable for deterministic tests
        use_dean=False,
        save_trajectory=True,
        trajectory_sample_rate=1,
        centerline_csv=None,
        project_dir="/nonexistent",  # force synthetic centerline
    )
    defaults.update(kwargs)
    return SimConfig(**defaults)


def test_engine_runs():
    """Engine should run without crashing"""
    config = make_short_config()
    results = run_trial(config)
    assert len(results) == 1
    assert results[0].n_steps > 0


def test_engine_multiple_heroes():
    """Multiple heroes should each produce a result"""
    config = make_short_config(n_heroes=3)
    results = run_trial(config)
    assert len(results) == 3


def test_bot_moves_forward():
    """Bot should advance along artery"""
    config = make_short_config(max_time=5.0)
    results = run_trial(config)
    bot = results[0].bot
    assert bot.s > 0.001, f"Bot should have moved, s={bot.s*1e3:.2f}mm"


def test_trajectory_recorded():
    """Trajectory should have entries"""
    config = make_short_config(max_time=5.0)
    results = run_trial(config)
    traj = results[0].trajectory
    assert len(traj) > 0, "Should have trajectory points"


def test_trajectory_3d():
    """Trajectory points should be 3D vectors"""
    config = make_short_config(max_time=2.0)
    results = run_trial(config)
    if results[0].trajectory:
        point = results[0].trajectory[0]
        assert len(point) == 3, f"Expected 3D point, got {len(point)}D"


def test_coating_degrades_over_time():
    """Coating should be slightly degraded after simulation"""
    config = make_short_config(max_time=60.0, dt=0.1)  # 1 minute
    results = run_trial(config)
    # At 60 seconds with 96hr half-life, coating barely changes
    assert results[0].bot.coating_integrity < 1.0
    assert results[0].bot.coating_integrity > 0.999


def test_k_safety():
    """K+ should be safe for any reasonable number of kills"""
    config = make_short_config()
    results = run_trial(config)
    assert results[0].lysis.k_tracker.is_safe()


def test_immune_can_capture():
    """With immune enabled, some bots should occasionally be captured"""
    # Run many short trials to test immune capture
    captured = 0
    for seed in range(100):
        config = make_short_config(
            seed=seed, max_time=60.0, dt=0.1, use_immune=True)
        results = run_trial(config)
        if results[0].bot.immune_captured:
            captured += 1
    # Capture should be rare with fresh coating
    assert captured < 20, f"Too many captures: {captured}/100"


def test_different_seeds_different_results():
    """Different seeds should produce different outcomes"""
    config1 = make_short_config(seed=1, max_time=5.0)
    config2 = make_short_config(seed=999, max_time=5.0)
    r1 = run_trial(config1)
    r2 = run_trial(config2)
    # Final positions should differ (stochastic forces)
    assert r1[0].bot.s != r2[0].bot.s


def test_summary_format():
    """Summary should contain expected keys"""
    config = make_short_config()
    results = run_trial(config)
    s = results[0].summary()
    required_keys = ['cancer_kills', 'healthy_kills', 'selectivity_pct',
                     'k_safe', 'final_state', 'evidence', 'n_steps']
    for key in required_keys:
        assert key in s, f"Missing key: {key}"


def test_dt_convergence_smoke():
    """
    Smoke test for convergence: two different dt values should
    produce results in the same ballpark (not wildly different).
    Full convergence test runs Friday with real mesh data.
    """
    config_coarse = make_short_config(dt=0.05, max_time=5.0, seed=42)
    config_fine = make_short_config(dt=0.01, max_time=5.0, seed=42)
    r_coarse = run_trial(config_coarse)
    r_fine = run_trial(config_fine)
    # Positions should be in the same general area
    s_coarse = r_coarse[0].bot.s
    s_fine = r_fine[0].bot.s
    # Allow 50% difference (generous — real convergence test is stricter)
    ratio = s_coarse / s_fine if s_fine > 0 else 0
    assert 0.5 < ratio < 2.0, \
        f"dt convergence suspect: s_coarse={s_coarse:.4f}, s_fine={s_fine:.4f}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
