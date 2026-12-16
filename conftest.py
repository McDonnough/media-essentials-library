"""Protect collection too, including the direct pytest invocation used by CI."""
import pytest

from tools import isolation

isolation.install()


def pytest_configure(config):
    config.option.basetemp = str(isolation.root / "pytest")


def pytest_collection_finish(session):
    isolation.check()


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session):
    try:
        isolation.check()
    except isolation.IsolationViolation as error:
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
        session.config.get_terminal_writer().line(str(error), red=True)
