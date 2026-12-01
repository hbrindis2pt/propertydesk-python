# Architecture

Server-rendered monolith: browser → FastAPI routes → SQLite query layer → Jinja2 HTML response. CSS served locally. No separate SPA, external API, or ORM.

## Data model

`clients`: id integer primary key, name, email, phone, company (required text).

`properties`: id integer primary key, client_id required foreign key to clients.id, name, address, type, status (Available or Occupied).

One client has zero or more properties; each property has exactly one owner. Enable SQLite foreign keys for every connection. Store a generated local database outside tracked source, and create deterministic sample data only during initialization. No application route writes data.

## Routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/clients` | Directory and `q` search |
| GET | `/clients/{id}` | Client details |
| GET | `/properties` | All properties |

Unknown client IDs return 404, including malformed IDs. Other application routes are read-only.

## ADR-001: framework
Initially considered Flask. The execution environment did not have Flask, and package installation failed. FastAPI, Jinja2 and Uvicorn were already installed. Choose FastAPI for a runnable and testable demo rather than ship unverified Flask code. Use normal HTML responses, not a separate JSON API. Disable automatic API documentation endpoints.
