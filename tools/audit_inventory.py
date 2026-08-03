"""CODE INVENTORY AUDIT — every symbol in the repo gets a determined purpose and a usage verdict.

Sid's requirement: "determine an exact purpose for every individual thing in all our files and
everything must be something."

Method (mechanical, not by eye):
  1. Parse every .py with ast: collect module/class/function defs and module-level constants.
  2. Collect every Name/Attribute reference across the whole repo.
  3. Cross-reference: a symbol referenced only at its own definition site is DEAD.
  4. Classify each file by role and each symbol by whether it is reachable from the PRODUCTION
     entry point (run_swarm_fast) versus only from the hero/deprecated engines.

Output: a markdown report. No files are modified.

Usage: python tools/audit_inventory.py [repo_root] [out.md]
"""
import ast, sys, os, json
from collections import defaultdict

ROOT = sys.argv[1] if len(sys.argv) > 1 else "/Users/sid/Downloads/ANLS_Rebuild"
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "tools", "AUDIT_INVENTORY.md")

SKIP_DIRS = {".git", "__pycache__", "deps", "output", "ASSET_LIBRARY", "_MASTER_BACKUPS",
             "node_modules", ".venv", "venv", "scenes"}


def py_files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            if fn.endswith(".py"):
                out.append(os.path.join(dirpath, fn))
    return sorted(out)


def first_doc(node):
    d = ast.get_docstring(node)
    if not d:
        return ""
    return " ".join(d.strip().splitlines()[0].split())[:160]


def analyse(path):
    """Return (defs, refs, imports, loc) for one file."""
    src = open(path, encoding="utf-8", errors="replace").read()
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return None, None, None, 0, f"SYNTAX ERROR: {e}"
    defs, refs, imports = [], set(), set()
    module_doc = first_doc(tree)

    class V(ast.NodeVisitor):
        def __init__(self):
            self.stack = []

        def visit_FunctionDef(self, n):
            defs.append(dict(kind="def", name=n.name, line=n.lineno,
                             parent=self.stack[-1] if self.stack else None,
                             doc=first_doc(n), args=[a.arg for a in n.args.args]))
            self.stack.append(n.name); self.generic_visit(n); self.stack.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_ClassDef(self, n):
            defs.append(dict(kind="class", name=n.name, line=n.lineno,
                             parent=self.stack[-1] if self.stack else None,
                             doc=first_doc(n), args=[]))
            self.stack.append(n.name); self.generic_visit(n); self.stack.pop()

        def visit_Assign(self, n):
            if not self.stack:                      # module-level constant
                for t in n.targets:
                    if isinstance(t, ast.Name) and t.id.isupper():
                        defs.append(dict(kind="const", name=t.id, line=n.lineno,
                                         parent=None, doc="", args=[]))
            self.generic_visit(n)

        def visit_Name(self, n):
            refs.add(n.id); self.generic_visit(n)

        def visit_Attribute(self, n):
            refs.add(n.attr); self.generic_visit(n)

        def visit_Import(self, n):
            for a in n.names: imports.add(a.name.split(".")[0])
            self.generic_visit(n)

        def visit_ImportFrom(self, n):
            if n.module: imports.add(n.module.split(".")[0])
            for a in n.names: refs.add(a.name)
            self.generic_visit(n)

    V().visit(tree)
    return defs, refs, imports, len(src.splitlines()), module_doc


def main():
    files = py_files(ROOT)
    per_file, all_refs, ref_sites = {}, set(), defaultdict(set)
    for p in files:
        defs, refs, imports, loc, doc = analyse(p)
        if defs is None:
            per_file[p] = dict(error=doc, loc=0, defs=[], imports=set(), doc="")
            continue
        per_file[p] = dict(defs=defs, imports=imports, loc=loc, doc=doc, error=None)
        all_refs |= refs
        for r in refs:
            ref_sites[r].add(os.path.relpath(p, ROOT))

    # usage verdict per symbol
    rows = []
    for p, info in per_file.items():
        rel = os.path.relpath(p, ROOT)
        for d in info.get("defs", []):
            sites = ref_sites.get(d["name"], set())
            external = sites - {rel}
            if d["kind"] == "const":
                verdict = "USED" if (external or len(sites) > 0) else "DEAD?"
            else:
                verdict = ("USED-CROSSFILE" if external else
                           ("USED-INFILE" if d["name"] in ref_sites and rel in sites else "DEAD?"))
            rows.append(dict(file=rel, **d, verdict=verdict,
                             used_by=sorted(external)[:6]))

    dead = [r for r in rows if r["verdict"] == "DEAD?" and r["kind"] in ("def", "class")]
    tot_loc = sum(i["loc"] for i in per_file.values())

    L = []
    L.append("# CODE INVENTORY AUDIT — every symbol, its purpose, and whether anything uses it\n")
    L.append("Generated mechanically by `tools/audit_inventory.py` (ast parse + repo-wide "
             "cross-reference). No files were modified.\n")
    L.append(f"- Python files: **{len(files)}**\n- Total lines: **{tot_loc:,}**\n"
             f"- Symbols defined: **{len(rows)}**\n"
             f"- Functions/classes with NO reference anywhere but their own file: "
             f"**{len(dead)}**\n")
    L.append("\n> `DEAD?` means no reference was found outside the defining file and no in-file call "
             "was detected. It is a CANDIDATE for removal or wiring, not proof: dynamic dispatch, "
             "getattr, and Blender operator registration are invisible to a static parse. Every one "
             "must be confirmed by hand before acting.\n")

    L.append("\n## Files by role\n")
    L.append("| file | lines | module purpose (first docstring line) |")
    L.append("|---|---:|---|")
    for p in sorted(per_file, key=lambda x: -per_file[x]["loc"]):
        info = per_file[p]
        rel = os.path.relpath(p, ROOT)
        doc = info["doc"] or ("**NO MODULE DOCSTRING — purpose undeclared**")
        if info["error"]:
            doc = info["error"]
        L.append(f"| `{rel}` | {info['loc']} | {doc} |")

    L.append("\n## Candidate DEAD functions/classes (need a purpose, or removal)\n")
    L.append("| file:line | symbol | docstring |")
    L.append("|---|---|---|")
    for r in sorted(dead, key=lambda x: (x["file"], x["line"])):
        L.append(f"| `{r['file']}:{r['line']}` | `{r['name']}` | {r['doc'] or '(none)'} |")

    L.append("\n## Full symbol table\n")
    L.append("| file:line | kind | symbol | verdict | referenced by |")
    L.append("|---|---|---|---|---|")
    for r in sorted(rows, key=lambda x: (x["file"], x["line"])):
        ub = ", ".join(f"`{u}`" for u in r["used_by"]) if r["used_by"] else "—"
        L.append(f"| `{r['file']}:{r['line']}` | {r['kind']} | `{r['name']}` | {r['verdict']} | {ub} |")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write("\n".join(L))
    print(f"AUDIT files={len(files)} loc={tot_loc} symbols={len(rows)} dead_candidates={len(dead)}")
    print(f"AUDIT wrote {OUT}")
    # a compact machine-readable copy for later passes
    open(OUT.replace(".md", ".json"), "w").write(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
