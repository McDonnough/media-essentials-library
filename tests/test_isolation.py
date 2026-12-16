import json

import pytest

from media_essentials_library import config, i18n, logging_config
from media_essentials_library.models.config import PlexServerConfig
from media_essentials_library.services import metadata, plex, secrets
from tools import isolation


def test_credentials_and_default_paths(tmp_path):
    assert isolation.root == isolation.root.resolve(strict=True)
    assert tmp_path.is_relative_to(isolation.root)
    assert config.get_config_path() == tmp_path / "mel" / "config.json"
    assert logging_config.get_log_path().parent == tmp_path / "mel"
    assert config.load_config() == PlexServerConfig()
    path = config.save_config(PlexServerConfig(language="de", token="one"))
    assert "token" not in json.loads(path.read_text())
    assert config.load_config().token == "one"
    config.save_config(PlexServerConfig(token="two"))
    assert secrets.load_plex_token() == "two"
    config.save_config(PlexServerConfig())
    assert not isolation.credentials
    assert not secrets.load_plex_token()


def test_legacy_fallback_on_storage_failure(monkeypatch):
    path = config.save_config(PlexServerConfig())
    path.write_text('{"token":"legacy"}')

    def unavailable(*args):
        raise OSError("synthetic")

    fake = secrets._load_keyring()
    monkeypatch.setattr(fake, "get_password", unavailable)
    monkeypatch.setattr(fake, "set_password", unavailable)
    assert config.load_config().token == "legacy"
    with pytest.raises(secrets.SecretStorageError):
        config.save_config(PlexServerConfig(token="synthetic"))
    assert config.load_config().token == "legacy"


@pytest.mark.parametrize("iteration", [1, 2])
def test_fresh_resources_even_after_mutation(iteration, monkeypatch, tmp_path):
    assert not config.get_config_path().exists()
    assert not isolation.credentials
    assert i18n.t("action.back") == "Back"
    assert plex.get_plex_server.cache_info().currsize == 0
    assert metadata.get_expected_episodes.cache_info().currsize == 0
    assert metadata._last_tvmaze_request_at == 0

    config.save_config(PlexServerConfig(token="synthetic"))
    locales = i18n.get_external_locales_dir()
    assert locales == tmp_path / "mel" / "locales"
    locales.mkdir()
    (locales / "en.json").write_text(
        '{"language_name":"Test","translations":{"action.back":"Override"}}'
    )
    assert i18n.t("action.back") == "Override"
    monkeypatch.setattr(plex, "PlexServer", lambda *args: object())
    assert plex.get_plex_server() is plex.get_plex_server()
    monkeypatch.setattr(metadata, "_fetch_expected_episodes", lambda title: [])
    assert metadata.get_expected_episodes("test") is metadata.get_expected_episodes("test")
    metadata._last_tvmaze_request_at = 10
