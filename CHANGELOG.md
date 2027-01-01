# Changelog

## [2.6.4] - 2027-01-01

- Redesigned the **Plasma System** theme (`themeIndex === 7`) to look native alongside KDE Plasma widgets: borderless flat layout with `Kirigami.Separator` section headers (`Fans`, `Temperatures`, `Fan Control`, `History`), symmetrical 50/50 CPU/GPU fan row with centered hairline divider, `Kirigami.Theme.highlightColor` accents, and native `PlasmaComponents3` controls (`ComboBox`, `Switch`, `Slider`, `Button`, `ToolButton`).
- Added configurable popup header options in *Configure… → Appearance* (`headerStyle`: *Auto / KDE Plasma Bar / Classic*; plus individual toggles for **Pin** (`window-pin`, *Keep Open* / `hideOnWindowDeactivate`), **Settings** (`configure`), and **Header Refresh** (`view-refresh`, which moves the refresh action into `PlasmaExtras.PlasmoidHeading` and hides the duplicate toolbar button when enabled)).

## [2.6.3] - 2027-01-01

- Expanded the bundled `acer-nitro-ec-control` DKMS kernel driver and installer (`advanced/install-hwmon-control-driver.sh`) from AN515-44-only to all upstream Acer Nitro AN515/AN517 models (`AN515-44`, `AN515-46`, `AN515-54`, `AN515-55`, `AN515-56`, `AN515-57`, `AN515-58`, `AN517-55`) with per-model temperature register selection, DMI modalias entries, and an opt-in `force=1` (`FORCE=1`) override for unlisted models.

## [2.6.2] - 2027-01-01

- Consolidated `.deb`, `.rpm`, and Arch Linux packaging into a single all-in-one `acer-nitro-fan-monitor` package per distro (Plasma 6 widget + AN515-44 DKMS driver + fan control service out of the box), dropping the separate `-ec-reader` / split subpackages; read-only `ec_sys` and custom setups continue to use `./install.sh` and README instructions.

## [2.6.1] - 2027-01-01

- Fixed collapsed panel sensor polling waiting 30 seconds between updates (`kIdleUpdateInterval`) and added a 6-second `sensorWatchdog`, immediate refresh when opening the popup, and scoped `fullView` graph repaint signals inside `fullRepresentation` so RPM recovers quickly after sleep/wake without stalling `isUpdating` or logging `ReferenceError: fullView is not defined`.
- Added native packaging for Debian/Ubuntu (`.deb` via `packaging/deb/build_deb.py`), Fedora/RPM (`packaging/rpm/acer-nitro-fan-monitor.spec`), and Arch Linux (`packaging/arch/PKGBUILD` + `.install` hooks), plus automated multi-distro package builds and release asset uploads in `.github/workflows/release-packages.yml`.

## [2.6.0] - 2026-12-26

- Added an opt-in experimental **Allow manual fan speed down to 0% (experimental)** setting (off by default, not guaranteed on EC firmware that clamps minimum RPM such as AN515-44, with an inline warning in Settings) backed by a thermal safety guard in `fan_control_service.py` that refuses speeds below 20% and automatically reverts fans to Factory mode if CPU or GPU reaches 70 °C (or if temperature sensors become unavailable).
- Added self-update support via `./update.sh`, `./install.sh --update`, and menu option `4` (pulls updates with `git pull --ff-only`, auto-detects Provider 1 / Provider 2 / `--widget-only`, re-execs the updated installer, and warns if the DKMS driver source changed).

## [2.5.3] - 2026-12-26

- Switched the in-widget installer command (with a relative clone directory) and `README.md` / `README.ru.md` clone instructions to target the `main` branch.
- Improved setup card contrast across light and dark themes (button text contrast on `Install in Terminal` and `controlFill` command box background) and added `$HOME/acer-nitro-fan-monitor-plasmoid/install.sh` lookup in `launchProviderInstaller()`.
- Updated `README.md`, `README.ru.md`, `metadata.json`, and `acer-nitro-fan-control.service` documentation/links; added cross-file version consistency checks in regression tests.

## [2.5.2] - 2026-12-26

- Enabled fan rotation animation by default (`enableAnimation: true`).
- Added an in-widget setup card when only the `.plasmoid` is installed without a system provider, with one-click **Install in Terminal**, **Copy Command**, and **GitHub** actions (plus clean missing-client detection instead of raw JSON parse errors).
- Added full uninstall support to `install.sh` (menu option `3` and `--uninstall` / `--remove` flag), removing the widget, services, DKMS module, and runtime files; silenced harmless missing-unit warnings in `remove-readonly-ec-reader.sh`.

## [2.5.1] - 2026-12-25

- Fixed manual CPU/GPU sliders not moving or applying speed (gave `Slider` non-zero `implicitHeight` and used conditional `Binding` + per-fan request queue so drags and status polls never conflict).
- Added mouse-wheel / touchpad speed adjustment (`±5%`) directly on the compact panel fans, popup fan cards, and temperature fan columns, alongside the manual sliders.
- Added native KDE Plasma OSD feedback (`org.kde.plasma.workspace.osd` `Osd`) when scrolling on the panel widget.

## [2.5.0] - 2026-12-24

- Wired "Show Fan Speeds" / "Show Fan Names" to cards, graphs and compact view; added options to hide fan names and RPM in graphs, RPM in the compact view, and the top fan cards.
- KDE System Monitor graph style now follows the selected widget theme colors.
- New "Plasma System" widget theme (uses the active KDE color scheme, no custom backdrop) and a matching flat "Plasma System" graph style.
- Number fields in settings share one width and have left padding; panel RPM is controlled only by its own option.
- New "Corner Roundness" setting (square corners to fully rounded).
- Popup now fills the Plasma dialog edge-to-edge on themed palettes (removing the outer grey margin frame); configurable mode button style (filled, outline, flat); polished Plasma System theme (native-looking combos, link-color CPU, muted axes, plain title).
- Fixed fan mode buttons being clipped by a fixed-height panel.
- Control service: pick the control hwmon device when the read-only driver registers the same chip name.
- Installer: refreshes control service files on re-run, waits for the control socket, no longer deletes the shared runtime directory, supports systemd, OpenRC, and runit services (with manual fallback for other init systems), and offers a Plasma restart (`restart-plasma.sh`).
- Control status polling starts immediately and cannot get stuck pending.

## [2.4.9] - 2026-12-22

- Hid bottom time labels in KDE System Monitor style.

## [2.4.8] - 2026-12-22

- Reduced the KDE System Monitor y-axis to four divisions and five labels for a cleaner scale.

## [2.4.7] - 2026-12-22

- Added a theme-colored vertical gradient fill beneath KDE System Monitor fan lines.

## [2.4.6] - 2026-12-22

- Refined KDE System Monitor style with neutral chart surface/frame and subdued fan labels to better match the supplied reference.

## [2.4.5] - 2026-12-22

- Added a KDE System Monitor-inspired chart style with subtle horizontal guides and clean continuous fan lines.

## [2.4.4] - 2026-12-22

- Added a setting to hide/show graphs and their range selector.
- Made Smooth line with area fill the default graph style.

## [2.4.3] - 2026-12-22

- Added 60-second, 5-minute and 10-minute graph ranges.
- Added a stored range-unit migration marker so the new 5-minute choice cannot be confused with legacy 5-hour settings.

## [2.4.2] - 2026-12-22

- Record one history point on every successful sensor response instead of coalescing into fixed time buckets.
- Removed chart-timer-generated samples; redraws no longer create datapoints without a sensor response.

## [2.4.1] - 2026-12-22

- Increased chart sampling to one point per ten seconds and retained an eight-hour history buffer, so short ranges show a moving trace sooner.

## [2.4.0] - 2026-12-22

- Added 15-minute, 30-minute and 1-hour graph ranges alongside 2/5/8 hours.
- Preserved compatibility with saved range values from previous versions.

## [2.3.2] - 2026-12-22

- Fixed RPM history bucket timestamps being refreshed on every poll, which pinned the latest graph point to the right edge.

## [2.3.1] - 2026-12-22

- Added an independent setting to show or hide warning and critical RPM threshold lines on every graph style.

## [2.3.0] - 2026-12-22

- Added the KDE Minimal graph style without background grid, keeping RPM threshold guides visible.

## [2.2.0] - 2026-12-22

- Added a graph style selector independent from the widget theme.
- Added a smooth per-fan line style with translucent area fill, matching the second supplied graph reference.
- Provider switching now validates the target before stopping a working provider, handles already-active and partial-install states, and documents the provider combination matrix.

## [2.1.2] - 2026-12-22

- Added explicit installer fallback to the read-only EC service when advanced driver setup fails.
- Added recovery checks for unsupported models, missing build tools/headers, LLVM/GCC build failures, Secure Boot rejection, and unavailable `ec_sys`/debugfs.
- Expanded the README troubleshooting guide with the action to take for each installer failure.

## [2.1.1] - 2026-12-22

- Documented that the advanced kernel driver source ships in the repository and is built/installed through DKMS by the provider installer.
- Added missing-driver-source checks with actionable install guidance.
- Added independent 5% mouse-wheel adjustments to CPU and GPU manual fan sliders.

## [2.1.0] - 2026-12-22

- Added an install-time choice between the read-only RPM reader and an advanced hwmon driver/control service.
- Added AN515-44-only temperatures and Factory, Smart Autofan, Turbo, and bounded manual CPU/GPU fan control based on the referenced acer-nitro-control modes.
- Kept privileged writes behind a root service with a restricted local socket, fixed mode names, and a 20–100% slider range.
- Added provider switching and driver removal scripts with kernel-header, DKMS, running-kernel, and hwmon validation.

### Settings and defaults
- Documented the current Appearance-first settings layout and defaults: Acer Nitro (Red), a space separator, and the GPU icon on the right of its RPM.
- Documented individual color pickers, theme-color reset, the explicit separator toggle, and preserved saved preferences on upgrade.
- Constrained settings control widths and fixed duplicate text in color picker buttons.
- Made the separator space work when older saved configurations contain an empty string; added the Hide separator setting.

## [2.0.0] - 2026-12-21 (compact separator and color controls)

- Made a visible space the compact separator default, including for previously blank configs; added an explicit Hide separator toggle.
- Fixed duplicate text in color picker buttons.

## [2.0.0] - 2026-12-21 (threshold visuals)

### Threshold-driven fan status
- Bound the three independent fan animation speeds to configured Warning and Critical RPM thresholds.
- Applied theme-aware warning and critical colors to fan icons, live RPM labels, and per-sample graph markers, while retaining individual fan colors below Warning.
- Added dashed Warning and Critical reference lines to each visible fan graph and refreshed compact/full views when thresholds change.

## [2.0.0] - 2026-12-21

### Acer Nitro sensors
- Renamed the plasmoid and assigned plugin ID `com.sexol123.acernitrofanmonitor`.
- Added modular Acer EC, Linux hwmon, and lm-sensors backends with JSON output.
- Added real RPM decoding using the verified AN515-44 low-byte/high-byte mapping.
- Removed simulated fan and temperature values from production operation.
- Kept the original themes, animations, settings, and graph while making missing sensor states explicit.
- Added EC decoding, invalid data, permission failure, and sensor-manager tests.
- Documented read-only behavior, driver review, installation, upgrade, and removal.

## [1.3.1] - 2026-09-20

### Sensors & Reliability
- Preserved duplicate sensor labels using their lm-sensors chip name.
- Cleared stale live readings after failed or invalid sensor updates.

## [1.3.0] - 2026-09-18

### UI and history
- Restored the compact RPM gradient and fixed graph history retention, clock updates, and range switching.
- Fixed temperature parsing, sensor labels, update interval units, and boolean settings.

## [2.0.0] - 2026-12-21 (follow-up)

### Fan display and Plasma reload fix
- Resolved the sensor manager path relative to the widget QML file.
- Added separate CPU and GPU RPM cards with a both/CPU/GPU selector.
- Increased the expanded widget layout height to fit both fan readings.

### Read-only EC access option
- Added an optional hardened systemd EC reader that publishes only the two verified RPM values when debugfs is root-only.
- Installer checks that `ec_sys` write support is disabled and validates the 256-byte interface; added a reversible removal script.
- Plasmoid consumes fresh RPM-only service output without running Plasma as root.

## [2.0.0] - 2026-12-21 (fan series follow-up)

- Stored CPU and GPU RPM independently in graph history and draw separate colored graph panels for selected fans.
- Updated graph readout, tooltip, animation, and compact panel RPM display to follow Both / CPU / GPU selection.
- Expanded the compact panel representation when both RPM values are selected.
- Added an Acer Nitro red theme while preserving the three original themes.
- Added a graphite and NVIDIA green theme as another independent appearance option.
- Mapped verified Acer Nitro EC hwmon fan channels to CPU/GPU and suppressed redundant debugfs permission errors when those RPM readings are available.
- Applied the selected theme accent to the refresh icon and increased themed graph grid contrast.
- Added graphite dark and silver light themes with matching controls, panel logo, and graph colors.
- Updated the optional fan animation to run smoothly at about 30 FPS with rotation proportional to measured RPM.
- Added separate CPU and GPU fan icons in the compact and expanded views; each selected fan animates from its own RPM.
- Added a configurable compact RPM separator and independent left/right placement for each fan icon.
- Moved the expanded CPU/GPU fan icons into their matching RPM cards, added separate icon/text color overrides, and slowed rotation into three RPM-based visual modes.
