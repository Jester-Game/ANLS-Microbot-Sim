"""IS THE TUMOUR SAMPLED WHERE THE BOT ACTUALLY IS? Measures the voxel-offset histogram of the
cell entries that survive interstitial.py's cap and therefore reach the kill model.

WHY THIS EXISTS (defect D2-locality). tumor.py activate_cells scans a cube of voxels around the
bot with r_vox = max(1, int(ACTIVATION_RADIUS / VOXEL_SIZE)). ACTIVATION_RADIUS is 150um but
VOXEL_SIZE is ~183um, so the int() floors to 0 and the max() lifts it back to 1: the scan is a
3x3x3 = 27-voxel block, i.e. it reaches ~183um in every direction to represent a 150um sphere.
The entries are appended in raw scan order, starting at the corner (dx,dy,dz) = (-1,-1,-1).

That ordering only matters because the consumer truncates. InterstitialSpace.from_voxel_grid caps
at 120 cells with at most 10 representatives per entry, so roughly the first 12 entries of the
scan are all that ever reach the kill model. Those first entries are the (-1,-1,*) corner. The
bot's OWN voxel (0,0,0) is the 14th cell of the 27 in scan order and is never reached.

MEASURED (2026-08-15, 60 real capillary terminals): of the 720 entries that reached the kill
model, the bot's own voxel contributed ZERO. 100% came from dx = -1.

Why that is a defect and not a detail: the bot lyses cells drawn from a voxel up to ~317um away
(the (-1,-1,-1) diagonal) while record_lysis writes the depletion into the bot's OWN voxel. So
the sampler and the depletion disagree about where the bot is, and the shared-tumour depletion
fix of 2026-07-18 does not actually deplete what is being killed. It also means the composition
the bot meets is the composition of a fixed corner offset, not of its neighbourhood.

WHAT THIS GUARD CHECKS, over real capillary terminals from vessel_endpoints_mapped_523.csv fed
into the same VoxelTumorGrid the sim builds:
  1. The bot's own voxel (0,0,0) contributes a non-trivial share of the entries that reach the
     kill model. A sampler centred on the bot cannot have its centre absent.
  2. The offset distribution is centred on the bot: mean offset near zero on each axis, and each
     axis roughly balanced between -1 and +1.
  3. The scan is not systematically one-sided: no single dx/dy/dz plane may own everything.
Failing 1 or 2 means the truncated scan order is deciding which tissue the bot kills.

This guard does NOT check kill counts and must never be satisfied by changing a frozen constant
(CONTACT_DIST, INTERSTITIAL_DWELL_TIME_S, sigma_rupture_healthy, or the 25<sel<60 band).

Usage: env -u PYTHONPATH OMP_NUM_THREADS=1 python tools/check_sampler_locality.py
       exit 0 = the sampler is centred on the bot; exit 1 = it is not.
"""
import csv
import os
import random
import sys
from collections import Counter

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

CSV_PATH = os.path.join(ROOT, "vessel_endpoints_mapped_523.csv")
TUMOR_CENTER = [0.007982, -0.059003, 0.009018]   # sim_engine.py: Blender TumorCell_0000
TUMOR_RADIUS = 0.006
N_TERMINALS = 60          # real terminals sampled, deterministic (seeded)
SEED = 0

# Thresholds. These are properties of "centred", not tuned performance numbers.
MIN_OWN_VOXEL_FRAC = 0.02     # the bot's own voxel must contribute something. 1/27 = 0.037 if
                              # the scan were uniform; 0.02 is a deliberately generous floor.
MAX_ABS_MEAN_OFFSET = 0.35    # per-axis mean offset, in voxels. 0 = perfectly centred.
MAX_ONE_SIDED_FRAC = 0.80     # no single plane (e.g. dx=-1) may own more than 80% of entries.


def surviving_entries(activated):
    """Replay interstitial.py from_voxel_grid's cap to find which activate_cells entries actually
    produce cells. Rule (interstitial.py:200-227): per entry n_reps = max(1, count//50), capped at
    10 reps, and the whole build stops adding once 120 cells exist.

    Returns (list of (entry, n_cells_contributed), total_cells).
    The total is cross-checked against the REAL from_voxel_grid below, so if that rule ever changes
    this guard reports desync instead of silently measuring the wrong thing.
    """
    out = []
    total = 0
    for entry in activated:
        count = entry[1]
        reps = min(max(1, count // 50), 10)
        added = max(0, min(reps, 120 - total))
        total += added
        if added > 0:
            out.append((entry, added))
    return out, total


def main():
    from tumor import VoxelTumorGrid
    from interstitial import InterstitialSpace

    if not os.path.exists(CSV_PATH):
        print(f"FAIL: {CSV_PATH} missing. Regenerate with scripts/map_endpoints.py")
        return 1

    rows = list(csv.DictReader(open(CSV_PATH)))
    tips = np.array([[float(r["tip_x"]), float(r["tip_y"]), float(r["tip_z"])] for r in rows])
    center = np.array(TUMOR_CENTER)
    shell = 1.5 * TUMOR_RADIUS
    inside = tips[np.linalg.norm(tips - center, axis=1) <= shell]
    if len(inside) == 0:
        print("FAIL: no capillary tips inside the activation shell — geometry is broken.")
        return 1

    # Same grid the sim builds: angiotropism seeded from every real terminal.
    grid = VoxelTumorGrid(center_3d=TUMOR_CENTER, radius=TUMOR_RADIUS,
                          capillary_positions=[tuple(p) for p in tips], seed=SEED)

    r_vox = max(1, int(grid.ACTIVATION_RADIUS / grid.VOXEL_SIZE))
    print(f"  grid: VOXEL_SIZE={grid.VOXEL_SIZE*1e6:.1f}um  "
          f"ACTIVATION_RADIUS={grid.ACTIVATION_RADIUS*1e6:.1f}um  -> r_vox={r_vox} "
          f"({(2*r_vox+1)**3} voxels scanned)")
    print(f"  terminals inside shell: {len(inside)} of {len(tips)}; sampling {N_TERMINALS}")

    rng = np.random.default_rng(SEED)
    pick = rng.choice(len(inside), size=min(N_TERMINALS, len(inside)), replace=False)

    hist = Counter()          # (dx,dy,dz) -> cells that reached the kill model
    n_entries_used = 0
    n_visits = 0
    n_empty = 0
    desync = 0

    for k in pick:
        pos = tuple(inside[k])
        activated = grid.activate_cells(pos, n_max=400)
        if not activated:
            n_empty += 1
            continue
        n_visits += 1
        vx, vy, vz = grid._pos_to_voxel(pos)
        space = InterstitialSpace.from_voxel_grid(grid, pos, 12000.0, random.Random(int(k)))

        # MEASURE THE REAL ALLOCATION, NOT A REPLAY OF IT (rewritten 2026-08-16).
        #
        # This guard used to re-implement interstitial.py's cap rule locally
        # (`reps = min(max(1, count // 50), 10)`) and cross-check it by comparing only
        # len(space.cells) against its own total. When the sampler was replaced by a
        # proportional allocator, BOTH still returned exactly 120 cells, so the cross-check
        # passed while the allocation had changed completely. The guard went on reporting the
        # deleted rule's histogram as fact: 0.0% own-voxel, 99% at dx=-1, all four checks FAIL,
        # when the real allocator was already centred (3.4% own voxel, mean dx -0.006).
        #
        # A guard that re-implements the thing it is checking is not a guard, it is a copy that
        # rots. interstitial.py now records the true source voxel of every sampled cell, so this
        # reads the actual allocation instead.
        srcs = getattr(space, "cell_source_voxels", None)
        if srcs is None:
            desync += 1
            continue
        if len(srcs) != len(space.cells):
            desync += 1
        for (jx, jy, jz) in srcs:
            hist[(jx - vx, jy - vy, jz - vz)] += 1
            n_entries_used += 1

    fails = []

    def check(label, ok, detail):
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}: {detail}")
        if not ok:
            fails.append(label)

    if n_visits == 0:
        print("FAIL: every sampled terminal returned an empty grid — nothing to measure.")
        return 1

    total_cells = sum(hist.values())
    print(f"\n  visits with cells: {n_visits}  (empty: {n_empty})   "
          f"entries reaching kill model: {n_entries_used}   cells: {total_cells}")

    print("\n  voxel-offset histogram of cells that reached the kill model "
          "(offset relative to the bot's own voxel):")
    for off, cnt in sorted(hist.items(), key=lambda kv: -kv[1]):
        print(f"    {off}  {cnt:6d}  {100.0*cnt/total_cells:5.1f}%")

    # 1. The bot's own voxel must be represented.
    own = hist.get((0, 0, 0), 0)
    check("bot's own voxel (0,0,0) reaches the kill model",
          own > 0 and own / total_cells >= MIN_OWN_VOXEL_FRAC,
          f"{own}/{total_cells} = {100.0*own/total_cells:.1f}% "
          f"(need >= {100*MIN_OWN_VOXEL_FRAC:.0f}%)")

    # 2. The distribution is centred on the bot.
    for ax, name in enumerate("xyz"):
        m = sum(off[ax] * c for off, c in hist.items()) / total_cells
        check(f"mean offset on {name} is ~0",
              abs(m) <= MAX_ABS_MEAN_OFFSET,
              f"{m:+.3f} voxels ({m*grid.VOXEL_SIZE*1e6:+.0f}um), "
              f"limit +/-{MAX_ABS_MEAN_OFFSET}")

    # 3. No single plane owns the sample.
    for ax, name in enumerate("xyz"):
        planes = Counter()
        for off, c in hist.items():
            planes[off[ax]] += c
        worst_off, worst_c = planes.most_common(1)[0]
        check(f"no single {name}-plane dominates",
              worst_c / total_cells <= MAX_ONE_SIDED_FRAC,
              f"d{name}={worst_off:+d} holds {100.0*worst_c/total_cells:.1f}% "
              f"(limit {100*MAX_ONE_SIDED_FRAC:.0f}%)")

    if desync:
        print(f"\n  WARNING: sampler did not report per-cell source voxels on "
              f"{desync}/{n_visits} visits. interstitial.py's cap rule changed — update "
              f"surviving_entries() in this file before trusting the histogram.")

    print()
    if fails:
        print(f"FAIL: {len(fails)} locality check(s) failed: {', '.join(fails)}")
        print("The truncated 3x3x3 scan order, not the bot's position, is deciding which tissue")
        print("reaches the kill model. record_lysis writes depletion into the bot's own voxel,")
        print("which is not the voxel these cells came from.")
        return 1
    print("PASS: the tumour sampler is centred on the bot.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
