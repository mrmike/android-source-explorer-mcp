import json
from pathlib import Path

from android_source_explorer.sync.index_builder import build_index, guess_fqcn_from_path


def test_guess_fqcn_from_package_declaration(tmp_path: Path):
    java_file = tmp_path / "Sample.java"
    java_file.write_text("package com.example.demo;\npublic class Sample {}\n", encoding="utf-8")
    assert guess_fqcn_from_path(java_file) == "com.example.demo.Sample"

    kt_file = tmp_path / "Helper.kt"
    kt_file.write_text("package com.example.demo\nclass Helper\n", encoding="utf-8")
    assert guess_fqcn_from_path(kt_file) == "com.example.demo.Helper"


def test_guess_fqcn_from_path_heuristic(tmp_path: Path):
    file_path = tmp_path / "src" / "com" / "example" / "NoPackage.java"
    file_path.parent.mkdir(parents=True)
    file_path.write_text("public class NoPackage {}\n", encoding="utf-8")

    assert guess_fqcn_from_path(file_path) == "com.example.NoPackage"


def test_build_index_prioritizes_local_sdk(tmp_path: Path):
    local_sdk = tmp_path / "sdk" / "android" / "app"
    local_sdk.mkdir(parents=True)
    local_activity = local_sdk / "Activity.java"
    local_activity.write_text("package android.app;\npublic class Activity {}\n", encoding="utf-8")

    fw_cache = tmp_path / "framework" / "android" / "app"
    fw_cache.mkdir(parents=True)
    cached_activity = fw_cache / "Activity.java"
    cached_activity.write_text("package android.app;\npublic class Activity {}\n", encoding="utf-8")
    cached_service = fw_cache / "Service.java"
    cached_service.write_text("package android.app;\npublic class Service {}\n", encoding="utf-8")

    androidx = tmp_path / "androidx" / "androidx" / "core"
    androidx.mkdir(parents=True)
    core_kt = androidx / "Core.kt"
    core_kt.write_text("package androidx.core\nclass Core\n", encoding="utf-8")

    index_path = tmp_path / "index" / "class_index.json"
    index = build_index(
        framework_dir=tmp_path / "framework",
        androidx_dir=tmp_path / "androidx",
        index_path=index_path,
        local_sdk_path=tmp_path / "sdk",
    )

    assert index["android.app.Activity"] == str(local_activity)
    assert index["android.app.Service"] == str(cached_service)
    assert index["androidx.core.Core"] == str(core_kt)

    saved = json.loads(index_path.read_text(encoding="utf-8"))
    assert saved == index
