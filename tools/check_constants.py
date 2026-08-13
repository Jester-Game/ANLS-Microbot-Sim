"""SINGLE-SOURCE-OF-TRUTH CHECK for physics constants. Fails on the F_GRAD_0 defect class.

WHY THIS EXISTS. On 2026-08-03 `F_GRAD_0` was found to exist as a literal in THREE places:
`constants.py`, a default argument in `interstitial.py`, and a stale block in
`training/train_ppo_v3.py`. The one that actually won every call was the DEFAULT ARGUMENT, because
`sim_engine.py` never passed it. So correcting a NEVER-VIOLATE constant in `constants.py` changed
the benchmark by exactly zero, and the production kill pipeline had never once read it.

That is invisible to review. A default argument reads like configuration, not like a constant, so
nobody looks twice. This script looks twice, mechanically, every time.

WHAT IT CHECKS
  1. NUMERIC DEFAULT ARGUMENTS in production code. Any `def f(..., x=<number>)` matching a
     constants.py value is a shadow and FAILS. Non-matching small ones are WARNED, because that is
     precisely where the next shadow will hide.
  2. DUPLICATED VALUES. Any distinctive constants.py value re-typed as a literal elsewhere in
     production FAILS, whether or not the name matches.
  3. constants.py COMMENT DRIFT. Any constant whose comment states a value disagreeing with what it
     actually computes -- the real `MAG_MOM  # ~1.19e-11` case, which computes to 1.2215e-11.

Common numbers (0, 1, 2, 0.5, 100 ...) are ignored or every loop bound would trip it. Deliberate
exceptions go in ALLOW below WITH A REASON, never silently.

LIMIT YOU MUST KNOW ABOUT. This matches on VALUE. It cannot tell you which constant a literal was
MEANT to be, and picking the wrong name is a real hazard when two constants happen to be nearly
equal. Live example from this repo: `95.4e-6` matches BOTH
    ECM_BOT_SPEED_MS_SYNC_UPPER = 9.540000e-05   (ECM step-out sync ceiling)
    V_PROP_WALL_FULL            = 9.538002e-05   (RFT wall propulsion)
which differ by 0.021%. Three sites used it as PROPULSION SPEED (`self.s += speed*dt`), so
V_PROP_WALL_FULL was correct and the first fix reached for the wrong one. Always read the call site
and choose the name by MEANING; this tool only tells you a duplicate exists.

Usage: python tools/check_constants.py      (exit 0 = no shadowed or duplicated constants)
"""
import ast
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Files whose numbers must agree with constants.py. Blender/demo/archive code is excluded: it is
# visualisation, it feeds no benchmark number, and it legitimately hardcodes scene values.
PRODUCTION = [
    "sim_engine.py", "interstitial.py", "forces.py", "bot.py", "blood.py", "tumor.py",
    "lysis.py", "traffic.py", "artery.py", "immune.py", "emf_environment.py",
    "ppo_integration.py", "stream.py",
    "training/train_ppo_v3.py", "training/train_ppo_real.py",
]

# Values so common they carry no information. Matching one is not evidence of a shadow.
BORING = {0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 0.5, 100.0, 1000.0, 0.1,
          0.25, 0.75, -1.0, 12.0, 15.0, 16.0, 20.0, 24.0, 30.0, 45.0, 50.0, 60.0, 90.0, 120.0,
          180.0, 200.0, 360.0, 500.0, 0.01, 0.001, 0.05, 0.9, 0.95, 0.99, 1.5, 2.5}

# Deliberate exceptions. Each needs a reason. An empty dict is the goal.
ALLOW = {
    # ("file.py", "SYMBOL"): "why this duplicate is correct and must stay",
}

REL_TOL = 1e-9


def load_constants():
    """{name: value} for every numeric module-level constant in constants.py, by importing it."""
    spec = importlib.util.spec_from_file_location("_anls_constants",
                                                  os.path.join(ROOT, "constants.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {k: float(v) for k, v in vars(mod).items()
            if k.isupper() and isinstance(v, (int, float)) and not isinstance(v, bool)}


def numeric_literals(tree):
    """Yield (value, lineno, kind) for numeric constants, tagging default arguments."""
    default_ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in list(node.args.defaults) + [x for x in node.args.kw_defaults if x]:
                for sub in ast.walk(d):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, (int, float)):
                        default_ids.add(id(sub))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
                and not isinstance(node.value, bool):
            kind = "default-arg" if id(node) in default_ids else "literal"
            yield float(node.value), node.lineno, kind


def close(a, b):
    if a == b:
        return True
    if b == 0:
        return abs(a) < 1e-300
    return abs(a - b) / abs(b) < REL_TOL


def sig_figs(x):
    """Significant figures in x. The discriminator between a real shadow and a coincidence.

    A first version of this check flagged 288 "failures" and was useless, because round numbers
    collide by accident: 0.3 matched SIX unrelated constants (FILL_FRACTION, MAX_WALL_STRAIN,
    MU_K_BASE, MU_WALL, PULSE_AMP, TISSUE_RELAX_TAU), and 2000 matched CAP_WALL_E. Nobody re-typed
    CAP_WALL_E; they typed 2000 because the number is 2000.

    A genuine shadow carries PRECISION that can only have been copied: 1.054e-10, 9.54e-05,
    1.084038e-10. Three or more significant figures is the line. Below it, a match is evidence of
    nothing, and reporting it buries the real case.
    """
    s = f"{abs(x):.12e}"                       # d.dddddddddddde[+-]xx
    mantissa = s.split("e")[0].replace(".", "").rstrip("0")
    return max(1, len(mantissa))


def comment_drift(consts):
    """Catch `X = <expr>   # ~<stale value>` where the comment disagrees with reality."""
    out = []
    path = os.path.join(ROOT, "constants.py")
    # The number must be the FIRST thing in the comment, optionally after ~ or =. Anything looser
    # picks up prose and produces garbage: "# midpoint of 5-10x" yielded 5, "# ln(2L/a) = 3.0"
    # yielded 2, and "# cancer modulus (Cross 2007)" yielded 2007 as if it were a value.
    # The real drift cases both look like `# ~1.19e-11 A.m^2`, i.e. value first.
    decl = re.compile(r"\s*([A-Z_][A-Z0-9_]*)\s*=[^#]*#\s*[~=]?\s*"
                      r"([0-9]+\.?[0-9]*(?:[eE][-+]?[0-9]+)?)\b")
    for i, line in enumerate(open(path).read().splitlines(), 1):
        m = decl.match(line)
        if not m:
            continue
        name, claimed = m.group(1), float(m.group(2))
        # A bare 4-digit number in 1900-2100 is a citation year, not a value.
        if claimed.is_integer() and 1900 <= claimed <= 2100:
            continue
        if name not in consts or claimed == 0:
            continue
        actual = consts[name]
        if actual == 0:
            continue
        drift = abs(actual - claimed) / abs(claimed)
        # Only flag a comment that is clearly TRYING to restate the same value in the same units.
        #
        # Most comments here restate the value in DIFFERENT units on purpose and are correct:
        #   BOT_LENGTH = 20e-6   # 20 um helix length     <- "20" vs 2e-5, off by 1e6, NOT drift
        #   B_FIELD    = 5e-3    # 5 mT external field    <- "5"  vs 5e-3, off by 1e3, NOT drift
        # Flagging those would bury the one case that matters under 30 false positives, and a check
        # nobody trusts is worse than no check. So require the comment to be within a FACTOR OF 2 of
        # the real value -- close enough that it can only be an attempt at the same number -- and
        # then demand it be right to 2%.
        #
        # The case this exists for: MAG_MOM's comment said "~1.19e-11" while it computed to
        # 1.2215e-11 (2.6% out), and F_GRAD's said "~1.05e-10" while it computed to 1.084e-10
        # (3.2% out). Both sit comfortably inside the factor-of-2 window and both are real drift.
        ratio = actual / claimed
        same_scale = 0.5 < ratio < 2.0
        if same_scale and drift > 0.02:
            out.append((i, name, claimed, actual, drift))
    return out


def main():
    consts = load_constants()
    distinctive = {n: v for n, v in consts.items() if v not in BORING and v != 0}
    by_value = {}
    for n, v in distinctive.items():
        by_value.setdefault(round(v, 15), []).append(n)

    failures, warnings = [], []

    for rel in PRODUCTION:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            warnings.append(f"{rel}: listed as production but missing from disk")
            continue
        tree = ast.parse(open(path).read())
        for val, line, kind in numeric_literals(tree):
            if val in BORING or val == 0:
                continue
            hits = sorted({n for v, names in by_value.items() if close(val, v) for n in names})
            # A shadow must be UNAMBIGUOUS (matches exactly one constant) and PRECISE (>=3 sig
            # figs). Multi-match means the value is round enough to collide by accident; low
            # precision means it was typed, not copied. Both filters exist because the unfiltered
            # version produced 288 hits, almost all coincidence.
            if len(hits) == 1 and sig_figs(val) >= 3:
                names = hits[0]
                if (rel, names) in ALLOW:
                    continue
                failures.append(f"{rel}:{line}  {kind} {val!r} DUPLICATES constants.{names} "
                                f"({sig_figs(val)} sig figs -- copied, not coincidence). "
                                f"Import it instead of re-typing it.")
            elif hits and kind == "default-arg" and sig_figs(val) >= 3:
                warnings.append(f"{rel}:{line}  default {val!r} matches several constants "
                                f"({', '.join(hits)}); ambiguous, check by hand")
            elif kind == "default-arg" and 0 < abs(val) < 1e-3 and sig_figs(val) >= 3:
                warnings.append(f"{rel}:{line}  numeric default {val!r} matches no constants.py "
                                f"value; if it is physics it belongs in constants.py")

    drifted = comment_drift(consts)

    print("SINGLE-SOURCE-OF-TRUTH CHECK")
    print(f"  constants.py exports {len(consts)} numeric constants "
          f"({len(distinctive)} distinctive enough to match on)")
    print(f"  scanned {len(PRODUCTION)} production files\n")

    if drifted:
        print("STALE COMMENTS in constants.py (comment disagrees with the computed value):")
        for line, name, claimed, actual, d in drifted:
            print(f"  FAIL constants.py:{line}  {name} says ~{claimed:g} but computes to "
                  f"{actual:.6g}  ({d*100:.1f}% out)")
        print()

    if failures:
        print("SHADOWED / DUPLICATED CONSTANTS:")
        for f in failures:
            print(f"  FAIL {f}")
        print()

    if warnings:
        print("WARNINGS (not failures, but this is where the next shadow hides):")
        for w in warnings:
            print(f"  WARN {w}")
        print()

    n_fail = len(failures) + len(drifted)
    if n_fail:
        print(f"RESULT: {n_fail} failure(s). A physics constant must be a literal in exactly ONE "
              f"place: constants.py.")
        return 1
    print(f"RESULT: no shadowed or duplicated physics constants. "
          f"{len(warnings)} warning(s) to keep an eye on.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
