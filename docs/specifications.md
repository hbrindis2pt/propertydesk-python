# PropertyDesk — specification v1.0

## Goal
Provide a staff-facing, read-only web directory of fictional real-estate clients and their properties. The demo is local-only and in English.

## Requirements

| ID | Requirement |
|---|---|
| FR-01 | List all clients with name, company, email and property count; each name links to its detail. |
| FR-02 | Search clients by case-insensitive literal substring of name or email. Blank search shows all clients. |
| FR-03 | Show selected client's name, company, email and phone. |
| FR-04 | Show all and only the properties of the selected client, including a useful empty state. |
| FR-05 | Show a consolidated list of all properties with links to their owners. |
| FR-06 | Show each property's name, type, address and status on property lists. |
| FR-07 | Dashboard displays client count, total properties, available properties, occupied properties and navigation. |
| FR-08 | Unknown or malformed client IDs return an HTTP 404 page; unmatched searches show an empty state with a reset link. |

## Nonfunctional requirements

- NFR-01: responsive HTML, keyboard-operable links and search; no required client-side JavaScript.
- NFR-02: use parameterized SQL, HTML escaping, foreign keys; no data mutation through HTTP.
- NFR-03: deterministic fictional fixtures, isolated test database, reproducible installation instructions.
- NFR-04: bind to localhost by default in documented run command; no external assets or network calls at runtime.

## Out of scope
Login, permissions, CRUD, uploads, real personal data, production deployment, API endpoints, financial information and geolocation. This is not suitable for production or public exposure without additional controls.
