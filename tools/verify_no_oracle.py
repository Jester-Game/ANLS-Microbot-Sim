"""NO-ORACLE CHECK. Proves, at RUNTIME, that no bot decision path reads the ground-truth cell type.

WHY THIS EXISTS. Until 2026-08-12 the headline selectivity of ~95% was an ORACLE artefact:
interstitial steering called `InterstitialSpace.nearest_cancer()`, which filters on `cell.cell_type`
-- the ground-truth label. The bot was TOLD which cells were cancer and drove straight at them, so
the paper's claim ("selectivity comes from cancer cells being mechanically softer") was circular.
The de-oracling changed steering to `nearest_cell()` (nearest cell of ANY type) and selectivity fell
to ~40%, which is the honest number.

WHY IT EXISTS *AGAIN* (the defect this file was written for). `SimConfig` has TWO oracle-capable
fields about 18 lines apart:
    guidance: str = 'evidence'               (line ~130)
    interstitial_guidance: str = 'blind'     (line ~148)
`run_swarm_fast` passes the SECOND one. `run_hero_trial` passes the FIRST one straight into
`simulate_interstitial(..., guidance=config.guidance)`, and `simulate_interstitial` routes
'evidence'|'ai'|'ppo' to `nearest_cancer()`. The 2026-08-12 de-oracling only touched the swarm
field. The HERO engine -- the full-physics engine, the one whose per-bot numbers get quoted in
figures and in the paper -- has been running the oracle the entire time.

WHY THIS IS NOT A STATIC SCAN. A grep or AST scan CANNOT catch this and must not be written:
  * `run_hero_trial` passes a NAME (`config.guidance`), not a literal, so no AST pass can resolve
    which branch of `simulate_interstitial` runs without executing it.
  * `interstitial.py` legitimately reads `cell.stiffness` and `cell.cell_type` inside the KILL loop
    (the rupture model is allowed to know what it just lysed; the STEERING is not). A text scan
    cannot separate "sensed to decide where to go" from "recorded after the fact".
So this guard RUNS the sim and counts actual calls. Ground truth, not inference.

WHAT IT CHECKS. `nearest_cancer` and `nearest_cell` are wrapped with counters, then:
  CHECK 1  swarm path (`run_swarm_fast`, 100 bots, 60s):  nearest_cancer == 0, nearest_cell > 0
  CHECK 2  hero path  (`run_trial`, 1 hero, 300s):        nearest_cancer == 0, nearest_cell > 0
  CHECK 3  NEGATIVE SELF-TEST: the same swarm run with the oracle deliberately requested MUST be
           detected (counter fires, or the code refuses with an ANLS_ALLOW_ORACLE error).
`nearest_cell > 0` is not decoration: without it a run that never reached interstitial space would
pass vacuously, which is exactly how a guard rots into a green light that measures nothing.
CHECK 3 is the same idea one level up -- a counter that has never been seen to fire is not evidence.

Usage: env -u PYTHONPATH OMP_NUM_THREADS=1 python tools/verify_no_oracle.py   (exit 0 = no oracle)
Runtime ~25s. It is NOT a physics check: green means no decision path read a ground-truth label,
nothing more.
"""
import contextlib
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)              # the sim resolves centerline / dijkstra CSVs relative to cwd
sys.path.insert(0, ROOT)

COUNTS = {"nearest_cancer": 0, "nearest_cell": 0}


def install_counters():
    """Wrap both nearest_* methods so every call is recorded, whatever calls it.

    The increment happens BEFORE delegating, so this still records the violation if a future
    `nearest_cancer` raises (see fix_spec: raise unless ANLS_ALLOW_ORACLE=1).
    """
    from interstitial import InterstitialSpace

    orig_cancer = InterstitialSpace.nearest_cancer
    orig_cell = InterstitialSpace.nearest_cell

    def counted_cancer(self):
        COUNTS["nearest_cancer"] += 1
        return orig_cancer(self)

    def counted_cell(self):
        COUNTS["nearest_cell"] += 1
        return orig_cell(self)

    InterstitialSpace.nearest_cancer = counted_cancer
    InterstitialSpace.nearest_cell = counted_cell


def reset():
    COUNTS["nearest_cancer"] = 0
    COUNTS["nearest_cell"] = 0


def run_quiet(fn):
    """Run fn with the sim's very loud stdout captured. Returns (ok, error_string)."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            fn()
        return True, ""
    except Exception as exc:                       # noqa: BLE001 - reported, never swallowed
        return False, f"{type(exc).__name__}: {exc}"


def swarm_run(guidance):
    from sim_engine import SimConfig, run_swarm_fast

    def go():
        run_swarm_fast(SimConfig(
            n_heroes=0, seed=42, dt=2e-3, max_time=60.0, use_immune=True, use_ai=True,
            n_swarm=100, save_trajectory=False,
            centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050,
            interstitial_guidance=guidance))
    return go


def hero_run():
    from sim_engine import SimConfig, run_trial

    def go():
        run_trial(SimConfig(
            n_heroes=1, seed=42, dt=2e-3, max_time=300.0, use_immune=True, use_ai=True,
            n_swarm=0, save_trajectory=False,
            centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050))
    return go


def check_path(label, runner, detail):
    """A production path must call nearest_cell and NEVER nearest_cancer."""
    reset()
    ok, err = run_quiet(runner)
    nc, ncell = COUNTS["nearest_cancer"], COUNTS["nearest_cell"]

    if nc > 0:
        print(f"  FAIL {label}: nearest_cancer() called {nc} times -- THE BOT IS READING "
              f"ground-truth cell_type. {detail}")
        if not ok:
            print(f"       (run then aborted: {err})")
        return False
    if not ok:
        print(f"  FAIL {label}: run did not complete, so this check proves NOTHING. {err}")
        return False
    if ncell == 0:
        print(f"  FAIL {label}: nearest_cell() called 0 times -- interstitial space was never "
              f"entered, so a zero nearest_cancer count is vacuous, not a pass.")
        return False
    print(f"  PASS {label}: nearest_cancer=0, nearest_cell={ncell} (path exercised, blind sensing)")
    return True


def check_negative(label, runner):
    """Self-test: with the oracle deliberately requested, this guard MUST notice.

    Two acceptable outcomes, both proving the oracle cannot pass unseen:
      (a) the counter fires        -- current behaviour, the guard detects it
      (b) the call refuses to run  -- post-fix behaviour, nearest_cancer raises without
                                      ANLS_ALLOW_ORACLE=1, so the oracle cannot even execute
    Anything else means this guard is blind and its green result is worthless.
    """
    reset()
    assert os.environ.get("ANLS_ALLOW_ORACLE") != "1", \
        "ANLS_ALLOW_ORACLE=1 is set; unset it or the negative self-test proves nothing"
    ok, err = run_quiet(runner)
    nc = COUNTS["nearest_cancer"]

    if nc > 0:
        print(f"  PASS {label}: oracle requested -> detected {nc} nearest_cancer() calls. "
              f"The counter fires, so a zero above is real evidence.")
        return True
    if not ok and "ORACLE" in err.upper():
        print(f"  PASS {label}: oracle requested -> refused at the source ({err[:90]}). "
              f"It cannot execute at all.")
        return True
    if not ok:
        print(f"  FAIL {label}: oracle requested but the run died for an unrelated reason, so the "
              f"self-test proves nothing. {err}")
        return False
    print(f"  FAIL {label}: oracle requested and NOTHING happened -- 0 calls counted, no refusal. "
          f"This guard is BLIND; do not trust any PASS above it.")
    return False


def main():
    print("NO-ORACLE CHECK (runtime call counters on InterstitialSpace)")
    print("  A bot may never consult cell_type to decide where to go. The kill model may read it "
          "AFTER contact;\n  the steering may not. nearest_cancer() filters on the ground-truth "
          "label, so any call from a\n  decision path is an oracle.\n")
    install_counters()

    results = []
    results.append(check_path(
        "swarm path  (run_swarm_fast, 100 bots, 60s)", swarm_run('blind'),
        "run_swarm_fast passes config.interstitial_guidance into simulate_interstitial."))
    results.append(check_path(
        "hero  path  (run_trial, 1 hero, 300s)      ", hero_run(),
        "run_hero_trial passes config.guidance (default 'evidence') into simulate_interstitial, "
        "which routes 'evidence'|'ai'|'ppo' to nearest_cancer()."))
    results.append(check_negative(
        "negative self-test (oracle forced on)      ", swarm_run('evidence')))
    print()

    n_fail = results.count(False)
    if n_fail:
        print(f"RESULT: {n_fail} failure(s). Selectivity produced while any decision path can read "
              f"cell_type is\n        an ORACLE number and must never be quoted. Fix the path, do "
              f"not relax this check.")
        return 1
    print("RESULT: no decision path reads ground-truth cell_type, on either engine, and the "
          "detector is\n        proven live by the negative self-test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
