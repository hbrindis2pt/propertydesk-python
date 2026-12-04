# PropertyDesk

Small, read-only real-estate intranet demo. All records are fictional. Python 3.11+.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip==26.2
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit http://127.0.0.1:8000. The local SQLite database is created and seeded on startup. Stop the server with Ctrl+C. For a fresh demo, stop the server and delete `data/propertydesk.sqlite3` (demo data only).

```bash
python -m pytest -q
```

The app is unauthenticated, read-only, and local-only by design; do not expose it publicly or enter real customer data.

Upgrade pip inside each newly created environment before installing dependencies. For a runtime-only installation, use `requirements.txt`; `requirements-dev.txt` also installs the test tools. FastAPI and Starlette are pinned together for compatibility and the security fixes described in [Security remediation](docs/security-remediation.md).

## Project documents

- [Specifications](docs/specifications.md)
- [Architecture](docs/architecture.md)
- [Acceptance criteria](docs/acceptance.md)
- [Security remediation](docs/security-remediation.md)
- [Continuous integration](docs/ci.md)
- [Agent instructions](AGENTS.md)

## Continuous integration

[GitHub Actions CI](https://github.com/hbrindis2pt/propertydesk-python/actions/workflows/ci.yml)
runs on every branch push and pull requests targeting `main`. It runs all 36
automated tests and `pip check` on Python 3.11, 3.12, 3.13 and 3.14 on Ubuntu
and Windows, plus a separate runtime/development dependency security audit.
Failed test jobs retain diagnostics for 14 days; audit reports are retained
on every run. CI does not deploy the application or use production credentials.

Manual execution is configured with `workflow_dispatch`; GitHub enables it
once the workflow exists on the default branch. See [CI configuration](docs/ci.md)
for environment isolation, action pins, logs, local commands and compatibility
limitations.

## Workflow

The first commit contains only specifications. Feature implementation and tests live in subsequent commits; inspect the history with `git log --oneline --graph --all`. Compare the final code against the initial specification commit with `git diff 18d9399..HEAD`.
