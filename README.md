<p align="center"><img src="data/io.github.ramosbiro.TuxGrip.svg" width="96" alt=""></p>
<h1 align="center">TuxGrip</h1>
<p align="center">The controllers of your Linux handheld: live test, settings and calibration, on a drawing of your own device.<br>
<a href="https://ramosbiro.github.io/tuxgrip/">Try it in the browser</a> · <a href="https://github.com/ramosbiro/tuxgrip/releases/latest">Download</a> · <a href="README.pt-BR.md">Português</a></p>

![TuxGrip with the Legion Go](docs/shots/live.png)

- **Live test.** Front and back react to every button; bars show the travel of triggers and sticks.
- **Calibration** of sticks, triggers and gyroscope, stored in the controllers themselves.
- **Lights.** Effect, color, brightness and speed, with the drawing lit like the device.
- **Gyroscope** of both controllers, with the drift of the sensor corrected.
- **Vibration, touchpad and mouse mode.**
- English, Portuguese and Spanish. No internet, no account.

## Supported devices

| Device | State |
|---|---|
| Lenovo Legion Go (Z1 Extreme) | beta: [what has been tried](docs/TESTED.md) |
| Legion Go 2, Legion Go S, ROG Ally, ROG Ally X, Steam Deck | planned |

TuxGrip adapts as a whole to the device it runs on: drawing, buttons and settings. A new model is [one data file and one drawing](CONTRIBUTING.md#add-a-device).

The settings need the Legion Go driver of the OGC kernel, included in Bazzite and other handheld systems. `tuxgrip --doctor` tells whether yours has it.

## Install

Download the package from the [latest release](https://github.com/ramosbiro/tuxgrip/releases).

| System | Command |
|---|---|
| Bazzite | `sudo rpm-ostree install ./tuxgrip-*.noarch.rpm`, then restart |
| Nobara, Fedora | `sudo dnf install ./tuxgrip-*.noarch.rpm` |
| CachyOS, Arch | `makepkg -si` with [this PKGBUILD](packaging/PKGBUILD) |
| Debian, Ubuntu | `sudo apt install ./tuxgrip_*_all.deb` |

No handheld at hand? `tuxgrip --demo` simulates one.

## Made with

Python 3 and its standard library read the controller through hidraw and write the driver settings through sysfs. A Mahony filter turns gyroscope and accelerometer into orientation. The screen is HTML, CSS and JavaScript with an SVG drawing, shown in a GTK 3 window with WebKitGTK or, without it, in your browser. polkit takes care of permissions: see [SECURITY.md](SECURITY.md).

The meaning of each bit of the controller and the scale of the gyroscope were learned from [InputPlumber](https://github.com/ShadowBlip/InputPlumber). Thank you!

## Family

[TuxKeys](https://github.com/ramosbiro/tuxkeys) is the on-screen keyboard, [TuxVolt](https://github.com/ramosbiro/tuxvolt) controls the hardware.

## License

[GPL-3.0-or-later](LICENSE). Not affiliated with any manufacturer. Trademarks belong to their owners and only identify the devices.
