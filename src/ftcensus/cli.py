from __future__ import annotations

import argparse
import sys


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="ftcensus")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("population", help="top-N PyPI projects + their release files from the PyPI JSON API")
    p.add_argument("--top", type=int, default=2000)
    p.add_argument("--out", default="results/raw/population.json")
    p = sub.add_parser("run", help="install (wheels only) on 3.14 and 3.14t, then import on 3.14t")
    p.add_argument("--population", default="results/raw/population.json")
    p.add_argument("--top", type=int, default=1000)
    p.add_argument("--out", default="results/raw/census.jsonl.gz")
    p.add_argument("--workdir", default=".work")
    p.add_argument("--workers", type=int, default=8)
    p = sub.add_parser("analyze", help="write results/RESULTS.md")
    p.add_argument("--raw", default="results/raw")
    p.add_argument("--out", default="results/RESULTS.md")
    args = ap.parse_args(argv)
    if args.cmd == "population":
        from .census import run_population
        run_population(args)
    elif args.cmd == "run":
        from .census import run
        run(args)
    else:
        from .analyze import run
        run(args)


if __name__ == "__main__":
    sys.exit(main())
