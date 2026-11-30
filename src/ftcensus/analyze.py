"""results/raw/{population.json,census.jsonl.gz} -> results/RESULTS.md"""
from __future__ import annotations

import gzip
import json
import os
from collections import Counter

from .census import norm


def pct(a, b):
    return f"{100.0 * a / b:.1f}%" if b else "-"


def load(path):
    out = {}
    if os.path.exists(path):
        with gzip.open(path, "rt") as f:
            try:
                for line in f:
                    r = json.loads(line)
                    out[r["rank"]] = r
            except (EOFError, json.JSONDecodeError):
                pass
    return [out[k] for k in sorted(out)]


def run(args) -> None:
    pop_doc = json.load(open(os.path.join(args.raw, "population.json")))
    pop = pop_doc["packages"]
    recs = load(os.path.join(args.raw, "census.jsonl.gz"))
    byrank = {p["rank"]: p for p in pop}
    L = []
    w = L.append
    w("# ftcensus results\n")
    w(f"Population: the top {len(pop):,} PyPI projects by downloads in the 30 days before "
      f"{pop_doc['source'].split('last_update ')[-1].rstrip(')')[:10]} (hugovk/top-pypi-packages), latest release "
      f"metadata from the PyPI JSON API, fetched {pop_doc['fetched'][:10]}.\n")

    # --- metadata view (whole population)
    meta = [p for p in pop if p.get("files")]
    f = lambda p: p["files"]  # noqa: E731
    compiled = [p for p in meta if not f(p)["pure"] and (f(p)["gil_abis"] or f(p)["ft_abis"] or f(p)["abi3"])]
    w("## What the latest releases ship (all projects, from metadata)\n")
    w("| | Projects | % |")
    w("|---|---:|---:|")
    rows = [
        ("pure-Python wheel (works on any build)", [p for p in meta if f(p)["pure"]]),
        ("compiled wheels", compiled),
        ("  ...including a cp314t (free-threaded 3.14) wheel", [p for p in compiled if f(p)["has_cp314t"]]),
        ("  ...including a cp315t wheel", [p for p in compiled if f(p)["has_cp315t"]]),
        ("  ...compiled for 3.14 with the GIL but not for 3.14t", [p for p in compiled if "cp314" in f(p)["gil_abis"] and not f(p)["has_cp314t"]]),
        ("  ...abi3 only (abi3 wheels cannot be loaded by a free-threaded interpreter)",
         [p for p in compiled if f(p)["abi3"] and not f(p)["ft_abis"] and not f(p)["gil_abis"]]),
        ("no wheel at all (sdist only)", [p for p in meta if not f(p)["n_wheels"]]),
        ("declare a 'Free Threading' trove classifier", [p for p in meta if p.get("ft_classifiers")]),
    ]
    for label, sel in rows:
        w(f"| {label} | {len(sel):,} | {pct(len(sel), len(meta))} |")
    fc = Counter(c.split("::")[-1].strip() for p in meta for c in p.get("ft_classifiers", []))
    if fc:
        w("\nFree Threading classifiers used: " + ", ".join(f"{k} ({v})" for k, v in fc.most_common()) + "\n")

    if not recs:
        open(args.out, "w").write("\n".join(L) + "\n")
        return
    n = len(recs)
    dl = lambda rs: sum(byrank.get(r["rank"], {}).get("downloads_30d", 0) for r in rs)  # noqa: E731
    tot = dl(recs)
    gil_ok = [r for r in recs if r.get("install_gil")]
    ft_ok = [r for r in recs if r.get("install_ft")]
    gap = [r for r in gil_ok if not r.get("install_ft")]
    imp = [r for r in ft_ok if r.get("import")]
    reen = [r for r in imp if r.get("gil_reenabled")]
    nothing = [r for r in ft_ok if not r.get("modules")]  # type stubs, meta-packages, data-only
    ready_imp = [r for r in imp if not r.get("gil_reenabled")]
    ready = ready_imp + nothing
    imp_err = [r for r in imp if any(m["error"] for m in r["import"]["modules"])]
    w(f"## Install and import, top {n:,} projects\n")
    w("Each project's latest release installed with `uv pip install --only-binary :all:` (no source builds) into "
      "a fresh venv for CPython 3.14 and for free-threaded 3.14t on linux-aarch64; on 3.14t every top-level module "
      "it ships was then imported in a fresh interpreter, recording `sys._is_gil_enabled()` and the "
      "\"GIL has been enabled to load module\" warnings.\n")
    w("| | Projects | % | % downloads |")
    w("|---|---:|---:|---:|")
    for label, sel in [
        ("install from wheels on 3.14 (GIL)", gil_ok),
        ("install from wheels on 3.14t (free-threaded)", ft_ok),
        ("**install on 3.14 but not on 3.14t**", gap),
        ("import on 3.14t with the GIL still off", ready_imp),
        ("install on 3.14t and ship no module of their own to import (stubs, meta-packages)", nothing),
        ("**import on 3.14t but turn the GIL back on**", reen),
        ("a top-level module raised on import (3.14t)", imp_err),
    ]:
        w(f"| {label} | {len(sel):,} | {pct(len(sel), n)} | {pct(dl(sel), tot)} |")
    w(f"\nOf the projects that install on 3.14, **{pct(len(ready), len(gil_ok))} are free-threading ready end to end** "
      f"(install from wheels on 3.14t and import without re-enabling the GIL, or have nothing of their own to import).\n")

    # blockers
    bl = Counter(r.get("blocker_ft") for r in gap if r.get("blocker_ft"))
    own = sum(1 for r in gap if r.get("blocker_ft") == norm(r["name"]))
    w("## What blocks 3.14t installs\n")
    w(f"{len(gap)} projects install on 3.14 but not on 3.14t. In {own} the project itself has no free-threaded "
      f"wheel; in {sum(1 for r in gap if r.get('blocker_ft') and r.get('blocker_ft') != norm(r['name']))} a dependency is "
      f"the blocker; {sum(1 for r in gap if not r.get('blocker_ft'))} could not be attributed from the resolver message.\n")
    w("| Blocking project (no cp314t wheel) | Top projects it blocks |")
    w("|---|---:|")
    for k, v in bl.most_common(20):
        w(f"| {k} | {v} |")
    w("")

    # GIL culprits
    cul = Counter()
    for r in reen:
        for c in r.get("gil_culprits", []):
            cul[c.split(".")[0]] += 1
    w("## Which extension modules turn the GIL back on\n")
    w("| Top-level package of the module | Projects whose import re-enabled the GIL through it |")
    w("|---|---:|")
    for k, v in cul.most_common(20):
        w(f"| {k} | {v} |")
    selfc = sum(1 for r in reen if any(c.split(".")[0] in r.get("modules", []) for c in r.get("gil_culprits", [])))
    w(f"\nIn {selfc} of {len(reen)} cases the module belongs to the project itself; otherwise it comes from a dependency.\n")

    w("## Most-downloaded projects that are not ready\n")
    w("| Rank | Project | 3.14 | 3.14t install | Blocker | GIL re-enabled by |")
    w("|---:|---|---|---|---|---|")
    shown = 0
    for r in recs:
        if r in ready or not r.get("install_gil"):
            continue
        w(f"| {r['rank']} | {r['name']} | yes | {'yes' if r.get('install_ft') else 'no'} | {r.get('blocker_ft') or ''} | "
          f"{', '.join(r.get('gil_culprits', [])[:3])} |")
        shown += 1
        if shown >= 40:
            break
    w("")
    nog = [r for r in recs if not r.get("install_gil")]
    blg = Counter(r.get("blocker_gil") for r in nog if r.get("blocker_gil"))
    w("## Not installable from wheels even on regular 3.14\n")
    w(f"{len(nog)} projects. Most common blockers: " + ", ".join(f"{k} ({v})" for k, v in blg.most_common(10)) + "\n")
    w("## Limits\n")
    w("- Wheels only: a project with no matching wheel may still build from source; that is counted as not installable "
      "because most users and CI images do not carry compilers.")
    w("- One platform (manylinux aarch64) and one interpreter pair (CPython 3.14 / 3.14t, via uv).")
    w("- Importing a module is not the same as being thread-safe without the GIL; this measures the floor "
      "(declared support), not correctness under contention.")
    w("- Top-level modules come from `top_level.txt` or `RECORD`; modules that need optional dependencies may fail to import.")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    open(args.out, "w").write("\n".join(L) + "\n")
    print(f"wrote {args.out}")
