%global plasmoid_id com.sexol123.acernitrofanmonitor
%global dkms_name acer-nitro-ec-control
%global dkms_ver 1.0.0

Name:           acer-nitro-fan-monitor
Version:        2.6.4
Release:        1%{?dist}
Summary:        All-in-one KDE Plasma 6 fan monitor and control for Acer Nitro laptops
License:        GPL-2.0-only AND GPL-3.0-or-later
URL:            https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

Requires:       python3
Requires:       dkms
Recommends:     kernel-devel gcc make lm_sensors
Obsoletes:      %{name}-ec-reader < %{version}-%{release}
Obsoletes:      %{name}-dkms < %{version}-%{release}
Conflicts:      %{name}-ec-reader
Conflicts:      %{name}-dkms

%description
All-in-one package containing the KDE Plasma 6 fan monitor widget, the
Acer Nitro AN515/AN517 acer-nitro-ec-control DKMS hwmon kernel module, and the
bounded root fan control service (Factory, Smart Autofan, Turbo, Manual).
For read-only ec_sys setup or custom installs, use install.sh from the git repo.

%prep
%autosetup -n %{name}-%{version}

%build
# No build step required; Python/QML files and DKMS source are packaged directly.

%install
rm -rf %{buildroot}

# Plasma 6 widget
install -d -m 0755 %{buildroot}%{_datadir}/plasma/plasmoids/%{plasmoid_id}
cp -a package/. %{buildroot}%{_datadir}/plasma/plasmoids/%{plasmoid_id}/
find %{buildroot}%{_datadir}/plasma/plasmoids/%{plasmoid_id} \
    \( -name '__pycache__' -o -name '*.pyc' -o -name '*.pyo' \) -exec rm -rf {} +

# Acer Nitro AN515/AN517 DKMS hwmon driver + fan control service
install -d -m 0755 %{buildroot}/usr/src/%{dkms_name}-%{dkms_ver}
install -m 0644 advanced/driver/acer-nitro-ec-control.c \
    %{buildroot}/usr/src/%{dkms_name}-%{dkms_ver}/acer-nitro-ec-control.c
install -m 0644 advanced/driver/Makefile \
    %{buildroot}/usr/src/%{dkms_name}-%{dkms_ver}/Makefile
install -m 0644 advanced/driver/dkms.conf \
    %{buildroot}/usr/src/%{dkms_name}-%{dkms_ver}/dkms.conf
install -D -m 0755 advanced/fan_control_service.py \
    %{buildroot}/usr/libexec/acer-nitro-fan-monitor/fan_control_service.py
install -D -m 0755 advanced/fan_control_client.py \
    %{buildroot}/usr/libexec/acer-nitro-fan-monitor/fan_control_client.py
install -D -m 0644 advanced/acer-nitro-fan-control.service \
    %{buildroot}/usr/lib/systemd/system/acer-nitro-fan-control.service
install -d -m 0755 %{buildroot}%{_sysconfdir}/modules-load.d
printf 'acer-nitro-ec-control\n' > %{buildroot}%{_sysconfdir}/modules-load.d/acer-nitro-ec-control.conf
chmod 0644 %{buildroot}%{_sysconfdir}/modules-load.d/acer-nitro-ec-control.conf

%post
getent group acer-nitro-control >/dev/null 2>&1 || groupadd --system acer-nitro-control
if [ -n "${SUDO_USER:-}" ] && [ "${SUDO_USER}" != root ] && id "${SUDO_USER}" >/dev/null 2>&1; then
    usermod -aG acer-nitro-control "${SUDO_USER}" >/dev/null 2>&1 || :
fi
if [ -d /run/systemd/system ]; then
    systemctl stop acer-nitro-ec-reader.service >/dev/null 2>&1 || :
    systemctl disable acer-nitro-ec-reader.service >/dev/null 2>&1 || :
fi
kver=$(uname -r)
if command -v dkms >/dev/null 2>&1; then
    dkms remove -m %{dkms_name} -v %{dkms_ver} --all >/dev/null 2>&1 || :
    dkms add -m %{dkms_name} -v %{dkms_ver} >/dev/null 2>&1 || :
    if [ -e "/lib/modules/$kver/build/Makefile" ]; then
        dkms build -m %{dkms_name} -v %{dkms_ver} -k "$kver" >/dev/null 2>&1 || :
        dkms install -m %{dkms_name} -v %{dkms_ver} -k "$kver" >/dev/null 2>&1 || :
    fi
fi
modprobe acer-nitro-ec-control >/dev/null 2>&1 || :
if [ -d /run/systemd/system ]; then
    systemctl daemon-reload >/dev/null 2>&1 || :
    systemctl enable acer-nitro-fan-control.service >/dev/null 2>&1 || :
    systemctl restart acer-nitro-fan-control.service >/dev/null 2>&1 || \
        systemctl start acer-nitro-fan-control.service >/dev/null 2>&1 || :
fi
echo "Ensure your desktop user belongs to acer-nitro-control, then log out and back in once:"
echo "  sudo usermod -aG acer-nitro-control \$USER"
echo "If you previously installed a local widget, remove it so the system package takes effect:"
echo "  kpackagetool6 -t Plasma/Applet -r %{plasmoid_id}"

%preun
if [ "$1" -eq 0 ]; then
    if [ -d /run/systemd/system ]; then
        systemctl stop acer-nitro-fan-control.service >/dev/null 2>&1 || :
        systemctl disable acer-nitro-fan-control.service >/dev/null 2>&1 || :
    fi
    modprobe -r acer-nitro-ec-control >/dev/null 2>&1 || :
    if command -v dkms >/dev/null 2>&1; then
        dkms remove -m %{dkms_name} -v %{dkms_ver} --all >/dev/null 2>&1 || :
    fi
fi

%postun
if [ "$1" -eq 0 ]; then
    rmdir /run/acer-nitro-fan-monitor 2>/dev/null || :
    [ -d /run/systemd/system ] && systemctl daemon-reload >/dev/null 2>&1 || :
fi

%files
%license LICENSE
%doc README.md README.ru.md CHANGELOG.md
%{_datadir}/plasma/plasmoids/%{plasmoid_id}/
/usr/src/%{dkms_name}-%{dkms_ver}/
/usr/libexec/acer-nitro-fan-monitor/fan_control_service.py
/usr/libexec/acer-nitro-fan-monitor/fan_control_client.py
/usr/lib/systemd/system/acer-nitro-fan-control.service
%config(noreplace) %{_sysconfdir}/modules-load.d/acer-nitro-ec-control.conf

%changelog
* Fri Jan 01 2027 sexol123 <https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid> - 2.6.4-1
- Redesign Plasma System theme with native controls, PlasmoidHeading, and configurable pin/settings/refresh header buttons.

* Fri Jan 01 2027 sexol123 <https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid> - 2.6.3-1
- Expand DKMS driver to support AN515-44/46/54/55/56/57/58 and AN517-55 plus force=1 override.

* Fri Jan 01 2027 sexol123 <https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid> - 2.6.2-1
- Combine widget, DKMS driver, and fan control service into a single package.
