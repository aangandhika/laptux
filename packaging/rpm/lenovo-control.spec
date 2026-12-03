# Build: rpmbuild -bb --define "_sourcedir $(pwd)" packaging/rpm/lenovo-control.spec
# (run from the repository root, after `git archive --prefix=lenovo-control-0.1.0/ -o lenovo-control-0.1.0.tar.gz HEAD`)
Name:           lenovo-control
Version:        0.1.0
Release:        1%{?dist}
Summary:        Battery, power and device settings for Lenovo laptops
License:        GPL-3.0-or-later
URL:            https://github.com/aangandhika/lenovo-control
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  make gettext systemd-rpm-macros
Requires:       python3 >= 3.11 python3-gobject gtk4 libadwaita >= 1.4 polkit
Recommends:     tuned-ppd fwupd

%description
A community-made control center for Lenovo laptops on Linux, inspired by
Lenovo Vantage: Conservation mode, Rapid Charge, charge thresholds, battery
health, power modes, Fn Lock, Always-on USB, keyboard backlight, hybrid GPU
status and diagnostics. Not affiliated with Lenovo.

%prep
%autosetup

%build
make build

%install
make install DESTDIR=%{buildroot} PREFIX=%{_prefix} UNITDIR=%{_unitdir}

%post
%systemd_post lenovo-control-restore.service

%preun
%systemd_preun lenovo-control-restore.service

%postun
%systemd_postun lenovo-control-restore.service

%files
%license LICENSE
%doc README.md data/polkit/50-lenovo-control.rules
%{_bindir}/lenovoctl
%{_bindir}/lenovo-control
%{_prefix}/lib/lenovo-control/
%{_libexecdir}/lenovo-control/
%{_datadir}/lenovo-control/
%{_datadir}/applications/io.github.lenovocontrol.LenovoControl.desktop
%{_datadir}/metainfo/io.github.lenovocontrol.LenovoControl.metainfo.xml
%{_datadir}/icons/hicolor/scalable/apps/io.github.lenovocontrol.LenovoControl.svg
%{_datadir}/locale/*/LC_MESSAGES/lenovo-control.mo
%{_datadir}/polkit-1/actions/io.github.lenovocontrol.policy
%{_unitdir}/lenovo-control-restore.service
%{_prefix}/lib/systemd/system-sleep/lenovo-control
