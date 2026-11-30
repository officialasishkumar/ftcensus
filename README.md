# ftcensus

Can the packages everyone installs run on free-threaded Python?

CPython 3.14 ships an officially supported free-threaded build (`python3.14t`, PEP 779). A package is
only usable there if it has a wheel for the `cp314t` ABI (or is pure Python), and a compiled extension
that has not declared free-threading support makes the interpreter quietly turn the GIL back on when it
is imported. `ftcensus` measures both for the most-downloaded projects on PyPI.

For each project, latest release:

1. `uv pip install --only-binary :all:` into a fresh venv for **3.14** and for **3.14t**: no source
   builds, as on most CI images and laptops. When the 3.14t install fails, the resolver message names the
   project with no usable wheel (the project itself or a dependency).
2. On 3.14t, import every top-level module the project ships in a fresh interpreter and record
   `sys._is_gil_enabled()` and every "The global interpreter lock (GIL) has been enabled to load module
   ..." warning, so the module that switched the GIL back on is known.
3. From PyPI metadata (top 2,000): pure-Python wheels, cp314t/cp315t wheels, abi3-only wheels,
   Free Threading trove classifiers.

Results (30 Nov 2026, linux-aarch64, CPython 3.14.7 / 3.14.7t): [results/RESULTS.md](results/RESULTS.md).

## Headline numbers (top 1,000)

- **90.2% of the projects that install on 3.14 are ready on 3.14t end to end** (95%+ of downloads).
- **81 projects (8.1%) install on 3.14 but not on 3.14t.** 48 of them are blocked by a dependency:
  **grpcio blocks 25** (google-cloud-*, OTLP exporters), **orjson blocks 14** (langchain, langchain-core,
  langgraph, langsmith), google-crc32c blocks 4. None of these ships a cp314t wheel on any platform.
- abi3 is a trap: pymupdf, polars, duckdb, safetensors, pycryptodome and litellm ship only stable-ABI
  wheels, which a free-threaded interpreter cannot load.
- **16 projects install but turn the GIL back on at import**; lxml accounts for 8 of them (python-docx,
  python-pptx, ...), and 11 of the 16 get it from a dependency.
- Only 65 of the top 2,000 declare a "Free Threading" trove classifier, while 165 ship cp314t wheels.

## Use

```bash
pip install -e .                    # Python 3.10+, needs uv on PATH (or UV=/path/to/uv)
ftcensus population --top 2000      # PyPI metadata
ftcensus run --top 1000 --workers 8 # installs and imports; runs package code, use a throwaway machine
ftcensus analyze                    # writes results/RESULTS.md
```

`ftcensus run` imports third-party packages, so run it in a disposable VM or container.

## Limits

- Wheels only. A project may still build from source on 3.14t; most users do not have the compilers.
- One platform (manylinux aarch64); blockers were checked against PyPI metadata for every platform.
- Import without the GIL is the floor, not proof of thread safety under contention.
- Projects whose code lives in another distribution (stubs, meta-packages such as `fastmcp`) have nothing
  of their own to import and are counted separately.

## License

MIT
