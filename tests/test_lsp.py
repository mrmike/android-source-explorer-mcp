import asyncio
import io
import tarfile
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from android_source_explorer.lsp.lsp_client import LSPClient
from android_source_explorer.lsp.lsp_installer import install_jdt_ls, install_kotlin_ls
from android_source_explorer.lsp.lsp_manager import LSPManager


def test_lsp_client_initial_state(tmp_path: Path):
    client = LSPClient(["echo"], tmp_path.as_uri())
    assert client.command == ["echo"]
    assert client.id_counter == 0
    assert client.process is None


def test_lsp_manager_unsupported_extension_returns_none(tmp_path: Path):
    manager = LSPManager()
    result = asyncio.run(manager.get_client_for_file(tmp_path / "notes.txt"))
    assert result is None


def test_lsp_manager_missing_binaries_raise(isolated_config: Path):
    manager = LSPManager()
    with pytest.raises(RuntimeError, match="Could not find Eclipse JDT LS"):
        asyncio.run(manager.get_client_for_file(isolated_config / "Main.java"))

    with pytest.raises(RuntimeError, match="Kotlin Language Server binary not found"):
        asyncio.run(manager.get_client_for_file(isolated_config / "Main.kt"))


def test_install_kotlin_ls_extracts_and_skips_when_present(tmp_path: Path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("server/bin/kotlin-language-server", "#!/bin/sh\necho ok\n")

    mock_resp = MagicMock(status_code=200, content=buf.getvalue())
    target = tmp_path / "kotlin"

    with patch("httpx.get", return_value=mock_resp) as mock_get:
        install_kotlin_ls(target)
        assert mock_get.call_count == 1
        assert (target / "server" / "bin" / "kotlin-language-server").exists()

        # Second call should skip download
        install_kotlin_ls(target)
        assert mock_get.call_count == 1


def test_install_jdt_ls_extracts_and_skips_when_present(tmp_path: Path):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        data = b"dummy"
        info = tarfile.TarInfo(name="plugins/org.eclipse.equinox.launcher_1.0.jar")
        info.size = len(data)
        tf.addfile(info, io.BytesIO(data))

    mock_resp = MagicMock(status_code=200, content=buf.getvalue())
    target = tmp_path / "java"

    with patch("httpx.get", return_value=mock_resp) as mock_get:
        install_jdt_ls(target)
        assert mock_get.call_count == 1
        assert (target / "plugins" / "org.eclipse.equinox.launcher_1.0.jar").exists()

        # Second call should skip download
        install_jdt_ls(target)
        assert mock_get.call_count == 1
