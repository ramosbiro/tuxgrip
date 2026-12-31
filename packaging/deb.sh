#!/bin/sh
# Builds dist/tuxjoy_<version>_all.deb. Needs only dpkg-deb.
set -e
version=$1 root=build/deb
rm -rf "$root"; mkdir -p "$root/DEBIAN" dist
make -s install DESTDIR="$PWD/$root"
gzip -9n "$root/usr/share/man/man1/tuxjoy.1"
install -Dm644 packaging/copyright "$root/usr/share/doc/tuxjoy/copyright"
gzip -9nc CHANGELOG.md > "$root/usr/share/doc/tuxjoy/NEWS.gz"
cat > "$root/DEBIAN/control" <<EOF
Package: tuxjoy
Version: $version
Architecture: all
Maintainer: Leandro Ramos <ramosbiro@users.noreply.github.com>
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Depends: python3 (>= 3.10), pkexec | policykit-1
Replaces: tuxgrip (<< 0.2.0)
Conflicts: tuxgrip
Provides: tuxgrip
Recommends: python3-gi, gir1.2-gtk-3.0, gir1.2-webkit2-4.1
Section: utils
Priority: optional
Homepage: https://ramosbiro.github.io/tuxjoy/
Description: set up and test the controllers of Linux handhelds
 TuxJoy shows a drawing of your own handheld that reacts to every button, stick
 and trigger, and sets up its lights, vibration, touchpad and calibration. The
 first supported device is the Legion Go.
EOF
dpkg-deb --root-owner-group -Zxz --build "$root" "dist/tuxjoy_${version}_all.deb"
