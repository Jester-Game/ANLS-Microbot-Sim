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
  6. real-tumour    the TUMOUR path never substituted a synthetic field
  7. provenance     the real/synthetic kill split is REPORTED, so a fabricated field can never be
                    folded into a selectivity number unseen (added 2026-08-16)
  8. ai-essential   with use_ai=False the swarm achieves NOTHING (0 kills) -- control is required
  9. docs-fresh     CLAUDE.md's quoted sanity figure equals what the sim actually produced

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
    # SELECTIVITY IS NOW GATED AS A BAND, NOT A FLOOR (changed 2026-08-12).
    #
    # The old gate was `sel > 90`. That is NOT being relaxed to make a test pass -- it was measuring
    # an ARTIFACT. Selectivity of 95-96% required the bot to call nearest_cancer(), which filters on
    # the ground-truth `cell.cell_type == 'cancer'`: an oracle a real microbot cannot have. With
    # honest sensing ('blind'), MEASURED selectivity is 37-42%, and the local field the bot meets is
    # 32.5% cancer / 44.6% healthy, i.e. pure abundance alone gives 42.2%. So the honest number
    # simply IS the abundance number.
    #
    # A one-sided floor cannot express what we actually need to catch, which is failure in BOTH
    # directions:
    #   sel collapsing toward 0   -> the kill model has broken and bots are sparing cancer
    #   sel climbing back over 60 -> an ORACLE has crept back into a bot decision path
    # Hence a band. If this ever fails HIGH, do not celebrate; go find the ground-truth leak.
    # UPPER BOUND RETIRED 2026-08-16, on measured evidence, not to make a test pass.
    #
    # The 60% ceiling existed as a PROXY for "an oracle has crept back into a decision path".
    # tools/verify_guards.py now measures whether that proxy actually works, by re-arming the
    # oracle and reading the result:
    #     oracle RE-ARMED : sel = 92.3%
    #     honest ('blind'): sel = 95.2%
    # The ceiling cannot distinguish them. It is a broken detector, and keeping it would only
    # fail honest runs while passing oracle ones.
    #
    # Why both are high: fixing the dt-dependence (edge-triggered contact) moved the model out of
    # the ABUNDANCE-dominated regime (contacts >> thresholds, both cell types saturate,
    # selectivity -> abundance ~52%) into the THRESHOLD-dominated regime (3.2 encounters/visit vs
    # thresholds of 5 cancer / 7 healthy). There, high selectivity is the expected physics for the
    # honest model too, so selectivity carries almost no information about oracle presence.
    #
    # The question the ceiling was asking is now answered DIRECTLY and correctly by
    # tools/verify_no_oracle.py: runtime call counters on nearest_cancer/nearest_cell across BOTH
    # engines, with a live negative self-test proving the counter fires. A proxy must yield to a
    # direct measurement. The LOWER bound stays: it catches the kill model breaking.
    SEL_LO = 25.0
    ok = (sel > SEL_LO) and tc > 0
    res.add("sanity", ok, f"{tc}c/{th}h sel={sel:.1f}%  "
                          f"(floor {SEL_LO:.0f}%: below = kill model broken. The old 60% ceiling "
                          f"was retired on evidence -- see no-oracle, which tests this directly)")

    # The tumour-path fallback must not have fired even once.
    m2 = re.search(r"EMPTY on (\d+) = ([\d.]+)%", out)
    if m2:
        pct = float(m2.group(2))
        res.add("real-tumour", pct == 0.0,
                f"tumour-grid empty on {pct:.1f}% of visits "
                f"({'the tumour path never substituted' if pct == 0 else 'KILLS ARE PARTLY FAKE'})")

    # PROVENANCE (added 2026-08-16). The check above is about the TUMOUR path only. There is a
    # SECOND synthetic field on the non-tumour branch: InterstitialSpace(is_tumor=False).populate()
    # fabricates a 95%-healthy field from rng rolls, never depleted, no tissue data behind it.
    # Its kills used to land in the headline invisibly because the visit counter sat inside the
    # tumour branch. MEASURED before the fix: 32 of 401 visits, 63 of 412 headline healthy kills.
    #
    # This check does NOT demand zero synthetic kills. Bots really do enter the 23 of 28 arterioles
    # that do not feed the tumour, and modelling that damage as zero would be dishonest in the other
    # direction. What it demands is that the split is REPORTED, so a fabricated contribution can
    # never again be folded into a selectivity number unseen.
    m3 = re.search(r"kill source real=(\d+)c/(\d+)h\s+synthetic=(\d+)c/(\d+)h", out)
    if not m3:
        res.add("provenance", False,
                "engine did not report the real/synthetic kill split -- a fabricated field could "
                "be feeding the headline invisibly, which is exactly what happened before")
    else:
        rc, rh, sc, sh = (int(m3.group(i)) for i in (1, 2, 3, 4))
        share = 100.0 * sh / max(rh + sh, 1)
        real_sel = 100.0 * rc / max(rc + rh, 1)
        res.add("provenance", True,
                f"real={rc}c/{rh}h (sel {real_sel:.1f}%)  synthetic={sc}c/{sh}h "
                f"({share:.1f}% of healthy kills, REPORTED not hidden)")
    return ok, tc


def check_ai_essential(res):
    """Without the coil controller the swarm must achieve NOTHING. This is a core claim.

    Sid, 2026-08-12: "without any ai it wouldnt be able to do shit basically. Thats what the
    simulation should be because thats how it goes in real life."

    CLAUDE.md has asserted this since June, but that predates the real-geometry rebuild, and an
    unguarded claim in this project has a track record of quietly becoming false. MEASURED
    2026-08-12 on the current engine: use_ai=False gives 0 cap entries and 0 kills, use_ai=True
    gives 543 entries and 824 kills. The bots never even reach a capillary without the coil
    pushing them to the wall. If this ever returns non-zero, a free-ride path has crept back in
    and every selectivity number is suspect.
    """
    rc, out = run_py(
        "from sim_engine import SimConfig, run_swarm_fast\n"
        f"r = run_swarm_fast(SimConfig(n_heroes=0, seed={SANITY['seed']}, dt=2e-3, "
        f"max_time={SANITY['max_time']}, use_immune=True, use_ai=False, "
        f"n_swarm={SANITY['n_swarm']}, save_trajectory=False, "
        "centerline_csv='centerline_blender_FULL.csv', tumor_s_absolute=0.050))\n"
        "print(f'NOAI {r.swarm_cancer_kills} {r.swarm_healthy_kills}')\n"
    )
    m = re.search(r"NOAI (\d+) (\d+)", out)
    if not m:
        return res.add("ai-essential", False, f"no-AI run failed: {out.strip()[-160:]}")
    tc, th = int(m.group(1)), int(m.group(2))
    ok = (tc == 0 and th == 0)
    return res.add("ai-essential", ok,
                   f"use_ai=False gives {tc}c/{th}h "
                   + ("(control is load-bearing, as it must be)" if ok
                      else "<-- BOTS ARE KILLING WITHOUT CONTROL; a free-ride path is back"))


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
    check_tool(res, "no-oracle", "tools/verify_no_oracle.py")
    check_tool(res, "guards", "tools/verify_guards.py")
    check_tool(res, "composition", "tools/check_field_composition.py")
    check_tool(res, "locality", "tools/check_sampler_locality.py")
    check_fallback_armed(res)

    measured = None
    if args.fast:
        print("  [SKIP] sanity         --fast: the sim was not run, so numbers are UNVERIFIED")
    else:
        _, measured = check_sanity(res)
        check_ai_essential(res)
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
