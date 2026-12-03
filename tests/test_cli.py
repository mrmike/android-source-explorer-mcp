from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from android_source_explorer.cli import main as cli_main


def test_cli_help():
    runner = CliRunner()
    result = runner.invoke(cli_main, ["--help"])
    assert result.exit_code == 0
    assert "Android Source Explorer MCP Server CLI" in result.output


def test_cli_status_without_index(isolated_config: Path):
    runner = CliRunner()
    result = runner.invoke(cli_main, ["status"])
    assert result.exit_code == 0
    assert "Index not built yet" in result.output


def test_cli_index_and_status(populated_sources: dict[str, Path]):
    runner = CliRunner()

    index_res = runner.invoke(cli_main, ["index"])
    assert index_res.exit_code == 0
    assert "Index built successfully with 2 classes" in index_res.output

    status_res = runner.invoke(cli_main, ["status"])
    assert status_res.exit_code == 0
    assert "Index built with 2 classes" in status_res.output


def test_cli_list_androidx():
    runner = CliRunner()
    with patch(
        "android_source_explorer.sync.artifact_catalog.get_all_androidx_groups",
        return_value=["androidx.activity", "androidx.lifecycle"],
    ):
        result = runner.invoke(cli_main, ["list-androidx"])

    assert result.exit_code == 0
    assert "androidx.activity" in result.output
    assert "Total: 2 artifact groups found." in result.output


def test_cli_update_with_empty_cache(isolated_config: Path):
    runner = CliRunner()
    result = runner.invoke(cli_main, ["update"])
    assert result.exit_code == 0
    assert "No updates were applied" in result.output
