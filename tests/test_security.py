"""Static-file security regressions; no SMB or other network access is allowed."""

import asyncio
import ntpath
import socket
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from starlette import staticfiles
from starlette.exceptions import HTTPException

from app.main import create_app


@pytest.fixture
def guarded_static_files(tmp_path, monkeypatch):
    app = create_app(tmp_path / 'unused.sqlite3')
    files = next(route.app for route in app.routes if route.path == '/static')
    # Pure Windows path operations make this regression runnable on every OS.
    # Replace this module's os reference, never the process-wide os.path object.
    # The mocked resolvers fail BEFORE Windows could authenticate to a UNC host.
    paths = SimpleNamespace(
        join=ntpath.join,
        normpath=ntpath.normpath,
        commonpath=ntpath.commonpath,
        realpath=Mock(side_effect=AssertionError('Filesystem resolution forbidden')),
        abspath=Mock(side_effect=AssertionError('Filesystem resolution forbidden')),
    )
    stat = Mock(side_effect=AssertionError('Filesystem access forbidden'))
    network = Mock(side_effect=AssertionError('Network access forbidden'))
    # Windows initializes the loop's wakeup socket using a loopback connection.
    # Initialize it before the guards; every connection during the test is blocked.
    with asyncio.Runner() as runner:
        runner.get_loop()
        with monkeypatch.context() as guards:
            guards.setattr(staticfiles, 'os', SimpleNamespace(path=paths, stat=stat))
            guards.setattr(socket, 'create_connection', network)
            guards.setattr(socket, 'getaddrinfo', network)
            guards.setattr(socket.socket, 'connect', network)
            guards.setattr(socket.socket, 'connect_ex', network)
            yield files, paths, stat, runner
            network.assert_not_called()


@pytest.mark.parametrize('follow_symlink', [False, True])
@pytest.mark.parametrize('path', [
    r'\\security-test.invalid\share\style.css',
    '//security-test.invalid/share/style.css',
    r'\\?\UNC\security-test.invalid\share\style.css',
    r'\rooted\style.css',
    '/rooted/style.css',
])
def test_absolute_static_paths_rejected_before_resolution(
    guarded_static_files, path, follow_symlink,
):
    """CVE-2026-48818: a 404 alone does not prove no SMB authentication occurred."""
    files, paths, stat, _ = guarded_static_files
    files.follow_symlink = follow_symlink
    assert files.lookup_path(path) == ('', None)
    paths.realpath.assert_not_called()
    paths.abspath.assert_not_called()
    stat.assert_not_called()


@pytest.mark.parametrize('route_path,relative', [
    (r'/static/\\security-test.invalid\share\style.css', False),
    ('/static///security-test.invalid/share/style.css', True),
    (r'/static/\\?\UNC\security-test.invalid\share\style.css', False),
])
def test_static_unc_requests_never_resolve_remote_paths(guarded_static_files, route_path, relative):
    """Exercise mounted-path normalization and response handling, without a socket."""
    files, paths, stat, runner = guarded_static_files
    scope = {'type': 'http', 'method': 'GET', 'path': route_path, 'root_path': '/static'}
    path = files.get_path(scope)
    assert ntpath.isabs(path) is not relative
    if relative:
        # Forward slashes normalize to a relative local path. Permit only mocked
        # local resolution, and simulate a missing file without touching disk.
        root = ntpath.normpath(str(files.directory))

        def resolve_local(value):
            value = str(value)
            assert not value.startswith(('\\\\', '//'))
            assert ntpath.commonpath([value, root]) == root
            return ntpath.normpath(value)

        paths.realpath.side_effect = resolve_local
        stat.side_effect = FileNotFoundError
    with pytest.raises(HTTPException) as rejected:
        runner.run(files.get_response(path, scope))
    assert rejected.value.status_code == 404
    paths.abspath.assert_not_called()
    if relative:
        assert paths.realpath.called
        stat.assert_called_once_with(ntpath.normpath(ntpath.join(str(files.directory), path)))
    else:
        paths.realpath.assert_not_called()
        stat.assert_not_called()
