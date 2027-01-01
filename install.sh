#!/bin/sh
set -eu

script_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
archive=$script_dir/acer-nitro-fan-monitor-2.6.4.plasmoid
provider=${1:-}

if [ "$(id -u)" -eq 0 ]; then
    echo "Run this script as your desktop user, without sudo." >&2
    exit 1
fi

if [ -z "$provider" ]; then
    printf '%s\n' \
        "Choose an action for Acer Nitro Fan Monitor:" \
        "  1) Install with Read-only EC reader service (no kernel module build)" \
        "  2) Install with Advanced hwmon fan controls and temperature (DKMS)" \
        "  3) Uninstall widget, services, and driver" \
        "  4) Update from GitHub (pull latest and refresh installed provider & widget)"
    printf 'Selection [1/2/3/4]: '
    IFS= read -r choice || choice=""
    case "$choice" in
        1) provider=service ;;
        2) provider=advanced-driver ;;
        3) provider=uninstall ;;
        4) provider=update ;;
        *) echo "Choose 1, 2, 3, or 4." >&2; exit 2 ;;
    esac
else
    case "$provider" in
        --service) provider=service ;;
        --advanced-driver) provider=advanced-driver ;;
        --widget-only) provider=widget-only ;;
        --update) provider=update ;;
        --uninstall|--remove) provider=uninstall ;;
        *) echo "Usage: $0 [--service|--advanced-driver|--widget-only|--update|--uninstall]" >&2; exit 2 ;;
    esac
fi

if [ "$provider" = update ]; then
    if [ -d "$script_dir/.git" ]; then
        if ! command -v git >/dev/null 2>&1; then
            echo "Missing git; cannot pull updates automatically." >&2
            exit 1
        fi
        if ! git -C "$script_dir" diff --quiet || ! git -C "$script_dir" diff --cached --quiet; then
            echo "Local tracked changes detected in $script_dir." >&2
            echo "Commit or stash your changes before running --update." >&2
            exit 1
        fi
        echo "Pulling latest updates from GitHub..."
        if ! git -C "$script_dir" pull --ff-only; then
            echo "git pull --ff-only failed. Resolve branch/network issues and retry." >&2
            exit 1
        fi
    else
        echo "Not a git checkout; refreshing from local files in $script_dir."
    fi

    if [ -d /sys/module/acer_nitro_ec_control ] || [ -f /usr/libexec/acer-nitro-fan-monitor/fan_control_service.py ]; then
        target=--advanced-driver
    elif [ -f /usr/libexec/acer-nitro-fan-monitor/ec-publisher.py ]; then
        target=--service
    else
        target=--widget-only
    fi
    echo "Detected installed mode: $target"
    exec "$script_dir/install.sh" "$target"
fi

if [ "$provider" != widget-only ]; then
    if command -v sudo >/dev/null 2>&1; then
        root_cmd=sudo
    elif command -v doas >/dev/null 2>&1; then
        root_cmd=doas
    else
        echo "Missing sudo/doas. Root is needed for system provider install/removal." >&2
        exit 1
    fi
fi

run_as_root() {
    if [ -n "${FORCE:-}" ]; then
        "$root_cmd" env "FORCE=$FORCE" "$@"
    else
        "$root_cmd" "$@"
    fi
}

if [ "$provider" = uninstall ]; then
    run_as_root "$script_dir/advanced/remove-hwmon-control-driver.sh"
    run_as_root "$script_dir/system/remove-readonly-ec-reader.sh"
    run_as_root rmdir /run/acer-nitro-fan-monitor 2>/dev/null || true
    if command -v kpackagetool6 >/dev/null 2>&1; then
        if kpackagetool6 -t Plasma/Applet -r com.sexol123.acernitrofanmonitor >/dev/null 2>&1; then
            echo "Removed Acer Nitro Fan Monitor Plasmoid."
        else
            echo "Plasmoid package was not installed."
        fi
    else
        echo "kpackagetool6 not found; skipped plasmoid package removal." >&2
    fi
    printf 'Restart Plasma now to complete removal? [y/N]: '
    answer=n
    if [ -t 0 ]; then IFS= read -r answer || answer=n; fi
    case "$answer" in
        y|Y|yes|YES|д|Д|да|Да)
            "$script_dir/restart-plasma.sh" || echo "Restart failed; run $script_dir/restart-plasma.sh manually." >&2
            ;;
        *)
            echo "Skipped. Restart later with: $script_dir/restart-plasma.sh"
            ;;
    esac
    exit 0
fi

if [ ! -f "$archive" ] || { command -v python3 >/dev/null 2>&1 && [ -f "$script_dir/tools/build_plasmoid.py" ] && [ -n "$(find "$script_dir/package" -type f -newer "$archive" 2>/dev/null | head -n 1)" ]; }; then
    if ! command -v python3 >/dev/null 2>&1; then
        echo "Plasmoid archive and Python 3 are missing; cannot build the package." >&2
        exit 1
    fi
    python3 "$script_dir/tools/build_plasmoid.py"
fi
if ! command -v kpackagetool6 >/dev/null 2>&1; then
    echo "Missing kpackagetool6. Install the Plasma 6 package tools first." >&2
    exit 1
fi

if [ "$provider" != widget-only ]; then
    . "$script_dir/tools/init-helpers.sh"
    init_system=$(detect_init_system)

    # Supported service managers: systemd, OpenRC, and runit.
    # On other init systems (s6, dinit, sysvinit) install only the widget and print manual steps.
    if [ "$init_system" = unknown ]; then
        echo "Unsupported init system detected (expected systemd, OpenRC, or runit)." >&2
        echo "Installing only the widget. Start the background service manually with your init system:" >&2
        echo "  read-only RPM : python3 system/acer_nitro_ec_publisher.py   (as root)" >&2
        echo "  fan control   : python3 advanced/fan_control_service.py     (as root, after loading acer-nitro-ec-control)" >&2
        echo "  copy advanced/fan_control_*.py to /usr/libexec/acer-nitro-fan-monitor/ first." >&2
        provider=manual
    fi
fi

case "$provider" in
    manual|widget-only) ;;
    service)
        if ! run_as_root "$script_dir/system/install-readonly-ec-reader.sh"; then
            echo "Read-only provider setup failed. The widget package was not changed." >&2
            echo "Check EC/debugfs access and write_support=N, then retry with --service." >&2
            exit 1
        fi
        if ! run_as_root "$script_dir/advanced/remove-hwmon-control-driver.sh"; then
            echo "Read-only service is running, but the advanced provider could not be removed." >&2
            echo "Both may be active; check for duplicate readings, then run the advanced removal script and rerun --service." >&2
            exit 1
        fi
        ;;
    advanced-driver)
        if run_as_root test -d /sys/module/acer_nitro_ec_control; then
            if [ -f /usr/src/acer-nitro-ec-control-1.0.0/acer-nitro-ec-control.c ] \
               && ! cmp -s "$script_dir/advanced/driver/acer-nitro-ec-control.c" /usr/src/acer-nitro-ec-control-1.0.0/acer-nitro-ec-control.c; then
                echo "NOTE: Bundled kernel driver source changed. To rebuild the DKMS module, run:"
                echo "  sudo ./advanced/remove-hwmon-control-driver.sh && ./install.sh --advanced-driver"
            fi
            if run_as_root sh -c '. "$1" && service_is_active acer-nitro-fan-control' sh "$script_dir/tools/init-helpers.sh"; then
                echo "Advanced driver is already loaded. Refreshing the control service files."
                if ! run_as_root "$script_dir/advanced/install-control-service.sh"; then
                    echo "Control service update failed; see messages above." >&2
                    exit 1
                fi
                if ! run_as_root "$script_dir/system/remove-readonly-ec-reader.sh"; then
                    echo "Advanced provider remains active, but the old reader could not be removed." >&2
                    echo "Both providers may publish duplicate readings. Remove the reader, then rerun this script." >&2
                    exit 1
                fi
            else
                echo "Advanced driver is loaded but its control service is not active; starting it."
                if ! run_as_root "$script_dir/advanced/install-control-service.sh"; then
                    echo "Control service could not be started; see messages above." >&2
                    exit 1
                fi
                if ! run_as_root "$script_dir/system/remove-readonly-ec-reader.sh"; then
                    echo "Old reader could not be removed; duplicate readings are possible." >&2
                fi
            fi
        elif ! run_as_root "$script_dir/advanced/install-hwmon-control-driver.sh"; then
            echo "Advanced driver setup failed; attempting the read-only EC service as a fallback." >&2
            run_as_root "$script_dir/advanced/remove-hwmon-control-driver.sh" || true
            if run_as_root "$script_dir/system/install-readonly-ec-reader.sh"; then
                provider=service
                echo "Fallback succeeded. RPM monitoring is available; manual controls and EC temperatures are unavailable." >&2
            else
                echo "Both providers failed. The widget package was not changed." >&2
                echo "Advanced driver: inspect the error above, matching kernel headers, DKMS, and journalctl/dmesg." >&2
                echo "Read-only service: verify ec_sys, debugfs, and write_support=N." >&2
                exit 1
            fi
        fi
        ;;
esac

if kpackagetool6 -t Plasma/Applet -u "$archive" >/dev/null 2>&1; then
    echo "Updated Acer Nitro Fan Monitor Plasmoid."
else
    kpackagetool6 -t Plasma/Applet -i "$archive"
fi
echo "Sensor provider selected: $provider"
if [ "$provider" = advanced-driver ] && ! id -nG | tr ' ' '\n' | grep -qx acer-nitro-control; then
    echo "NOTE: log out and back in once so your session joins the acer-nitro-control group; until then fan controls stay unavailable."
fi
printf 'Restart Plasma now to load the new version? [y/N]: '
answer=n
if [ -t 0 ]; then IFS= read -r answer || answer=n; fi
case "$answer" in
    y|Y|yes|YES|д|Д|да|Да)
        "$script_dir/restart-plasma.sh" || echo "Restart failed; run $script_dir/restart-plasma.sh manually." >&2
        ;;
    *)
        echo "Skipped. Restart later with: $script_dir/restart-plasma.sh"
        ;;
esac
