# Acceptance criteria (defined before implementation)

| ID | Given / when / then |
|---|---|
| AC-01 / FR-01 | Seeded database, GET /clients → 200, each client visible with correct property count and detail link. |
| AC-02 / FR-02 | Search by mixed-case name or email substring → only matches; blank query → all clients; percent and underscore are treated literally. |
| AC-03 / FR-03 | GET /clients/1 → 200, correct name/company/email/phone. |
| AC-04 / FR-04 | Client detail shows all and only owned properties; client with zero properties shows an empty state. |
| AC-05 / FR-05 | GET /properties → 200, all seeded properties and correct owner links. |
| AC-06 / FR-06 | Property detail fields appear in both lists. |
| AC-07 / FR-07 | GET / → 200, client and property totals and status counts equal database fixtures. |
| AC-08 / FR-08 | Unknown and malformed IDs → 404; search with no matches → helpful empty state and clear link. |
| AC-09 / NFR-02 | SQL-like search does not bypass filtering, HTML-like query and fixture values are escaped; foreign key rejects orphan property; POST rejected. |
| AC-10 / NFR-01 | Inspect UI on desktop and narrow screen, navigate by keyboard, verify form label and no horizontal overflow. |
| AC-11 / NFR-03,04 | Initialize fresh database twice without duplication; tests use temporary database; documented local launch works. |
