import io
import json
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from android_source_explorer.sync.androidx_sync import (
    download_artifact_sources,
    get_local_androidx_libraries,
    sync_androidx,
    update_androidx,
)
from android_source_explorer.sync.artifact_catalog import (
    get_all_androidx_groups,
    get_artifacts_in_group,
    get_latest_stable_version,
)
from android_source_explorer.sync.framework_sync import find_latest_tag


def _make_jar_bytes(entries: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, content in entries.items():
            zf.writestr(name, content)
    return buf.getvalue()


def test_get_latest_stable_version():
    assert get_latest_stable_version(["1.0.0-alpha01", "1.0.0", "1.2.0", "1.10.0", "2.0.0-rc01"]) == "1.10.0"
    assert get_latest_stable_version(["1.0.0-alpha01", "1.0.0-beta02"]) == "1.0.0-beta02"
    assert get_latest_stable_version([]) is None


def test_get_artifacts_in_group():
    ok_resp = MagicMock(
        status_code=200,
        text='<androidx.lifecycle><lifecycle-viewmodel versions="2.7.0,2.8.0,2.9.0-alpha01"/></androidx.lifecycle>',
    )
    with patch("httpx.get", return_value=ok_resp):
        artifacts = get_artifacts_in_group("androidx.lifecycle")
    assert artifacts == {"lifecycle-viewmodel": ["2.7.0", "2.8.0", "2.9.0-alpha01"]}

    err_resp = MagicMock(status_code=404, text="")
    with patch("httpx.get", return_value=err_resp):
        assert get_artifacts_in_group("androidx.missing") == {}


def test_get_all_androidx_groups():
    ok_resp = MagicMock(
        status_code=200,
        text="<metadata><androidx_navigation/><androidx_core/><com_google_android/></metadata>",
    )
    with patch("httpx.get", return_value=ok_resp):
        groups = get_all_androidx_groups()
    assert groups == ["androidx.core", "androidx.navigation"]


def test_sync_and_update_androidx(tmp_path: Path):
    jar_v1 = _make_jar_bytes({"androidx/lifecycle/Foo.kt": "package androidx.lifecycle\nclass Foo\n"})
    jar_v2 = _make_jar_bytes({"androidx/lifecycle/Foo.kt": "package androidx.lifecycle\nclass FooV2\n"})

    def fake_get_v1(url: str, **kwargs):
        resp = MagicMock(status_code=200)
        if "group-index.xml" in url:
            resp.text = '<androidx.lifecycle><lifecycle-common versions="2.8.0"/></androidx.lifecycle>'
        else:
            resp.content = jar_v1
        return resp

    with patch("httpx.get", side_effect=fake_get_v1):
        sync_androidx("lifecycle", tmp_path)

    artifact_root = tmp_path / "androidx.lifecycle.lifecycle-common"
    assert (artifact_root / "2.8.0" / "androidx" / "lifecycle" / "Foo.kt").exists()
    meta = json.loads((artifact_root / ".metadata.json").read_text(encoding="utf-8"))
    assert meta["group"] == "androidx.lifecycle"
    assert meta["artifact"] == "lifecycle-common"

    libs = get_local_androidx_libraries(tmp_path)
    assert len(libs) == 1
    assert libs[0]["versions"] == ["2.8.0"]

    def fake_get_v2(url: str, **kwargs):
        resp = MagicMock(status_code=200)
        if "group-index.xml" in url:
            resp.text = '<androidx.lifecycle><lifecycle-common versions="2.8.0,2.9.0"/></androidx.lifecycle>'
        else:
            resp.content = jar_v2
        return resp

    with patch("httpx.get", side_effect=fake_get_v2):
        updated = update_androidx(tmp_path, clean=True, target_androidx="lifecycle")

    assert updated == 1
    assert (artifact_root / "2.9.0" / "androidx" / "lifecycle" / "Foo.kt").exists()
    assert not (artifact_root / "2.8.0").exists()


def test_sync_androidx_none_is_noop(tmp_path: Path):
    with patch("httpx.get") as mock_get:
        sync_androidx("none", tmp_path)
    mock_get.assert_not_called()


def test_download_artifact_sources_skips_existing_and_writes_metadata(tmp_path: Path):
    existing_ver = tmp_path / "androidx.core.core-ktx" / "1.15.0"
    existing_ver.mkdir(parents=True)
    (existing_ver / "Dummy.kt").write_text("package androidx.core\n", encoding="utf-8")

    with patch("httpx.get") as mock_get:
        download_artifact_sources("androidx.core", "core-ktx", "1.15.0", tmp_path)

    mock_get.assert_not_called()
    assert (tmp_path / "androidx.core.core-ktx" / ".metadata.json").exists()


def test_find_latest_tag_parses_highest_revision():
    mock_result = MagicMock(
        stdout=(
            "abc123\trefs/tags/android-16.0.0_r1\n"
            "def456\trefs/tags/android-16.0.0_r12\n"
            "ghi789\trefs/tags/android-16.0.0_r4\n"
        )
    )
    with patch("subprocess.run", return_value=mock_result):
        assert find_latest_tag("36") == "android-16.0.0_r12"


def test_find_latest_tag_fallback_on_error():
    with patch("subprocess.run", side_effect=RuntimeError("network error")):
        assert find_latest_tag("36") == "android-16.0.0_r1"
