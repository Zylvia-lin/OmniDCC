# Dependency License Inventory

Review date: 2026-11-10. Versions match the root [uv.lock](../../uv.lock) and declarations in [pyproject.toml](../../pyproject.toml). The table below covers all **94 locked packages** excluding OmniDCC itself, without omitting development or platform-conditional dependencies.

## Evidence & Scope

- All 92 locally installed packages match `uv.lock`; licenses and repositories are drawn from distribution metadata and bundled license files. "Release Metadata" links point to exact-version PyPI JSON for verification.
- `jeepney` and `secretstorage` are not installed on Windows and are documented from exact-version PyPI metadata without verifying wheel-bundled license files.
- Scope merges Runtime / Dev / Nuke reachability across the lockfile graph (including optional-dependencies edges); actual activation still depends on platform, Python version, and extras.
- License strings preserve distribution metadata phrasing (including generic `BSD`, `MIT style`, or classifiers) without guessing narrower SPDX identifiers. Audit full license texts and vendored components before distributing binaries.
- `nuke-mcp` is pinned to a Git commit; other links come from package metadata, while exact install inputs remain governed by `uv.lock`.

## Python Packages

| Package | Locked Version | Scope | Source Repository / Project | License (Metadata) | Evidence |
| --- | --- | --- | --- | --- | --- |
| `annotated-doc` | `0.0.5` | Nuke | [fastapi/annotated-doc](https://github.com/fastapi/annotated-doc) | MIT | [Release Metadata](https://pypi.org/pypi/annotated-doc/0.0.5/json) |
| `annotated-types` | `0.8.0` | Runtime / Nuke | [annotated-types/annotated-types](https://github.com/annotated-types/annotated-types) | MIT | [Release Metadata](https://pypi.org/pypi/annotated-types/0.8.0/json) |
| `anyio` | `4.16.0` | Runtime / Nuke | [agronholm/anyio](https://github.com/agronholm/anyio) | MIT | [Release Metadata](https://pypi.org/pypi/anyio/4.16.0/json) |
| `attrs` | `26.1.0` | Runtime / Nuke | [python-attrs/attrs](https://github.com/python-attrs/attrs) | MIT | [Release Metadata](https://pypi.org/pypi/attrs/26.1.0/json) |
| `authlib` | `1.9.2` | Nuke | [authlib/authlib](https://github.com/authlib/authlib) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/authlib/1.9.2/json) |
| `beartype` | `0.23.1` | Nuke | [beartype/beartype](https://github.com/beartype/beartype) | MIT | [Release Metadata](https://pypi.org/pypi/beartype/0.23.1/json) |
| `build` | `1.6.1` | Dev | [pypa/build](https://github.com/pypa/build) | MIT | [Release Metadata](https://pypi.org/pypi/build/1.6.1/json) |
| `burner-redis` | `0.1.7` | Nuke | [PrefectHQ/burner-redis](https://github.com/PrefectHQ/burner-redis) | MIT | [Release Metadata](https://pypi.org/pypi/burner-redis/0.1.7/json) |
| `cachetools` | `7.2.8` | Nuke | [tkem/cachetools](https://github.com/tkem/cachetools/) | MIT | [Release Metadata](https://pypi.org/pypi/cachetools/7.2.8/json) |
| `certifi` | `2026.10.23` | Runtime / Nuke | [certifi/python-certifi](https://github.com/certifi/python-certifi) | MPL-2.0 | [Release Metadata](https://pypi.org/pypi/certifi/2026.10.23/json) |
| `cffi` | `2.1.1` | Runtime / Nuke | [python-cffi/cffi](https://github.com/python-cffi/cffi) | MIT-0 | [Release Metadata](https://pypi.org/pypi/cffi/2.1.1/json) |
| `click` | `8.5.0` | Runtime / Nuke | [pallets/click](https://github.com/pallets/click/) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/click/8.5.0/json) |
| `cloudpickle` | `3.1.2` | Nuke | [cloudpipe/cloudpickle](https://github.com/cloudpipe/cloudpickle) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/cloudpickle/3.1.2/json) |
| `colorama` | `0.4.6` | Dev / Nuke | [tartley/colorama](https://github.com/tartley/colorama) | Classifier: BSD License | [Release Metadata](https://pypi.org/pypi/colorama/0.4.6/json) |
| `coverage` | `7.17.0` | Dev | [coveragepy/coveragepy](https://github.com/coveragepy/coveragepy) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/coverage/7.17.0/json) |
| `cronsim` | `2.7` | Nuke | [cuu508/cronsim](https://github.com/cuu508/cronsim.git) | Classifier: BSD License | [Release Metadata](https://pypi.org/pypi/cronsim/2.7/json) |
| `cryptography` | `50.0.2` | Runtime / Nuke | [pyca/cryptography](https://github.com/pyca/cryptography/) | Apache-2.0 OR BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/cryptography/50.0.2/json) |
| `cyclopts` | `5.3.2` | Nuke | [BrianPugh/cyclopts](https://github.com/BrianPugh/cyclopts) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/cyclopts/5.3.2/json) |
| `diskcache` | `5.6.3` | Nuke | [grantjenks/python-diskcache](https://github.com/grantjenks/python-diskcache) | Apache 2.0 | [Release Metadata](https://pypi.org/pypi/diskcache/5.6.3/json) |
| `dnspython` | `2.9.1` | Runtime / Nuke | [rthalley/dnspython](https://github.com/rthalley/dnspython.git) | ISC | [Release Metadata](https://pypi.org/pypi/dnspython/2.9.1/json) |
| `docstring-parser` | `0.18.0` | Nuke | [rr-/docstring_parser](https://github.com/rr-/docstring_parser) | MIT | [Release Metadata](https://pypi.org/pypi/docstring-parser/0.18.0/json) |
| `email-validator` | `2.3.0` | Runtime / Nuke | [JoshData/python-email-validator](https://github.com/JoshData/python-email-validator) | Unlicense | [Release Metadata](https://pypi.org/pypi/email-validator/2.3.0/json) |
| `exceptiongroup` | `1.3.1` | Nuke | [agronholm/exceptiongroup](https://github.com/agronholm/exceptiongroup) | Classifier: MIT License | [Release Metadata](https://pypi.org/pypi/exceptiongroup/1.3.1/json) |
| `fakeredis` | `2.34.1` | Nuke | [cunla/fakeredis-py](https://github.com/cunla/fakeredis-py) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/fakeredis/2.34.1/json) |
| `fastmcp` | `2.14.7` | Nuke | [jlowin/fastmcp](https://github.com/jlowin/fastmcp) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/fastmcp/2.14.7/json) |
| `fxhoudinimcp` | `2.25.0` | Runtime | [healkeiser/fxhoudinimcp](https://github.com/healkeiser/fxhoudinimcp) | MIT | [Release Metadata](https://pypi.org/pypi/fxhoudinimcp/2.25.0/json) |
| `h11` | `0.16.0` | Runtime / Nuke | [python-hyper/h11](https://github.com/python-hyper/h11) | MIT | [Release Metadata](https://pypi.org/pypi/h11/0.16.0/json) |
| `httpcore` | `1.0.9` | Runtime / Nuke | [encode/httpcore](https://github.com/encode/httpcore) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/httpcore/1.0.9/json) |
| `httpx` | `0.28.1` | Runtime / Nuke | [encode/httpx](https://github.com/encode/httpx) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/httpx/0.28.1/json) |
| `httpx-sse` | `0.4.3` | Runtime / Nuke | [florimondmanca/httpx-sse](https://github.com/florimondmanca/httpx-sse) | MIT | [Release Metadata](https://pypi.org/pypi/httpx-sse/0.4.3/json) |
| `idna` | `3.20` | Runtime / Nuke | [kjd/idna](https://github.com/kjd/idna) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/idna/3.20/json) |
| `iniconfig` | `2.3.1` | Dev | [pytest-dev/iniconfig](https://github.com/pytest-dev/iniconfig) | MIT | [Release Metadata](https://pypi.org/pypi/iniconfig/2.3.1/json) |
| `jaraco-classes` | `3.4.0` | Nuke | [jaraco/jaraco.classes](https://github.com/jaraco/jaraco.classes) | Classifier: MIT License | [Release Metadata](https://pypi.org/pypi/jaraco-classes/3.4.0/json) |
| `jaraco-context` | `6.1.2` | Nuke | [jaraco/jaraco.context](https://github.com/jaraco/jaraco.context) | MIT | [Release Metadata](https://pypi.org/pypi/jaraco-context/6.1.2/json) |
| `jaraco-functools` | `4.6.0` | Nuke | [jaraco/jaraco.functools](https://github.com/jaraco/jaraco.functools) | MIT | [Release Metadata](https://pypi.org/pypi/jaraco-functools/4.6.0/json) |
| `jeepney` | `0.9.0` | Nuke | [takluyver/jeepney](https://gitlab.com/takluyver/jeepney) | MIT | [Release Metadata](https://pypi.org/pypi/jeepney/0.9.0/json) (not installed locally) |
| `joserfc` | `1.7.7` | Nuke | [authlib/joserfc](https://github.com/authlib/joserfc) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/joserfc/1.7.7/json) |
| `jsonref` | `1.1.0` | Nuke | [gazpachoking/jsonref](https://github.com/gazpachoking/jsonref) | MIT | [Release Metadata](https://pypi.org/pypi/jsonref/1.1.0/json) |
| `jsonschema` | `4.26.0` | Runtime / Nuke | [python-jsonschema/jsonschema](https://github.com/python-jsonschema/jsonschema) | MIT | [Release Metadata](https://pypi.org/pypi/jsonschema/4.26.0/json) |
| `jsonschema-path` | `0.5.0` | Nuke | [p1c2u/jsonschema-path](https://github.com/p1c2u/jsonschema-path) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/jsonschema-path/0.5.0/json) |
| `jsonschema-specifications` | `2025.9.1` | Runtime / Nuke | [python-jsonschema/jsonschema-specifications](https://github.com/python-jsonschema/jsonschema-specifications) | MIT | [Release Metadata](https://pypi.org/pypi/jsonschema-specifications/2025.9.1/json) |
| `keyring` | `25.7.0` | Nuke | [jaraco/keyring](https://github.com/jaraco/keyring) | MIT | [Release Metadata](https://pypi.org/pypi/keyring/25.7.0/json) |
| `lupa` | `2.8` | Nuke | [scoder/lupa](https://github.com/scoder/lupa) | MIT style | [Release Metadata](https://pypi.org/pypi/lupa/2.8/json) |
| `markdown-it-py` | `4.2.0` | Nuke | [executablebooks/markdown-it-py](https://github.com/executablebooks/markdown-it-py) | Classifier: MIT License | [Release Metadata](https://pypi.org/pypi/markdown-it-py/4.2.0/json) |
| `mcp` | `1.30.0` | Runtime / Nuke | [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) | MIT | [Release Metadata](https://pypi.org/pypi/mcp/1.30.0/json) |
| `mdurl` | `0.1.2` | Nuke | [executablebooks/mdurl](https://github.com/executablebooks/mdurl) | Classifier: MIT License | [Release Metadata](https://pypi.org/pypi/mdurl/0.1.2/json) |
| `more-itertools` | `11.2.1` | Nuke | [more-itertools/more-itertools](https://github.com/more-itertools/more-itertools) | MIT | [Release Metadata](https://pypi.org/pypi/more-itertools/11.2.1/json) |
| `nuke-mcp` | `0.1.0` | Nuke | [kleer001/nuke-mcp](https://github.com/kleer001/nuke-mcp/tree/6cbed80a2f35b997263fc51c988c5bb1405657fd) | MIT | [Pinned Commit License](../../licenses/nuke-mcp-MIT.txt) |
| `openapi-pydantic` | `0.6.0` | Nuke | [mike-oakley/openapi-pydantic](https://github.com/mike-oakley/openapi-pydantic) | MIT | [Release Metadata](https://pypi.org/pypi/openapi-pydantic/0.6.0/json) |
| `opentelemetry-api` | `1.45.2` | Nuke | [open-telemetry/opentelemetry-python](https://github.com/open-telemetry/opentelemetry-python) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/opentelemetry-api/1.45.2/json) |
| `packaging` | `26.3` | Dev / Nuke | [pypa/packaging](https://github.com/pypa/packaging) | Apache-2.0 OR BSD-2-Clause | [Release Metadata](https://pypi.org/pypi/packaging/26.3/json) |
| `pathable` | `0.6.0` | Nuke | [p1c2u/pathable](https://github.com/p1c2u/pathable) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/pathable/0.6.0/json) |
| `pathvalidate` | `3.3.1` | Nuke | [thombashi/pathvalidate](https://github.com/thombashi/pathvalidate) | MIT License | [Release Metadata](https://pypi.org/pypi/pathvalidate/3.3.1/json) |
| `platformdirs` | `4.14.3` | Nuke | [tox-dev/platformdirs](https://github.com/tox-dev/platformdirs) | MIT | [Release Metadata](https://pypi.org/pypi/platformdirs/4.14.3/json) |
| `pluggy` | `1.7.0` | Dev | [pytest-dev/pluggy](https://github.com/pytest-dev/pluggy) | MIT | [Release Metadata](https://pypi.org/pypi/pluggy/1.7.0/json) |
| `prometheus-client` | `0.26.0` | Nuke | [prometheus/client_python](https://github.com/prometheus/client_python) | Apache-2.0 AND BSD-2-Clause | [Release Metadata](https://pypi.org/pypi/prometheus-client/0.26.0/json) |
| `py-key-value-aio` | `0.3.0` | Nuke | [strawgate/py-key-value](https://github.com/strawgate/py-key-value) | Classifier: Apache Software License | [Release Metadata](https://pypi.org/pypi/py-key-value-aio/0.3.0/json) |
| `py-key-value-shared` | `0.3.0` | Nuke | [strawgate/py-key-value](https://github.com/strawgate/py-key-value/tree/0.3.0/key-value/key-value-shared) | Classifier: Apache Software License | [Release Metadata](https://pypi.org/pypi/py-key-value-shared/0.3.0/json) |
| `pycparser` | `3.12` | Runtime / Nuke | [eliben/pycparser](https://github.com/eliben/pycparser) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/pycparser/3.12/json) |
| `pydantic` | `2.14.2` | Runtime / Nuke | [pydantic/pydantic](https://github.com/pydantic/pydantic) | MIT | [Release Metadata](https://pypi.org/pypi/pydantic/2.14.2/json) |
| `pydantic-core` | `2.50.2` | Runtime / Nuke | [pydantic/pydantic](https://github.com/pydantic/pydantic/tree/main/pydantic-core) | MIT | [Release Metadata](https://pypi.org/pypi/pydantic-core/2.50.2/json) |
| `pydantic-settings` | `2.16.2` | Runtime / Nuke | [pydantic/pydantic-settings](https://github.com/pydantic/pydantic-settings) | MIT | [Release Metadata](https://pypi.org/pypi/pydantic-settings/2.16.2/json) |
| `pydocket` | `0.27.1` | Nuke | [chrisguidry/docket](https://github.com/chrisguidry/docket) | MIT | [Release Metadata](https://pypi.org/pypi/pydocket/0.27.1/json) |
| `pygments` | `2.21.0` | Dev / Nuke | [pygments/pygments](https://github.com/pygments/pygments) | BSD-2-Clause | [Release Metadata](https://pypi.org/pypi/pygments/2.21.0/json) |
| `pyjwt` | `2.15.1` | Runtime / Nuke | [jpadilla/pyjwt](https://github.com/jpadilla/pyjwt) | MIT | [Release Metadata](https://pypi.org/pypi/pyjwt/2.15.1/json) |
| `pyperclip` | `1.11.0` | Nuke | [asweigart/pyperclip](https://github.com/asweigart/pyperclip) | BSD | [Release Metadata](https://pypi.org/pypi/pyperclip/1.11.0/json) |
| `pyproject-hooks` | `1.3.3` | Dev | [pypa/pyproject-hooks](https://github.com/pypa/pyproject-hooks) | MIT | [Release Metadata](https://pypi.org/pypi/pyproject-hooks/1.3.3/json) |
| `pytest` | `8.4.2` | Dev | [pytest-dev/pytest](https://github.com/pytest-dev/pytest) | MIT | [Release Metadata](https://pypi.org/pypi/pytest/8.4.2/json) |
| `pytest-asyncio` | `1.4.1.post1` | Dev | [pytest-dev/pytest-asyncio](https://github.com/pytest-dev/pytest-asyncio) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/pytest-asyncio/1.4.1.post1/json) |
| `pytest-cov` | `7.1.0` | Dev | [pytest-dev/pytest-cov](https://github.com/pytest-dev/pytest-cov) | MIT | [Release Metadata](https://pypi.org/pypi/pytest-cov/7.1.0/json) |
| `python-dotenv` | `1.2.4` | Runtime / Nuke | [theskumar/python-dotenv](https://github.com/theskumar/python-dotenv) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/python-dotenv/1.2.4/json) |
| `python-json-logger` | `4.2.0` | Nuke | [nhairs/python-json-logger](https://github.com/nhairs/python-json-logger) | BSD-2-Clause | [Release Metadata](https://pypi.org/pypi/python-json-logger/4.2.0/json) |
| `python-multipart` | `0.0.33` | Runtime / Nuke | [Kludex/python-multipart](https://github.com/Kludex/python-multipart) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/python-multipart/0.0.33/json) |
| `pywin32` | `312` | Runtime / Nuke | [mhammond/pywin32](https://github.com/mhammond/pywin32) | PSF | [Release Metadata](https://pypi.org/pypi/pywin32/312/json) |
| `pywin32-ctypes` | `0.2.3` | Nuke | [enthought/pywin32-ctypes](https://github.com/enthought/pywin32-ctypes) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/pywin32-ctypes/0.2.3/json) |
| `pyyaml` | `6.0.3` | Nuke | [yaml/pyyaml](https://github.com/yaml/pyyaml) | MIT | [Release Metadata](https://pypi.org/pypi/pyyaml/6.0.3/json) |
| `redis` | `8.1.0` | Nuke | [redis/redis-py](https://github.com/redis/redis-py) | MIT | [Release Metadata](https://pypi.org/pypi/redis/8.1.0/json) |
| `referencing` | `0.37.0` | Runtime / Nuke | [python-jsonschema/referencing](https://github.com/python-jsonschema/referencing) | MIT | [Release Metadata](https://pypi.org/pypi/referencing/0.37.0/json) |
| `rich` | `15.0.0` | Nuke | [Textualize/rich](https://github.com/Textualize/rich) | MIT | [Release Metadata](https://pypi.org/pypi/rich/15.0.0/json) |
| `rich-rst` | `2.2.0` | Nuke | [wasi-master/rich-rst](https://github.com/wasi-master/rich-rst) | MIT | [Release Metadata](https://pypi.org/pypi/rich-rst/2.2.0/json) |
| `rpds-py` | `2026.9.1` | Runtime / Nuke | [crate-py/rpds](https://github.com/crate-py/rpds) | MIT | [Release Metadata](https://pypi.org/pypi/rpds-py/2026.9.1/json) |
| `ruff` | `0.17.3` | Dev | [astral-sh/ruff](https://github.com/astral-sh/ruff) | MIT | [Release Metadata](https://pypi.org/pypi/ruff/0.17.3/json) |
| `secretstorage` | `3.5.0` | Nuke | [mitya57/secretstorage](https://github.com/mitya57/secretstorage) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/secretstorage/3.5.0/json) (not installed locally) |
| `shellingham` | `1.5.4` | Nuke | [sarugaku/shellingham](https://github.com/sarugaku/shellingham) | ISC License | [Release Metadata](https://pypi.org/pypi/shellingham/1.5.4/json) |
| `sortedcontainers` | `2.4.0` | Nuke | [grantjenks/python-sortedcontainers](https://github.com/grantjenks/python-sortedcontainers) | Apache 2.0 | [Release Metadata](https://pypi.org/pypi/sortedcontainers/2.4.0/json) |
| `sse-starlette` | `3.6.0` | Runtime / Nuke | [sysid/sse-starlette](https://github.com/sysid/sse-starlette) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/sse-starlette/3.6.0/json) |
| `starlette` | `1.10.0` | Runtime / Nuke | [Kludex/starlette](https://github.com/Kludex/starlette) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/starlette/1.10.0/json) |
| `typer` | `0.27.3` | Nuke | [fastapi/typer](https://github.com/fastapi/typer) | MIT | [Release Metadata](https://pypi.org/pypi/typer/0.27.3/json) |
| `typing-extensions` | `4.16.0` | Runtime / Dev / Nuke | [python/typing_extensions](https://github.com/python/typing_extensions) | PSF-2.0 | [Release Metadata](https://pypi.org/pypi/typing-extensions/4.16.0/json) |
| `typing-inspection` | `0.4.4` | Runtime / Nuke | [pydantic/typing-inspection](https://github.com/pydantic/typing-inspection) | MIT | [Release Metadata](https://pypi.org/pypi/typing-inspection/0.4.4/json) |
| `tzdata` | `2026.6` | Nuke | [python/tzdata](https://github.com/python/tzdata) | Apache-2.0 | [Release Metadata](https://pypi.org/pypi/tzdata/2026.6/json) |
| `uncalled-for` | `0.4.1` | Nuke | [chrisguidry/uncalled-for](https://github.com/chrisguidry/uncalled-for) | MIT | [Release Metadata](https://pypi.org/pypi/uncalled-for/0.4.1/json) |
| `uvicorn` | `0.54.0` | Runtime / Nuke | [Kludex/uvicorn](https://github.com/Kludex/uvicorn) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/uvicorn/0.54.0/json) |
| `websockets` | `17.4` | Nuke | [python-websockets/websockets](https://github.com/python-websockets/websockets) | BSD-3-Clause | [Release Metadata](https://pypi.org/pypi/websockets/17.4/json) |

## Build & Installation Tools Outside `uv.lock`

| Project | Role in OmniDCC | License Reference |
| --- | --- | --- |
| [Hatch / Hatchling](https://github.com/pypa/hatch) | `build-system.requires` specifies `hatchling>=1.25,<2` (resolved to `1.33.0` in isolated builds) | [Hatch LICENSE](https://github.com/pypa/hatch/blob/master/LICENSE.txt) |
| [uv](https://github.com/astral-sh/uv) | Dependency installation, locking, and execution (user tool, not vendored) | [uv License](https://github.com/astral-sh/uv#license) |
| [Git](https://github.com/git/git) | Cloning and version control (not vendored) | [Git COPYING](https://github.com/git/git/blob/master/COPYING) |
| [WinGet CLI](https://github.com/microsoft/winget-cli) | Optional Windows installer dependency for Git / uv (not vendored) | [WinGet LICENSE](https://github.com/microsoft/winget-cli/blob/master/LICENSE) |
| [CPython](https://github.com/python/cpython) | Python 3.12+ host runtime; Maya bridge also supports in-app Python 2 | [Python License](https://docs.python.org/3/license.html) |
| [PowerShell](https://github.com/PowerShell/PowerShell) | Installer runtime using Windows-provided `powershell.exe` | Subject to Windows PowerShell terms |

## Vendored / Nested Components Requiring Extra Audit Before Binary Redistribution

- `cryptography`: Apache / BSD plus wheel-bundled OpenSSL notices.
- `lupa`: Covers Lupa, Lua, and LuaJIT—retain full license file.
- `pywin32`: Bundles multiple licenses (Scintilla, IDLE, MAPIStubLibrary, etc.).
- `rich-rst` (`_vendor/LICENSES.txt`) and `typer` (`_click/LICENSE.txt`): contain vendored notices.
- `rpds-py`: Points to Rust upstream [orium/rpds](https://github.com/orium/rpds); native wheels may embed Rust/C crates.
- `certifi` (MPL-2.0) and Apache NOTICE requirements must be honored rather than collapsed under OmniDCC's MIT license.

## Maintenance

Whenever `pyproject.toml` or `uv.lock` changes, re-verify locked versions, Git commits, package `METADATA`, licenses, and `NOTICE` files, then update this inventory and [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).
