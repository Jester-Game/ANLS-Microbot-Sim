"""WHERE DID EACH KILL'S CELLS COME FROM? Provenance guard for the headline numbers.

    python tools/check_kill_provenance.py            # 120s sanity run, ~60s wall
    python tools/check_kill_provenance.py --time 30 --bots 100   # quick smoke

WHY THIS EXISTS
---------------
verify_all.py already has a "real-tumour" check. It reads the engine's own line

    INVARIANTS: interstitial visits=N, tumor grid returned EMPTY on 0 = 0.0%

and passes when that percentage is 0.0. That check is TRUE and STRUCTURALLY BLIND at the same
time, which is the worst combination a guard can have.

sim_engine.py has TWO interstitial paths at the capillary exit:

    if is_tumor_branch:                                   # sim_engine.py:1580
        _inv["interstitial_calls"] += 1                   # sim_engine.py:1592  <-- counter is HERE
        ...
        space = InterstitialSpace.from_voxel_grid(...)    # real, shared, DEPLETING tumour
    else:
        space = InterstitialSpace(is_tumor=False)         # sim_engine.py:1597
        space.populate(py_rng, n_cells=120)               # sim_engine.py:1598

The counter sits INSIDE the tumour branch. So `interstitial_calls` is not "interstitial visits",
it is "tumour-branch visits", and the 0.0% is computed over a denominator that excludes the other
path entirely. The non-tumour path builds a fabricated 95%-healthy / 5%-stromal field from a random
number generator, never touches the voxel grid, is never depleted by record_lysis, and its kills are
added to the SAME c_kills / h_kills arrays that produce the headline selectivity.

That is a second synthetic field feeding the headline, and the existing guard cannot see it by
construction. This file closes that hole by measuring provenance at the only place where it is
unambiguous: the object handed to simulate_interstitial().

HOW IT MEASURES
---------------
It does not parse source text and it does not trust any counter in the engine. It wraps the two
constructors so every InterstitialSpace is stamped with how it was built:

    InterstitialSpace.from_voxel_grid  ->  provenance 'real'       (cells came from VoxelTumorGrid)
    InterstitialSpace.populate         ->  provenance 'synthetic'  (cells came from rng rolls)

then wraps simulate_interstitial() and attributes that call's cancer/healthy kills to the stamp. A
space that reaches simulate_interstitial() carrying NO stamp is a third construction path nobody
knew about, and is reported as 'unstamped' -- also a failure.

PASS means all three of:
    1. zero kills from a synthetic field
    2. zero visits with unstamped provenance
    3. the engine's own reported visit count equals the true visit count
       (if it does not, verify_all's real-tumour percentage has a short denominator and is
        reporting on a subset of the run while appearing to report on all of it)

Check 3 is the one that matters most. A guard that measures a subset while claiming coverage is how
this project got burned in July, and it will happen again with a different subset unless the
denominator itself is checked.

Exit 0 = pass. Exit 1 = a synthetic field is feeding the headline, or the existing guard is blind.
"""
import argparse
import io
import os
import sys
from contextlib import redirect_stdout

os.environ.setdefault("OMP_NUM_THREADS", "1")   # reproducible: must be set before numpy loads
os.environ.pop("PYTHONPATH", None)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# The run CLAUDE.md tells every session to start with.
SANITY = dict(seed=42, max_time=120.0, n_swarm=300)


class Ledger:
    """Kills and visits, split by how the cell field was built."""

    def __init__(self):
        self.visits = {"real": 0, "synthetic": 0, "unstamped": 0}
        self.cancer = {"real": 0, "synthetic": 0, "unstamped": 0}
        self.healthy = {"real": 0, "synthetic": 0, "unstamped": 0}

    def record(self, kind, ck, hk):
        self.visits[kind] += 1
        self.cancer[kind] += ck
        self.healthy[kind] += hk

    def total_visits(self):
        return sum(self.visits.values())

    @staticmethod
    def sel(c, h):
        return 100.0 * c / (c + h) if (c + h) else float("nan")


def install_probes(ledger):
    """Stamp every InterstitialSpace with its provenance, then attribute kills to the stamp.

    sim_engine.py does `from interstitial import InterstitialSpace, simulate_interstitial` INSIDE
    the capillary-exit block, i.e. it re-reads the module attribute on every visit. So patching the
    module here is picked up by the engine with no change to sim_engine.py.
    """
    import interstitial

    _orig_populate = interstitial.InterstitialSpace.populate
    _orig_from_grid = interstitial.InterstitialSpace.from_voxel_grid.__func__
    _orig_sim = interstitial.simulate_interstitial

    def populate(self, *a, **kw):
        out = _orig_populate(self, *a, **kw)
        # Cells here come from rng rolls against hardcoded composition fractions
        # (interstitial.py:143-176). No voxel grid, no depletion, infinite supply.
        object.__setattr__(self, "_anls_provenance", "synthetic")
        return out

    def from_voxel_grid(cls, voxel_grid, bot_pos_3d, stiffness, rng, **kw):
        nav = _orig_from_grid(cls, voxel_grid, bot_pos_3d, stiffness, rng, **kw)
        object.__setattr__(nav, "_anls_provenance", "real")
        return nav

    def simulate_interstitial(space, *a, **kw):
        out = _orig_sim(space, *a, **kw)
        kind = getattr(space, "_anls_provenance", "unstamped")
        ledger.record(kind, out.get("cancer_kills", 0), out.get("healthy_kills", 0))
        return out

    interstitial.InterstitialSpace.populate = populate
    interstitial.InterstitialSpace.from_voxel_grid = classmethod(from_voxel_grid)
    interstitial.simulate_interstitial = simulate_interstitial


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SANITY["seed"])
    ap.add_argument("--time", type=float, default=SANITY["max_time"])
    ap.add_argument("--bots", type=int, default=SANITY["n_swarm"])
    args = ap.parse_args()

    ledger = Ledger()
    install_probes(ledger)

    from sim_engine import SimConfig, run_swarm_fast

    buf = io.StringIO()
    with redirect_stdout(buf):
        res = run_swarm_fast(SimConfig(
            n_heroes=0, seed=args.seed, dt=2e-3, max_time=args.time,
            use_immune=True, use_ai=True, n_swarm=args.bots, save_trajectory=False,
            centerline_csv="centerline_blender_FULL.csv", tumor_s_absolute=0.050))
    engine_out = buf.getvalue()

    # What the engine itself thinks it counted.
    import re
    m = re.search(r"interstitial visits=(\d+)", engine_out)
    engine_visits = int(m.group(1)) if m else None

    tc, th = res.swarm_cancer_kills, res.swarm_healthy_kills
    true_visits = ledger.total_visits()

    print("KILL PROVENANCE")
    print(f"  run: seed={args.seed}  t={args.time:.0f}s  bots={args.bots}\n")
    print(f"  {'field':<11}{'visits':>8}{'cancer':>9}{'healthy':>9}{'selectivity':>13}")
    for kind in ("real", "synthetic", "unstamped"):
        c, h, v = ledger.cancer[kind], ledger.healthy[kind], ledger.visits[kind]
        s = f"{Ledger.sel(c, h):.2f}%" if (c + h) else "-"
        print(f"  {kind:<11}{v:>8}{c:>9}{h:>9}{s:>13}")
    print(f"  {'HEADLINE':<11}{true_visits:>8}{tc:>9}{th:>9}"
          f"{Ledger.sel(tc, th):>12.2f}%")
    print()

    fails = []

    # ---- 0. the guard actually measured something ----------------------------------------------
    # MEASURED while writing this file: at --time 20 --bots 100 the run produces ZERO interstitial
    # visits (kills only start accruing once wall-pinned bots reach the slow-flow tumour zone), and
    # all the checks below passed on an empty ledger. A guard that reports PASS having observed
    # nothing is worse than no guard, because it launders absence of evidence into a green tick.
    if true_visits == 0:
        fails.append("ZERO interstitial visits were observed, so nothing was actually checked. "
                     "Use the full sanity run (--time 120 --bots 300); short runs never reach the "
                     "tumour zone.")
        print(f"  [FAIL] guard-is-live       {fails[-1]}")
        print("\nRESULT: 1 check FAILED (vacuous run).")
        return 1
    print(f"  [PASS] guard-is-live       observed {true_visits} interstitial visits")

    # ---- 1. no synthetic kills in the headline -------------------------------------------------
    sc, sh = ledger.cancer["synthetic"], ledger.healthy["synthetic"]
    if sc or sh:
        share_c = 100.0 * sc / tc if tc else 0.0
        share_h = 100.0 * sh / th if th else 0.0
        fails.append(
            f"{sc}c/{sh}h of the headline came from a FABRICATED cell field "
            f"({share_c:.1f}% of cancer kills, {share_h:.1f}% of healthy kills). "
            f"Source: sim_engine.py:1597-1598, InterstitialSpace(is_tumor=False).populate(120) "
            f"-- rng rolls, no voxel grid, never depleted.")
        print(f"  [FAIL] no-synthetic-kills  {fails[-1]}")
        rc, rh = ledger.cancer["real"], ledger.healthy["real"]
        print(f"         real-field-only selectivity would be {Ledger.sel(rc, rh):.2f}% "
              f"vs the {Ledger.sel(tc, th):.2f}% currently quoted. This number is NOT a result; "
              f"it is the size of the contamination.")
    else:
        print("  [PASS] no-synthetic-kills  every headline kill came from the real voxel tumour")

    # ---- 2. every visit accounted for ----------------------------------------------------------
    if ledger.visits["unstamped"]:
        fails.append(f"{ledger.visits['unstamped']} interstitial visits used a space built by "
                     f"neither from_voxel_grid nor populate -- a third construction path exists")
        print(f"  [FAIL] all-visits-stamped  {fails[-1]}")
    else:
        print("  [PASS] all-visits-stamped  every space was built by a known path")

    # ---- 3. the EXISTING guard's denominator is the whole run -----------------------------------
    if engine_visits is None:
        fails.append("engine printed no 'interstitial visits=' line; cannot check the denominator "
                     "verify_all's real-tumour check divides by")
        print(f"  [FAIL] guard-denominator  {fails[-1]}")
    elif engine_visits != true_visits:
        missed = true_visits - engine_visits
        fails.append(
            f"engine reports {engine_visits} interstitial visits, there were actually "
            f"{true_visits} ({missed} = {100.0*missed/true_visits:.1f}% invisible). "
            f"_inv['interstitial_calls'] += 1 sits at sim_engine.py:1592, INSIDE "
            f"`if is_tumor_branch:`, so verify_all's real-tumour 0.0% is computed over the "
            f"tumour branch only while reading as a statement about the whole run.")
        print(f"  [FAIL] guard-denominator   {fails[-1]}")
    else:
        print(f"  [PASS] guard-denominator   engine counted all {true_visits} visits; "
              f"verify_all's real-tumour percentage covers the whole run")

    print()
    if fails:
        print(f"RESULT: {len(fails)} check(s) FAILED.")
        print("A synthetic field feeding the headline is not a small error: it is a number with no "
              "tumour behind it. Fix the engine, do not relax this file.")
        return 1
    print("RESULT: all 3 checks pass. Every kill is traceable to the real depleting tumour, and "
          "the existing real-tumour guard sees the whole run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
