"""Process-lifetime MEL test defaults. Import only stdlib until install()."""
import logging
import os
import socket
import sys
import tempfile
import threading
import urllib.request
import webbrowser
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

_lock = threading.Lock()
_violations = []
_pair = threading.local()
_endpoints = set()
_session = None
_initial_threads = set()
credentials = {}


class IsolationViolation(RuntimeError):
    pass


def deny(operation, exception=IsolationViolation):
    def blocked(*args, **kwargs):
        with _lock:
            _violations.append(operation)
        raise exception(operation)
    return blocked


def check():
    if set(threading.enumerate()) - _initial_threads:
        deny("unfinished background thread")()
    if _endpoints:
        deny("unclosed local service permission")()
    with _lock:
        if _violations:
            raise IsolationViolation("Unexpected operation(s): " + ", ".join(_violations))


@contextmanager
def local_service(listener):
    """Allow only a test-owned, already listening IPv4 loopback socket."""
    host, port = listener.getsockname()
    if host != "127.0.0.1" or not listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN):
        raise ValueError("Expected a loopback listener")
    endpoint = (host, port)
    _endpoints.add(endpoint)
    try:
        yield
    finally:
        _endpoints.remove(endpoint)


def _allowed(address):
    if not isinstance(address, tuple):
        return False
    listener = getattr(_pair, "listener", None)
    if listener and listener.getsockname()[:2] == address[:2]:
        return True
    return address[:2] in _endpoints


def _guard_connect(original):
    def connect(sock, address):
        if not _allowed(address):
            deny("network connection")()
        return original(sock, address)
    return connect


def _network():
    # Windows builds a socket pair using a private, ephemeral TCP listener.
    pair, listen = socket.socketpair, socket.socket.listen

    def remember_listener(sock, *args, **kwargs):
        result = listen(sock, *args, **kwargs)
        if hasattr(_pair, "listener") and sock.getsockname()[0] in ("127.0.0.1", "::1"):
            # Restricted Windows hosts can silently discard the local connection.
            sock.settimeout(5)
            _pair.listener = sock
        return result

    def socketpair(*args, **kwargs):
        _pair.listener = None
        try:
            return pair(*args, **kwargs)
        finally:
            del _pair.listener

    socket.socketpair = socketpair
    socket.socket.listen = remember_listener
    for name in ("connect", "connect_ex"):
        setattr(socket.socket, name, _guard_connect(getattr(socket.socket, name)))
    for name in ("sendto", "sendmsg"):
        if hasattr(socket.socket, name):
            setattr(socket.socket, name, deny("datagram"))
    resolve = socket.getaddrinfo

    def lookup(host, port, *args, **kwargs):
        if (host, port) not in _endpoints:
            deny("name resolution")()
        return resolve(host, port, *args, **kwargs)

    socket.getaddrinfo = lookup
    for name in ("gethostbyname", "gethostbyname_ex", "gethostbyaddr", "getnameinfo"):
        setattr(socket, name, deny("name resolution"))
    urllib.request.urlopen = deny("HTTP request", OSError)
    for name in ("open", "open_new", "open_new_tab"):
        setattr(webbrowser, name, deny("browser"))

    if sys.platform == "win32":
        # The Windows proactor calls Winsock directly for TCP and UDP.
        from asyncio.windows_events import IocpProactor

        original = IocpProactor.connect

        def connect(proactor, sock, address):
            if sock.type != socket.SOCK_STREAM or not _allowed(address):
                deny("async connection")()
            return original(proactor, sock, address)

        IocpProactor.connect = connect
        IocpProactor.sendto = deny("async datagram")


def install():
    global _session, root, directory
    if _session is not None:
        return
    integrations = {"media_essentials_library", "plexapi", "keyring", "textual"}
    if integrations.intersection(sys.modules):
        raise IsolationViolation("Integration imported before protection")
    _initial_threads.update(threading.enumerate())
    session = tempfile.TemporaryDirectory(prefix="mel-check-")
    # pytest resolves basetemp. Windows TEMP may use a short (8.3) user name.
    root = Path(session.name).resolve(strict=True)
    directory = root / "collection"
    for name in list(os.environ):
        if name.startswith(("PLEXAPI_", "TEXTUAL_")) or name.upper().endswith("_PROXY"):
            del os.environ[name]
    os.environ["NO_PROXY"] = "*"
    os.environ["NETRC"] = str(root / "empty.netrc")
    ini = root / "config.ini"
    ini.write_text("[header]\nidentifier = mel-verification\ndevice_name = synthetic\n")
    os.environ["PLEXAPI_CONFIG_PATH"] = str(ini)
    _network()

    fake = ModuleType("keyring")
    fake.get_password = lambda service, key: credentials.get((service, key))
    fake.set_password = lambda service, key, value: credentials.update({(service, key): value})
    fake.delete_password = lambda service, key: credentials.pop((service, key), None)
    barrier = ModuleType("keyring")
    for method in ("get_password", "set_password", "delete_password", "get_keyring"):
        setattr(barrier, method, deny("direct keyring access"))
    sys.modules["keyring"] = barrier

    with patch("uuid.getnode", return_value=1):
        import plexapi

    if (
        plexapi.CONFIG_PATH != str(ini)
        or plexapi.X_PLEX_IDENTIFIER != "mel-verification"
        or not isinstance(plexapi.loghandler, logging.NullHandler)
    ):
        raise IsolationViolation("Unsupported PlexAPI configuration or logging")
    from plexapi.myplex import MyPlexAccount
    from plexapi.server import PlexServer
    from textual.app import App

    MyPlexAccount.__init__ = deny("Plex account")
    PlexServer.__init__ = deny("Plex server")
    App.open_url = deny("browser")

    from media_essentials_library import paths

    paths.user_config_dir = lambda *args, **kwargs: str(directory)
    from media_essentials_library import config
    from media_essentials_library.services import secrets

    secrets._load_keyring = lambda: fake

    original = config.get_config_path

    def config_path(config_dir=None):
        if config_dir is not None:
            path = Path(config_dir)
            if not path.is_relative_to(root) or not path.resolve().is_relative_to(root):
                deny("external configuration")()
        return original(config_dir)

    config.get_config_path = config_path
    check()
    _session = session
