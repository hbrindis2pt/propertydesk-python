# Implementation review

Reviewed against the original specification commit `18d9399`, not a rewritten specification. Review conducted by the same assistant in a separate review pass, not an independent model or human reviewer.

| Criteria | Result | Evidence |
|---|---|---|
| AC-01 / FR-01 | Pass | Client IDs, links, names, companies, emails and per-owner counts checked. |
| AC-02 / FR-02 | Pass | Mixed-case name/email, blank query, literal %/_ and Unicode case-folding tested. |
| AC-03 / FR-03 | Pass | Contact fields checked for every client. |
| AC-04 / FR-04 | Pass | Exact owned property IDs and zero-property state checked. |
| AC-05 / FR-05 | Pass | All property IDs and owner links checked. |
| AC-06 / FR-06 | Pass | Name, type, address, status checked in both views. |
| AC-07 / FR-07 | Pass | Dashboard totals: 5 clients, 8 properties, 4 available, 4 occupied. |
| AC-08 / FR-08 | Pass | Missing/malformed/overflowing client IDs and unmatched search checked. |
| AC-09 / NFR-02 | Pass | SQL-like search, escaped HTML, FK rejection, HTTP POST rejection tested. |
| AC-10 / NFR-01 | Partial | Chromium rendered actual response HTML with inline CSS and JS disabled, 1360px and 390px viewports; initial Tab focus and search label/input checked. Live navigation and form submit were blocked by the browser environment. Full keyboard and accessibility audit not performed. |
| AC-11 / NFR-03,04 | Partial | Isolated fixture database and repeat initialization verified. Uvicorn startup/shutdown observed. Fresh dependency installation could not be tested (environment package installation restricted); used installed pinned versions. |

## Review finding and correction
Initial SQLite LIKE search only guaranteed case-insensitivity for ASCII. Replaced it with parameterized `instr(casefold(...), ?)` and added a Unicode regression test. The specification did not change.

## Verification
`python -m pytest -q`: 21 passed (Python 3.13.5). `git diff --check main..HEAD`: clean. No GitHub remote created or PR published. The feature branch remains unmerged for the user to review. No actual Codex CLI or separate reviewer agent was invoked; this is a prepared workflow demonstration.

## Remaining limitations
- No authentication or authorization, no production deployment, no real data.
- No external dependency audit, load test, full browser end-to-end test, or fresh environment install. Python 3.11+ is the target, not a verified version matrix.
- SQLite search is intentionally simple and scans the directory; no pagination for this small demo.

## Recommendation
Ready for local human acceptance testing. Do not merge until the reviewer checks the live browser and fresh installation, then approves the changes.

## Retest on 2026-12-01

This section supersedes the earlier verification and recommendation for the current checkout. Tested on Windows with Python 3.14.6, on the existing `feature/read-only-directory` branch. Application code and requirements were unchanged; two repeatable HTTP acceptance tests were added in `tests/test_live_acceptance.py`. No merge or deployment was performed.

### Results

| Check | Result | Evidence |
|---|---|---|
| AC-01 through AC-08 | Pass | All original directory, search, contact, ownership, inventory, dashboard, and error-state assertions passed. |
| AC-09 | Pass | Original injection, escaping, and foreign-key checks passed. Live HTTP additionally rejected POST, PUT, PATCH, and DELETE on all eight seeded application pages, before and after restart; database contents were unchanged. API documentation endpoints returned 404. |
| AC-10 | Blocked | Browser inventory reported that browser access was unavailable. Native Firefox access was attempted and retried after the user reported closing the tab. Both attempts were stopped by the computer-use tool: "browser URL policy enforcement is not yet supported for the current Windows browser." No new visual, keyboard, form-submission, overflow, or browser accessibility result is claimed. |
| AC-11 | Pass on Python 3.14.6 | Installed the unchanged development requirements into a newly created isolated environment. Tests used temporary databases. Real Uvicorn processes started against a fresh database, served HTML and local CSS, then stopped and restarted with identical contents and fixture counts. |
| Concurrent HTTP smoke test | Pass | 200 requests across 10 workers, covering dashboard, directory, search, details, inventory, CSS, and expected 404s; zero unexpected responses and unchanged database contents. Observed 0.241 seconds total, 830.1 requests/second, p95 30.9 ms, maximum 63.5 ms. These are local observations, not a production capacity target. |
| Dependency compatibility | Pass | `pip check`: no broken requirements. |
| Dependency security audit | Findings | `pip-audit` exited 1: 14 returned entries, representing 7 unique advisory IDs across 3 packages. See below. No packages were skipped. |
| Patch whitespace | Pass | `git diff --check` exited 0. |

The existing suite passed first: **21 passed**. With the new tests: **23 passed, 1 warning in 5.05 seconds**. The warning is a dependency deprecation: Starlette imports the deprecated `anyio.abc.BlockingPortal` alias. It did not fail the tests.

### Reproduction commands

Run from the repository root in PowerShell. The nested environment names preserve the pre-existing `.venv`; all generated environments, logs, and audit output remain under the ignored `.venv/` directory.

```powershell
python -m venv .venv/verification
.venv/verification/Scripts/python.exe -m pip install -r requirements-dev.txt
New-Item -ItemType Directory -Force -Path .venv/verification-artifacts
.venv/verification/Scripts/python.exe -m pytest -q -rP -p no:cacheprovider --basetemp=.venv/verification-artifacts/live-tests
.venv/verification/Scripts/python.exe -m pip check
git diff --check
```

`-p no:cacheprovider` avoids the inaccessible pre-existing `.pytest_cache`. `--basetemp` keeps test databases and server logs inside this workspace; pytest replaces this test-only directory on subsequent runs. Without the fresh environment, the global Python could not collect tests because FastAPI was absent. An initial test invocation also used a missing temporary parent directory; creating `verification-artifacts` resolved that setup error.

The launch tests use the documented `python -m uvicorn app.main:app --host 127.0.0.1` entry point, with OS-selected free ports and `PROPERTYDESK_DB` pointing to a temporary database. Port 8000 was already occupied, so the separate browser-check server used port 8765 and an ignored fictional database. The tests terminate and wait for their child processes; they do not verify graceful signal handling on Windows. No pre-existing server or database was modified.

### Dependency audit findings

Decision: installed **pip-audit 2.10.1** only into a separate disposable audit environment, so the application/test environment and project requirements remained unchanged. Audited all 25 installed distributions, including the virtual environment's bundled pip. The first audit attempt could not write its default user cache under sandbox permissions; the approved retry used a workspace-local cache and completed.

```powershell
python -m venv .venv/audit-tools
.venv/audit-tools/Scripts/python.exe -m pip install pip-audit
.venv/audit-tools/Scripts/python.exe -m pip_audit --path .venv/verification/Lib/site-packages --cache-dir .venv/verification-artifacts/audit-cache --format json --output .venv/verification-artifacts/dependency-audit.json
```

| Installed package | Unique advisory | Reported fixed version |
|---|---|---|
| pip 26.1.2 (environment tool) | [CVE-2026-13346](https://github.com/advisories/GHSA-qwm4-qh6w-59xr) | 26.2.0 |
| pytest 9.0.2 (development dependency) | [CVE-2025-71176](https://github.com/advisories/GHSA-6w46-j5rx-g56g) | 9.0.3 |
| Starlette 0.50.0 (runtime dependency) | [CVE-2026-48710](https://github.com/Kludex/starlette/security/advisories/GHSA-86qp-5c8j-p5mr) | 1.0.1 |
| Starlette 0.50.0 | [CVE-2026-48818](https://github.com/Kludex/starlette/security/advisories/GHSA-wqp7-x3pw-xc5r) | 1.1.0 |
| Starlette 0.50.0 | [CVE-2026-48817](https://github.com/Kludex/starlette/security/advisories/GHSA-x746-7m8f-x49c) | 1.1.0 |
| Starlette 0.50.0 | [CVE-2026-54283](https://github.com/Kludex/starlette/security/advisories/GHSA-82w8-qh3p-5jfq) | 1.3.1 |
| Starlette 0.50.0 | [CVE-2026-54282](https://github.com/Kludex/starlette/security/advisories/GHSA-jp82-jpqv-5vv3) | 1.3.0 |

The Windows StaticFiles advisory (CVE-2026-48818) is relevant to this project's Windows runtime and default static-file mount: affected requests can trigger outbound SMB authentication before rejection. No credential-disclosure payload was executed. The pytest advisory concerns UNIX temporary directories. A dependency audit identifies affected versions; it does not prove every advisory is exploitable through this application's routes.

The pinned FastAPI 0.128.2 requires Starlette below 0.51.0, so forcing only Starlette to the reported fixed versions would violate its dependency constraint. Remediation needs a reviewed compatible dependency update and a rerun of these tests. Requirements were preserved for this testing request.

### Remaining gaps

- AC-10 and browser end-to-end navigation/form submission remain blocked by the computer-use tool. Desktop and narrow-screen rendering, visible focus, keyboard table scrolling, search submit/reset, and absence of page-level horizontal overflow still need a supported browser session or human verification.
- A full accessibility audit, including assistive-technology testing, was not performed.
- Only Python 3.14.6 was available. Python 3.11, 3.12, and 3.13 and other operating systems were not verified in this run.
- The concurrency check is a small local smoke test, not a sustained load or stress test; the specification provides no performance acceptance threshold.

Functional HTTP acceptance checks passed. The browser acceptance gap and dependency audit findings remain unresolved; the earlier readiness recommendation should not be treated as full acceptance.
