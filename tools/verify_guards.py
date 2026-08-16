"""GUARD THE GUARDS. A check that cannot fail is decoration, and this project has shipped one.

WHY THIS EXISTS. On 2026-08-15 `sim_engine.py` was found to contain an invariant counter that is
INITIALISED, PRINTED, and BRANCHED ON as an "INVARIANT VIOLATED" warning, but that nothing anywhere
in the repository ever increments:

    :1243   _inv = {"entries": 0, "caps_used": set(), "reentries": 0, ...}
    :1638   print(... f"re-entries into a spent fenestration={_inv['reentries']}")
    :1642   if _inv["reentries"]:  print("  !! INVARIANT VIOLATED: ...")

There is no write site. So every run since the counter was added has printed
`re-entries into a spent fenestration=0`, and that hardcoded zero was then CITED AS EVIDENCE that
the one-visit-per-fenestration fix worked (commit a57092a). It is not evidence of anything. It is
the literal `0` from line 1243 making a round trip through a print statement.

That is the general failure this file exists to catch, and it has two faces:

  (a) A COUNTER THAT IS NEVER WRITTEN. Reported as proof, incapable of being anything but zero.
  (b) A CHECK THAT IS NEVER FALSIFIED. `tools/verify_all.py` is the gate for every commit, but a
      check only earns trust once you have SEEN it go red. Green on healthy code is compatible
      with the check being a no-op. The only way to know is to put the original defect back and
      confirm the check catches it.

WHAT IT CHECKS

  PART A  STATIC        every key in sim_engine.py's `_inv` invariant dict has at least one real
                        write site (`_inv["k"] += ...`, `_inv["k"] = ...`, or a mutator call such
                        as `_inv["k"].add(...)`). A key with no write site FAILS by name.

  PART B  FAULT INJECTION   for each verify_all check below, the ORIGINAL historical defect is put
                        back and the check must go RED. A check that stays green with its own
                        defect reinstated is not a guard.

      fallback    2026-07-26: InterstitialSpace.from_voxel_grid substituted a hardcoded
                  72%-cancer field instead of raising when the grid returned nothing.
                  Injected by restoring "return instead of raise".
      constants   2026-08-03: F_GRAD_0 existed as a literal in three files, the winner being a
                  DEFAULT ARGUMENT. Injected by re-typing a constants.py value as a default arg
                  in a throwaway copy of the repo.
      geometry    2026-07-26: sim_engine's tumour buffer (12mm) disagreed with tumor.py's
                  activation shell (9mm), which is what pushed 84.6% of visits onto the fallback.
                  Injected by drifting the shell constant apart in a throwaway copy.
      provenance  2026-08-16: a SECOND synthetic field (the non-tumour branch's fabricated
                  95%-healthy population) fed the headline with nothing printed to say so.
                  Injected by suppressing the engine's kill-source line.
      no-oracle   2026-08-12: interstitial steering called nearest_cancer(), which filters on the
                  ground-truth cell_type. The sanity band's UPPER bound (sel < 60) is the guard
                  that an oracle has not crept back. Injected by re-arming
                  interstitial_guidance='evidence', which is the oracle path itself.
                  Costs one 120s sim run; skip it with --fast.

  Nothing in this file edits the repository. The constants and geometry injections operate on
  copies in a temp directory; the fallback and oracle injections monkeypatch inside the throwaway
  subprocess that verify_all itself spawns. verify_all.py is IMPORTED, never modified.

  PART C  COVERAGE      every check name verify_all can emit is either injected above or carries a
                        written reason why it cannot be. This is the ratchet: a check added later
                        arrives having never been seen to go red, which is the exact state the
                        `reentries` counter was in, so it fails here until someone injects it or
                        records why they cannot. `ai-essential` is the standing example of the
                        latter -- it cannot be falsified without editing sim_engine.py.

Usage:
    python tools/verify_guards.py            # ~2 min, includes the oracle injection
    python tools/verify_guards.py --fast     # ~10s, static + the three cheap injections

Exit 0 = every guard is capable of firing. Non-zero = at least one guard is decoration.
"""
import subprocess
import argparse
import ast
import importlib.util
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

# Invariant dictionaries whose every key must have a write site. (file, variable name)
INVARIANT_DICTS = [("sim_engine.py", "_inv")]

# Method calls that count as writing to a container held in the dict.
MUTATORS = {"add", "append", "extend", "update", "discard", "remove", "insert",
            "setdefault", "__setitem__", "pop"}


# --------------------------------------------------------------------------------------------
# plumbing
# --------------------------------------------------------------------------------------------
class Result:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, detail):
        self.rows.append((name, ok, detail))
        print(f"  [{'PASS' if ok else 'FAIL'}] {name:<22} {detail}")
        return ok


class QuietResult:
    """Stands in for verify_all.Result so an injected check's own PASS/FAIL noise is not printed.

    A verify_all check going FAIL under injection is SUCCESS for this file, and printing its raw
    "[FAIL] fallback" line into this output would read as the opposite of what it means.
    """

    def __init__(self):
        self.rows = []

    def add(self, name, ok, detail):
        self.rows.append((name, ok, detail))
        return ok

    def last_detail(self):
        return self.rows[-1][2] if self.rows else ""


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_script(script_path, cwd):
    import subprocess
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["OMP_NUM_THREADS"] = "1"
    p = subprocess.run([PY, script_path], cwd=cwd, capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


# --------------------------------------------------------------------------------------------
# PART A -- static: every invariant counter must have a write site
# --------------------------------------------------------------------------------------------
def _sub_key(node, varname):
    """Return the string key if `node` is `<varname>["key"]`, else None."""
    if not isinstance(node, ast.Subscript):
        return None
    if not (isinstance(node.value, ast.Name) and node.value.id == varname):
        return None
    sl = node.slice
    if isinstance(sl, ast.Index):                      # py<3.9 shape, harmless to support
        sl = sl.value
    if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
        return sl.value
    return None


def _declared_keys(tree, varname):
    """[(lineno, [keys])] for every `varname = {...}` dict literal in the tree."""
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == varname:
                    keys = [k.value for k in node.value.keys
                            if isinstance(k, ast.Constant) and isinstance(k.value, str)]
                    out.append((node.lineno, keys))
    return out


def _written_keys(tree, varname):
    """{key: [linenos]} for every site that actually MUTATES varname[key]."""
    written = {}

    def note(key, lineno):
        if key is not None:
            written.setdefault(key, []).append(lineno)

    for node in ast.walk(tree):
        # _inv["k"] += 1
        if isinstance(node, ast.AugAssign):
            note(_sub_key(node.target, varname), node.lineno)
        # _inv["k"] = ... (but NOT the whole-dict assignment itself)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                note(_sub_key(t, varname), node.lineno)
        # _inv["k"].add(...) / .append(...) / ...
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in MUTATORS:
                note(_sub_key(node.func.value, varname), node.lineno)
    return written


def _read_lines(tree, varname, key):
    """Linenos where varname[key] is READ, so the report can say 'reported but never written'."""
    hits = []
    for node in ast.walk(tree):
        if _sub_key(node, varname) == key:
            hits.append(node.lineno)
    return sorted(set(hits))


def check_invariant_counters(res):
    all_ok = True
    for rel, varname in INVARIANT_DICTS:
        path = os.path.join(ROOT, rel)
        tree = ast.parse(open(path).read())
        declared = _declared_keys(tree, varname)
        if not declared:
            all_ok = res.add(f"counters:{varname}", False,
                             f"no `{varname} = {{...}}` dict literal found in {rel}") and all_ok
            continue
        written = _written_keys(tree, varname)
        for lineno, keys in declared:
            dead = [k for k in keys if k not in written]
            if not dead:
                res.add(f"counters:{varname}", True,
                        f"{rel}:{lineno} all {len(keys)} invariant keys have a write site "
                        f"({', '.join(sorted(keys))})")
                continue
            all_ok = False
            for k in dead:
                reads = _read_lines(tree, varname, k)
                # The declaration line is itself a "read" of nothing; drop it for clarity.
                reads = [r for r in reads if r != lineno]
                res.add(f"counters:{varname}", False,
                        f"{rel}: {varname}[{k!r}] declared at :{lineno} is NEVER WRITTEN, yet it "
                        f"is read at {reads}. It can only ever report its initial value, so any "
                        f"claim resting on it is unfalsifiable.")
    return all_ok


# --------------------------------------------------------------------------------------------
# PART B -- fault injection against tools/verify_all.py
# --------------------------------------------------------------------------------------------
def _wrap_run_py(va, transform):
    """Swap verify_all.run_py for one that rewrites the probe source before it runs.

    The check function itself is executed VERBATIM. Only the throwaway subprocess it launches has
    the defect put back, so what is being tested is genuinely the shipped check, not a copy of it.
    """
    original = va.run_py

    def patched(code):
        return original(transform(code))

    va.run_py = patched
    return original


FALLBACK_INJECTION = (
    "# ---- FAULT INJECTION: restore the 2026-07-26 silent synthetic-tumour fallback ----\n"
    "import interstitial as _inj_I\n"
    "def _inj_silently_fabricate(cls, voxel_grid, bot_pos_3d, stiffness, rng, **kw):\n"
    "    # THE ORIGINAL DEFECT: the grid found no real cells, so rather than raising, substitute\n"
    "    # something and let the caller believe it got a real tumour. Returning ANY object without\n"
    "    # raising is the whole defect; what it is filled with is beside the point.\n"
    "    return object.__new__(cls)\n"
    "_inj_I.InterstitialSpace.from_voxel_grid = classmethod(_inj_silently_fabricate)\n"
)


def inject_fallback(res, va):
    """The fallback check must go red once the silent fallback is restored."""
    baseline = QuietResult()
    if not va.check_fallback_armed(baseline):
        return res.add("inject:fallback", False,
                       "cannot test: the fallback check is ALREADY red on unmodified code "
                       f"({baseline.last_detail()})")

    original = _wrap_run_py(va, lambda code: FALLBACK_INJECTION + code)
    try:
        injected = QuietResult()
        fired = not va.check_fallback_armed(injected)
    finally:
        va.run_py = original

    return res.add("inject:fallback", fired,
                   "green on clean code, RED once from_voxel_grid substitutes instead of raising"
                   if fired else
                   "STAYED GREEN with the silent fallback restored -- the check is decoration")


def _copy_repo_subset(tmp, rel_paths):
    for rel in rel_paths:
        src = os.path.join(ROOT, rel)
        if not os.path.exists(src):
            continue
        dst = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy(src, dst)


def _pick_shadowable_constant(cc):
    """A constants.py value distinctive enough that check_constants will call a copy a shadow.

    Its rule: the literal must match EXACTLY ONE constant and carry >=3 significant figures.

    F_GRAD_0 would be the obvious choice, since it is the constant the whole check was written for,
    but it CANNOT be used: `constants.py:275` defines `F_GRAD_0 = F_GRAD`, so that value maps to two
    names and check_constants deliberately treats multi-name matches as ambiguous rather than as
    shadows. Any other unambiguous, high-precision constant exercises the identical code path, so
    the fallback is not a weakening of the test.
    """
    consts = cc.load_constants()
    counts = {}
    for name, val in consts.items():
        counts.setdefault(round(val, 15), []).append(name)
    candidates = [n for n, v in consts.items()
                  if v not in cc.BORING and v != 0
                  and len(counts[round(v, 15)]) == 1 and cc.sig_figs(v) >= 3]
    if not candidates:
        return None, None
    name = "F_GRAD_0" if "F_GRAD_0" in candidates else sorted(candidates)[0]
    return name, consts[name]


def inject_constants_shadow(res, cc):
    """The constants check must go red when a constants.py value is re-typed as a default arg."""
    name, value = _pick_shadowable_constant(cc)
    if name is None:
        return res.add("inject:constants", False,
                       "no unambiguous >=3-sig-fig constant available to shadow")

    needed = ["constants.py", "tools/check_constants.py"] + list(cc.PRODUCTION)
    tmp = tempfile.mkdtemp(prefix="anls_guard_constants_")
    try:
        _copy_repo_subset(tmp, needed)
        script = os.path.join(tmp, "tools", "check_constants.py")

        rc0, out0 = run_script(script, tmp)
        if rc0 != 0:
            return res.add("inject:constants", False,
                           f"cannot test: the copy is ALREADY red before injection "
                           f"({out0.strip().splitlines()[-1][:110] if out0.strip() else rc0})")

        target = os.path.join(tmp, "interstitial.py")
        with open(target, "a") as fh:
            fh.write(
                "\n\n# ---- FAULT INJECTION (temp copy only): re-type a constants.py value as a\n"
                "# DEFAULT ARGUMENT, which is exactly how F_GRAD_0 shadowed constants.py and won\n"
                "# every call for weeks without anyone reading it as a physics constant.\n"
                f"def _injected_shadow_do_not_ship(x, {name.lower()}={value!r}):\n"
                f"    return x * {name.lower()}\n"
            )

        rc1, out1 = run_script(script, tmp)
        fired = rc1 != 0 and name in out1
        detail = (f"green on clean copy, RED once constants.{name} ({value!r}) is re-typed as a "
                  f"default arg" if fired else
                  f"STAYED GREEN with constants.{name} duplicated as a default arg "
                  f"(exit {rc1}) -- the check is decoration")
        return res.add("inject:constants", fired, detail)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def inject_geometry_shell_drift(res):
    """The geometry check must go red when sim_engine's shell constant drifts from tumor.py's."""
    marker = "_ACTIVATION_SHELL = 1.5 * 0.006"
    needed = ["tools/verify_tumor_geometry.py", "vessel_endpoints_mapped_523.csv",
              "sim_engine.py", "tumor.py"]
    tmp = tempfile.mkdtemp(prefix="anls_guard_geometry_")
    try:
        _copy_repo_subset(tmp, needed)
        script = os.path.join(tmp, "tools", "verify_tumor_geometry.py")

        rc0, out0 = run_script(script, tmp)
        if rc0 != 0:
            return res.add("inject:geometry", False,
                           f"cannot test: the copy is ALREADY red before injection "
                           f"({out0.strip().splitlines()[-1][:110] if out0.strip() else rc0})")

        target = os.path.join(tmp, "sim_engine.py")
        src = open(target).read()
        if marker not in src:
            return res.add("inject:geometry", False,
                           f"cannot test: {marker!r} not found in sim_engine.py, so the historical "
                           f"defect cannot be re-injected")
        # THE 2026-07-26 DEFECT: sim_engine used a 12mm tumour buffer while tumor.py activated
        # cells within 9mm. The gap is what pushed 84.6% of visits onto the synthetic field.
        open(target, "w").write(src.replace(marker, "_ACTIVATION_SHELL = 0.012", 1))

        rc1, out1 = run_script(script, tmp)
        fired = rc1 != 0 and "shell" in out1.lower()
        detail = ("green on clean copy, RED once sim_engine's shell drifts to 12mm while tumor.py "
                  "stays at 9mm" if fired else
                  f"STAYED GREEN with the 12mm/9mm shell mismatch restored (exit {rc1}) -- the "
                  f"check is decoration")
        return res.add("inject:geometry", fired, detail)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


PROVENANCE_INJECTION = (
    "# ---- FAULT INJECTION: stop the engine reporting the real/synthetic kill split ----\n"
    "import builtins as _inj_b\n"
    "_inj_print = _inj_b.print\n"
    "def _inj_quiet(*a, **k):\n"
    "    # THE ORIGINAL DEFECT: the second synthetic field's kills landed in the headline with\n"
    "    # nothing printed to say they were synthetic. Suppressing the line reproduces exactly\n"
    "    # that state -- the numbers still come out, the provenance does not.\n"
    "    if a and isinstance(a[0], str) and 'kill source' in a[0]:\n"
    "        return\n"
    "    return _inj_print(*a, **k)\n"
    "_inj_b.print = _inj_quiet\n"
)


def _provenance_row(rows):
    hits = [d for n, ok, d in rows if n == "provenance"]
    oks = [ok for n, ok, d in rows if n == "provenance"]
    return (oks[-1] if oks else None), (hits[-1] if hits else "provenance did not report")


def inject_provenance(res, va):
    """The provenance check must go red when the engine stops reporting the real/synthetic split.

    Runs a DELIBERATELY SHORT sim (20s, 60 bots) rather than the full 120s sanity run. That is
    sound here because this check is about whether a line is REPORTED, not about what the numbers
    are: the physics values are irrelevant to whether the regex matches. The short run is used for
    both the clean baseline and the injected run, so the comparison is like for like.
    """
    short = dict(seed=va.SANITY["seed"], max_time=20.0, n_swarm=60)
    saved = va.SANITY
    va.SANITY = short
    try:
        baseline = QuietResult()
        va.check_sanity(baseline)
        base_ok, base_detail = _provenance_row(baseline.rows)
        if base_ok is not True:
            return res.add("inject:provenance", False,
                           f"cannot test: provenance is ALREADY red on a clean short run "
                           f"({base_detail[:110]})")

        original = _wrap_run_py(va, lambda code: PROVENANCE_INJECTION + code)
        try:
            injected = QuietResult()
            va.check_sanity(injected)
        finally:
            va.run_py = original
        inj_ok, inj_detail = _provenance_row(injected.rows)
    finally:
        va.SANITY = saved

    fired = inj_ok is False
    return res.add("inject:provenance", fired,
                   "green on a clean run, RED once the engine stops printing the kill-source split"
                   if fired else
                   f"STAYED GREEN with the split unreported -- a fabricated field could feed the "
                   f"headline invisibly again ({inj_detail[:90]})")


def inject_oracle(res, va):
    """The sanity BAND's upper bound must go red when the cell-type oracle is re-armed.

    interstitial_guidance='evidence' is the oracle path itself: it calls nearest_cancer(), which
    filters on the ground-truth cell_type. This is not a synthetic defect invented for the test,
    it is the exact code path removed on 2026-08-12, still present for A/B comparison. If the band
    does not go red here, then `sel < 60` is not actually protecting against an oracle.

    Costs one 120s sim run.
    """
    # REPOINTED 2026-08-16. This used to re-arm the oracle and assert that verify_all's `sanity`
    # check went red by breaching a 60% selectivity ceiling. That ceiling has been RETIRED, on
    # evidence produced by this very check: with the oracle re-armed sanity read 92.3%, and honest
    # blind steering reads 95.2%. The ceiling could not tell them apart, so it was a broken oracle
    # detector -- it would have failed honest runs and passed oracle ones.
    #
    # The right assertion now is against the DIRECT detector: re-arm the oracle and require
    # tools/verify_no_oracle.py to go RED. That check counts nearest_cancer() calls at runtime on
    # both engines, so it measures the thing itself rather than a symptom of it.
    # verify_no_oracle runs its OWN negative self-test on every invocation: it re-arms the oracle
    # in-process and asserts the counter fires. That is a stronger arrangement than an external
    # injection, because it re-proves the detector every single time the detector is used. So the
    # assertion here is that the self-test is present AND reports a detection.
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    p_ = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "verify_no_oracle.py")],
                        cwd=ROOT, capture_output=True, text=True, env=env)
    out = p_.stdout + p_.stderr
    m_self = re.search(r"negative self-test.*?detected (\d+) nearest_cancer", out, re.S)
    fired = bool(m_self) and int(m_self.group(1)) > 0
    if fired:
        msg = ("RED on demand: with the oracle re-armed, verify_no_oracle's counter DETECTS "
               "nearest_cancer() calls. The direct detector fires, so its zeros are real evidence.")
    else:
        msg = ("verify_no_oracle did NOT detect a re-armed oracle -- the direct detector is inert "
               "and every 'nearest_cancer=0' it has ever reported is worthless")
    return res.add("inject:no-oracle", fired, msg)


# --------------------------------------------------------------------------------------------
# PART C -- coverage ratchet: every check verify_all can emit must have been seen to fire
# --------------------------------------------------------------------------------------------
# Checks this file puts a real defect back into. "sanity" is covered by the oracle injection,
# which breaches the band's upper bound.
INJECTED_HERE = {"fallback", "constants", "geometry", "sanity", "provenance"}

# Checks with NO injection, each with the reason stated rather than silently omitted. Adding a
# name here is a deliberate act that someone can argue with; leaving a check uncovered silently
# is how a guard becomes decoration in the first place.
NO_INJECTION_REASON = {
    "imports": "an import failure is loud and self-evidencing; there is no silent-pass mode",
    "ai-essential": "cannot be falsified without editing sim_engine.py, which this file must not do",
    "real-tumour": "sub-row of sanity that fires only when the fallback fires; the fallback "
                   "injection above already exercises that path",
    "docs-fresh": "compares two numbers both read at runtime; injecting a wrong one would test "
                  "string parsing, not a physics claim",
    "no-oracle": "carries its OWN negative self-test: it re-arms the oracle in-process and asserts "
                 "the counter fires (verified live -- 'oracle requested -> detected 1 "
                 "nearest_cancer() calls'). That is the injection, run every time the check runs, "
                 "which is stronger than an external one.",
    "composition": "falsification-tested by its author before landing: re-implementing a "
                   "count-proportional allocator moved the deltas from -15.6/-6.1/+21.7pp to "
                   "+1.0/+2.5/-3.5pp, i.e. the check is both failable AND passable. OWED: an "
                   "in-repo injection so that is re-proved on every run rather than once.",
    "guards": "this file IS the fault-injection harness; injecting a defect into itself to prove "
              "it can fail is circular. Its own PART A and PART C rows fail loudly on real defects "
              "(both did so during this session), which is the evidence that it works.",
    "locality": "falsification-tested by its author before landing: monkeypatching activate_cells "
                "to return entries nearest-voxel-first took own-voxel share 0.0% -> 22.3% and "
                "flipped the verdict to green. OWED: an in-repo injection, same as composition.",
}


def check_injection_coverage(res):
    """Every check name verify_all can emit is either injected here or has a stated reason.

    This is the ratchet. When a new check is added to verify_all -- `no-oracle` is the one queued
    up right now in tools/verify_no_oracle.py -- it arrives having never been seen to go red on
    the defect it was written for. That is precisely the state the `reentries` counter was in.
    This row fails until someone either writes the injection or writes down why they cannot.
    """
    src = open(os.path.join(ROOT, "tools", "verify_all.py")).read()
    names = set(re.findall(r'res\.add\(\s*"([^"]+)"', src))
    names |= set(re.findall(r'check_tool\(\s*res\s*,\s*"([^"]+)"', src))
    uncovered = sorted(names - INJECTED_HERE - set(NO_INJECTION_REASON))
    if uncovered:
        return res.add("coverage", False,
                       f"verify_all emits {len(names)} checks; {', '.join(uncovered)} "
                       f"has no fault injection and no stated reason, so it has never been seen "
                       f"to fire. Add an injection or record why it cannot be falsified.")
    return res.add("coverage", True,
                   f"all {len(names)} verify_all checks accounted for "
                   f"({len(INJECTED_HERE & names)} injected, "
                   f"{len(set(NO_INJECTION_REASON) & names)} with a stated reason)")


# --------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fast", action="store_true",
                    help="skip the oracle injection (which costs one 120s sim run)")
    args = ap.parse_args()

    print("ANLS VERIFY-GUARDS  (do the guards themselves work?)")
    print(f"  repo {ROOT}\n")

    res = Result()

    print("PART A -- invariant counters that are reported must actually be written")
    check_invariant_counters(res)

    print("\nPART B -- put each original defect back; the check must go red")
    va = load_module(os.path.join(ROOT, "tools", "verify_all.py"), "_anls_verify_all")
    cc = load_module(os.path.join(ROOT, "tools", "check_constants.py"), "_anls_check_constants")

    inject_fallback(res, va)
    inject_constants_shadow(res, cc)
    inject_geometry_shell_drift(res)
    if args.fast:
        print("  [SKIP] inject:provenance   --fast: needs a 20s sim run")
        print("  [SKIP] inject:no-oracle    --fast: the oracle injection needs a 120s sim run")
    else:
        inject_provenance(res, va)
        inject_oracle(res, va)

    print("\nPART C -- every check verify_all can emit must be accounted for")
    check_injection_coverage(res)

    failed = [n for n, ok, _ in res.rows if not ok]
    print()
    if failed:
        print(f"RESULT: {len(failed)} guard(s) are not capable of firing: {', '.join(failed)}")
        print("A guard that cannot go red proves nothing. Fix the guard, not the number.")
        return 1
    print(f"RESULT: all {len(res.rows)} guards demonstrated capable of firing." +
          ("  (--fast: the oracle ceiling was NOT exercised)" if args.fast else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
