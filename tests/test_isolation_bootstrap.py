"""Fresh-process probes use only synthetic resources below the guards."""
import logging
import os
import subprocess
import sys
import threading
from pathlib import Path

import plexapi
import pytest

from tools import isolation

# Evaluated during collection, before any fixture can help.
assert Path(plexapi.CONFIG_PATH) == isolation.root / "config.ini"
assert plexapi.X_PLEX_IDENTIFIER == "mel-verification"


def probe(code, tmp_path):
    env = dict(os.environ, PLEXAPI_LOG_PATH=str(tmp_path / "decoy.log"),
               PLEXAPI_CONFIG_PATH=str(tmp_path / "decoy.ini"),
               TEXTUAL_LOG=str(tmp_path / "decoy.log"))
    result = subprocess.run(
        [sys.executable, "-I", "-c",
         "import sys; sys.path[:0] = ['.', 'src']; from tools import isolation as iso\n" + code],
        cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    assert not (tmp_path / "decoy.log").exists()


def test_premature_dependency(tmp_path):
    probe("""
sys.modules['plexapi'] = object()
try:
    iso.install()
except iso.IsolationViolation:
    pass
else:
    raise AssertionError
""", tmp_path)


def test_interception_before_import(tmp_path):
    probe("""
import socket, urllib.request, webbrowser, threading
def unreachable(*args, **kwargs):
    raise AssertionError('reached substitute')
socket.socket.connect = socket.socket.connect_ex = socket.socket.sendto = unreachable
socket.getaddrinfo = urllib.request.urlopen = webbrowser.open = unreachable
iso.install()
from media_essentials_library.services import updates, metadata
from textual.constants import LOG_FILE
assert LOG_FILE is None
def attempt(action):
    try:
        action()
    except (RuntimeError, OSError):
        pass
    else:
        raise AssertionError
with socket.socket() as s:
    attempt(lambda: s.connect(('192.0.2.1', 1)))
    attempt(lambda: s.connect_ex(('127.0.0.1', 1)))
    attempt(lambda: s.sendto(b'x', ('192.0.2.1', 1)))
attempt(lambda: socket.getaddrinfo('example.invalid', 1))
attempt(lambda: webbrowser.open('https://example.invalid'))
attempt(lambda: metadata.get_expected_episodes('synthetic'))
worker = threading.Thread(target=updates.fetch_latest_release)
worker.start()
worker.join()
try:
    iso.check()
except iso.IsolationViolation as error:
    assert str(error).count('HTTP request') == 2
    assert str(error).count('network connection') == 2
    assert all(word in str(error) for word in ('browser','datagram','resolution'))
else:
    raise AssertionError
""", tmp_path)


@pytest.mark.parametrize("address", [("127.0.0.1", 1), ("192.0.2.1", 1)])
def test_no_implicit_permission(address):
    assert not isolation._allowed(address)


def test_swallowed_request_fails_session(tmp_path):
    probe("""
import os, urllib.request
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
urllib.request.urlopen = lambda *a, **kw: None
iso.install()
import pytest, conftest
test = iso.root / 'test_probe.py'
test.write_text('''from media_essentials_library.services import updates
def test_caught():
    assert updates.fetch_latest_release() is None
''')
result = pytest.main(['-p', 'no:cacheprovider', '--noconftest', str(test)], plugins=[conftest])
assert result == pytest.ExitCode.TESTS_FAILED
assert iso._violations == ['HTTP request']
""", tmp_path)


def test_logging_in_child(tmp_path):
    before = (list(logging.root.handlers), sys.excepthook, threading.excepthook)
    probe("""
iso.install()
from media_essentials_library.logging_config import configure_logging, shutdown_logging
path = configure_logging()
assert path.parent == iso.directory and path.is_file()
shutdown_logging()
""", tmp_path)
    assert before == (logging.root.handlers, sys.excepthook, threading.excepthook)


def test_unfinished_thread(tmp_path):
    probe("""
import threading
iso.install()
release = threading.Event()
worker = threading.Thread(target=release.wait, args=(5,))
worker.start()
try:
    iso.check()
except iso.IsolationViolation as error:
    assert 'unfinished' in str(error)
else:
    raise AssertionError
finally:
    release.set()
    worker.join()
""", tmp_path)


def test_provider_and_resource_barriers(tmp_path):
    probe("""
import socket
socket.socket.connect = lambda *args: None
iso.install()
keyring = sys.modules['keyring']
assert not hasattr(keyring, '__file__')
from media_essentials_library import config
from media_essentials_library.services import plex
for action in (
    lambda: keyring.get_password('test', 'test'),
    lambda: config.get_config_path(iso.root.parent / 'decoy'),
    lambda: plex.MyPlexAccount(token='synthetic'),
    lambda: plex.PlexServer('https://example.invalid', 'synthetic'),
):
    try:
        action()
    except iso.IsolationViolation:
        pass
    else:
        raise AssertionError
assert iso._violations == ['direct keyring access', 'external configuration',
                           'Plex account', 'Plex server']
""", tmp_path)


def test_launcher_ignores_inherited_pytest_options(tmp_path):
    env = dict(os.environ, PYTEST_ADDOPTS="--noconftest --invalid-option",
               PYTEST_PLUGINS="nonexistent_mel_plugin", TEXTUAL_LOG=str(tmp_path / "log"))
    result = subprocess.run(
        [sys.executable, "-I", "tools/verify.py", "--collect-only", "tests/test_config.py"],
        cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, timeout=30,
    )
    assert result.returncode == 0
    assert b"test_save_config_keeps_token_out_of_config_file" in result.stdout
    assert not (tmp_path / "log").exists()
