# PropertyDesk

Small, read-only real-estate intranet demo. All records are fictional. Python 3.11+.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit http://127.0.0.1:8000. The local SQLite database is created and seeded on startup. Stop the server with Ctrl+C. For a fresh demo, stop the server and delete `data/propertydesk.sqlite3` (demo data only).

```bash
python -m pytest -q
```

The app is unauthenticated, read-only, and local-only by design; do not expose it publicly or enter real customer data.

## Project documents

- [Specifications](docs/specifications.md)
- [Architecture](docs/architecture.md)
- [Acceptance criteria](docs/acceptance.md)
- [Agent instructions](AGENTS.md)

## Workflow

The first commit contains only specifications. Feature implementation and tests live in subsequent commits; inspect the history with `git log --oneline --graph --all`. Compare the final code against the initial specification commit with `git diff 18d9399..HEAD`.
