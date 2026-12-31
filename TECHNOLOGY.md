# TuxGrip: how it is made

[Português](TECNOLOGIA.md) · [Back to the README](README.md)

TuxGrip tests, sets up and calibrates the built-in controllers of Linux gaming handhelds, on a drawing of the device itself. The hard part is that the raw input reports and the driver settings belong to root, while the interface is a web page. The project joins the two without giving the page, or the program that serves it, any administrator power beyond a closed list of settings.

This document describes version 0.1.2, a beta.

## Stack

| Layer | Technology | Why |
|---|---|---|
| Program | Python 3.10 or later, standard library only | Already present in the target systems; nothing to compile |
| Controller input | hidraw, 64-byte reports | Gives the rear buttons, the wheel, the touchpad and both motion sensors in one place |
| Settings | sysfs files of the Legion Go HID driver | The kernel driver validates and talks to the hardware |
| Permissions | polkit and a small helper | Only the helper runs as root, and only for the active local session |
| Orientation | Mahony filter in pure Python | Joins gyroscope and accelerometer with little code and no dependency |
| Transport | Local HTTP server and Server-Sent Events | One-way, low-latency stream with no library on either side |
| Interface | HTML, CSS, JavaScript and SVG, with no framework | The same page runs in the window, in a browser and on the website |
| Window | GTK 3 and WebKitGTK, optional | Without them the page opens in the default browser |
| Packages | deb, rpm and PKGBUILD | The families used on handhelds and desktops |

## Architecture

```mermaid
flowchart LR
  FW["Firmware model (DMI)"] --> PROFILE["Device profile (JSON)"]
  PROFILE --> SERVER["Local server (user)"]
  PROFILE --> HELPER["Helper (root, polkit)"]
  HID["Controller (hidraw)"] -->|"64-byte reports"| HELPER
  HELPER -->|"pipe, read only"| READER["Reader and Mahony filter"]
  READER --> SERVER
  SERVER -->|"Server-Sent Events"| PAGE["Page: HTML and SVG"]
  PAGE -->|"name and value"| SERVER
  SERVER -->|"name and value"| HELPER
  HELPER --> SYSFS["Driver settings (sysfs)"]
```

The program reads the model from the firmware and picks a profile. The profile names the drawing, the report reader, the controller interface and each setting with its type. The page receives this state and builds only the cards that the device and its kernel offer.

There are two processes. The first runs as the user: it serves the page, decodes the reports and computes the orientation. The second is the helper, started by polkit. It copies the reports of one controller to a pipe or writes one setting, and nothing else.

## Engineering decisions

**1. The privileged helper never accepts a path.**
Problem: a root program that receives "write this value to this file" is a way to write anywhere. Solution: [`helper.py`](tuxgrip/helper.py) accepts only `read` or `set NAME VALUE`. Paths, names and accepted values come from the installed profile, chosen by the model that the firmware reports. Consequence: the caller can only ask for what the profile already allows. The installed files belong to root, so there is no installation mode in the home folder.

**2. The same validation on both sides.**
Problem: checking only in the interface protects nothing, and two sets of rules drift apart. Solution: [`settings.py`](tuxgrip/settings.py) is used by the server and by the helper. It knows five types: switch, choice, range, color and calibration. For choices, the accepted list is read from the driver at that moment. Consequence: an invalid value is refused before the privilege request and again after it.

**3. A new device is data, not code.**
Problem: each handheld has other buttons, drivers and settings. Solution: a [JSON profile](tuxgrip/devices/legion-go.json) and an SVG drawing describe the model. In the SVG, each button carries the name used by the reader. Consequence: a model that uses a known report format needs no change in the program. A new format needs one [reader module](tuxgrip/legion_go.py).

**4. The process of root ends by itself.**
Problem: the program runs as the user and cannot stop a process of root when the window closes. Solution: the helper watches its own output and leaves when nobody reads it any more. Consequence: no privileged process is left behind, and no extra permission is needed to stop it.

**5. Buttons at once, sensors at 60 Hz.**
Problem: the motion sensors change in every report, and sending all of them would flood the page. Solution: [`server.py`](tuxgrip/server.py) compares the event without the gyroscope. A change in a button, stick or trigger is sent immediately; when only the sensors changed, the limit is 60 updates per second. Consequence: quick presses are not lost and the page has less to draw.

**6. Corrections taken from how the hardware behaves.**
Problem: a trigger pressed to the end moves the stick beside it a little, and the wheel may send an echo in the opposite direction. Solution: the reader ignores small stick movements while the trigger is pressed, and counts only the first value of the wheel after a rest. Consequence: the live test shows what the person did. Each case has a test.

**7. Orientation that does not drift at rest.**
Problem: a gyroscope alone accumulates error. Solution: [`orientation.py`](tuxgrip/orientation.py) measures the drift during the first 0.8 s at rest and refines it at each new rest. The accelerometer corrects the tilt, except while the device is shaken. Consequence: an automated test turns the simulated sensor by 90 degrees and accepts an error of up to 1.5 degrees.

## Numbers

Measured in the repository at version 0.1.2.

| What was counted | Value |
|---|---|
| Python modules in `tuxgrip/` | 8 |
| Lines of Python in `tuxgrip/` | 556 |
| Lines of JavaScript, HTML and CSS in `tuxgrip/web/` | 356 |
| Automated tests executed by `make check` | 15 |
| Settings described in the Legion Go profile | 20 |
| Interface languages | 3 |
| Mandatory Python dependencies outside the standard library | 0 |

## Quality and releases

- The tests use a driver made of ordinary files and artificial reports. They cover detection, accepted and refused values, decoding, orientation, the access token and the event stream.
- The CI runs the tests on Python 3.10, 3.12 and 3.14, and checks that the page on the website is the same as the one in the program.
- A version tag builds the deb and rpm packages and publishes them with a `SHA256SUMS` file and the notes of the changelog.
- `tuxgrip --demo` simulates the device in the page, and `tuxgrip --doctor` prints the data needed for a report.
- There is no automatic update: new versions are installed by hand.

## Privacy and security

- The program collects nothing and does not use the internet. Links to the outside open in the browser of the system.
- The server listens only on `127.0.0.1`, on a port chosen at each start. Each request to the interface of the program needs a random token and the expected host name.
- The page has a Content Security Policy that only allows its own files.
- polkit allows the helper without a password for the active local session, and denies it to inactive and remote sessions. This is the permission needed to read the controller and write its settings.
- The input reports are opened read only.

See [SECURITY.md](SECURITY.md) for the policy and the way to report a problem.

## Known limits

- Only the first Lenovo Legion Go (Z1 Extreme, model 83E1) has a profile. Other models are planned.
- The published version has not been recorded as tested on a real Legion Go. What was tried is in [TESTED.md](docs/TESTED.md): a private tool from which it grew, on the device, and version 0.1.0 with a simulated one.
- The settings need the Legion Go driver of the OGC kernel. Without it, those cards do not appear.
- The horizontal rotation has no absolute reference, because the sensors used have no compass.
- The packages carry no signature of their own; `SHA256SUMS` allows checking the download.

## License and credits

- TuxGrip: [GPL-3.0-or-later](LICENSE).
- [InputPlumber](https://github.com/ShadowBlip/InputPlumber) (GPL-3.0, as noted in the source): the meaning of the bits of the report and the scale of the gyroscope were learned from it. The code here is a separate implementation.
- GTK 3, WebKitGTK, PyGObject and polkit are used from the system and are not distributed with the project.
- The website uses the Unbounded and Instrument Sans fonts, [SIL Open Font License 1.1](docs/fontes). The program itself includes no font.

Independent project, not affiliated with any manufacturer.
