# ftcensus results

Population: the top 2,000 PyPI projects by downloads in the 30 days before 2026-11-01 (hugovk/top-pypi-packages), latest release metadata from the PyPI JSON API, fetched 2026-11-30.

## What the latest releases ship (all projects, from metadata)

| | Projects | % |
|---|---:|---:|
| pure-Python wheel (works on any build) | 1,657 | 82.8% |
| compiled wheels | 256 | 12.8% |
|   ...including a cp314t (free-threaded 3.14) wheel | 165 | 8.2% |
|   ...including a cp315t wheel | 119 | 6.0% |
|   ...compiled for 3.14 with the GIL but not for 3.14t | 42 | 2.1% |
|   ...abi3 only (abi3 wheels cannot be loaded by a free-threaded interpreter) | 39 | 1.9% |
| no wheel at all (sdist only) | 25 | 1.2% |
| declare a 'Free Threading' trove classifier | 65 | 3.2% |

Free Threading classifiers used: 2 - Beta (31), 3 - Stable (15), Free Threading (9), 1 - Unstable (6), 4 - Resilient (5)

## Install and import, top 1,000 projects

Each project's latest release installed with `uv pip install --only-binary :all:` (no source builds) into a fresh venv for CPython 3.14 and for free-threaded 3.14t on linux-aarch64; on 3.14t every top-level module it ships was then imported in a fresh interpreter, recording `sys._is_gil_enabled()` and the "GIL has been enabled to load module" warnings.

| | Projects | % | % downloads |
|---|---:|---:|---:|
| install from wheels on 3.14 (GIL) | 990 | 99.0% | 99.8% |
| install from wheels on 3.14t (free-threaded) | 909 | 90.9% | 95.5% |
| **install on 3.14 but not on 3.14t** | 81 | 8.1% | 4.3% |
| import on 3.14t with the GIL still off | 865 | 86.5% | 94.2% |
| install on 3.14t and ship no module of their own to import (stubs, meta-packages) | 28 | 2.8% | 0.8% |
| **import on 3.14t but turn the GIL back on** | 16 | 1.6% | 0.4% |
| a top-level module raised on import (3.14t) | 21 | 2.1% | 2.4% |

Of the projects that install on 3.14, **90.2% are free-threading ready end to end** (install from wheels on 3.14t and import without re-enabling the GIL, or have nothing of their own to import).

## What blocks 3.14t installs

81 projects install on 3.14 but not on 3.14t. In 33 the project itself has no free-threaded wheel; in 48 a dependency is the blocker; 0 could not be attributed from the resolver message.

| Blocking project (no cp314t wheel) | Top projects it blocks |
|---|---:|
| grpcio | 25 |
| orjson | 14 |
| google-crc32c | 4 |
| pymupdf | 3 |
| lz4 | 3 |
| brotli | 2 |
| ruamel-yaml-clib | 2 |
| polars-runtime-32 | 2 |
| pyiceberg | 2 |
| psycopg2-binary | 1 |
| zstandard | 1 |
| psycopg-binary | 1 |
| grpcio-tools | 1 |
| litellm | 1 |
| safetensors | 1 |
| pycryptodome | 1 |
| fastuuid | 1 |
| duckdb | 1 |
| opencv-python-headless | 1 |
| tree-sitter | 1 |

## Which extension modules turn the GIL back on

| Top-level package of the module | Projects whose import re-enabled the GIL through it |
|---|---:|
| lxml | 8 |
| triton | 3 |
| ctranslate2 | 2 |
| pymssql | 1 |
| hiredis | 1 |
| fastavro | 1 |

In 5 of 16 cases the module belongs to the project itself; otherwise it comes from a dependency.

## Most-downloaded projects that are not ready

| Rank | Project | 3.14 | 3.14t install | Blocker | GIL re-enabled by |
|---:|---|---|---|---|---|
| 92 | grpcio | yes | no | grpcio |  |
| 96 | grpcio-status | yes | no | grpcio |  |
| 146 | psycopg2-binary | yes | no | psycopg2-binary |  |
| 152 | orjson | yes | no | orjson |  |
| 173 | zstandard | yes | no | zstandard |  |
| 181 | psycopg-binary | yes | no | psycopg-binary |  |
| 191 | google-cloud-storage | yes | no | google-crc32c |  |
| 192 | google-cloud-bigquery | yes | no | grpcio |  |
| 195 | google-crc32c | yes | no | google-crc32c |  |
| 198 | langchain | yes | no | orjson |  |
| 202 | google-resumable-media | yes | no | google-crc32c |  |
| 207 | langchain-core | yes | no | orjson |  |
| 210 | grpcio-tools | yes | no | grpcio-tools |  |
| 256 | opentelemetry-exporter-otlp-proto-grpc | yes | no | grpcio |  |
| 258 | python-docx | yes | yes |  | lxml.etree |
| 262 | pymupdf | yes | no | pymupdf |  |
| 266 | grpc-google-iam-v1 | yes | no | grpcio |  |
| 268 | python-pptx | yes | yes |  | lxml.etree |
| 283 | brotli | yes | no | brotli |  |
| 295 | litellm | yes | no | litellm |  |
| 299 | google-cloud-aiplatform | yes | no | grpcio |  |
| 308 | langsmith | yes | no | orjson |  |
| 313 | safetensors | yes | no | safetensors |  |
| 319 | lz4 | yes | no | lz4 |  |
| 330 | pycryptodome | yes | no | pycryptodome |  |
| 334 | fastuuid | yes | no | fastuuid |  |
| 366 | duckdb | yes | no | duckdb |  |
| 376 | ruamel.yaml.clib | yes | no | ruamel-yaml-clib |  |
| 382 | opentelemetry-exporter-otlp | yes | no | grpcio |  |
| 396 | polars | yes | no | polars-runtime-32 |  |
| 407 | google-cloud-secret-manager | yes | no | grpcio |  |
| 425 | polars-runtime-32 | yes | no | polars-runtime-32 |  |
| 426 | langgraph | yes | no | orjson |  |
| 436 | langgraph-sdk | yes | no | orjson |  |
| 441 | langgraph-checkpoint | yes | no | orjson |  |
| 448 | langgraph-prebuilt | yes | no | orjson |  |
| 449 | opencv-python-headless | yes | no | opencv-python-headless |  |
| 457 | google-cloud-resource-manager | yes | no | grpcio |  |
| 473 | triton | yes | yes |  | triton._C.libtriton |
| 480 | tree-sitter | yes | no | tree-sitter |  |

## Not installable from wheels even on regular 3.14

10 projects. Most common blockers: pyspark (2), psycopg2 (1), backports-zstd (1), dbt-core-experimental-parser (1), docopt (1), swifter (1), pywin32 (1), antlr4-python3-runtime (1), mysqlclient (1)

## Limits

- Wheels only: a project with no matching wheel may still build from source; that is counted as not installable because most users and CI images do not carry compilers.
- One platform (manylinux aarch64) and one interpreter pair (CPython 3.14 / 3.14t, via uv).
- Importing a module is not the same as being thread-safe without the GIL; this measures the floor (declared support), not correctness under contention.
- Top-level modules come from `top_level.txt` or `RECORD`; modules that need optional dependencies may fail to import.
