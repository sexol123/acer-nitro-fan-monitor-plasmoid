# Acer Nitro Fan Monitor Plasmoid

[Русская версия → README.ru.md](README.ru.md)

A KDE Plasma 6 widget that shows **CPU / GPU fan speed (RPM)** and **temperatures** of Acer Nitro laptops, draws live history graphs, and — with the optional advanced provider — lets you **switch fan modes** (Factory / Smart Autofan / Turbo) and set **manual CPU/GPU fan speed**.

All values are measured from real sensors, never simulated.

- Compact panel view (icons + RPM) and a full popup with cards, temperatures, controls and graphs
- 8 themes (Acer Nitro red, NVIDIA green, graphite, silver, Utterly Sweet variants, and *Plasma System* following your KDE palette) and 5 graph styles, including *KDE System Monitor* and *Plasma System*
- Switchable labels: fan cards, fan names, RPM — independently in the compact view, in cards and in graphs
- Warning / critical RPM thresholds that recolor icons, text and graph points
- Fan rotation animation (enabled by default), configurable icon and text colors per fan

> **Status:** developed and verified on **Acer Nitro AN515-44** only. See [Supported models](#supported-models).

## Preview

| Acer Nitro (Red) | NVIDIA (Green) |
| :---: | :---: |
| ![Acer Nitro Red theme](Screenshot_1.png) | ![NVIDIA Green theme](Screenshot_2.png) |

---

## Credits and what this is based on

| Project | What it provided |
| --- | --- |
| [limankotovic-byte/fan-monitor-plasmoid](https://github.com/limankotovic-byte/fan-monitor-plasmoid) | The original widget this fork started from (UI, animation, themes) |
| [OrnelasD-Rogers/acer-nitro-ec](https://github.com/OrnelasD-Rogers/acer-nitro-ec) | hwmon kernel driver for Acer Nitro AN515/AN517 EC fan control and temperatures; the shipped driver here is an AN515-44-only subset of it |
| [Totsamuychel/acer-nitro-control](https://github.com/Totsamuychel/acer-nitro-control) | Documented the EC register map, the modes (Factory / Turbo / Manual) and the Smart Autofan thresholds |
| Linux `ec_sys`, `hwmon`, `lm-sensors` | Read-only data sources |

This repository ships its own small root service, installer scripts and the AN515-44 driver adaptation. It does **not** include the RAM / process / GPU-load / launcher features of the projects above.

License: GPL-3.0-or-later (see [LICENSE](LICENSE)); the kernel driver is GPL-2.0.

---

## Supported models

| Model | Status |
| --- | --- |
| **Acer Nitro AN515-44** | ✅ Verified by the author: RPM, temperatures, all modes, manual control |
| AN515-46, AN515-54, AN515-55, AN515-56, AN515-57, AN515-58, AN517-55 | ⚠️ **Not verified.** The upstream driver [acer-nitro-ec](https://github.com/OrnelasD-Rogers/acer-nitro-ec) lists them as supported, so the full upstream driver *may* work with this widget. See [Trying other models](#trying-other-models-at-your-own-risk) |
| Other Acer laptops / other brands | ⚠️ Only the generic hwmon/lm-sensors fallback: any fan or temperature that Linux already exposes will be shown, but there are **no** controls |

Why only one model is verified: fan and temperature values live in the laptop's Embedded Controller (EC), and the register layout differs between models. Reading or writing the wrong registers can show wrong numbers or misbehave, so the bundled driver and the read-only reader are intentionally locked to AN515-44.

Check your model: `cat /sys/class/dmi/id/product_name`

---

## Requirements

| Needed for | Requirements |
| --- | --- |
| The widget | KDE Plasma 6, `kpackagetool6`, Python 3 |
| Temperatures without EC access | `lm-sensors` (optional if hwmon already provides them) |
| **Provider 1** (read-only RPM) | systemd, OpenRC, or runit; `/usr/bin/python3`; kernel module `ec_sys`; debugfs |
| **Provider 2** (modes + manual control) | systemd, OpenRC, or runit; `dkms`; kernel headers matching `uname -r`; a compiler (GCC or LLVM/Clang for LLVM-built kernels); `sudo`. Secure Boot may require module signing |

Install dependencies (package names differ per distribution; only Debian/Ubuntu-family naming was used by the author, the others are provided as a guide and are untested):

```sh
# Debian / Ubuntu / PikaOS
sudo apt install dkms linux-headers-$(uname -r) build-essential lm-sensors python3
# Arch / CachyOS / Manjaro
sudo pacman -S dkms linux-headers base-devel lm_sensors python
# Fedora
sudo dnf install dkms kernel-devel gcc make lm_sensors python3
```

---

## Installation

### Which provider do I need?

| | Provider 1 — read-only service | Provider 2 — advanced driver |
| --- | --- | --- |
| Fan RPM | ✅ | ✅ |
| CPU / GPU / EC temperatures | via lm-sensors | ✅ from EC |
| Factory / Smart / Turbo buttons | ❌ | ✅ |
| Manual CPU/GPU speed (20–100%) | ❌ | ✅ |
| Builds a kernel module | no | yes (DKMS) |
| Risk | minimal (reads EC, writes nothing) | writes fan control registers through a validated service |

If unsure, start with Provider 1; you can switch later by re-running the installer.

### Quick install (recommended)

```sh
git clone --branch main https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid.git
cd acer-nitro-fan-monitor-plasmoid
./install.sh
```

Run it as your normal user, **without** `sudo`; it asks for your password via `sudo` (or `doas`) only for the system parts. The script:

1. asks whether to install Provider 1, install Provider 2, uninstall, or update from GitHub (or use `./install.sh --service`, `--advanced-driver`, `--uninstall`, or `--update`);
2. installs the provider (with a fallback to Provider 1 if the advanced build fails);
3. installs/updates the widget package;
4. asks whether to restart Plasma now (`restart-plasma.sh`).

Then add **Acer Nitro Fan Monitor Plasmoid** from the widget browser (right-click panel/desktop → *Add Widgets*).

> **Advanced provider, first install:** the installer adds you to the `acer-nitro-control` group. **Log out and back in once**, otherwise the widget cannot reach the control socket and shows *"Fan controls unavailable"*.

Re-running `./install.sh` is safe: it refreshes the files of an already installed provider, waits for the control socket to appear and checks that the service answers.

### Updating

To pull the latest release from GitHub and automatically refresh your installed provider (Provider 1, Provider 2, or widget-only) and widget package:

```sh
./update.sh
# or: ./install.sh --update (or menu option 4)
```

### Widget only (no sensors service)

```sh
kpackagetool6 -t Plasma/Applet -i acer-nitro-fan-monitor-2.6.1.plasmoid   # first install
kpackagetool6 -t Plasma/Applet -u acer-nitro-fan-monitor-2.6.1.plasmoid   # upgrade
```

The widget then shows whatever hwmon / lm-sensors provide, and displays a setup card with one-click **Install in Terminal**, **Copy Command**, and **GitHub** buttons so you can install a provider without hunting for commands.

### Packages (`.deb`, `.rpm`, Arch Linux)

Prebuilt `.deb`, `.rpm`, `.pkg.tar.zst`, and `.plasmoid` artifacts are built automatically by GitHub Actions (`.github/workflows/release-packages.yml`) and attached to tagged [GitHub Releases](https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid/releases). Each distro splits into three packages (base widget + one of the two mutually exclusive providers):

- `acer-nitro-fan-monitor` — KDE Plasma 6 widget installed system-wide to `/usr/share/plasma/plasmoids/com.sexol123.acernitrofanmonitor/`
- `acer-nitro-fan-monitor-ec-reader` *(conflicts with `-dkms`)* — Provider 1 read-only EC service (`ec_sys` with `write_support=0`)
- `acer-nitro-fan-monitor-dkms` *(conflicts with `-ec-reader`)* — Provider 2 AN515-44 DKMS hwmon driver + fan control service

```sh
# Debian / Ubuntu / PikaOS (local build or downloaded from Releases)
python3 packaging/deb/build_deb.py
sudo apt install ./dist/acer-nitro-fan-monitor_2.6.1_all.deb ./dist/acer-nitro-fan-monitor-ec-reader_2.6.1_all.deb
# or with AN515-44 fan control instead of ec-reader:
sudo apt install ./dist/acer-nitro-fan-monitor_2.6.1_all.deb ./dist/acer-nitro-fan-monitor-dkms_2.6.1_all.deb

# Fedora / RPM
sudo dnf install ./acer-nitro-fan-monitor-2.6.1-*.noarch.rpm ./acer-nitro-fan-monitor-dkms-2.6.1-*.noarch.rpm

# Arch Linux (from packaging/arch/PKGBUILD or downloaded .pkg.tar.zst)
cd packaging/arch && makepkg -si
```

> **Package notes:**
> 1. If you previously installed a user-local widget via `./install.sh` or `kpackagetool6`, remove it so Plasma loads the system package: `kpackagetool6 -t Plasma/Applet -r com.sexol123.acernitrofanmonitor`.
> 2. If you install `-dkms`, add your desktop user to `acer-nitro-control` (`sudo usermod -aG acer-nitro-control $USER`) and log out and back in once. On Arch, enable the service with `sudo systemctl enable --now acer-nitro-fan-control.service` (or `acer-nitro-ec-reader.service` for `-ec-reader`).

### Manual provider install

```sh
sudo ./system/install-readonly-ec-reader.sh        # Provider 1
sudo ./advanced/install-hwmon-control-driver.sh    # Provider 2
```

### Restarting Plasma

After an upgrade Plasma may keep the old QML in memory. Use the helper:

```sh
./restart-plasma.sh
```

It uses `systemctl --user restart plasma-plasmashell.service` when available, and falls back to `kquitapp6` + `kstart` / `setsid` on non-systemd sessions.

### Distributions without systemd (OpenRC, runit, s6…)

- **OpenRC** (Gentoo, Artix OpenRC, Alpine) and **runit** (Void Linux, Artix runit, Devuan) are **supported automatically** by `./install.sh` and the provider install/remove scripts (note: written for standard OpenRC/runit conventions, untested live by the author):
  - OpenRC installs `/etc/init.d/acer-nitro-ec-reader` or `/etc/init.d/acer-nitro-fan-control` and enables it in the `default` runlevel.
  - runit installs `/etc/sv/acer-nitro-ec-reader/run` or `/etc/sv/acer-nitro-fan-control/run` and links it into `/var/service`, `/etc/runit/runsvdir/default`, or `/etc/service`.
  - Both services load their kernel module (`ec_sys` or `acer-nitro-ec-control`) in `start_pre` / `run` and set the `acer-nitro-control` group permissions on `/run/acer-nitro-fan-monitor/control.sock`.
- On **other init systems** (s6, dinit, sysvinit), `install.sh` detects this, installs only the widget, and prints what to run manually:

```sh
sudo python3 system/acer_nitro_ec_publisher.py          # Provider 1 (RPM)
# Provider 2: load the module, copy advanced/fan_control_*.py to
# /usr/libexec/acer-nitro-fan-monitor/ and run as root:
sudo python3 advanced/fan_control_service.py
```

---

## Using the widget

- **Panel:** fan icon(s) with RPM. Hover for a tooltip; in manual mode, scroll the mouse wheel / touchpad over a fan icon to adjust its speed (`±5%`) with native Plasma OSD feedback.
- **Popup:** fan cards, temperatures, control panel, graphs. Choose time range (60 seconds – 8 hours) and which fans to show.
- **Fan modes** (Provider 2): *Factory (Quiet)* — firmware auto curve; *Smart Autofan* — below 72 °C firmware auto, 72–82 °C linear 20→100 %, from 82 °C Turbo; *TURBO (100%)* — full speed.
- **Manual Fan Speed Control** switch enables separate CPU/GPU sliders (20–100 %, mouse wheel = 5 % on sliders, fan cards, or temperature columns). Mode buttons are disabled while manual mode is on. Optionally, you can enable an experimental 0–19 % range in Settings (off by default, not guaranteed — EC firmware on AN515-44 clamps minimum RPM around ~2000–2400 RPM; guarded by automatic fallback to Factory mode at ≥ 70 °C).

### Settings

*Right-click the widget → Configure…*

| Setting | Effect |
| --- | --- |
| Widget theme, Graph style | Look of widget and graphs (8 themes, 5 graph styles) |
| Mode buttons, Corner roundness | Button style (Filled / Outline / Flat) and corner radius |
| Fan animation | Toggle fan icon rotation (enabled by default) |
| Show fan graphs / thresholds | Graphs and dashed warning/critical lines |
| Show fan names in graphs, Show RPM in graphs | Hide the text above each graph |
| Show RPM next to fan icon | Hide the number in the compact panel view |
| Show CPU/GPU fan cards at the top | Hide the two top summary cards |
| Show Fan Speeds / Show Fan Names | Global switches for RPM values and fan names |
| Warning / Critical RPM | Recoloring thresholds and animation speed |
| Allow manual fan speed down to 0% (experimental) | Experimental 0–19 % manual range (off by default, not guaranteed on EC firmware that enforces a minimum RPM; auto-reverts to Factory at ≥ 70 °C) |
| Colors, icon side, separator, unit | Per-fan customization of the compact view |

---

## Safety design

- The widget runs as your user and never writes to sysfs or the EC directly.
- **Provider 1** opens the EC read-only, refuses to start unless `ec_sys` has `write_support=N`, and publishes only two RPM numbers in `/run/acer-nitro-fan-monitor/rpm.json`.
- **Provider 2** uses a root service on a Unix socket (`/run/acer-nitro-fan-monitor/control.sock`, group `acer-nitro-control`, mode 0660). It accepts only the modes `factory | smart | turbo | manual` and speeds 20–100 % by default (or 0–100 % when opt-in low speed is explicitly enabled, guarded by an automatic revert to Factory mode at ≥ 70 °C or on unreadable temperatures). Arbitrary registers or values cannot be sent. The service returns fans to Factory mode when it stops.
- No sudoers rules are created; Plasma is never run as root.
- The kernel module refuses to load on anything but AN515-44 (DMI check). Do not bypass this.

---

## Trying other models (at your own risk)

The bundled driver is hard-locked to AN515-44. If you own another model from the upstream list (AN515-46/54/55/56/57/58, AN517-55) and accept the risk, you can try the **upstream** driver, which is unverified with this widget:

1. Check your model: `cat /sys/class/dmi/id/product_name`.
2. Build/install [OrnelasD-Rogers/acer-nitro-ec](https://github.com/OrnelasD-Rogers/acer-nitro-ec) following its README (it also exposes `hwmon` chip `acer_nitro_ec` with `fan1/2_input`, `pwm1/2`, `pwm*_enable`, `temp1-3_input`).
3. Install the widget only (`kpackagetool6 …`) and the control service files from `advanced/` by hand; the service locates the hwmon chip by name and does not care which module provides it.
4. Watch the RPM against what you hear, and stop immediately if values look wrong.

Notes: **Provider 1** (the debugfs reader) uses AN515-44 register offsets — do not use it on other models. **Provider 2's** bundled DKMS installer will refuse to run on them. Please report your results via an issue so the table above can be updated.

---

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Cards show `--- RPM` | No provider installed or the service is stopped. Run `./install.sh`, then `systemctl status acer-nitro-ec-reader.service` (P1) or `acer-nitro-fan-control.service` (P2) |
| `Acer EC unavailable: Permission denied` | Install Provider 1 or 2 |
| **"Fan controls unavailable … No such file or directory"** | The control socket is missing. `ls -l /run/acer-nitro-fan-monitor/control.sock`; if absent: `sudo systemctl restart acer-nitro-fan-control.service` (once, wait a second) |
| "Fan controls unavailable … Permission denied" | You are not in the `acer-nitro-control` group in this session: `id`, then log out and in |
| Service is `active` but the socket is not visible | Do not restart it twice in a row; restart once: `sudo systemctl restart acer-nitro-fan-control.service` |
| Mode buttons not visible after upgrade | Plasma kept the old QML: `./restart-plasma.sh` |
| DKMS build fails | Headers/compiler for the running kernel: `ls /lib/modules/$(uname -r)/build`; log: `/var/lib/dkms/acer-nitro-ec-control/1.0.0/build/make.log` |
| Module refuses to load | `sudo dmesg \| tail -n 80`; if `mokutil --sb-state` says enabled, sign the module or use Provider 1 |
| Duplicate `acer_nitro_ec` hwmon devices | Normal when both the read-only and control drivers are loaded; the control service picks the `acer-nitro-ec-control` one |

Useful commands:

```sh
systemctl status acer-nitro-fan-control.service --no-pager
journalctl -u acer-nitro-fan-control.service -n 40 --no-pager
python3 /usr/libexec/acer-nitro-fan-monitor/fan_control_client.py     # expect "ok": true
python3 package/contents/code/sensor_manager.py                        # what the widget reads
```

---

## Uninstall

Full uninstall in one step (removes the widget, both providers, services, and the DKMS module):

```sh
./install.sh --uninstall
```

Or remove components individually:

```sh
sudo ./advanced/remove-hwmon-control-driver.sh     # Provider 2
sudo ./system/remove-readonly-ec-reader.sh         # Provider 1
kpackagetool6 -t Plasma/Applet -r com.sexol123.acernitrofanmonitor
```

The reader removal does not unload `ec_sys` (another program may use it); it stays loaded until reboot.

---

## Development

```sh
python3 tools/build_plasmoid.py                          # build .plasmoid (stdlib only)
python3 packaging/deb/build_deb.py                       # build .deb packages into dist/
python3 -m unittest discover -s tests -v                 # tests
python3 -m json.tool package/metadata.json >/dev/null    # validate metadata
```

Layout: `package/` (widget), `system/` (Provider 1), `advanced/` (Provider 2: driver, service, client), `packaging/` (`.deb`, `.rpm` spec, Arch `PKGBUILD`), `tools/`, `tests/`, `install.sh`, `update.sh`, `restart-plasma.sh`.

See [CHANGELOG.md](CHANGELOG.md) for release notes.
