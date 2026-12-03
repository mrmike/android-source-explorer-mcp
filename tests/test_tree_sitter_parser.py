from pathlib import Path
import pytest

from android_source_explorer.parser.tree_sitter_parser import (
    extract_class_hierarchy,
    extract_class_members,
    extract_method,
    parse_file,
)


def test_parse_and_extract_java_method(populated_sources: dict[str, Path]):
    tree, src, lang = parse_file(populated_sources["java_file"])
    method = extract_method(tree, src, lang, "onCreate", class_filter="android.app.Activity")

    assert method is not None
    assert "Called when the activity is starting." in method
    assert "@Override" in method
    assert "protected void onCreate(Bundle savedInstanceState)" in method


def test_extract_java_nested_class_method(populated_sources: dict[str, Path]):
    tree, src, lang = parse_file(populated_sources["java_file"])
    method = extract_method(
        tree,
        src,
        lang,
        "clear",
        class_filter="android.app.Activity.NonConfigurationInstances",
    )

    assert method is not None
    assert "public void clear()" in method


def test_extract_java_missing_method_returns_none(populated_sources: dict[str, Path]):
    tree, src, lang = parse_file(populated_sources["java_file"])
    assert extract_method(tree, src, lang, "doesNotExist", class_filter="android.app.Activity") is None


def test_extract_java_members_and_hierarchy(populated_sources: dict[str, Path]):
    tree, src, lang = parse_file(populated_sources["java_file"])

    members = extract_class_members(tree, src, lang, class_filter="android.app.Activity")
    assert any("mResumed" in m for m in members)
    assert any("onCreate" in m for m in members)

    hierarchy = extract_class_hierarchy(tree, src, lang, class_name="android.app.Activity")
    assert hierarchy["superclass"] == "ContextThemeWrapper"
    assert hierarchy["interfaces"] == ["Window.Callback", "KeyEvent.Callback"]


def test_parse_and_extract_kotlin(populated_sources: dict[str, Path]):
    tree, src, lang = parse_file(populated_sources["kt_file"])

    method = extract_method(tree, src, lang, "onCleared", class_filter="androidx.lifecycle.ViewModel")
    assert method is not None
    assert "protected open fun onCleared()" in method

    members = extract_class_members(tree, src, lang, class_filter="androidx.lifecycle.ViewModel")
    assert any("cleared" in m for m in members)
    assert any("onCleared" in m for m in members)


def test_parse_unsupported_extension_raises(tmp_path: Path):
    txt_file = tmp_path / "notes.txt"
    txt_file.write_text("hello", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported file extension"):
        parse_file(txt_file)
