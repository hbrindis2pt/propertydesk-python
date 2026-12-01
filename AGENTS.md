# Agent instructions

Read `docs/specifications.md`, `docs/architecture.md`, and `docs/acceptance.md` before modifying code. The specification is the source of truth; do not silently expand scope.

- Python 3.11+, FastAPI, Jinja2, SQLite; no frontend build step.
- Keep the UI server-rendered, accessible, responsive, and read-only.
- Use parameterized SQL, enable foreign keys, and preserve template autoescaping.
- Never commit real customer data, credentials, or generated databases.
- Keep changes small, on a feature branch. Do not merge or deploy without approval in a real project.
- Implement and run acceptance tests. Report the commands, results, and any gaps.
- Do not add dependencies or alter requirements without documenting the decision.
