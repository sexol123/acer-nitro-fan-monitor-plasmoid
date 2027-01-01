#!/usr/bin/env python3
"""Verify release consistency: versions, .plasmoid contents, links, scripts, and tests."""

import json
import os
from pathlib import Path
import py_compile
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPO_URL = "https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid"


def fail(errors):
    for err in errors:
        print(f"FAIL: {err}", file=sys.stderr)
    raise SystemExit(1)


def check_versions_and_plasmoid(errors):
    meta_path = ROOT / "package/metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    version = meta["KPlugin"]["Version"]

    expected_archive = f"acer-nitro-fan-monitor-{version}.plasmoid"
    checks = [
        ("package/contents/ui/ConfigGeneral.qml", f'text: "{version}"'),
        ("install.sh", expected_archive),
        ("README.md", expected_archive),
        ("README.ru.md", expected_archive),
        ("packaging/rpm/acer-nitro-fan-monitor.spec", f"Version:        {version}"),
        ("packaging/arch/PKGBUILD", f"pkgver={version}"),
    ]
    for rel, needle in checks:
        text = (ROOT / rel).read_text(encoding="utf-8")
        if needle not in text:
            errors.append(f"{rel} is missing expected version marker: {needle}")

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    first_release = re.search(r"^## \[([^\]]+)\]", changelog, re.M)
    if not first_release or first_release.group(1) != version:
        found = first_release.group(1) if first_release else "none"
        errors.append(f"CHANGELOG.md top release is '{found}', expected '{version}'")

    # Ensure only the current version .plasmoid exists at repo root.
    plasmoids = sorted(p.name for p in ROOT.glob("*.plasmoid"))
    if plasmoids != [expected_archive]:
        errors.append(f"Expected only [{expected_archive}] at repo root, found {plasmoids}")

    archive_path = ROOT / expected_archive
    if archive_path.is_file():
        expected_files = {}
        for path in sorted((ROOT / "package").rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                expected_files[path.relative_to(ROOT).as_posix()] = path.read_bytes()
        with ZipFile(archive_path) as zf:
            bad = zf.testzip()
            if bad:
                errors.append(f"{expected_archive} corrupted at {bad}")
            actual_files = {name: zf.read(name) for name in zf.namelist()}
        if actual_files != expected_files:
            missing = sorted(set(expected_files) - set(actual_files))
            extra = sorted(set(actual_files) - set(expected_files))
            changed = sorted(k for k in set(expected_files) & set(actual_files)
                             if expected_files[k] != actual_files[k])
            errors.append(
                f"{expected_archive} is out of sync with package/ "
                f"(missing={missing}, extra={extra}, changed={changed}); "
                "run: python3 tools/build_plasmoid.py"
            )


def check_links_and_branches(errors):
    main_qml = (ROOT / "package/contents/ui/main.qml").read_text(encoding="utf-8")
    for rel in ("README.md", "README.ru.md", "package/contents/ui/main.qml"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        if "--branch acer-nitro" in text:
            errors.append(f"{rel} still references --branch acer-nitro (expected --branch main)")
        if "--branch main" not in text:
            errors.append(f"{rel} is missing --branch main")

    if "&& cd acer-nitro-fan-monitor-plasmoid && ./install.sh" not in main_qml:
        errors.append("main.qml installShellCommand must use relative cd acer-nitro-fan-monitor-plasmoid")
    if "$HOME/fan-monitor-plasmoid" in main_qml:
        errors.append("main.qml still references stale $HOME/fan-monitor-plasmoid path")

    for rel in ("system/acer-nitro-ec-reader.service", "advanced/acer-nitro-fan-control.service"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        if f"Documentation={REPO_URL}" not in text:
            errors.append(f"{rel} is missing Documentation={REPO_URL}")

    # Verify local file links in README.md and README.ru.md.
    link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
    for rel in ("README.md", "README.ru.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        for target in link_re.findall(text):
            if target.startswith(("http://", "https://", "#")):
                continue
            clean = target.split("#", 1)[0]
            if clean and not (ROOT / clean).exists():
                errors.append(f"{rel} has broken local link: {target}")


def check_xml_and_scripts(errors):
    try:
        ET.parse(ROOT / "package/contents/config/main.xml")
    except ET.ParseError as exc:
        errors.append(f"Invalid XML in package/contents/config/main.xml: {exc}")

    sh_files = [
        "install.sh",
        "update.sh",
        "restart-plasma.sh",
        "tools/init-helpers.sh",
        "system/install-readonly-ec-reader.sh",
        "system/remove-readonly-ec-reader.sh",
        "advanced/install-control-service.sh",
        "advanced/install-hwmon-control-driver.sh",
        "advanced/remove-hwmon-control-driver.sh",
    ]
    for rel in sh_files:
        path = ROOT / rel
        if not path.is_file():
            errors.append(f"Missing shell script: {rel}")
            continue
        if rel != "tools/init-helpers.sh" and not os.access(path, os.X_OK):
            errors.append(f"Script is not executable (+x): {rel}")
        shell = "bash" if rel == "restart-plasma.sh" else "sh"
        res = subprocess.run([shell, "-n", str(path)], capture_output=True, text=True)
        if res.returncode != 0:
            errors.append(f"{shell} -n failed for {rel}: {res.stderr.strip()}")

    py_files = [
        "tools/build_plasmoid.py",
        "tools/check_release.py",
        "packaging/deb/build_deb.py",
        "package/contents/code/sensor_backends.py",
        "package/contents/code/sensor_manager.py",
        "system/acer_nitro_ec_publisher.py",
        "advanced/fan_control_service.py",
        "advanced/fan_control_client.py",
        "tests/test_regressions.py",
    ]
    for rel in py_files:
        try:
            py_compile.compile(str(ROOT / rel), doraise=True)
        except py_compile.PyCompileError as exc:
            errors.append(f"Python syntax error in {rel}: {exc}")


def check_tests_and_qmllint(errors):
    res = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        errors.append(f"Unit tests failed:\n{res.stdout}\n{res.stderr}")

    qmllint = shutil.which("qmllint") or ("/usr/lib/qt6/bin/qmllint" if Path("/usr/lib/qt6/bin/qmllint").is_file() else None)
    if qmllint:
        qml_files = sorted(str(p) for p in (ROOT / "package/contents/ui").glob("*.qml"))
        res = subprocess.run([qmllint, "--unqualified", "disable", *qml_files], cwd=ROOT, capture_output=True, text=True)
        if res.returncode != 0:
            errors.append(f"qmllint failed:\n{res.stdout}\n{res.stderr}")
    else:
        print("NOTE: qmllint not installed; skipped QML lint.")


def main():
    errors = []
    check_versions_and_plasmoid(errors)
    check_links_and_branches(errors)
    check_xml_and_scripts(errors)
    check_tests_and_qmllint(errors)
    if errors:
        fail(errors)
    print("OK: all release consistency, link, script, .plasmoid, and test checks passed.")


if __name__ == "__main__":
    main()
