"""Free-threading census: can the most-downloaded PyPI packages be installed and imported on a
free-threaded CPython (3.14t) without turning the GIL back on?

For each package: install it from wheels only (no source builds) into a fresh venv for the regular
build (3.14) and for the free-threaded build (3.14t); if the 3.14t install works, import every
top-level module it ships in a fresh interpreter and record whether the GIL got re-enabled and which
extension module caused it.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

UA = "ftcensus/0.1 (+https://github.com/officialasishkumar/ftcensus)"
TOP_URL = "https://hugovk.dev/top-pypi-packages/top-pypi-packages.min.json"
UV = os.environ.get("UV", "uv")
PY_GIL = os.environ.get("FTCENSUS_PY", "3.14")
PY_FT = os.environ.get("FTCENSUS_PY_FT", "3.14t")
FT_TAG = "cp314t"

IMPORT_SCRIPT = r'''
import importlib, json, sys, warnings, traceback
names = json.loads(sys.argv[1])
out = {"gil_at_start": sys._is_gil_enabled(), "modules": []}
for n in names:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        before = sys._is_gil_enabled()
        try:
            importlib.import_module(n)
            err = None
        except BaseException as e:  # noqa
            err = f"{type(e).__name__}: {str(e)[:200]}"
        after = sys._is_gil_enabled()
    gil_msgs = [str(w.message) for w in caught if "global interpreter lock" in str(w.message).lower()]
    out["modules"].append({"name": n, "error": err, "gil_before": before, "gil_after": after,
                           "gil_warnings": gil_msgs[:20]})
out["gil_at_end"] = sys._is_gil_enabled()
print("FTCENSUS_JSON " + json.dumps(out))
'''

GIL_MOD_RX = re.compile(r"to load module '([^']+)'")
NO_WHEEL_RX = re.compile(r"Because ([A-Za-z0-9_.\-]+)(?:==|\s)[^\s]* has no (?:usable )?(?:wheels|source distribution)", re.I)
HINT_RX = re.compile(r"Wheels are required for `([^`]+)`")
NO_WHEEL_RX2 = re.compile(r"([A-Za-z0-9_.\-]+)==[^\s]+ has no wheels with a matching", re.I)


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def http_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:  # noqa: BLE001
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    return {}


def wheel_tags(filename: str) -> tuple[str, str, str]:
    parts = filename[:-4].split("-")
    return parts[-3], parts[-2], parts[-1]


def classify_files(files: list[dict]) -> dict:
    wheels = [f["filename"] for f in files if f["filename"].endswith(".whl") and not f.get("yanked")]
    sdist = any(f["filename"].endswith((".tar.gz", ".zip")) for f in files)
    pure = any(wheel_tags(w)[1] == "none" and wheel_tags(w)[2] == "any" for w in wheels)
    abis = {wheel_tags(w)[1] for w in wheels}
    ft = sorted({wheel_tags(w)[1] for w in wheels if wheel_tags(w)[1].endswith("t") and wheel_tags(w)[1].startswith("cp3")})
    gil = sorted({a for a in abis if re.fullmatch(r"cp3\d+", a)})
    plats = sorted({wheel_tags(w)[2] for w in wheels if wheel_tags(w)[1] == FT_TAG})
    return {"n_wheels": len(wheels), "sdist": sdist, "pure": pure, "abi3": "abi3" in abis,
            "ft_abis": ft, "gil_abis": gil, "has_cp314t": FT_TAG in ft, "cp314t_platforms": plats,
            "has_cp315t": "cp315t" in ft}


def fetch_meta(name: str) -> dict:
    d = http_json(f"https://pypi.org/pypi/{name}/json")
    info = d.get("info", {})
    files = d.get("urls", [])
    cls = info.get("classifiers") or []
    return {"name": info.get("name", name), "version": info.get("version"),
            "requires_python": info.get("requires_python"),
            "ft_classifiers": [c for c in cls if "Free Threading" in c],
            "n_requires": len([r for r in (info.get("requires_dist") or []) if "extra ==" not in r]),
            "files": classify_files(files)}


def env(work: Path) -> dict:
    e = dict(os.environ)
    e.update({"UV_CACHE_DIR": str(work / "uv-cache"), "UV_PYTHON_INSTALL_DIR": str(work / "pythons"),
              "UV_NO_PROGRESS": "1", "PYTHONDONTWRITEBYTECODE": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1"})
    e.pop("PYTHON_GIL", None)
    return e


def install(work: Path, venv: Path, py: str, spec: str) -> tuple[bool, str, float]:
    shutil.rmtree(venv, ignore_errors=True)
    r = subprocess.run([UV, "venv", "-q", "-p", py, str(venv)], env=env(work), capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        return False, "venv: " + (r.stderr or r.stdout)[-500:], 0.0
    t0 = time.time()
    r = subprocess.run([UV, "pip", "install", "--python", str(venv / "bin" / "python"), "--only-binary", ":all:",
                        "--no-progress", spec], env=env(work), capture_output=True, text=True, timeout=900)
    return r.returncode == 0, (r.stderr + r.stdout)[-1500:], time.time() - t0


def top_level_modules(venv: Path, dist_name: str) -> list[str]:
    sp = next((venv / "lib").glob("python3*/site-packages"), None)
    if not sp:
        return []
    want = norm(dist_name)
    for di in sp.glob("*.dist-info"):
        base = di.name[: -len(".dist-info")].rsplit("-", 1)[0]
        if norm(base) != want:
            continue
        tl = di / "top_level.txt"
        names = []
        if tl.exists():
            names = [l.strip() for l in tl.read_text().splitlines() if l.strip()]
        else:
            rec = di / "RECORD"
            if rec.exists():
                for line in rec.read_text().splitlines():
                    path = line.split(",", 1)[0]
                    first = path.split("/", 1)[0]
                    if first.endswith((".dist-info", ".data")) or first in ("..", "__pycache__", "bin"):
                        continue
                    if "/" in path:
                        names.append(first)
                    elif path.endswith((".py", ".so", ".pyd")):
                        names.append(first.split(".", 1)[0])
        out = []
        for n in names:
            n = n.replace("/", ".")
            if n and not n.startswith("_") or n in ("_cffi_backend", "_yaml"):
                if n not in out and n.isidentifier() or "." in n:
                    out.append(n)
        # keep only names that exist in site-packages
        return [n for n in out if (sp / n.split(".")[0]).exists() or any(sp.glob(n.split(".")[0] + ".*"))][:15]
    return []


def blocker(log: str) -> str | None:
    m = HINT_RX.search(log) or NO_WHEEL_RX.search(log) or NO_WHEEL_RX2.search(log)
    return norm(m.group(1)) if m else None


def run_one(p: dict, work: Path) -> dict:
    name, ver = p["name"], p.get("version")
    spec = f"{name}=={ver}" if ver else name
    rec = {"rank": p["rank"], "name": name, "version": ver}
    base = work / "venvs" / f"{p['rank']:05d}"
    ok_gil, log_gil, t_gil = install(work, base / "gil", PY_GIL, spec)
    rec["install_gil"] = ok_gil
    if not ok_gil:
        rec["install_gil_log"] = log_gil[-700:]
        rec["blocker_gil"] = blocker(log_gil)
    ok_ft, log_ft, t_ft = install(work, base / "ft", PY_FT, spec)
    rec["install_ft"] = ok_ft
    rec["install_seconds"] = round(t_gil + t_ft, 1)
    if not ok_ft:
        rec["install_ft_log"] = log_ft[-700:]
        rec["blocker_ft"] = blocker(log_ft)
    else:
        mods = top_level_modules(base / "ft", name)
        rec["modules"] = mods
        if mods:
            py = base / "ft" / "bin" / "python"
            try:
                r = subprocess.run([str(py), "-c", IMPORT_SCRIPT, json.dumps(mods)], env=env(work), capture_output=True,
                                   text=True, timeout=180, cwd=str(base))
                line = next((l for l in r.stdout.splitlines() if l.startswith("FTCENSUS_JSON ")), None)
                if line:
                    res = json.loads(line[len("FTCENSUS_JSON "):])
                    rec["import"] = res
                    culprits = []
                    for m in res["modules"]:
                        for w in m["gil_warnings"]:
                            mm = GIL_MOD_RX.search(w)
                            if mm:
                                culprits.append(mm.group(1))
                    rec["gil_reenabled"] = bool(res["gil_at_end"])
                    rec["gil_culprits"] = sorted(set(culprits))
                else:
                    rec["import_error"] = (r.stderr or r.stdout)[-600:]
            except subprocess.TimeoutExpired:
                rec["import_error"] = "timeout"
        # which installed distributions ship compiled extensions (for attribution)
        sp = next((base / "ft" / "lib").glob("python3*/site-packages"), None)
        if sp:
            exts = {}
            for so in sp.rglob("*.so"):
                exts[so.relative_to(sp).parts[0]] = exts.get(so.relative_to(sp).parts[0], 0) + 1
            rec["ext_top_dirs"] = sorted(exts)
    shutil.rmtree(base, ignore_errors=True)
    return rec


def run(args) -> None:
    pop = json.load(open(args.population))["packages"][: args.top]
    work = Path(args.workdir).resolve()
    work.mkdir(parents=True, exist_ok=True)
    done = set()
    if os.path.exists(args.out):
        with gzip.open(args.out, "rt") as f:
            try:
                done = {json.loads(l)["rank"] for l in f}
            except (EOFError, json.JSONDecodeError):
                pass
    todo = [p for p in pop if p["rank"] not in done]
    print(f"{len(done)} done, {len(todo)} to test", flush=True)
    # make sure both interpreters are present before the pool starts
    for py in (PY_GIL, PY_FT):
        subprocess.run([UV, "python", "install", py], env=env(work), check=True, capture_output=True)
    with gzip.open(args.out, "at") as out, ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(run_one, p, work): p for p in todo}
        for i, fut in enumerate(as_completed(futs), 1):
            p = futs[fut]
            try:
                rec = fut.result()
            except Exception as e:  # noqa: BLE001
                rec = {"rank": p["rank"], "name": p["name"], "harness_error": f"{type(e).__name__}: {e}"[:300]}
            rec["when"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            out.write(json.dumps(rec) + "\n")
            out.flush()
            if i % 50 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    print("census finished", flush=True)


def run_population(args) -> None:
    top = http_json(TOP_URL)
    rows = top["rows"][: args.top]
    out = []

    def one(i_row):
        i, row = i_row
        try:
            m = fetch_meta(row["project"])
        except Exception as e:  # noqa: BLE001
            m = {"name": row["project"], "version": None, "error": str(e)[:200]}
        m["rank"] = i
        m["downloads_30d"] = row["download_count"]
        return m

    with ThreadPoolExecutor(16) as ex:
        out = list(ex.map(one, enumerate(rows, 1)))
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump({"fetched": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "source": f"{TOP_URL} (last_update {top.get('last_update')}) + https://pypi.org/pypi/<name>/json",
               "packages": out}, open(args.out, "w"), indent=1)
    print(f"{len(out)} packages")
