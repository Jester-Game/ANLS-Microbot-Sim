"""VERIFY THAT THE CELL FIELD A BOT MEETS IS THE CELL FIELD THAT IS ACTUALLY THERE.

WHY THIS EXISTS (defect D1-composition, found 2026-08-13, verified by hand before this guard was
written). `InterstitialSpace.from_voxel_grid` in interstitial.py turns the voxel block returned by
`tumor.VoxelTumorGrid.activate_cells` into a list of representative cells. Each entry of that block
is (cell_type, count, ix, iy, iz) — the COUNT is how many cells of that type live in that voxel, and
it is the only thing that carries the composition of the tissue. The sampler does:

    n_reps = max(1, count // 50)
    for _ in range(min(n_reps, 10)):
        if len(nav.cells) >= 120: break

A voxel holds on the order of 15,000 cells, so `count // 50` is ALWAYS >= 10 and every single entry
saturates at the 10-rep ceiling. The count field is therefore DISCARDED: a voxel with 12,000 cancer
cells and a voxel with 60 neoendo cells contribute exactly 10 representatives each. Worse, the
120-cell total cap then means only the first 12 entries of a ~70-entry block are ever reached, in
raw voxel-scan order.

CONSEQUENCE, MEASURED: the sampled field reads 32.5% cancer / 44.6% healthy / 22.9% neoendo, while
the true count-weighted field at the same terminals is 30.1% / 66.0% / 3.9%. Neoendo is
over-represented about 5.9x. That matters directly for the paper's headline number, because the
abundance null — cancer/(cancer+healthy), the selectivity you would get from pure abundance with no
mechanism at all — is 42.2% in the sampled field and 31.3% in the real one. The measured blind
selectivity of ~40% is BELOW the sampled null (mechanism looks worthless) but ABOVE the true null
(mechanism may be doing real work). A sampling bug was deciding a scientific conclusion.

WHAT THIS GUARD DOES. It walks the real tumour-feeding capillary terminals (the tips of
vessel_endpoints_mapped_523.csv that lie inside tumor.py's activation shell — the same test
sim_engine uses to decide which arterioles feed the tumour), and for each terminal compares:
    SAMPLED       — the cell_type histogram of InterstitialSpace.from_voxel_grid at that terminal
    COUNT-WEIGHTED — the count-weighted histogram of the SAME activated block from activate_cells
FAIL if any cell type differs by more than TOL_PP percentage points, or if the abundance null moves
by more than TOL_PP. That is the whole pass/fail surface, and it is deliberately fix-agnostic: it
says nothing about HOW representatives are chosen, only that the histogram must come out right. Two
further numbers are printed as DIAGNOSTICS of the current implementation and are not pass/fail —
they re-implement the `count // 50` formula in order to describe it, so they would go on firing
after a correct rewrite and must never be turned into a gate.

This guard does NOT tune anything. The sampler must reproduce the composition of the tissue it is
sampling; that is not a knob, it is the definition of a sample. CONTACT_DIST,
INTERSTITIAL_DWELL_TIME_S, sigma_rupture_healthy and the 25<sel<60 band are frozen and are not
touched here.

Usage: python tools/check_field_composition.py     (exit 0 = the sample represents the tissue)
"""
import csv
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

CSV = os.path.join(ROOT, "vessel_endpoints_mapped_523.csv")

# Geometry, identical to sim_engine.run_swarm_fast.
TUMOR_CENTER = np.array([0.007982, -0.059003, 0.009018])   # Blender TumorCell_0000
TUMOR_RADIUS = 0.006
SHELL = 1.5 * TUMOR_RADIUS                 # must equal tumor.py activate_cells cutoff
GRID_SEED = 42                             # benchmark seed
N_MAX = 400                                # the n_max from_voxel_grid passes to activate_cells

# How far the sampled composition may drift from the real one, in percentage points.
# 5.0 pp is generous: it allows ordinary sampling noise over ~180 terminals while still catching
# a sampler that has thrown the count field away. It is a tolerance on a SAMPLE, not a physics knob.
TOL_PP = 5.0

TYPES = ("cancer", "healthy", "neoendo")


def pct(part, whole):
    return 100.0 * part / whole if whole else 0.0


def main():
    if not os.path.exists(CSV):
        print(f"FAIL: {CSV} missing. Regenerate with scripts/map_endpoints.py")
        return 1

    from tumor import VoxelTumorGrid
    from interstitial import InterstitialSpace

    rows = list(csv.DictReader(open(CSV)))
    tips = np.array([[float(r["tip_x"]), float(r["tip_y"]), float(r["tip_z"])] for r in rows])

    # Same grid the sim builds: angiotropism seeded from every real terminal.
    grid = VoxelTumorGrid(center_3d=TUMOR_CENTER.tolist(), radius=TUMOR_RADIUS,
                          capillary_positions=[tuple(p) for p in tips], seed=GRID_SEED)

    inside = np.linalg.norm(tips - TUMOR_CENTER, axis=1) <= SHELL
    feeding = tips[inside]
    print(f"  terminals: {len(tips)} total, {len(feeding)} inside the {SHELL*1e3:.1f}mm "
          f"activation shell (these are where lysis happens)")
    if len(feeding) == 0:
        print("FAIL: no tumour-feeding terminals found — geometry is broken, not the sampler")
        return 1

    rng = np.random.default_rng(0)
    true_counts = {t: 0.0 for t in TYPES}
    samp_counts = {t: 0.0 for t in TYPES}
    n_entries = 0
    n_saturated = 0        # entries whose rep count hits the 10 ceiling (count field discarded)
    n_entries_seen = 0     # entries the 120-cell cap actually let through
    n_empty = 0
    n_used = 0
    cells_returned = 0

    for tip in feeding:
        activated = grid.activate_cells(tip.tolist(), n_max=N_MAX)
        if not activated:
            n_empty += 1
            continue
        n_used += 1

        # Truth: the composition of the activated block, weighted by the count in every voxel.
        for cell_type, count, _ix, _iy, _iz in activated:
            if cell_type in true_counts:
                true_counts[cell_type] += float(count)
            n_entries += 1
            if min(max(1, int(count) // 50), 10) == 10:
                n_saturated += 1

        # What the sampler hands the bot at that same position.
        space = InterstitialSpace.from_voxel_grid(grid, tip.tolist(), 1500.0, rng, max_time=25.0)
        cells_returned += len(space.cells)
        for c in space.cells:
            if c.cell_type in samp_counts:
                samp_counts[c.cell_type] += 1.0
        n_entries_seen += min(len(activated), 12)   # 120-cell cap / 10 reps per entry

    if n_used == 0:
        print("FAIL: every tumour-feeding terminal returned an empty voxel block")
        return 1

    true_tot = sum(true_counts.values())
    samp_tot = sum(samp_counts.values())
    if true_tot == 0 or samp_tot == 0:
        print("FAIL: no cells to compare")
        return 1

    fails = []

    print(f"  terminals walked: {n_used} ({n_empty} returned an empty block)")
    print(f"  composition over all tumour-feeding terminals:")
    print(f"    {'type':<9} {'SAMPLED':>9} {'TRUE(count-weighted)':>22} {'delta':>8}")
    for t in TYPES:
        s = pct(samp_counts[t], samp_tot)
        v = pct(true_counts[t], true_tot)
        d = s - v
        ok = abs(d) <= TOL_PP
        if not ok:
            fails.append(f"{t} {d:+.1f}pp")
        print(f"    [{'PASS' if ok else 'FAIL'}] {t:<9} {s:8.1f}% {v:21.1f}% {d:+7.1f}pp")

    s_null = pct(samp_counts["cancer"], samp_counts["cancer"] + samp_counts["healthy"])
    v_null = pct(true_counts["cancer"], true_counts["cancer"] + true_counts["healthy"])
    d_null = s_null - v_null
    ok_null = abs(d_null) <= TOL_PP
    if not ok_null:
        fails.append(f"abundance null {d_null:+.1f}pp")
    print(f"  [{'PASS' if ok_null else 'FAIL'}] abundance null cancer/(cancer+healthy): "
          f"sampled {s_null:.1f}%, true {v_null:.1f}%, delta {d_null:+.1f}pp")
    print(f"         (this null is what blind selectivity must be judged against — if it is wrong, "
          f"every selectivity claim is measured against the wrong baseline)")

    # ---- DIAGNOSTICS, NOT GATES ----------------------------------------------------------------
    # These describe the CURRENT `count // 50` sampler. They are printed to explain the failure
    # above, never to decide it: they re-implement the formula under suspicion, so a correct
    # rewrite would make them meaningless rather than green. Do not promote them to checks.
    sat = pct(n_saturated, n_entries)
    print(f"  diagnostic (not a gate): the current count//50 rep count hits its 10-per-entry "
          f"ceiling on {sat:.1f}% of voxel entries")
    print(f"         at that rate the voxel COUNT field barely influences the sample at all")
    print(f"  diagnostic (not a gate): {n_entries/n_used:.1f} entries offered per terminal, of which "
          f"~{n_entries_seen/n_used:.1f} are reachable before the 120-cell cap, in raw scan order")
    print(f"  observed: {cells_returned/n_used:.1f} cells returned per terminal")

    print()
    if fails:
        print("FAIL: the field the bot samples is NOT the field that is there — " + "; ".join(fails))
        print("      The sampler must weight representatives by the voxel count and must not stop")
        print("      after the first handful of entries in raw scan order.")
        return 1
    print("PASS: sampled composition reproduces the count-weighted tissue composition")
    return 0


if __name__ == "__main__":
    sys.exit(main())
