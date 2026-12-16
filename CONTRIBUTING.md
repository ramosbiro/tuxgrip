# Contributing to TuxGrip

English or Portuguese, both are fine.

    python3 -m tuxgrip --demo   # run it with a simulated device
    make check                  # test it

Only the standard library of Python, and no build step for the page.

## Tell us how it went

Open an issue with the output of `tuxgrip --doctor`. Success counts too: it goes into [docs/TESTED.md](docs/TESTED.md).

## Add a device

1. **Data file**, `tuxgrip/devices/<model>.json`. Copy `legion-go.json` and change:
   - `match`: what `/sys/class/dmi/id` says on that model;
   - `root` and `settings`: where its driver keeps each setting, and of which kind: `switch`, `choice`, `range`, `color` or `calibration`. Leave out what it does not have, and the page leaves it out too;
   - `hidraw`: USB vendor and interface of its controller.
2. **Drawing**, `tuxgrip/devices/<model>.svg`. Line art of your own, without logos, that shows where each button really is. Give each button the attribute `data-b` with the name the reader uses (`South`, `LeftBumper`, `DPadUp`…). The sticks need the ids `cap-L`, `cap-L2`, `cap-R` and `cap-R2`, their light rings `ringL` and `ringR`.
3. **Reader**, only if its input report is new: a module like `tuxgrip/legion_go.py` with `SIZE` and a `Reader` whose `decode()` returns the same names.
4. **Test** in `tests/`, with a report of the real device.

Please try it on the real device before opening the pull request, and say what you could not try.

| File | Job |
|---|---|
| `helper.py` | the only part that runs as root |
| `settings.py` | which values each setting accepts |
| `server.py` | serves the page to this computer |
| `legion_go.py`, `orientation.py` | input report, gyroscope |
| `web/` | the page; `web/texts.js` has the translations |
