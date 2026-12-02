"""Acceptance checks against the documented Uvicorn entry point and real HTTP."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import time

import httpx

from app import db


ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def local_server(database):
    # Let the OS select a free loopback port rather than depend on port 8000.
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        port = listener.getsockname()[1]
    env = {**os.environ, 'PROPERTYDESK_DB': str(database)}
    with (database.parent / 'uvicorn.log').open('a', encoding='utf-8') as log:
        process = subprocess.Popen(
            [sys.executable, '-m', 'uvicorn', 'app.main:app',
             '--host', '127.0.0.1', '--port', str(port)],
            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            with httpx.Client(base_url=f'http://127.0.0.1:{port}',
                              trust_env=False, timeout=5) as client:
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    assert process.poll() is None, 'Uvicorn exited before readiness; see uvicorn.log'
                    try:
                        if client.get('/').status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.05)
                else:
                    raise AssertionError('Uvicorn did not become ready; see uvicorn.log')
                yield client
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)


def database_contents(path):
    with sqlite3.connect(path) as connection:
        return tuple(connection.iterdump())


def test_documented_local_launch_and_restart(tmp_path):
    """AC-09/11: fresh startup, real routes, no writes, and idempotent restart."""
    database = tmp_path / 'live.sqlite3'
    assert not database.exists()
    original = None
    for _ in range(2):
        with local_server(database) as client:
            assert db.stats(database) == {
                'clients': 5, 'properties': 8, 'available': 4, 'occupied': 4,
            }
            original = original or database_contents(database)
            for route in ['/', '/clients', '/properties',
                          *(f'/clients/{cid}' for cid, *_ in db.CLIENTS)]:
                response = client.get(route)
                assert response.status_code == 200
                assert response.headers['content-type'].startswith('text/html')
                assert '<script' not in response.text.lower()
                for method in ['POST', 'PUT', 'PATCH', 'DELETE']:
                    assert client.request(method, route).status_code == 405
            css = client.get('/static/style.css')
            assert css.status_code == 200
            assert css.headers['content-type'].startswith('text/css')
            for route in ['/clients/999', '/clients/abc', '/docs',
                          '/redoc', '/openapi.json']:
                assert client.get(route).status_code == 404
            assert database_contents(database) == original


def test_concurrent_reads_preserve_database(tmp_path):
    """Bounded local smoke test; no production throughput target is specified."""
    database = tmp_path / 'concurrent.sqlite3'
    paths = ['/', '/clients', '/clients?q=ELENA', '/clients/1',
             '/clients/4', '/properties', '/static/style.css',
             '/clients/abc', '/clients/999', '/clients?q=nobody'] * 20
    with local_server(database) as client:
        original = database_contents(database)

        def fetch(path):
            start = time.perf_counter()
            response = client.get(path)
            expected = 404 if path in ['/clients/abc', '/clients/999'] else 200
            assert response.status_code == expected, (path, response.status_code)
            return time.perf_counter() - start

        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=10) as workers:
            durations = sorted(workers.map(fetch, paths))
        elapsed = time.perf_counter() - start
        assert database_contents(database) == original
        print(f'HTTP smoke: {len(paths)} requests, 10 workers, '
              f'{elapsed:.3f}s elapsed, {len(paths) / elapsed:.1f} requests/s, '
              f'p95 {durations[int(len(durations) * .95) - 1] * 1000:.1f}ms, '
              f'max {durations[-1] * 1000:.1f}ms; zero unexpected responses')
