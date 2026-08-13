"""ONE COMMAND THAT SAYS WHETHER THE PROJECT IS SOUND. Run it before every commit.

    python tools/verify_all.py            # ~90s, includes the sanity sim
    python tools/verify_all.py --fast     # ~5s, skips the sim

WHY THIS EXISTS. This project kept going round the same loop: a fix reveals a bug, the numbers
move, the docs keep quoting the old numbers, and a claim nobody checked turns out to have been
false for weeks. Concretely, all four of these were live at once:

  * F_GRAD_0 existed as a literal in THREE files; the one that won was a default argument.
  * CLAUDE.md asserted kills came from the real zoned tumour. They did not, on 84.6% of visits.
  * A SILENT fallback fabricated a 72%-cancer field instead of failing.
  * 523 dijkstra paths were read as 523 vessels; they are 28 arterioles.

Every one of those was a claim with no guard behind it. So each now has a guard, and this runs all
of them together. A green run does NOT mean the physics is right -- it means nothing we have
already learned has quietly come undone.

CHECKS
  1. imports        every production module loads
  2. constants      no physics constant is a literal in two places (tools/check_constants.py)
  3. geometry       every geometry claim in CLAUDE.md re-derives from the CSV
  4. fallback-armed the synthetic-tumour fallback still raises rather than substituting
  5. sanity         the 120s sim matches the number CLAUDE.md advertises
  6. docs-fresh     CLAUDE.md's quoted sanity figure equals what the sim actually produced

Exit 0 = all green. Non-zero = read the output; do not commit.
"""
import argparse
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

PRODUCTION_MODULES = [
    "constants", "artery", "forces", "bot", "blood", "tumor", "lysis", "traffic",
    "interstitial", "immune", "emf_environment", "ppo_integration", "stream", "sim_engine",
]

# The sanity run CLAUDE.md tells every session to start with.
SANITY = dict(seed=42, max_time=120.0, n_swarm=300)


class Result:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, detail):
        self.rows.append((name, ok, detail))
        print(f"  [{'PASS' if ok else 'FAIL'}] {name:<14} {detail}")
        return ok


def run_py(code):
    """Run code in a clean interpreter rooted at the repo. Returns (rc, stdout+stderr)."""
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env["OMP_NUM_THREADS"] = "1"          # single-thread: the benchmark must be reproducible
    p = subprocess.run([PY, "-c", code], cwd=ROOT, env=env,
                       capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def check_imports(res):
    rc, out = run_py(
        "import importlib, sys\n"
        f"mods = {PRODUCTION_MODULES!r}\n"
        "bad = []\n"
        "for m in mods:\n"
        "    try: importlib.import_module(m)\n"
        "    except Exception as e: bad.append(f'{m}: {type(e).__name__}: {e}')\n"
        "print('OK' if not bad else 'BAD ' + ' | '.join(bad))\n"
    )
    ok = rc == 0 and "OK" in out and "BAD" not in out
    detail = (f"{len(PRODUCTION_MODULES)} production modules load"
              if ok else out.strip().splitlines()[-1][:160])
    return res.add("imports", ok, detail)


def check_tool(res, name, script, expect_rc=0):
    p = subprocess.run([PY, os.path.join(ROOT, script)], cwd=ROOT,
                       capture_output=True, text=True,
                       env={**{k: v for k, v in os.environ.items() if k != "PYTHONPATH"}})
    ok = p.returncode == expect_rc
    tail = [l for l in (p.stdout + p.stderr).strip().splitlines() if l.strip()]
    return res.add(name, ok, tail[-1][:160] if tail else f"exit {p.returncode}")


def check_fallback_armed(res):
    """The synthetic-tumour fallback must RAISE, not substitute. Proven by making it fire."""
    rc, out = run_py(
        "import random, os\n"
        "os.environ.pop('ANLS_ALLOW_SYNTHETIC_TUMOR', None)\n"
        "from interstitial import InterstitialSpace\n"
        "from tumor import VoxelTumorGrid\n"
        "g = VoxelTumorGrid(center_3d=[0,0,0], radius=0.006, capillary_positions=[], seed=1)\n"
        "far = (1.0, 1.0, 1.0)          # a metre away: the grid can return nothing here\n"
        "try:\n"
        "    InterstitialSpace.from_voxel_grid(g, far, 12000.0, random.Random(0))\n"
        "    print('NOT_ARMED: it silently fabricated a tumour')\n"
        "except RuntimeError:\n"
        "    print('ARMED')\n"
    )
    ok = "ARMED" in out and "NOT_ARMED" not in out
    detail = ("synthetic-tumour fallback raises instead of substituting"
              if ok else "FALLBACK IS SILENT AGAIN -- this is how fake kill counts got in")
    return res.add("fallback", ok, detail)


def read_claimed_sanity():
    """The cancer-kill figure CLAUDE.md advertises for the sanity run."""
    txt = open(os.path.join(ROOT, "CLAUDE.md")).read()
    m = re.search(r"Expect\s*~?(\d+)c", txt)
    return int(m.group(1)) if m else None


def check_sanity(res):
    rc, out = run_py(
        "from sim_engine import SimConfig, run_swarm_fast\n"
        f"r = run_swarm_fast(SimConfig(n_heroes=0, seed={SANITY['seed']}, dt=2e-3, "
        f"max_time={SANITY['max_time']}, use_immune=True, use_ai=True, "
        f"n_swarm={SANITY['n_swarm']}, save_trajectory=False, "
        "centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050))\n"
        "tc, th = r.swarm_cancer_kills, r.swarm_healthy_kills\n"
        "print(f'RESULT {tc} {th} {tc/(tc+max(th,1))*100:.2f}')\n"
    )
    m = re.search(r"RESULT (\d+) (\d+) ([\d.]+)", out)
    if not m:
        return res.add("sanity", False, f"sim did not complete: {out.strip()[-160:]}"), None
    tc, th, sel = int(m.group(1)), int(m.group(2)), float(m.group(3))
    ok = sel > 90 and tc > 0
    res.add("sanity", ok, f"{tc}c/{th}h sel={sel:.1f}%  (gate: sel>90 and kills>0)")

    # The fallback must not have fired even once.
    m2 = re.search(r"EMPTY on (\d+) = ([\d.]+)%", out)
    if m2:
        pct = float(m2.group(2))
        res.add("real-tumour", pct == 0.0,
                f"synthetic-field substitutions: {pct:.1f}% of interstitial visits "
                f"({'all kills from the real zoned tumour' if pct == 0 else 'KILLS ARE PARTLY FAKE'})")
    return ok, tc


def check_docs_fresh(res, measured_tc):
    """CLAUDE.md must quote the number the sim actually produces, or the docs are lying again."""
    claimed = read_claimed_sanity()
    if claimed is None:
        return res.add("docs-fresh", False, "could not find an 'Expect ~NNNc' figure in CLAUDE.md")
    if measured_tc is None:
        return res.add("docs-fresh", False, "no measured value (sanity did not run)")
    # 2% band: the model is quantized so small drift is not expected, but seed-level jitter in
    # future variants should not fail the build for a rounding difference.
    drift = abs(measured_tc - claimed) / max(claimed, 1)
    ok = drift <= 0.02
    return res.add("docs-fresh", ok,
                   f"CLAUDE.md says ~{claimed}c, sim produced {measured_tc}c "
                   f"({drift*100:.1f}% apart)" +
                   ("" if ok else "  <-- UPDATE CLAUDE.md, do not ignore this"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true",
                    help="skip the 120s sanity sim (static checks only)")
    args = ap.parse_args()

    print("ANLS VERIFY-ALL")
    print(f"  repo {ROOT}\n")

    res = Result()
    check_imports(res)
    check_tool(res, "constants", "tools/check_constants.py")
    check_tool(res, "geometry", "tools/verify_tumor_geometry.py")
    check_fallback_armed(res)

    measured = None
    if args.fast:
        print("  [SKIP] sanity         --fast: the sim was not run, so numbers are UNVERIFIED")
    else:
        _, measured = check_sanity(res)
        check_docs_fresh(res, measured)

    failed = [n for n, ok, _ in res.rows if not ok]
    print()
    if failed:
        print(f"RESULT: {len(failed)} check(s) FAILED: {', '.join(failed)}")
        print("Do not commit until these are green or you can say exactly why they are not.")
        return 1
    print(f"RESULT: all {len(res.rows)} checks pass." +
          ("  (--fast: physics numbers unverified)" if args.fast else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
