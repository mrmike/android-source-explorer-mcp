import pytest
from pathlib import Path

from android_source_explorer.config import config
from android_source_explorer.sync.index_builder import build_index

SAMPLE_JAVA = """package android.app;

public class Activity extends ContextThemeWrapper implements Window.Callback, KeyEvent.Callback {
    private boolean mResumed = false;

    /** Called when the activity is starting. */
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
    }

    public static class NonConfigurationInstances {
        public Object activity;

        public void clear() {
            activity = null;
        }
    }
}
"""

SAMPLE_KOTLIN = """package androidx.lifecycle

abstract class ViewModel {
    val cleared: Boolean = false

    protected open fun onCleared() {
        // cleanup
    }
}
"""


@pytest.fixture
def isolated_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Redirect global config.source_dir to a temporary directory for each test."""
    monkeypatch.setattr(config, "source_dir", tmp_path)
    monkeypatch.setattr(config, "android_home", None)
    monkeypatch.delenv("ANDROID_SOURCE_API_LEVEL", raising=False)
    monkeypatch.delenv("ANDROID_SOURCE_LSP", raising=False)
    return tmp_path


@pytest.fixture
def populated_sources(isolated_config: Path) -> dict[str, Path]:
    """Create sample Java and Kotlin source files and build the class index."""
    fw_file = isolated_config / "framework" / "android-36" / "core" / "java" / "android" / "app" / "Activity.java"
    fw_file.parent.mkdir(parents=True, exist_ok=True)
    fw_file.write_text(SAMPLE_JAVA, encoding="utf-8")

    kt_file = (
        isolated_config
        / "androidx"
        / "androidx.lifecycle.lifecycle-viewmodel"
        / "2.8.0"
        / "androidx"
        / "lifecycle"
        / "ViewModel.kt"
    )
    kt_file.parent.mkdir(parents=True, exist_ok=True)
    kt_file.write_text(SAMPLE_KOTLIN, encoding="utf-8")

    build_index(
        framework_dir=isolated_config / "framework" / "android-36",
        androidx_dir=isolated_config / "androidx",
        index_path=config.class_index_path,
    )

    return {
        "root": isolated_config,
        "java_file": fw_file,
        "kt_file": kt_file,
    }
