#!/bin/sh
# Builds dist/tuxjoy-<version>-1.noarch.rpm. Needs rpmbuild.
set -e
version=$1 top=$PWD/build/rpm
rm -rf "$top"; mkdir -p "$top/SOURCES"
cp "dist/tuxjoy-$version.tar.gz" "$top/SOURCES/"
rpmbuild -bb --nodeps --define "_topdir $top" --define "tux_version $version" packaging/tuxjoy.spec
cp "$top"/RPMS/noarch/*.rpm dist/
