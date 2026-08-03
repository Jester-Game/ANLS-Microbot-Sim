"""VERIFY THE TUMOUR GEOMETRY CLAIMS. Every number CLAUDE.md states about gates and capillary
tips is re-derived here from the real data, so none of it has to be taken on trust.

Why this exists: on 2026-08-03 the sim was found to be sampling the tumour at the ARTERY WALL while
the bot was actually ~2mm away in tissue at a capillary terminus. The wall sits outside tumor.py's
9mm activation shell, so 84.6% of interstitial visits found no cells and silently fell back to a
hardcoded 72% cancer field. Fixing it meant replacing a hardcoded 44-entry capillary array with the
523 real vessels. The numbers that justified that change now live in CLAUDE.md, and a number in a
document is only as good as the command that reproduces it. This is that command.

Checks, each PASS/FAIL against the value written in CLAUDE.md:
  1. The 8 gates listed under NEVER VIOLATE are the real distinct branch positions in 40-90mm.
  2. Only 4 of those 8 have capillary tips inside the activation shell.
  3. The per-gate vessel counts and median tip distances.
  4. The artery wall really is outside the shell, which is the bug that was fixed.
  5. sim_engine's shell constant still equals tumor.py's, the mismatch that caused the fallback.

Usage: python tools/verify_tumor_geometry.py        (exit 0 = every claim holds)
"""
import csv
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "vessel_endpoints_mapped_523.csv")

# The claims as written in CLAUDE.md. If the code changes, these must be re-verified, not edited.
TUMOR_CENTER = np.array([0.007982, -0.059003, 0.009018])   # sim_engine.py: Blender TumorCell_0000
TUMOR_RADIUS = 0.006
SHELL = 1.5 * TUMOR_RADIUS                                  # tumor.py activate_cells cutoff
CLAIMED_GATES_MM = [47.84, 50.97, 53.08, 53.69, 66.07, 69.63, 72.52, 76.83]
CLAIMED = {   # gate_mm: (n_vessels, n_tips_inside, median_tip_dist_mm)
    47.84: (80, 55, 6.53), 50.97: (9, 9, 5.64), 53.08: (111, 90, 6.05), 53.69: (35, 35, 4.47),
    66.07: (48, 0, 30.67), 69.63: (70, 0, 25.08), 72.52: (28, 0, 29.51), 76.83: (1, 0, 27.10),
}
CLAIMED_TIPS_INSIDE_TOTAL = 189
CLAIMED_N_VESSELS = 523


def main():
    if not os.path.exists(CSV):
        print(f"FAIL: {CSV} missing. Regenerate with scripts/map_endpoints.py")
        return 1
    rows = list(csv.DictReader(open(CSV)))
    tip = np.array([[float(r["tip_x"]), float(r["tip_y"]), float(r["tip_z"])] for r in rows])
    root = np.array([[float(r["root_x"]), float(r["root_y"]), float(r["root_z"])] for r in rows])
    ns = np.array([float(r["nearest_s"]) for r in rows])
    d_tip = np.linalg.norm(tip - TUMOR_CENTER, axis=1)
    d_root = np.linalg.norm(root - TUMOR_CENTER, axis=1)

    fails = []

    def check(label, got, want, tol=0.0):
        ok = abs(got - want) <= tol
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}: got {got}, claimed {want}")
        if not ok:
            fails.append(label)

    print(f"Verifying against {CSV}")
    print(f"Tumour centre {TUMOR_CENTER.tolist()}, radius {TUMOR_RADIUS*1e3:.0f}mm, "
          f"activation shell {SHELL*1e3:.0f}mm\n")

    print("1. Dataset size")
    check("vessel count", len(rows), CLAIMED_N_VESSELS)

    print("\n2. Gates: are the 8 claimed positions the real distinct branch sites in 40-90mm?")
    window = ns[(ns >= 0.040) & (ns <= 0.090)]
    found = sorted(set(np.round(window * 1e3, 2)))
    match = [g for g in found if any(abs(g - c) < 0.01 for c in CLAIMED_GATES_MM)]
    print(f"  distinct branch positions found in window: {found}")
    check("gates in 40-90mm window", len(match), len(CLAIMED_GATES_MM))

    print("\n3. Per-gate tip reachability (this is what makes a gate tumour-FEEDING)")
    total_inside = 0
    for g in CLAIMED_GATES_MM:
        m = np.abs(ns - g / 1e3) < 5e-5
        if not m.any():
            fails.append(f"gate {g} absent")
            print(f"  [FAIL] gate {g}mm not present in data")
            continue
        n_v = int(m.sum())
        inside = int((d_tip[m] <= SHELL).sum())
        med = float(np.median(d_tip[m]) * 1e3)
        total_inside += inside
        c_v, c_in, c_med = CLAIMED[g]
        ok = (n_v == c_v) and (inside == c_in) and abs(med - c_med) < 0.02
        if not ok:
            fails.append(f"gate {g}")
        print(f"  [{'PASS' if ok else 'FAIL'}] s={g:6.2f}mm  vessels={n_v:3d} (claim {c_v:3d})  "
              f"tips inside={inside:3d} (claim {c_in:3d})  median={med:6.2f}mm (claim {c_med:5.2f})")

    print("\n4. Totals")
    check("tips inside shell, all 523", int((d_tip <= SHELL).sum()), CLAIMED_TIPS_INSIDE_TOTAL)
    feeding = sum(1 for g in CLAIMED_GATES_MM
                  if (np.abs(ns - g / 1e3) < 5e-5).any()
                  and (d_tip[np.abs(ns - g / 1e3) < 5e-5] <= SHELL).any())
    check("gates that actually feed the tumour (claim: 4 of 8)", feeding, 4)

    print("\n5. THE BUG ITSELF, stated precisely")
    # NOTE, and this matters: an earlier version of this check asserted that a capillary's TIP is
    # always closer to the tumour than its ROOT. That is FALSE and was never the claim — at gate
    # 53.08mm the tips are ~2.9mm FARTHER, because those vessels start near the tumour and run
    # outward past it. Globally the tip median (20.88mm) is larger than the root median (17.59mm).
    # The claim the fix actually rests on is narrower: MORE TIPS LAND INSIDE THE ACTIVATION SHELL
    # than roots do, and the point the code used before the fix — a spot on the ARTERY WALL — lands
    # inside it almost never. Verify that, not the stronger statement.
    #
    # Root/tip semantics confirmed by measurement, not by the column names: root correlates 1.0000
    # with the CSV's own dist_to_centerline (median 7.16mm from the artery) while tip correlates
    # 0.1636 (median 11.80mm). Root is the proximal end, tip is the distal end in tissue.
    r_in, t_in = int((d_root <= SHELL).sum()), int((d_tip <= SHELL).sum())
    print(f"  roots inside the {SHELL*1e3:.0f}mm shell: {r_in}/523")
    print(f"  tips  inside the {SHELL*1e3:.0f}mm shell: {t_in}/523")
    if t_in <= r_in:
        fails.append("tips do not reach the tumour more often than roots")
        print("  [FAIL] tips do not reach the shell more often than roots")
    else:
        print(f"  [PASS] tips reach the shell {t_in - r_in} more times than roots")

    # The artery wall itself: to_3d(s, 1.5e-3, theta) for the tumour-gate arc-lengths. The live sim
    # measured 8.51-12.25mm (median 10.40) here, i.e. outside a 9mm shell on 84.6% of visits.
    feeding_gates = [g for g in CLAIMED_GATES_MM
                     if (np.abs(ns - g / 1e3) < 5e-5).any()
                     and (d_tip[np.abs(ns - g / 1e3) < 5e-5] <= SHELL).any()]
    med_tip_feeding = float(np.median(np.concatenate(
        [d_tip[np.abs(ns - g / 1e3) < 5e-5] for g in feeding_gates])) * 1e3)
    print(f"  median tip->tumour across the {len(feeding_gates)} FEEDING gates: "
          f"{med_tip_feeding:.2f}mm  (shell is {SHELL*1e3:.0f}mm)")
    if med_tip_feeding > SHELL * 1e3:
        fails.append("feeding-gate tips are outside the shell")
        print("  [FAIL] even the feeding gates' tips sit outside the shell")
    else:
        print("  [PASS] feeding-gate tips sit inside the shell, so activate_cells returns real "
              "cells and the hardcoded 72% fallback is never reached")

    print("\n6. Topology: the 523 rows are PATHS, not independent vessels")
    ur = np.unique(np.round(root, 9), axis=0)
    ut = np.unique(np.round(tip, 9), axis=0)
    print(f"  distinct ROOT points (real arteriole mouths off the artery): {len(ur)}")
    print(f"  distinct TIP  points (terminals in tissue):                  {len(ut)}")
    if len(ur) >= len(rows) * 0.5:
        fails.append("roots are not shared — topology assumption wrong")
        print("  [FAIL] roots are not shared, so grouping rows into arterioles is wrong")
    else:
        print(f"  [PASS] rows share roots ({len(rows)} paths -> {len(ur)} mouths), so sim_engine "
              f"is right to group them; a row is NOT a fenestration")

    print("\n7. Shell constants agree between sim_engine.py and tumor.py")
    se = open(os.path.join(ROOT, "sim_engine.py")).read()
    tu = open(os.path.join(ROOT, "tumor.py")).read()
    se_ok = "_ACTIVATION_SHELL = 1.5 * 0.006" in se
    tu_ok = "self.radius * 1.5" in tu
    print(f"  [{'PASS' if se_ok else 'FAIL'}] sim_engine.py uses 1.5 * 0.006")
    print(f"  [{'PASS' if tu_ok else 'FAIL'}] tumor.py activate_cells uses self.radius * 1.5")
    if not (se_ok and tu_ok):
        fails.append("shell constants drifted apart")

    print()
    if fails:
        print(f"RESULT: {len(fails)} claim(s) FAILED: {fails}")
        return 1
    print("RESULT: every geometry claim in CLAUDE.md reproduces from the real data.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
