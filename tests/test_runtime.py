"""Exercise the real Windows event loop without contacting external services."""
import asyncio
import socket

from textual.app import App

from media_essentials_library import app
from media_essentials_library.screens.start import StartScreen
from tools import isolation


def test_socketpair():
    reader, writer = socket.socketpair()
    with reader, writer:
        reader.settimeout(2)
        writer.sendall(b"x")
        assert reader.recv(1) == b"x"


def test_asyncio():
    async def run():
        assert await asyncio.to_thread(str, 42) == "42"

    asyncio.run(run())


def test_local_listener():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(2)
        address = listener.getsockname()
        assert not isolation._allowed(address)
        with isolation.local_service(listener):
            assert not isolation._allowed(("127.0.0.1", address[1] - 1))
            with socket.create_connection(address, timeout=2) as client:
                server, _ = listener.accept()
                with server:
                    assert server.getpeername() == client.getsockname()
        assert not isolation._allowed(address)


def test_headless():
    async def run():
        async with App().run_test() as pilot:
            await pilot.pause()

    asyncio.run(run())


def test_mel_startup(monkeypatch):
    calls = []
    monkeypatch.setattr(app, "check_for_update", lambda: calls.append("checked"))

    async def run():
        application = app.MediaEssentialsLibraryApp()
        async with application.run_test(size=(120, 40)):
            await application.workers.wait_for_complete()
            assert isinstance(application.screen, StartScreen)
            assert application.screen.language == "en"

    asyncio.run(run())
    assert calls == ["checked"]
