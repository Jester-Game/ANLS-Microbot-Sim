"""dt-INVARIANCE CHECK for the interstitial kill model. Fails on the per-STEP accumulation defect.

WHY THIS EXISTS. `interstitial.simulate_interstitial()` walks the bot for `steps = dwell_time/dt`
iterations and, on every iteration, does this for each cell within CONTACT_DIST:

    cell.sigma_membrane += delta_sigma        # one contact = one TIMESTEP inside the contact radius
    cell.n_contacts     += 1

so membrane tension accrues PER STEP, not PER SECOND. `dt` is an integrator knob — nothing physical
depends on it — yet halving it doubles the tension delivered during the same 25s physical dwell.
MEASURED on the real capillary-terminal field (this script, 384 terminals, 25s dwell): contacts per
visit go 35.2 / 61.0 / 105.5 / 190.3 at dt = 0.4 / 0.2 / 0.1 / 0.05. That is contacts ~ 1/dt, which
is the signature of a counter that is really counting steps.

Kills drift LESS than contacts do, and the reason matters: the bot travels the same physical
distance in 25s at any dt, so it meets the same cells. Shrinking dt only makes it easier for each
cell it passes to reach its 5-contact (cancer) / 7-contact (healthy) rupture count. Kills therefore
rise with 1/dt and then SATURATE once every cell the bot passes dies anyway. The drift is real but
bounded, which is exactly why this went unnoticed: no benchmark number screams, it just quietly
means the headline kill count is partly a property of the timestep.

WHAT THIS SCRIPT GATES ON. Cancer kills and healthy kills per interstitial visit, over an 8x range
of dt at a FIXED 25s physical dwell, in the deployed configuration (guidance and thresholds read
from SimConfig, cells sampled from the real VoxelTumorGrid at real capillary terminals). If either
count moves by more than TOL_REL_SPREAD across that range, the kill model is dt-dependent and this
FAILS. A physical model must give the same answer when you change only the integrator step.

WHAT IT DOES NOT GATE ON, AND WHY. The raw contact COUNT is printed but never gated. A correct
rate-based fix (tension per SECOND of contact) may legitimately leave `n_contacts` scaling with
1/dt, because that field would then be counting timesteps-in-range, a diagnostic rather than a
dose. What must become dt-invariant is the DELIVERED TENSION, and kills are the observable proxy
for it. Gating on contacts would fail on correctly fixed code, which is worse than not gating.

LIMITS YOU MUST KNOW ABOUT.
  1. This is a STATISTICAL guard. Kills per visit are ~1, so it runs N_SPACES real terminals and
     compares means. It prints the paired standard error and FAILS LOUD if that error is too large
     to resolve the tolerance -- a guard that cannot see the defect must say so rather than pass.
  2. Saturation caps the effect. Below dt ~ 0.05 the kill drift flattens, so widening the dt range
     further does NOT strengthen the signal. 8x is where the measurement is.
  3. Passing does not mean the accumulation is physically right, only that it no longer depends on
     the integrator step. The rate constant itself still needs a derivation and a citation.

VERIFIED FIRING (2026-08-16, 640 terminals, measured not assumed). A guard nobody has watched fire
is a guess. All four of these were run through this exact script:
  current code (tension per STEP)            cancer spread 21.6%, healthy 24.7%   -> FAIL (correct)
  tension scaled by dt, nothing else         cancer spread 57.4%, healthy 51.6%   -> FAIL (correct)
  tension AND post-contact nudge scaled      cancer spread  138%, healthy  119%   -> FAIL (correct)
  tension per second + nudge on rising edge  cancer spread  8.2%, healthy  7.0%   -> PASS
The two failing "fixes" are the instructive ones. Scaling delta_sigma by dt alone makes it WORSE,
and it flips the sign of the drift: the ~4um post-contact nudge (`nudge = cell.radius * 0.5`) is
ALSO applied on every in-range step, so at fine dt the bot is shoved off the cell dozens of times
and lingers far less. The trajectory itself is dt-dependent, not just the tension. Any fix has to
make the CONTACT an event with a duration -- accumulate tension per second in range, and displace
the bot once per contact episode (rising edge), not once per timestep. The 7-8% residual in the
passing variant is genuine O(dt) discretisation, which is what sets the tolerance below.

ANTI-TUNING. CONTACT_DIST (3.5 um), INTERSTITIAL_DWELL_TIME_S, sigma_rupture_cancer and
sigma_rupture_healthy are FROZEN. This script never varies them and no fix may move them to
restore an old kill count. Fixing the accumulation WILL change the headline kill number; that is
the correction landing, not a regression.

Usage: python tools/check_dt_invariance.py       (exit 0 = kills are dt-invariant)
"""
import copy
import csv
import inspect
import io
import contextlib
import os
import random
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

CSV = os.path.join(ROOT, "vessel_endpoints_mapped_523.csv")

# Geometry, same values tools/verify_tumor_geometry.py re-derives from the CSV.
TUMOR_CENTER = (0.007982, -0.059003, 0.009018)   # sim_engine.py: Blender TumorCell_0000
TUMOR_RADIUS = 0.006
SHELL = 1.5 * TUMOR_RADIUS                        # tumor.py activate_cells cutoff

# The sweep. 8x range, centred on the deployed dt. Anything finer than 0.05 is saturated (see
# LIMITS above), anything coarser than 0.4 starts under-resolving the trajectory itself.
DTS = (0.4, 0.2, 0.1, 0.05)

# Independent real capillary terminals sampled per dt. Kills per visit are ~1, so the sample size
# IS the resolving power. MEASURED: paired SE was 5.2% of the mean at N=384, which failed this
# script's own power self-check (it needs SE <= TOL/3 = 5%). 640 brings it to ~4%. Runtime ~35s.
# If you cut this to make the script faster you will make it BLIND, and it will say so.
N_SPACES = 640

# Gate. Relative spread = (max - min) / mean of the per-visit kill count across DTS.
# 15% is roughly 3x the statistical noise floor at N_SPACES and well under the ~25-30% the defect
# actually produces, so it fires on the defect without flagging discretisation noise once fixed.
TOL_REL_SPREAD = 0.15

# Values sim_engine passes at the deployed call site (sim_engine.py:1601-1607). Read from SimConfig
# where SimConfig owns them, so this guard follows the deployment instead of duplicating it.
BOT_SPEED_UM_S = 0.2117          # literal at sim_engine.py:1604, Brinkman-Ogston ECM speed
STIFFNESS_PA = 12000.0           # literal at sim_engine.py:1595, from_voxel_grid stiffness argument
CELLS_N_MAX = 400                # literal at sim_engine.py:1593, activate_cells n_max


def build_spaces(n, deployed):
    """n InterstitialSpaces sampled from the REAL voxel tumour at REAL capillary terminals.

    Same construction path as the deployed one: VoxelTumorGrid -> activate_cells(terminal) ->
    InterstitialSpace.from_voxel_grid. No synthetic 72% field is involved, and none is permitted:
    if the grid comes back empty, from_voxel_grid raises and this guard dies loudly.
    """
    from tumor import VoxelTumorGrid
    from interstitial import InterstitialSpace

    rows = list(csv.DictReader(open(CSV)))
    tips = np.array([[float(r["tip_x"]), float(r["tip_y"]), float(r["tip_z"])] for r in rows])
    inside = tips[np.linalg.norm(tips - np.array(TUMOR_CENTER), axis=1) < SHELL]
    if len(inside) == 0:
        raise RuntimeError("no capillary tips inside the activation shell -- geometry is broken, "
                           "run tools/verify_tumor_geometry.py")

    with contextlib.redirect_stdout(io.StringIO()):   # the grid prints its own build banner
        grid = VoxelTumorGrid(center_3d=TUMOR_CENTER, radius=TUMOR_RADIUS,
                              capillary_positions=[tuple(p) for p in tips], seed=42)

    spaces = []
    for k in range(n):
        pos = tuple(inside[(k * 7) % len(inside)])    # stride 7 to walk the tumour, not one corner
        grid.activate_cells(pos, n_max=CELLS_N_MAX)
        spaces.append(InterstitialSpace.from_voxel_grid(grid, pos, STIFFNESS_PA,
                                                        random.Random(1000 + k)))
    return spaces, len(inside)


def sweep(spaces, deployed):
    """Run every space at every dt. Same space object (deep-copied) and same RNG seed per dt, so
    the comparison across dt is PAIRED: only the integrator step differs."""
    from interstitial import simulate_interstitial

    out = {}
    for dt in DTS:
        c, h, n = [], [], []
        for k, sp in enumerate(spaces):
            r = simulate_interstitial(copy.deepcopy(sp), random.Random(k), dt=dt, **deployed)
            c.append(r["cancer_kills"])
            h.append(r["healthy_kills"])
            n.append(r["total_contacts"])
        out[dt] = (np.array(c, float), np.array(h, float), np.array(n, float))
    return out


def main():
    if not os.path.exists(CSV):
        print(f"FAIL: {CSV} missing. Regenerate with scripts/map_endpoints.py")
        return 1

    from sim_engine import SimConfig
    from interstitial import simulate_interstitial

    cfg = SimConfig()
    deployed = dict(dwell_time=cfg.interstitial_dwell_time,
                    guidance=cfg.interstitial_guidance,
                    bot_speed_um_s=BOT_SPEED_UM_S,
                    sigma_rupture_cancer=cfg.sigma_rupture_cancer,
                    sigma_rupture_healthy=cfg.sigma_rupture_healthy)
    dt_default = inspect.signature(simulate_interstitial).parameters["dt"].default

    print("dt-INVARIANCE OF THE INTERSTITIAL KILL MODEL")
    print(f"  deployed config : dwell={deployed['dwell_time']}s guidance='{deployed['guidance']}' "
          f"speed={BOT_SPEED_UM_S}um/s sigma_c={deployed['sigma_rupture_cancer']} "
          f"sigma_h={deployed['sigma_rupture_healthy']}")
    print(f"  deployed dt     : {dt_default} (simulate_interstitial default; sim_engine does not "
          f"override it)")
    print(f"  sweep           : dt = {list(DTS)}  ({max(DTS)/min(DTS):.0f}x range, "
          f"physical dwell FIXED)")
    print(f"  sample          : {N_SPACES} real capillary terminals, real VoxelTumorGrid\n")

    if dt_default not in DTS:
        print(f"  WARNING: deployed dt {dt_default} is not in the sweep -- update DTS so the sweep "
              f"still brackets what production runs.\n")

    spaces, n_inside = build_spaces(N_SPACES, deployed)
    print(f"  built {len(spaces)} spaces from {n_inside} terminals inside the {SHELL*1e3:.0f}mm "
          f"shell, {len(spaces[0].cells)} cells each\n")

    res = sweep(spaces, deployed)

    print("  dt      steps   cancer/visit   healthy/visit   contacts/visit")
    for dt in DTS:
        c, h, n = res[dt]
        print(f"  {dt:<6}  {int(deployed['dwell_time']/dt):>5}   {c.mean():>10.3f}   "
              f"{h.mean():>13.3f}   {n.mean():>14.1f}")

    fails = []
    print()
    for label, idx in (("cancer kills", 0), ("healthy kills", 1)):
        means = np.array([res[dt][idx].mean() for dt in DTS])
        lo_dt, hi_dt = DTS[int(means.argmin())], DTS[int(means.argmax())]
        spread = (means.max() - means.min()) / means.mean()
        # Paired error on the largest gap: same space, same RNG seed, only dt differs.
        diff = res[hi_dt][idx] - res[lo_dt][idx]
        se_rel = diff.std(ddof=1) / np.sqrt(len(diff)) / means.mean()
        ok = spread <= TOL_REL_SPREAD
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}: spread {spread*100:.1f}% across "
              f"{max(DTS)/min(DTS):.0f}x dt (tolerance {TOL_REL_SPREAD*100:.0f}%) -- "
              f"{means.min():.3f} at dt={lo_dt} vs {means.max():.3f} at dt={hi_dt}, "
              f"paired SE {se_rel*100:.1f}%")
        if not ok:
            fails.append(label)
        if se_rel > TOL_REL_SPREAD / 3.0:
            print(f"  [FAIL] {label}: paired SE {se_rel*100:.1f}% is too large to resolve a "
                  f"{TOL_REL_SPREAD*100:.0f}% tolerance. This guard is BLIND at N_SPACES="
                  f"{N_SPACES}; raise it rather than trusting the verdict.")
            fails.append(label + " (no statistical power)")

    n_means = np.array([res[dt][2].mean() for dt in DTS])
    print(f"\n  DIAGNOSTIC (not gated): contacts/visit {n_means.max()/n_means.min():.1f}x across "
          f"{max(DTS)/min(DTS):.0f}x dt. ~1/dt scaling is the per-STEP accumulation itself. A "
          f"rate-based fix may leave this ratio in place; it is the delivered TENSION, and hence "
          f"the kills above, that must go flat.")

    if fails:
        print(f"\nFAIL: kill counts depend on the integrator timestep ({', '.join(fails)}).")
        print("Tension is accumulated per STEP in interstitial.simulate_interstitial. Make it "
              "per SECOND of contact. Do NOT rescale to preserve the current kill number, and do "
              "NOT touch CONTACT_DIST, the dwell, or the rupture thresholds -- they are frozen.")
        return 1

    print("\nPASS: cancer and healthy kills are invariant to the integrator timestep.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
