# Changelog

This project follows [semantic versioning](https://semver.org).

## 0.3.0 (2027-01-01)

- **Icon in the notification area**, beside the clock: a touch opens TuxJoy, and the right button goes straight to the live test, the gyroscope or the calibration. Turn it on in Settings, the first card. It is a small process of its own, so the window does not stay in memory.
- `tuxjoy --tab calibration` opens at that page.
- The icon follows the colors of the panel, in KDE Plasma and in the other desktops that show these icons. GNOME needs the AppIndicator extension, and the settings have the link there.

## 0.2.0 (2026-12-31)

- New name: TuxGrip is now TuxJoy. The new package takes the place of the old one; the command is `tuxjoy`.

## 0.1.2 (2026-12-31)

- Clearer wording in Portuguese.

## 0.1.1 (2026-12-29)

- The window never opens larger than the screen.

## 0.1.0 (2026-12-16)

First public version, a beta, with the Legion Go (Z1 Extreme).

- Live test on a drawing of the device, front and back.
- Lights, vibration, touchpad and mouse sensitivity.
- Calibration of sticks, triggers and gyroscope.
- Gyroscope of both controllers.
- Simulated device with `--demo`, which a controller connected to the computer can move.
- English, Portuguese and Spanish.
