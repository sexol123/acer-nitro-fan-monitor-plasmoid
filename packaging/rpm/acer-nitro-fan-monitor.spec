%global plasmoid_id com.sexol123.acernitrofanmonitor
%global dkms_name acer-nitro-ec-control
%global dkms_ver 1.0.0

Name:           acer-nitro-fan-monitor
Version:        2.6.1
Release:        1%{?dist}
Summary:        KDE Plasma 6 fan speed and temperature monitor for Acer Nitro
License:        GPL-3.0-or-later
URL:            https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch

Requires:       python3
Recommends:     lm_sensors
Suggests:       %{name}-ec-reader

%description
A KDE Plasma 6 widget that displays CPU/GPU fan speed (RPM) and temperatures
of Acer Nitro laptops with live history graphs, themes, and optional fan control
on verified hardware (Acer Nitro AN515-44).

%package ec-reader
Summary:        Read-only Acer EC fan RPM publisher service
License:        GPL-3.0-or-later
Requires:       %{name} = %{version}-%{release}
Requires:       python3
Requires:       kmod
Conflicts:      %{name}-dkms

%description ec-reader
Publishes read-only CPU/GPU fan RPM from ec_sys (write_support=0) for
Acer Nitro AN515-44 without compiling a kernel module.

%package dkms
Summary:        AN515-44 DKMS hwmon driver and bounded fan control service
License:        GPL-2.0-only AND GPL-3.0-or-later
Requires:       %{name} = %{version}-%{release}
Requires:       dkms
Requires:       python3
Recommends:     kernel-devel gcc make
Conflicts:      %{name}-ec-reader

%description dkms
Installs the AN515-44-restricted acer-nitro-ec-control DKMS hwmon kernel module
and the bounded root control service (Factory, Smart Autofan, Turbo, Manual).

%prep
%autosetup -n %{name}-%{version}

%build
# No build step required; Python/QML files and DKMS source are packaged directly.

%install
rm -rf %{buildroot}

# Base plasmoid
install -d -m 0755 %{buildroot}%{_datadir}/plasma/plasmoids/%{plasmoid_id}
cp -a package/. %{buildroot}%{_datadir}/plasma/plasmoids/%{plasmoid_id}/
find %{buildroot}%{_datadir}/plasma/plasmoids/%{plasmoid_id} \
    \( -name '__pycache__' -o -name '*.pyc' -o -name '*.pyo' \) -exec rm -rf {} +

# Read-only EC reader provider
install -D -m 0755 system/acer_nitro_ec_publisher.py \
    %{buildroot}/usr/libexec/acer-nitro-fan-monitor/ec-publisher.py
install -D -m 0644 system/acer-nitro-ec-reader.service \
    %{buildroot}/usr/lib/systemd/system/acer-nitro-ec-reader.service
install -D -m 0644 system/acer-nitro-ec-reader.modprobe \
    %{buildroot}%{_sysconfdir}/modprobe.d/acer-nitro-ec-reader.conf
install -D -m 0644 system/acer-nitro-ec-reader.modules \
    %{buildroot}%{_sysconfdir}/modules-load.d/acer-nitro-ec-reader.conf

# Advanced DKMS driver + fan control service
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
echo "Acer Nitro Fan Monitor Plasmoid installed to %{_datadir}/plasma/plasmoids/%{plasmoid_id}."
echo "If you previously installed a user-local copy, remove it so the system package takes effect:"
echo "  kpackagetool6 -t Plasma/Applet -r %{plasmoid_id}"

%post ec-reader
modprobe ec_sys write_support=0 >/dev/null 2>&1 || :
if [ -d /run/systemd/system ]; then
    systemctl daemon-reload >/dev/null 2>&1 || :
    systemctl enable acer-nitro-ec-reader.service >/dev/null 2>&1 || :
    systemctl restart acer-nitro-ec-reader.service >/dev/null 2>&1 || \
        systemctl start acer-nitro-ec-reader.service >/dev/null 2>&1 || :
fi

%preun ec-reader
if [ "$1" -eq 0 ] && [ -d /run/systemd/system ]; then
    systemctl stop acer-nitro-ec-reader.service >/dev/null 2>&1 || :
    systemctl disable acer-nitro-ec-reader.service >/dev/null 2>&1 || :
fi

%postun ec-reader
if [ "$1" -eq 0 ]; then
    rmdir /run/acer-nitro-fan-monitor 2>/dev/null || :
    [ -d /run/systemd/system ] && systemctl daemon-reload >/dev/null 2>&1 || :
fi

%post dkms
getent group acer-nitro-control >/dev/null 2>&1 || groupadd --system acer-nitro-control
if [ -n "${SUDO_USER:-}" ] && [ "${SUDO_USER}" != root ] && id "${SUDO_USER}" >/dev/null 2>&1; then
    usermod -aG acer-nitro-control "${SUDO_USER}" >/dev/null 2>&1 || :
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
echo "Ensure your desktop user is in acer-nitro-control, then log out and back in once:"
echo "  sudo usermod -aG acer-nitro-control \$USER"

%preun dkms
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

%postun dkms
if [ "$1" -eq 0 ]; then
    rmdir /run/acer-nitro-fan-monitor 2>/dev/null || :
    [ -d /run/systemd/system ] && systemctl daemon-reload >/dev/null 2>&1 || :
fi

%files
%license LICENSE
%doc README.md README.ru.md CHANGELOG.md
%{_datadir}/plasma/plasmoids/%{plasmoid_id}/

%files ec-reader
/usr/libexec/acer-nitro-fan-monitor/ec-publisher.py
/usr/lib/systemd/system/acer-nitro-ec-reader.service
%config(noreplace) %{_sysconfdir}/modprobe.d/acer-nitro-ec-reader.conf
%config(noreplace) %{_sysconfdir}/modules-load.d/acer-nitro-ec-reader.conf

%files dkms
/usr/src/%{dkms_name}-%{dkms_ver}/
/usr/libexec/acer-nitro-fan-monitor/fan_control_service.py
/usr/libexec/acer-nitro-fan-monitor/fan_control_client.py
/usr/lib/systemd/system/acer-nitro-fan-control.service
%config(noreplace) %{_sysconfdir}/modules-load.d/acer-nitro-ec-control.conf

%changelog
* Fri Jan 01 2027 sexol123 <https://github.com/sexol123/acer-nitro-fan-monitor-plasmoid> - 2.6.1-1
- Add RPM packaging alongside polling/wake-from-sleep fixes.
