# Continuous integration

The workflow is [`.github/workflows/ci.yml`](../.github/workflows/ci.yml).
It validates the existing application without changing its specifications,
tests or dependency versions. It performs no deployment.

## Events and jobs

- `push`: every branch, including `main`; tags are excluded by the branch filter.
- `pull_request`: PRs whose base branch is `main`, including fork PRs under
  GitHub's normal approval policy. A branch push with an open PR can produce
  two runs; the PR run tests GitHub's merge ref.
- `workflow_dispatch`: manual execution. Once the workflow is on the default
  branch, open **Actions > CI > Run workflow** and select the desired branch.
  GitHub requires the workflow on the default branch before dispatch is enabled;
  see [GitHub's manual execution documentation](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

| Job | Environment | Checks |
|---|---|---|
| Tests (8 combinations) | `ubuntu-latest` and `windows-latest`, CPython 3.11, 3.12, 3.13, 3.14 | Fresh virtual environment, pip 26.2, `requirements-dev.txt`, `pip check`, full pytest discovery (currently 36 tests). |
| Dependency security audit | `ubuntu-latest`, CPython 3.14 | Separate runtime, development and audit-tool environments; compatibility checks and strict audits of both installed application inventories, including transitive dependencies and pip. |

Each job has a 15-minute timeout. Matrix `fail-fast: false` lets all eight
combinations finish even when one fails. There are no test exclusions, warning
filters, expected failures, vulnerability ignores or `continue-on-error` settings.
Explicit Bash shells use GitHub's `-e -o pipefail` behavior, so piping output to
`tee` preserves failures. Windows runners supply Git Bash. UTF-8 mode keeps
Python console encoding consistent between operating systems.

## Dependency installation and audit

GitHub-hosted jobs start on fresh runners. Tests additionally create `.venv/ci`
and add its platform-specific executable directory to `GITHUB_PATH` for later
steps. Nothing uses a pre-existing developer environment or dependency cache.
Every new environment upgrades pip to the existing documented version, 26.2,
before installing the unchanged requirements. `requirements-dev.txt` includes
`requirements.txt`, so each test job installs both runtime and test tools.

The audit job installs `requirements.txt` and `requirements-dev.txt` into distinct
virtual environments. It installs `pip-audit==2.10.1` only into a third environment,
following the [security remediation](security-remediation.md) decision. This is
CI tooling, not an added application or development requirement. It scans the
two target `site-packages` directories with `--strict`, avoiding contamination
of application inventories by audit-tool dependencies. Separate steps ensure
the development audit still runs if the runtime audit finds vulnerabilities.
Findings, collection errors and vulnerability-service failures fail the job.
The audit uses the default PyPI advisory service and does not auto-fix packages.
See [pip-audit 2.10.1 documentation](https://pypi.org/project/pip-audit/2.10.1/).

Direct requirements are pinned; transitives remain resolver-selected, as before.
Each job records its installed inventory. Audit results describe the Ubuntu
Python 3.14 resolutions at execution time, not all OS-specific resolutions or
undiscovered vulnerabilities. For example, pytest's Windows-only `colorama`
dependency is installed and compatibility-checked in Windows test jobs but is
not part of this Ubuntu audit inventory. Dependency updates and a broader audit
matrix require a separate reviewed change.

## Permissions and action pins

The workflow grants only `contents: read` to `GITHUB_TOKEN`; unspecified token
permissions are disabled. Checkout sets `persist-credentials: false`. No secrets,
production environments, write tokens, `pull_request_target`, external services
for the application, or deployment steps are configured. Artifact upload uses
GitHub's job-scoped artifact service without granting `actions: write`.

The actions are maintained by GitHub and pinned to full immutable commit SHAs.
The release pages and their commit links were verified when adding CI:

| Action | Release | Pinned commit |
|---|---|---|
| [actions/checkout](https://github.com/actions/checkout/releases/tag/v7.0.1) | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| [actions/setup-python](https://github.com/actions/setup-python/releases/tag/v7.1.0) | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| [actions/upload-artifact](https://github.com/actions/upload-artifact/releases/tag/v7.0.2) | v7.0.2 | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |

These actions use Node 24 on GitHub-hosted runners. Update SHAs and adjacent
version comments together after reviewing upstream release notes and verifying
the tag-to-commit mapping. Runner images and Python patch versions are allowed
to advance within the selected OS labels and Python minor versions.

## Logs and troubleshooting

Open the [CI runs](https://github.com/hbrindis2pt/propertydesk-python/actions/workflows/ci.yml)
and choose a job to inspect step output. A failed test job uploads
`test-failure-<os>-python-<version>` containing installation logs, `pip check`
output, the resolved inventory, pytest console output and JUnit XML when those
steps ran. Existing live tests write `uvicorn.log` under pytest's temporary
directory; those logs are also uploaded. Explicit paths exclude temporary
SQLite databases and virtual environments. An early setup failure may produce
no artifact, but GitHub still retains its step log.

The audit job always attempts to upload `dependency-audit`, including JSON
findings, inventories and console/install logs when available. Artifact retention
is 14 days, subject to repository policy. Cancellation or runner loss may prevent
upload. Pytest's cache and base temporary directory are placed under runner
temporary storage so they do not depend on a developer's `.pytest_cache`.

## Cross-platform review and local reproduction

All three existing test files were inspected before adding CI:

- Acceptance tests use pytest temporary paths, SQLite and HTTPX's in-process
  client. No fixed drive, shell or platform-specific executable is required.
- Live tests use `sys.executable`, `pathlib`, environment copies and OS-selected
  loopback ports, with a 20-second startup deadline and process cleanup. They
  need local sockets and subprocesses. The free-port selection has a small
  bind/launch race; slow runners or transient port collisions can fail visibly.
  `terminate()` differs across operating systems, so these checks do not establish
  graceful Windows signal handling.
- Security regressions deliberately use pure `ntpath` operations and replace
  only Starlette's module-local filesystem reference. Resolvers and network
  calls are mocked; an `asyncio.Runner` is initialized before socket guards to
  allow Windows event-loop initialization. These tests can run on Ubuntu while
  exercising Windows path syntax; they do not exercise native SMB access.

No definite cross-platform incompatibility was found by inspection. None of the
36 tests was changed or disabled. Execution on every matrix combination must
still be confirmed in GitHub Actions; local Windows verification alone cannot
establish Ubuntu or other Python-version compatibility. Existing dependency
deprecation warnings remain visible. Browser/keyboard/accessibility acceptance
(AC-10) is not covered by these automated tests and remains a manual gap.

To reproduce locally, choose a new environment and artifact directory (the
`--basetemp` directory below is disposable and replaced by pytest on reruns):

```powershell
python -m venv .venv/ci-local
.venv/ci-local/Scripts/python.exe -m pip install --upgrade pip==26.2
.venv/ci-local/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/ci-local/Scripts/python.exe -m pip check
.venv/ci-local/Scripts/python.exe -m pytest -q -rA --junitxml=.venv/ci-local-results.xml --basetemp=.venv/ci-local-tests -o cache_dir=.venv/ci-local-cache
```

On Ubuntu use `.venv/ci-local/bin/python` instead of the `Scripts/python.exe`
path. The audit job's commands show the two installed-inventory audits; on
Windows replace each `bin/python` with `Scripts/python.exe` and each
`lib/python3.14/site-packages` with `Lib/site-packages`.

## Initial local validation (2026-12-04)

Started from clean `main` at `17badc7`, matching the freshly fetched `github/main`.
`github` is the HTTPS GitHub remote; `origin` is the original local bundle.
The CI branch is `chore/github-actions`. No changes were made to application
code, tests, requirements, functional specifications or acceptance criteria.

| Command / check | Result |
|---|---|
| Fresh local development and runtime installs using the commands above and `requirements.txt` respectively | Passed on Windows, CPython 3.14.6. |
| `python -m pip check` in the development, runtime and audit-tool environments | Passed; no broken requirements. |
| Local pytest command above, using `.venv/ci-artifacts/` for output | 36 passed, 2 existing deprecation warnings in 5.69 seconds; no skips. |
| Separate `pip-audit==2.10.1 --path ... --strict` checks | Runtime: 16/16 distributions; development: 25/25; zero findings or skipped packages. Inventories matched `pip list`. |
| `actionlint -shellcheck= .github/workflows/ci.yml` (v1.7.12, downloaded archive checksum verified) | Passed; shellcheck integration was unavailable. |
| Git Bash `-n` for every workflow `run` block | All 7 blocks passed. |
| YAML checks for events, permissions, matrix and full SHA pins; `git diff --check` | Passed. |
| Diff against `main` for app, tests, dependencies and specification documents | Empty. |

Generated local environments, inventories, JUnit XML and logs are ignored under
`.venv/`. These local results do not establish hosted-runner success. Consult
the branch's GitHub Actions runs and PR checks for the actual matrix results.
Manual dispatch remains unverified until the workflow reaches the default
branch; merging is outside this change's authorization. Failure-only artifact
upload also needs a failed hosted job to verify it end to end.
