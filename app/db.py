import sqlite3
from contextlib import contextmanager
from pathlib import Path

CLIENTS = [
    (1, 'Elena Vargas', 'elena@example.test', '+52 555 010 0001', 'Vargas & Co.'),
    (2, 'Daniel Moreno', 'daniel@example.test', '+52 555 010 0002', 'Moreno Studio'),
    (3, 'Sofia Reyes', 'sofia@example.test', '+52 555 010 0003', 'Reyes Holdings'),
    (4, 'Mateo Cruz', 'mateo@example.test', '+52 555 010 0004', 'Independent'),
    (5, 'Lucia Torres', 'lucia@example.test', '+52 555 010 0005', 'Torres Capital'),
]
PROPERTIES = [
    (1, 1, 'Casa Olivo', '12 Avenida Demo, Mexico City', 'House', 'Occupied'),
    (2, 1, 'Loft Norte', '48 Calle Ejemplo, Mexico City', 'Apartment', 'Available'),
    (3, 2, 'Estudio Centro', '7 Paseo Ficticio, Mexico City', 'Office', 'Occupied'),
    (4, 3, 'Torre Aurora', '90 Avenida Demo, Mexico City', 'Apartment', 'Available'),
    (5, 3, 'Bodega Sur', '23 Calle Ejemplo, Puebla', 'Warehouse', 'Occupied'),
    (6, 3, 'Casa Cedro', '15 Paseo Ficticio, Puebla', 'House', 'Available'),
    (7, 5, 'Oficina Atlas', '31 Avenida Demo, Queretaro', 'Office', 'Occupied'),
    (8, 5, 'Suite Luna', '19 Calle Ejemplo, Queretaro', 'Apartment', 'Available'),
]
SCHEMA = '''
CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
    phone TEXT NOT NULL, company TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS properties (
    id INTEGER PRIMARY KEY, client_id INTEGER NOT NULL REFERENCES clients(id),
    name TEXT NOT NULL, address TEXT NOT NULL, type TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('Available','Occupied'))
);
CREATE INDEX IF NOT EXISTS idx_properties_client ON properties(client_id);
'''

@contextmanager
def connection(path: Path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    db.create_function('casefold', 1, str.casefold, deterministic=True)
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with connection(path) as db:
        db.executescript(SCHEMA)
        db.executemany('INSERT OR IGNORE INTO clients VALUES (?, ?, ?, ?, ?)', CLIENTS)
        db.executemany('INSERT OR IGNORE INTO properties VALUES (?, ?, ?, ?, ?, ?)', PROPERTIES)


def clients(path: Path, query: str):
    # instr implements literal substring matching, including % and _.
    with connection(path) as db:
        return db.execute("""SELECT c.*, COUNT(p.id) AS property_count FROM clients c
            LEFT JOIN properties p ON p.client_id = c.id
            WHERE instr(casefold(c.name), ?) > 0 OR instr(casefold(c.email), ?) > 0
            GROUP BY c.id ORDER BY c.name COLLATE NOCASE""", (query.casefold(), query.casefold())).fetchall()


def client_detail(path: Path, client_id: int):
    with connection(path) as db:
        client = db.execute('SELECT * FROM clients WHERE id = ?', (client_id,)).fetchone()
        properties = db.execute('SELECT * FROM properties WHERE client_id = ? ORDER BY name', (client_id,)).fetchall()
        return client, properties


def properties(path: Path):
    with connection(path) as db:
        return db.execute('''SELECT p.*, c.name AS owner FROM properties p
            JOIN clients c ON c.id = p.client_id ORDER BY p.name''').fetchall()


def stats(path: Path):
    with connection(path) as db:
        return dict(db.execute('''SELECT (SELECT COUNT(*) FROM clients) AS clients,
            COUNT(*) AS properties, COUNT(CASE WHEN status='Available' THEN 1 END) AS available,
            COUNT(CASE WHEN status='Occupied' THEN 1 END) AS occupied FROM properties''').fetchone())
