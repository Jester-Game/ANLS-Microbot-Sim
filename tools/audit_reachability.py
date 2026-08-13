"""AUDIT PASS 2 — REACHABILITY. Give every file an exact purpose, and prove what is orphaned.

Pass 1 (audit_inventory.py) listed every symbol. This pass answers "what is it FOR" by building the
real import graph and walking it from the declared entry points. A file that nothing reaches is not
doing anything, which is exactly what Sid asked to find and prune.

Entry points are declared explicitly below, not guessed, because "reachable" is meaningless without
saying reachable FROM WHAT.

Classification:
  PRODUCTION  reachable from run_swarm_fast (the engine every benchmark number comes from)
  DEMO        reachable from the Blender scene builders / live demo
  TOOLING     reachable from an audit, capture or render utility
  TRAINING    reachable from a PPO training entry
  ARCHIVE     lives under archive/ or is explicitly deprecated
  ORPHAN      nothing reaches it  <- prune candidates

Usage: python tools/audit_reachability.py [repo_root] [out.md]
"""
import ast, sys, os, json
from collections import defaultdict, deque

ROOT = sys.argv[1] if len(sys.argv) > 1 else "/Users/sid/Downloads/ANLS_Rebuild"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "tools", "AUDIT_REACHABILITY.md")
SKIP_DIRS = {".git", "__pycache__", "deps", "output", "ASSET_LIBRARY", "_MASTER_BACKUPS", "scenes"}

# Declared entry points. Each is a real way the code gets executed.
ENTRIES = {
    "sim_engine.py":                       "PRODUCTION",   # run_swarm_fast, the benchmark engine
    "blender_demo/scripts/build_scene_baked.py": "DEMO",
    "blender_demo/scripts/build_tumor_scene.py": "DEMO",
    "blender_demo/scripts/render_scene.py":      "DEMO",
    "blender_demo/scripts/open_phase1.py":       "DEMO",
    "blender_demo/scripts/live_demo_full.py":    "DEMO",
    "blender_demo/scripts/live_demo_simple.py":  "DEMO",
    "blender_demo/scripts/live_demo.py":         "DEMO",
    "blender_demo/scripts/capture_stream.py":    "TOOLING",
    "sim_dashboard.py":                    "TOOLING",
    "stream_receiver.py":                  "TOOLING",
    "tools/audit_inventory.py":            "TOOLING",
    "tools/audit_reachability.py":         "TOOLING",
    "tools/verify_tumor_geometry.py":      "TOOLING",   # re-derives CLAUDE.md's geometry claims
    "make_demo_video.py":                  "TOOLING",
}


def py_files(root):
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in fns:
            if fn.endswith(".py"):
                out.append(os.path.relpath(os.path.join(dp, fn), root))
    return sorted(out)


def module_key(rel):
    return os.path.splitext(os.path.basename(rel))[0]


def main():
    files = py_files(ROOT)
    by_mod = defaultdict(list)
    for f in files:
        by_mod[module_key(f)].append(f)

    imports, docs, locs = {}, {}, {}
    for rel in files:
        p = os.path.join(ROOT, rel)
        src = open(p, encoding="utf-8", errors="replace").read()
        locs[rel] = len(src.splitlines())
        try:
            tree = ast.parse(src)
        except SyntaxError:
            imports[rel] = set(); docs[rel] = "SYNTAX ERROR"; continue
        d = ast.get_docstring(tree)
        docs[rel] = " ".join(d.strip().splitlines()[0].split())[:150] if d else ""
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names: mods.add(a.name.split(".")[0])
            elif isinstance(n, ast.ImportFrom):
                if n.module: mods.add(n.module.split(".")[0])
        imports[rel] = mods

    # edges: file -> files it imports (only local modules count)
    edges = defaultdict(set)
    for rel, mods in imports.items():
        for m in mods:
            for tgt in by_mod.get(m, []):
                if tgt != rel:
                    edges[rel].add(tgt)

    # BFS from each entry point
    label = {}
    for entry, kind in ENTRIES.items():
        if entry not in imports:
            continue
        q, seen = deque([entry]), {entry}
        while q:
            cur = q.popleft()
            label.setdefault(cur, kind)
            for nxt in edges[cur]:
                if nxt not in seen:
                    seen.add(nxt); q.append(nxt)
                    label.setdefault(nxt, kind)

    for rel in files:
        if rel.startswith("_QUARANTINE/"):
            label[rel] = "QUARANTINED"      # already marked 2026-08-03; not a fresh candidate
        elif rel.startswith("archive/") or "/archive/" in rel:
            label[rel] = "ARCHIVE"
        elif rel.startswith("training/"):
            label.setdefault(rel, "TRAINING")
        else:
            label.setdefault(rel, "ORPHAN")

    counts = defaultdict(int); loc_by = defaultdict(int)
    for rel in files:
        counts[label[rel]] += 1; loc_by[label[rel]] += locs[rel]

    orphans = sorted([f for f in files if label[f] == "ORPHAN"], key=lambda f: -locs[f])

    # merge pass-1 dead-symbol data if present
    dead_by_file = defaultdict(int)
    inv = os.path.join(ROOT, "tools", "AUDIT_INVENTORY.json")
    if os.path.exists(inv):
        for r in json.load(open(inv)):
            if r["verdict"] == "DEAD?" and r["kind"] in ("def", "class"):
                dead_by_file[r["file"]] += 1

    L = ["# AUDIT PASS 2 — REACHABILITY: what every file is FOR, and what nothing reaches\n",
         "Built by `tools/audit_reachability.py`: real import graph, walked from DECLARED entry "
         "points (listed in the script). No files were modified.\n",
         "\n## Summary\n", "| class | files | lines |", "|---|---:|---:|"]
    for k in ("PRODUCTION", "DEMO", "TOOLING", "TRAINING", "ARCHIVE", "QUARANTINED", "ORPHAN"):
        L.append(f"| {k} | {counts[k]} | {loc_by[k]:,} |")
    L.append(f"| **TOTAL** | **{len(files)}** | **{sum(locs.values()):,}** |")

    L.append("\n## ORPHANS — nothing imports these and they are not an entry point\n")
    L.append("These are the prune candidates. Each still needs a human decision: a file can be a "
             "legitimate standalone script that is run by hand and imported by nothing.\n")
    L.append("| file | lines | dead symbols | declared purpose |")
    L.append("|---|---:|---:|---|")
    for f in orphans:
        L.append(f"| `{f}` | {locs[f]} | {dead_by_file.get(f,0)} | "
                 f"{docs[f] or '**none — no module docstring**'} |")

    L.append("\n## PRODUCTION set — the files every benchmark number depends on\n")
    L.append("| file | lines | dead symbols | declared purpose |")
    L.append("|---|---:|---:|---|")
    for f in sorted([x for x in files if label[x] == "PRODUCTION"]):
        L.append(f"| `{f}` | {locs[f]} | {dead_by_file.get(f,0)} | "
                 f"{docs[f] or '**none — no module docstring**'} |")

    L.append("\n## Full classification\n")
    L.append("| file | class | lines | purpose |")
    L.append("|---|---|---:|---|")
    for f in sorted(files, key=lambda x: (label[x], x)):
        L.append(f"| `{f}` | {label[f]} | {locs[f]} | {docs[f] or '—'} |")

    open(OUT, "w").write("\n".join(L))
    json.dump({f: dict(cls=label[f], loc=locs[f], doc=docs[f],
                       dead=dead_by_file.get(f, 0)) for f in files},
              open(OUT.replace(".md", ".json"), "w"), indent=1)
    print("REACH " + "  ".join(f"{k}={counts[k]}" for k in
          ("PRODUCTION", "DEMO", "TOOLING", "TRAINING", "ARCHIVE", "QUARANTINED", "ORPHAN")))
    print(f"REACH orphan lines = {loc_by['ORPHAN']:,} of {sum(locs.values()):,} "
          f"({100*loc_by['ORPHAN']/max(sum(locs.values()),1):.0f}%)")
    print(f"REACH wrote {OUT}")


if __name__ == "__main__":
    main()
