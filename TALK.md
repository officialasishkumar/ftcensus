# Talk: is your stack ready for free-threaded Python?

Numbers from [results/RESULTS.md](results/RESULTS.md) (30 Nov 2026).

## Title

**Who Still Needs the GIL? Installing the Top 1,000 PyPI Packages on Python 3.14t**

### Alternates

1. grpcio, orjson and lxml: What Stands Between Your Stack and Free-Threaded Python
2. 90% Ready: A Free-Threading Census of PyPI

## Abstract (~1,000 characters)

Python 3.14 made the free-threaded build officially supported, but a package is only usable there if it has a
cp314t wheel, and one undeclared extension module quietly turns the GIL back on for the whole process. I
installed the 1,000 most-downloaded PyPI projects from wheels on 3.14 and on 3.14t, then imported every module
each one ships and watched sys._is_gil_enabled(). 90% are ready end to end. The rest fail in a few repeatable
ways: grpcio alone blocks 25 popular projects, including the Google Cloud clients and the OTLP exporter;
orjson blocks langchain, langgraph and langsmith; abi3-only wheels (polars, duckdb, safetensors) cannot load at
all; and lxml re-enables the GIL for python-docx and python-pptx. The talk explains each failure mode, shows how
to check your own lock file in a minute, and what maintainers need to change: cp314t wheels, Py_mod_gil, and a
plan for abi3.

## Outline (30 min)

1. Free-threaded 3.14 in one slide: what t means, what Py_mod_gil does (3)
2. Method: uv, wheels only, two interpreters, import every module, catch the GIL warning (5)
3. Results: 90% ready; the 81 that cannot install and who blocks them (7)
4. Failure modes: no cp314t wheel, abi3-only, undeclared extensions, transitive blockers (7)
5. Check your own project: a requirements file through the same script (5)
6. What maintainers can do; Q&A (3)

## Key numbers

- Top 1,000: 990 install from wheels on 3.14; 909 on 3.14t; 81 only on 3.14 (48 blocked by a dependency).
- Blockers: grpcio 25, orjson 14, google-crc32c 4, pymupdf 3, lz4 3; none has a cp314t wheel on any platform.
- 16 projects re-enable the GIL on import; lxml 8; 11 of 16 via a dependency.
- 90.2% of 3.14-installable projects ready end to end.
- Top 2,000 metadata: 82.8% pure-Python wheels; 165 cp314t wheels; 119 cp315t; 65 Free Threading classifiers.
