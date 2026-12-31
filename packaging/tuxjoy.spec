Name:           tuxjoy
Version:        %{tux_version}
Release:        1
Summary:        Set up and test the controllers of Linux handhelds
License:        GPL-3.0-or-later
URL:            https://ramosbiro.github.io/tuxjoy/
Source0:        tuxjoy-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  make
Requires:       python3 >= 3.10
Requires:       polkit
Obsoletes:      tuxgrip < 0.2.0
Provides:       tuxgrip = %{version}
# openSUSE splits PyGObject and the typelibs, and names them differently
Recommends:     python3-gobject
Recommends:     (typelib-1_0-Gtk-3_0 if openSUSE-release else gtk3)
Recommends:     (typelib-1_0-WebKit2-4_1 if openSUSE-release else webkit2gtk4.1)

%global __python %{nil}
%global __brp_python_bytecompile %{nil}

%description
TuxJoy shows a drawing of your own handheld that reacts to every button, stick
and trigger, and sets up its lights, vibration, touchpad and calibration. The
first supported device is the Legion Go.

%prep
%setup -q

%install
make install DESTDIR=%{buildroot}

%files
%license LICENSE
%doc README.md CHANGELOG.md
/usr/bin/tuxjoy
/usr/libexec/tuxjoy-helper
/usr/share/tuxjoy
/usr/share/polkit-1/actions/*.policy
/usr/share/applications/*.desktop
/usr/share/icons/hicolor/scalable/apps/*.svg
/usr/share/metainfo/*.xml
/usr/share/man/man1/tuxjoy.1*
