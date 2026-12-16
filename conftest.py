"""Protect collection too, including the direct pytest invocation used by CI."""
import pytest

from tools import isolation

isolation.install()


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    config.option.basetemp = str(isolation.root / "pytest")


def pytest_collection_finish(session):
    isolation.check()


def _reset():
    from media_essentials_library.services import metadata, plex

    isolation.credentials.clear()
    plex.reset_plex_server()
    metadata.get_expected_episodes.cache_clear()
    metadata._last_tvmaze_request_at = 0.0


@pytest.fixture(autouse=True)
def isolated_resources(tmp_path):
    isolation.check()
    isolation.directory = tmp_path / "mel"
    _reset()
    yield
    # Never recycle state while a previous test still owns a worker.
    isolation.check()
    _reset()
    isolation.directory = isolation.root / "collection"


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session):
    try:
        isolation.check()
    except isolation.IsolationViolation as error:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
        session.config.get_terminal_writer().line(str(error), red=True)
