# Build from the repository root: packaging/rpm/build-rpm.sh (the package lands in dist/).
Name:           laptux
Version:        0.2.0
Release:        1%{?dist}
Summary:        Laptop control center for Linux
License:        GPL-3.0-or-later
URL:            https://github.com/aangandhika/laptux
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  make gettext systemd-rpm-macros
Requires:       python3 >= 3.11 python3-gobject gtk4 libadwaita >= 1.4 polkit
Recommends:     tuned-ppd fwupd

%description
A community-made control center for laptops on Linux. It reads and changes
battery charge limits (Conservation mode, Rapid Charge, start/stop thresholds),
can charge to full while the laptop is off, and changes power modes, keyboard
backlight, Fn Lock, Always-on USB, fans and hybrid GPU mode. It shows battery
health and diagnostics. Lenovo, MSI, ASUS, Dell, HP, Acer, Samsung, Huawei,
HONOR, Framework and Gigabyte laptops are supported today. Not affiliated with
any laptop manufacturer.

%prep
%autosetup

%build
make build

%install
make install DESTDIR=%{buildroot} PREFIX=%{_prefix} UNITDIR=%{_unitdir}

%post
%systemd_post laptux-restore.service laptux-shutdown.service

%preun
%systemd_preun laptux-restore.service laptux-shutdown.service

%postun
%systemd_postun laptux-restore.service laptux-shutdown.service

%files
%license LICENSE
%doc README.md data/polkit/50-laptux.rules
%{_bindir}/laptux
%{_bindir}/laptux-gui
%{_prefix}/lib/laptux/
%{_libexecdir}/laptux/
%{_datadir}/laptux/
%{_datadir}/applications/io.github.aangandhika.Laptux.desktop
%{_datadir}/metainfo/io.github.aangandhika.Laptux.metainfo.xml
%{_datadir}/icons/hicolor/scalable/apps/io.github.aangandhika.Laptux.svg
%{_datadir}/locale/*/LC_MESSAGES/laptux.mo
%{_datadir}/polkit-1/actions/io.github.aangandhika.Laptux.policy
%{_unitdir}/laptux-restore.service
%{_unitdir}/laptux-shutdown.service
%{_prefix}/lib/systemd/system-sleep/laptux
