from pathlib import Path
import pytest

from android_source_explorer.config import Config, DEFAULT_FALLBACK_API, config, setup_directories


def test_api_level_fallback_and_detection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("ANDROID_SOURCE_API_LEVEL", raising=False)
    cfg = Config(source_dir=tmp_path, android_home=None)

    assert cfg.api_level == DEFAULT_FALLBACK_API

    (cfg.framework_dir / "android-34").mkdir(parents=True)
    (cfg.framework_dir / "android-35").mkdir(parents=True)
    assert cfg.api_level == "35"

    monkeypatch.setenv("ANDROID_SOURCE_API_LEVEL", "33")
    assert cfg.api_level == "33"


def test_lsp_enabled_flag(monkeypatch: pytest.MonkeyPatch):
    cfg = Config()
    monkeypatch.delenv("ANDROID_SOURCE_LSP", raising=False)
    assert cfg.lsp_enabled is False

    monkeypatch.setenv("ANDROID_SOURCE_LSP", "true")
    assert cfg.lsp_enabled is True

    monkeypatch.setenv("ANDROID_SOURCE_LSP", "TRUE")
    assert cfg.lsp_enabled is True

    monkeypatch.setenv("ANDROID_SOURCE_LSP", "false")
    assert cfg.lsp_enabled is False


def test_get_local_sdk_sources(tmp_path: Path):
    sdk_sources = tmp_path / "sources" / "android-36"
    sdk_sources.mkdir(parents=True)
    cfg = Config(source_dir=tmp_path, android_home=tmp_path)

    assert cfg.get_local_sdk_sources("36") == sdk_sources
    assert cfg.get_local_sdk_sources("35") is None


def test_setup_directories(isolated_config: Path):
    setup_directories()
    assert config.framework_dir.is_dir()
    assert config.androidx_dir.is_dir()
    assert config.index_dir.is_dir()
    assert config.lsp_dir.is_dir()
