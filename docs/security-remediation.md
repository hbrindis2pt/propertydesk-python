# Dependency security remediation

Date: 2026-12-01. Implementation and verification on Windows 11, CPython
3.14.6 (64-bit), on `fix/dependency-security`.

## Scope and decisions

Before editing, `git branch --show-current` returned `fix/dependency-security`;
`git status --short` was empty. Read `AGENTS.md`, the specifications,
architecture, acceptance criteria, implementation review, and existing tests.
The original functional requirements and acceptance criteria remain unchanged.
No application code or existing tests needed compatibility changes. No commit,
merge, remote publication, or deployment was performed.

| Distribution | Previous | Remediated | Decision |
|---|---|---|---|
| FastAPI | 0.128.2 | 0.136.3 | The previous release requires Starlette `<0.51.0`. The selected release permits `starlette>=0.46.0`, including the patched release. |
| Starlette | 0.50.0 | 1.3.1 | Explicit security pin for all five reported Starlette advisories. |
| pytest | 9.0.2 | 9.0.3 | Fixes insecure temporary-directory handling. Development dependency only. |
| pip | 26.1.2 in freshly created environments | 26.2 | Upgrade environment tooling before installing packages; do not add pip to runtime requirements. `26.2` and `26.2.0` denote the same release. |

Retained Jinja2 3.1.6, Uvicorn 0.48.0, and HTTPX 0.28.1. No optional framework
extras or new application/test dependency families were added. Installed
`pip-audit==2.10.1` exclusively in a new, separate audit-tools environment.
README setup instructions now include the pip upgrade and distinguish runtime
from development installation.

The selected FastAPI release supports Python >=3.10 and Pydantic >=2.9.0;
Starlette supports Python >=3.10 and AnyIO >=3.6.2,<5. The resolved Pydantic
2.14.4 and AnyIO 4.16.0 satisfy those constraints. Python 3.11 remains the
project minimum. Published metadata: [FastAPI 0.136.3](https://pypi.org/pypi/fastapi/0.136.3/json)
and [Starlette 1.3.1](https://pypi.org/pypi/starlette/1.3.1/json).

Starlette 1.x removes deprecated lifespan and template interfaces. The app
already uses `lifespan`, `Jinja2Templates(directory=...)`, and
`TemplateResponse(request=..., name=...)`. Escaping, parameterized SQLite
queries, foreign keys, read-only HTTP behavior, localhost launch, local assets,
and server-rendered pages remain intact. The existing acceptance tests passed
without modifying application code.

## Reported advisories

The previous audit's 14 entries represented seven unique advisory IDs, not
14 distinct vulnerabilities. No findings were ignored during remediation.

| Advisory | Package | First fixed version | Selected version |
|---|---|---|---|
| [CVE-2026-48710](https://github.com/Kludex/starlette/security/advisories/GHSA-86qp-5c8j-p5mr) | Starlette: malformed Host affects URL path | 1.0.1 | 1.3.1 |
| [CVE-2026-48818](https://github.com/Kludex/starlette/security/advisories/GHSA-wqp7-x3pw-xc5r) | Starlette: Windows UNC resolution can disclose NTLM credentials | 1.1.0 | 1.3.1 |
| [CVE-2026-48817](https://github.com/Kludex/starlette/security/advisories/GHSA-x746-7m8f-x49c) | Starlette: arbitrary method dispatch in HTTPEndpoint | 1.1.0 | 1.3.1 |
| [CVE-2026-54282](https://github.com/Kludex/starlette/security/advisories/GHSA-jp82-jpqv-5vv3) | Starlette: malformed path affects URL hostname | 1.3.0 | 1.3.1 |
| [CVE-2026-54283](https://github.com/Kludex/starlette/security/advisories/GHSA-82w8-qh3p-5jfq) | Starlette: URL-encoded form limits ignored | 1.3.1 | 1.3.1 |
| [CVE-2025-71176](https://docs.pytest.org/en/stable/changelog.html#pytest-9-0-3-2026-04-07) | pytest: insecure temporary directory | 9.0.3 | 9.0.3 |
| [CVE-2026-13346](https://pip.pypa.io/en/stable/news/#v26-2) | pip: double decoding of package URLs | 26.2 | 26.2 |

## Isolation and reproduction commands

Run these commands from the repository root in PowerShell with Python 3.14.6.
The three security environment names must be unused for a fresh reproduction;
the implementation checked this before creation. All generated databases,
environments, caches, install reports, and raw results are under ignored `.venv/`.
No real customer data or credentials were introduced.

The pre-existing `.venv/verification` was never activated, installed into, or
used to run tests. SHA-256 snapshots before and after verification matched for
all **2,841 files**. Other pre-existing environments were preserved.

```powershell
git branch --show-current
git status --short
python --version
py --list-paths

New-Item -ItemType Directory -Path .venv/security-artifacts
python -m venv .venv/security-verification
python -m venv .venv/security-runtime
python -m venv .venv/security-audit-tools

.venv/security-verification/Scripts/python.exe -m pip install --upgrade pip==26.2 --no-cache-dir --disable-pip-version-check
.venv/security-runtime/Scripts/python.exe -m pip install --upgrade pip==26.2 --no-cache-dir --disable-pip-version-check
.venv/security-audit-tools/Scripts/python.exe -m pip install --upgrade pip==26.2 --no-cache-dir --disable-pip-version-check

.venv/security-verification/Scripts/python.exe -m pip install -r requirements-dev.txt --no-cache-dir --disable-pip-version-check --report .venv/security-artifacts/install-development.json
.venv/security-runtime/Scripts/python.exe -m pip install -r requirements.txt --no-cache-dir --disable-pip-version-check --report .venv/security-artifacts/install-runtime.json
.venv/security-audit-tools/Scripts/python.exe -m pip install pip-audit==2.10.1 --no-cache-dir --disable-pip-version-check --report .venv/security-artifacts/install-audit-tools.json

.venv/security-verification/Scripts/python.exe -m pip check
.venv/security-runtime/Scripts/python.exe -m pip check
.venv/security-audit-tools/Scripts/python.exe -m pip check

.venv/security-verification/Scripts/python.exe -m pip list --format=json --disable-pip-version-check | Set-Content -Encoding UTF8 .venv/security-artifacts/resolved-development.json
.venv/security-runtime/Scripts/python.exe -m pip list --format=json --disable-pip-version-check | Set-Content -Encoding UTF8 .venv/security-artifacts/resolved-runtime.json
.venv/security-audit-tools/Scripts/python.exe -m pip list --format=json --disable-pip-version-check | Set-Content -Encoding UTF8 .venv/security-artifacts/resolved-audit-tools.json

.venv/security-verification/Scripts/python.exe -m pytest tests/test_acceptance.py tests/test_live_acceptance.py -q -rP -o cache_dir=.venv/security-artifacts/pytest-cache-original --basetemp=.venv/security-artifacts/original-tests
.venv/security-verification/Scripts/python.exe -m pytest tests/test_security.py -q -o cache_dir=.venv/security-artifacts/pytest-cache-security --basetemp=.venv/security-artifacts/security-tests
.venv/security-verification/Scripts/python.exe -m pytest -q -rP -o cache_dir=.venv/security-artifacts/pytest-cache --basetemp=.venv/security-artifacts/full-tests --junitxml=.venv/security-artifacts/pytest-results.xml

.venv/security-audit-tools/Scripts/python.exe -m pip_audit --path .venv/security-verification/Lib/site-packages --strict --cache-dir .venv/security-artifacts/audit-cache-development --format json --output .venv/security-artifacts/audit-development.json
.venv/security-audit-tools/Scripts/python.exe -m pip_audit --path .venv/security-runtime/Lib/site-packages --strict --cache-dir .venv/security-artifacts/audit-cache-runtime --format json --output .venv/security-artifacts/audit-runtime.json
.venv/security-audit-tools/Scripts/python.exe -m pip_audit --path .venv/security-audit-tools/Lib/site-packages --strict --cache-dir .venv/security-artifacts/audit-cache-audit-tools --format json --output .venv/security-artifacts/audit-audit-tools.json

git diff --check
git diff --exit-code -- AGENTS.md docs/specifications.md docs/architecture.md docs/acceptance.md docs/review.md app tests/test_acceptance.py tests/test_live_acceptance.py
```

`--disable-pip-version-check` disables pip's update notification, not Python
warnings or security checks. Pytest's cache is redirected because the old
root `.pytest_cache` is inaccessible; no plugin or test was disabled.
`--basetemp` is dedicated test-only scratch space which pytest replaces when
rerun. No warning filters, skipped tests, vulnerability ignores, or audit
exclusions were added.

## Verification results

| Check | Result |
|---|---|
| Fresh runtime and development installs | Passed; separate environments, resolver completed successfully. |
| Dependency compatibility | All three `pip check` commands exited 0: `No broken requirements found.` |
| Original acceptance suite | **23 passed, 2 warnings in 5.49 seconds**; original test files unchanged. |
| New security suite | **13 passed in 0.50 seconds** in its targeted run. |
| Combined suite | **36 passed, 2 warnings in 5.38 seconds**, exit 0; no skipped or expected-failure tests. |
| Live launch and restart | Passed through the combined suite; HTML, CSS, disabled documentation endpoints, rejected writes, unchanged fixture data after restart. |
| Concurrent HTTP reads | Combined suite: 200 requests / 10 workers, zero unexpected responses, unchanged database; 0.283 seconds, p95 25.5 ms, max 60.4 ms. Observational smoke test only. |
| Separate runtime-only server checks | Both existing live acceptance functions passed against Uvicorn launched with the runtime environment's interpreter. |
| Development dependency audit | **25/25 distributions audited, 0 findings, 0 skipped**, exit 0. |
| Runtime dependency audit | **16/16 distributions audited, 0 findings, 0 skipped**, exit 0. |
| Audit-tools dependency audit | **28/28 distributions audited, 0 findings, 0 skipped**, exit 0. |
| Original verification environment | All 2,841 SHA-256 file hashes matched the initial snapshot. |
| Specification and existing implementation | Specifications, acceptance criteria, architecture, review, app, and existing tests have no diff. |
| Final whitespace check | `git diff --check` exited 0; both new files also passed trailing-whitespace/final-newline checks. Git separately reported its usual LF-to-CRLF conversion warning for the new files. |
| Test process cleanup | All 11 server PIDs recorded in the new test logs had exited at the final per-PID check. |

All audit inventories were compared against `pip list`: normalized distribution
names and exact versions matched, including pip itself. Every audit used
`--strict` and the default PyPI vulnerability service with a new local cache.
Raw JSON inventories, audit reports, `audit-summary.json`, JUnit XML, and
`pytest-output.txt` remain in `.venv/security-artifacts/` for local review.
These generated artifacts are not tracked; the inventories below preserve the
resolved versions in this document.

The additional runtime-only smoke used the existing live-test functions, with
their server interpreter overridden in the unwrapped test helper's globals.
The HTTP client remained in the development environment; the server installed
only runtime requirements. To reproduce the extra check:

```powershell
$runtimeSmoke = @'
from pathlib import Path
import runpy
from tempfile import mkdtemp
from types import SimpleNamespace

suite = runpy.run_path('tests/test_live_acceptance.py')
suite['local_server'].__wrapped__.__globals__['sys'] = SimpleNamespace(
    executable=str(Path('.venv/security-runtime/Scripts/python.exe').resolve()),
)
for name in ('test_documented_local_launch_and_restart', 'test_concurrent_reads_preserve_database'):
    temporary = Path(mkdtemp(prefix='runtime-smoke-', dir='.venv/security-artifacts'))
    suite[name](temporary)
    print(name + ': passed with runtime-only Uvicorn')
'@
.venv/security-verification/Scripts/python.exe -c $runtimeSmoke
```

Runtime-only concurrency: 200 requests, 10 workers, zero unexpected responses,
0.260 seconds, p95 33.0 ms, max 58.4 ms. The smoke helper and captured output
are also retained in `.venv/security-artifacts/`.

## Security regression design and verification corrections

`tests/test_security.py` exercises the application's actual static mount:

- Ten parameterized cases reject UNC, extended UNC, slash-prefixed, and
  backslash-prefixed paths before either resolver or `stat` can run, under both
  `follow_symlink` settings.
- Three cases cover mounted-path normalization and 404 handling. Backslash UNC
  requests never reach a resolver. A forward-slash request normalizes to a
  relative local path; its mocked resolver accepts only paths within the static
  directory, and mocked `stat` reports a missing file.

Filesystem resolvers are mocked before supplying hostile input, so even a
regression cannot invoke native Windows UNC resolution. DNS and Python socket
connection functions also raise on access. Tests use pure `ntpath` operations
to exercise Windows path syntax without contacting any host. This does not
constitute verification on another operating system.

Initial test development exposed harness issues: blocking socket connections
before constructing Windows' event loop blocked its loopback wakeup socket,
causing three failures/teardown errors and an unraisable-exception warning.
The loop is now initialized before installing the guards; connection attempts
during the actual test remain forbidden. Further initial failures corrected
the forward-slash normalization expectation and made the mock accept PathLike
directory values. The final run has neither these failures nor that warning.
No dependency or application security behavior was weakened to fix the tests.

The optional runtime smoke helper initially needed the repository on `sys.path`
and the contextmanager's unwrapped function globals. One failed helper attempt
left a server running; its own log identified PID 15468, which was stopped.
The corrected helper waits for its server processes through the existing live
test's `finally` block. Immediate temporary-directory deletion also encountered
a Windows SQLite handle; smoke artifacts are now retained under the ignored
artifact directory. Process-wide CIM inventory was unavailable (access denied).
These were local verification-helper corrections; application code and original
test files were not changed, and no existing server was stopped.

## Resolved application and test environment

The runtime environment contains the 16 rows marked Both; the development
environment contains all 25 rows, including pip.

| Distribution | Version | Environment |
|---|---|---|
| annotated-doc | 0.0.7 | Both |
| annotated-types | 0.8.0 | Both |
| anyio | 4.16.0 | Both |
| certifi | 2026.11.20 | Development |
| click | 8.5.1 | Both |
| colorama | 0.4.6 | Development |
| fastapi | 0.136.3 | Both |
| h11 | 0.16.0 | Both |
| httpcore | 1.0.9 | Development |
| httpx | 0.28.1 | Development |
| idna | 3.20 | Both |
| iniconfig | 2.3.1 | Development |
| Jinja2 | 3.1.6 | Both |
| MarkupSafe | 3.0.4 | Both |
| packaging | 26.4 | Development |
| pip | 26.2 | Both |
| pluggy | 1.7.0 | Development |
| pydantic | 2.14.4 | Both |
| pydantic-core | 2.50.5 | Both |
| Pygments | 2.21.0 | Development |
| pytest | 9.0.3 | Development |
| starlette | 1.3.1 | Both |
| typing-extensions | 4.16.0 | Both |
| typing-inspection | 0.4.5 | Both |
| uvicorn | 0.48.0 | Both |

Resolved audit-tools environment (28 distributions, separate from the app):

```text
boolean.py==5.0
CacheControl==0.15.0
certifi==2026.11.20
charset-normalizer==3.5.3
cyclonedx-python-lib==11.14.0
defusedxml==0.7.1
filelock==4.3.2
idna==3.20
license-expression==30.4.4
markdown-it-py==4.3.0
mdurl==0.1.2
msgpack==1.2.4
packageurl-python==0.17.6
packaging==26.4
pip==26.2
pip-api==0.0.35
pip-audit==2.10.1
pip-requirements-parser==32.0.1
platformdirs==4.14.9
py-serializable==2.2.0
Pygments==2.21.0
pyparsing==3.3.3
requests==2.34.2
rich==15.0.0
sortedcontainers==2.4.0
tomli==2.5.0
tomli-w==1.2.0
urllib3==2.8.0
```

## Warnings and remaining limitations

- Two dependency warnings remain visible and unsuppressed: Starlette's HTTPX
  fallback is deprecated in favor of HTTPX2, and its use of
  `anyio.abc.BlockingPortal` is deprecated in favor of
  `anyio.from_thread.BlockingPortal`. They did not fail the tests; an HTTPX2
  migration is outside this approved dependency set.
- Only CPython **3.14.6 on Windows 11** was available and tested. PATH discovery
  found Python314 only; `py --list-paths` returned `No installed Pythons found!`.
  The local Python installation directory contained Python314 only; registry
  checks found no additional registered interpreter. Python 3.11, 3.12, and
  3.13, Linux, and macOS were unavailable and are not verified.
- AC-10 remains open from the review: desktop/narrow-screen inspection, complete
  keyboard interaction, search submission/reset, overflow, and accessibility
  still need a supported browser session or human verification. No new browser
  or assistive-technology result is claimed in this dependency-only change.
- The live checks cover startup, termination, and restart; they do not verify
  graceful Windows signal handling or sustained production load.
- Audit results describe known advisories returned on the verification date,
  not a guarantee that packages have no undiscovered vulnerabilities. Transitive
  dependencies remain resolver-selected; their exact tested versions are
  recorded above, rather than introducing a new lockfile mechanism.
- The demo remains local-only, unauthenticated, read-only, and limited to
  fictional data. Review these uncommitted changes before committing them.
