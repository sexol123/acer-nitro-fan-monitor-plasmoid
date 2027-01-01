#!/usr/bin/env python3
"""Build .deb packages for Acer Nitro Fan Monitor (plasmoid, ec-reader, dkms)."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PKG_ID = "com.sexol123.acernitrofanmonitor"
REPO_URL = "https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid"

EXCLUDED_DIRS = {"__pycache__"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".o", ".ko", ".mod", ".cmd"}
EXCLUDED_NAMES = {"Module.symvers", "modules.order"}


def ensure_dir(path: Path, mode: int = 0o755):
    """Create directory tree with explicit permissions (avoids strict dpkg-deb umask errors)."""
    for parent in reversed([path, *path.parents]):
        if not parent.exists():
            parent.mkdir(exist_ok=True)
            parent.chmod(mode)
    path.chmod(mode)


def copy_clean_tree(src: Path, dst: Path):
    """Copy package tree without caches or compiled artifacts."""
    ensure_dir(dst, 0o755)
    for item in sorted(src.rglob("*")):
        rel = item.relative_to(src)
        if any(part in EXCLUDED_DIRS or part.startswith(".") for part in rel.parts):
            continue
        if item.is_dir():
            ensure_dir(dst / rel, 0o755)
            continue
        if item.suffix in EXCLUDED_SUFFIXES or item.name in EXCLUDED_NAMES or item.name.endswith(".mod.c"):
            continue
        target = dst / rel
        ensure_dir(target.parent, 0o755)
        shutil.copy2(item, target)
        target.chmod(0o755 if os.access(item, os.X_OK) else 0o644)


def install_file(src: Path, dst: Path, mode: int):
    ensure_dir(dst.parent, 0o755)
    shutil.copy2(src, dst)
    dst.chmod(mode)


def write_script(path: Path, content: str, mode: int = 0o755):
    ensure_dir(path.parent, 0o755)
    path.write_text(content, encoding="utf-8")
    path.chmod(mode)


def installed_size_kib(root: Path) -> int:
    total = sum(
        p.stat().st_size
        for p in root.rglob("*")
        if p.is_file() and "DEBIAN" not in p.relative_to(root).parts
    )
    return max(1, (total + 1023) // 1024)


def build_deb(stage: Path, out_dir: Path, name: str, version: str, control_fields: list[str],
              conffiles: list[str] = None, scripts: dict[str, str] = None) -> Path:
    ensure_dir(stage, 0o755)
    debian = stage / "DEBIAN"
    ensure_dir(debian, 0o755)
    lines = [
        f"Package: {name}",
        f"Version: {version}",
        "Section: utils",
        "Priority: optional",
        "Architecture: all",
        "Maintainer: sexol123 <https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid>",
        f"Homepage: {REPO_URL}",
        f"Installed-Size: {installed_size_kib(stage)}",
        *control_fields,
    ]
    control = debian / "control"
    control.write_text("\n".join(lines) + "\n", encoding="utf-8")
    control.chmod(0o644)

    if conffiles:
        conffiles_path = debian / "conffiles"
        conffiles_path.write_text("\n".join(conffiles) + "\n", encoding="utf-8")
        conffiles_path.chmod(0o644)

    for script_name, body in (scripts or {}).items():
        write_script(debian / script_name, body, 0o755)

    out_path = out_dir / f"{name}_{version}_all.deb"
    subprocess.run(
        ["dpkg-deb", "--root-owner-group", "--build", str(stage), str(out_path)],
        check=True,
    )
    return out_path


def main():
    os.umask(0o022)
    parser = argparse.ArgumentParser(description="Build Acer Nitro Fan Monitor .deb packages.")
    parser.add_argument("--out-dir", default=str(ROOT / "dist"), help="Output directory for .deb files")
    args = parser.parse_args()

    meta = json.loads((ROOT / "package/metadata.json").read_text(encoding="utf-8"))
    version = meta["KPlugin"]["Version"]
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    built = []
    with tempfile.TemporaryDirectory(prefix="acer-nitro-deb-") as tmp:
        tmp_root = Path(tmp)

        # 1. Base Plasma 6 widget package
        base_stage = tmp_root / "base"
        plasmoid_dst = base_stage / "usr/share/plasma/plasmoids" / PKG_ID
        copy_clean_tree(ROOT / "package", plasmoid_dst)
        doc_dir = base_stage / "usr/share/doc/acer-nitro-fan-monitor"
        for doc in ("README.md", "README.ru.md", "CHANGELOG.md", "LICENSE"):
            install_file(ROOT / doc, doc_dir / doc, 0o644)

        built.append(build_deb(
            base_stage,
            out_dir,
            "acer-nitro-fan-monitor",
            version,
            [
                "Depends: python3",
                "Recommends: lm-sensors, acer-nitro-fan-monitor-ec-reader | acer-nitro-fan-monitor-dkms",
                "Description: KDE Plasma 6 fan speed and temperature monitor for Acer Nitro",
                " Displays CPU/GPU fan RPM, temperatures, and live history graphs.",
                " Install acer-nitro-fan-monitor-ec-reader (read-only EC RPM) or",
                " acer-nitro-fan-monitor-dkms (AN515-44 modes and manual fan control).",
            ],
            scripts={
                "postinst": f"""#!/bin/sh
set -e
if [ "$1" = configure ]; then
    echo "Acer Nitro Fan Monitor Plasmoid installed to /usr/share/plasma/plasmoids/{PKG_ID}."
    echo "If you previously installed a user-local copy via install.sh or kpackagetool6, remove it first:"
    echo "  kpackagetool6 -t Plasma/Applet -r {PKG_ID}"
fi
""",
            },
        ))

        # 2. Read-only EC reader provider
        reader_stage = tmp_root / "ec-reader"
        install_file(
            ROOT / "system/acer_nitro_ec_publisher.py",
            reader_stage / "usr/libexec/acer-nitro-fan-monitor/ec-publisher.py",
            0o755,
        )
        install_file(
            ROOT / "system/acer-nitro-ec-reader.service",
            reader_stage / "usr/lib/systemd/system/acer-nitro-ec-reader.service",
            0o644,
        )
        install_file(
            ROOT / "system/acer-nitro-ec-reader.modprobe",
            reader_stage / "etc/modprobe.d/acer-nitro-ec-reader.conf",
            0o644,
        )
        install_file(
            ROOT / "system/acer-nitro-ec-reader.modules",
            reader_stage / "etc/modules-load.d/acer-nitro-ec-reader.conf",
            0o644,
        )

        built.append(build_deb(
            reader_stage,
            out_dir,
            "acer-nitro-fan-monitor-ec-reader",
            version,
            [
                f"Depends: acer-nitro-fan-monitor (= {version}), python3, kmod",
                "Conflicts: acer-nitro-fan-monitor-dkms",
                "Replaces: acer-nitro-fan-monitor-dkms",
                "Description: Read-only Acer EC RPM publisher service for Acer Nitro Fan Monitor",
                " Publishes read-only CPU/GPU fan RPM from ec_sys (write_support=0) for",
                " Acer Nitro AN515-44 without building a kernel module.",
            ],
            conffiles=[
                "/etc/modprobe.d/acer-nitro-ec-reader.conf",
                "/etc/modules-load.d/acer-nitro-ec-reader.conf",
            ],
            scripts={
                "postinst": """#!/bin/sh
set -e
if [ "$1" = configure ]; then
    modprobe ec_sys write_support=0 >/dev/null 2>&1 || true
    if [ -d /run/systemd/system ]; then
        systemctl daemon-reload >/dev/null 2>&1 || true
        systemctl enable acer-nitro-ec-reader.service >/dev/null 2>&1 || true
        systemctl restart acer-nitro-ec-reader.service >/dev/null 2>&1 || \
            systemctl start acer-nitro-ec-reader.service >/dev/null 2>&1 || true
    fi
fi
""",
                "prerm": """#!/bin/sh
set -e
if [ "$1" = remove ] || [ "$1" = deconfigure ]; then
    if [ -d /run/systemd/system ]; then
        systemctl stop acer-nitro-ec-reader.service >/dev/null 2>&1 || true
        systemctl disable acer-nitro-ec-reader.service >/dev/null 2>&1 || true
    fi
fi
""",
                "postrm": """#!/bin/sh
set -e
if [ "$1" = remove ] || [ "$1" = purge ]; then
    rmdir /run/acer-nitro-fan-monitor 2>/dev/null || true
    if [ -d /run/systemd/system ]; then
        systemctl daemon-reload >/dev/null 2>&1 || true
    fi
fi
""",
            },
        ))

        # 3. Advanced DKMS hwmon driver + fan control service
        dkms_stage = tmp_root / "dkms"
        src_dst = dkms_stage / "usr/src/acer-nitro-ec-control-1.0.0"
        for filename in ("acer-nitro-ec-control.c", "Makefile", "dkms.conf"):
            install_file(ROOT / "advanced/driver" / filename, src_dst / filename, 0o644)
        install_file(
            ROOT / "advanced/fan_control_service.py",
            dkms_stage / "usr/libexec/acer-nitro-fan-monitor/fan_control_service.py",
            0o755,
        )
        install_file(
            ROOT / "advanced/fan_control_client.py",
            dkms_stage / "usr/libexec/acer-nitro-fan-monitor/fan_control_client.py",
            0o755,
        )
        install_file(
            ROOT / "advanced/acer-nitro-fan-control.service",
            dkms_stage / "usr/lib/systemd/system/acer-nitro-fan-control.service",
            0o644,
        )
        write_script(
            dkms_stage / "etc/modules-load.d/acer-nitro-ec-control.conf",
            "acer-nitro-ec-control\n",
            0o644,
        )

        built.append(build_deb(
            dkms_stage,
            out_dir,
            "acer-nitro-fan-monitor-dkms",
            version,
            [
                f"Depends: acer-nitro-fan-monitor (= {version}), dkms, python3",
                "Recommends: linux-headers-amd64 | linux-headers-generic | linux-headers, build-essential | clang",
                "Conflicts: acer-nitro-fan-monitor-ec-reader",
                "Replaces: acer-nitro-fan-monitor-ec-reader",
                "Description: AN515-44 DKMS hwmon driver and fan control service",
                " Builds the AN515-44-restricted acer-nitro-ec-control kernel module via DKMS",
                " and runs the bounded fan control service (Factory / Smart Autofan / Turbo / Manual).",
            ],
            conffiles=["/etc/modules-load.d/acer-nitro-ec-control.conf"],
            scripts={
                "postinst": """#!/bin/sh
set -e
if [ "$1" = configure ]; then
    getent group acer-nitro-control >/dev/null 2>&1 || groupadd --system acer-nitro-control
    if [ -n "${SUDO_USER:-}" ] && [ "${SUDO_USER}" != root ] && id "${SUDO_USER}" >/dev/null 2>&1; then
        usermod -aG acer-nitro-control "${SUDO_USER}" >/dev/null 2>&1 || true
    fi

    kver=$(uname -r)
    if command -v dkms >/dev/null 2>&1; then
        dkms remove -m acer-nitro-ec-control -v 1.0.0 --all >/dev/null 2>&1 || true
        dkms add -m acer-nitro-ec-control -v 1.0.0 >/dev/null 2>&1 || true
        if [ -e "/lib/modules/$kver/build/Makefile" ]; then
            llvm_arg=
            if [ -r /proc/version ] && grep -qi clang /proc/version && command -v clang >/dev/null 2>&1 && command -v ld.lld >/dev/null 2>&1; then
                llvm_arg=1
            fi
            if ! LLVM="$llvm_arg" dkms build -m acer-nitro-ec-control -v 1.0.0 -k "$kver" >/dev/null 2>&1; then
                if [ "$llvm_arg" = 1 ] && command -v gcc >/dev/null 2>&1; then
                    dkms remove -m acer-nitro-ec-control -v 1.0.0 --all >/dev/null 2>&1 || true
                    dkms add -m acer-nitro-ec-control -v 1.0.0 >/dev/null 2>&1 || true
                    LLVM= dkms build -m acer-nitro-ec-control -v 1.0.0 -k "$kver" >/dev/null 2>&1 || true
                fi
            fi
            dkms install -m acer-nitro-ec-control -v 1.0.0 -k "$kver" >/dev/null 2>&1 || true
        else
            echo "NOTE: Kernel headers for $kver not found; skipping DKMS build for now." >&2
        fi
    fi

    modprobe acer-nitro-ec-control >/dev/null 2>&1 || true
    if [ -d /run/systemd/system ]; then
        systemctl daemon-reload >/dev/null 2>&1 || true
        systemctl enable acer-nitro-fan-control.service >/dev/null 2>&1 || true
        systemctl restart acer-nitro-fan-control.service >/dev/null 2>&1 || \
            systemctl start acer-nitro-fan-control.service >/dev/null 2>&1 || true
    fi
    echo "Ensure your desktop user belongs to acer-nitro-control, then log out and back in once:"
    echo "  sudo usermod -aG acer-nitro-control \\$USER"
fi
""",
                "prerm": """#!/bin/sh
set -e
if [ "$1" = remove ] || [ "$1" = deconfigure ]; then
    if [ -d /run/systemd/system ]; then
        systemctl stop acer-nitro-fan-control.service >/dev/null 2>&1 || true
        systemctl disable acer-nitro-fan-control.service >/dev/null 2>&1 || true
    fi
    modprobe -r acer-nitro-ec-control >/dev/null 2>&1 || true
    if command -v dkms >/dev/null 2>&1; then
        dkms remove -m acer-nitro-ec-control -v 1.0.0 --all >/dev/null 2>&1 || true
    fi
fi
""",
                "postrm": """#!/bin/sh
set -e
if [ "$1" = remove ] || [ "$1" = purge ]; then
    rmdir /run/acer-nitro-fan-monitor 2>/dev/null || true
    if [ -d /run/systemd/system ]; then
        systemctl daemon-reload >/dev/null 2>&1 || true
    fi
fi
""",
            },
        ))

    for path in built:
        print(path)


if __name__ == "__main__":
    main()
