"""The only part that runs as root, started through polkit.

  set NAME VALUE   writes one setting listed in the profile of this very device
  read             copies the input reports of its controller to the output, read only

It takes no path and no device from the caller: both come from the profile files,
which belong to root, and only for the model the firmware reports.
"""
import glob
import os
import select
import sys

from . import devices, settings

REPORT = 64


def find_hidraw(profile):
    wanted = profile["hidraw"]
    for entry in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        device = os.path.realpath(entry + "/device")
        if f"0000{wanted['vendor']}" in (devices.read(device + "/uevent") or "").upper() and devices.read(os.path.dirname(device) + "/bInterfaceNumber") == wanted["interface"]:
            return "/dev/" + os.path.basename(entry)
    return None


def copy_reports(profile):
    path = find_hidraw(profile)
    if not path:
        return 3
    source, listener = os.open(path, os.O_RDONLY), select.poll()
    listener.register(1, 0)
    while not listener.poll(0):  # nobody reads any more: the window is gone, and so are we
        if select.select([source], [], [], 2)[0]:
            report = os.read(source, REPORT)
            try:
                os.write(1, report.ljust(REPORT, b"\0"))
            except BrokenPipeError:
                return 0
    return 0


def main(arguments):
    profile = devices.detect()
    if not profile:
        return 2
    if arguments == ["read"]:
        return copy_reports(profile)
    if len(arguments) == 3 and arguments[0] == "set":
        try:
            settings.write(profile, arguments[1], arguments[2])
            return 0
        except (settings.Refused, OSError) as error:
            print(error, file=sys.stderr)
            return 1
    print(__doc__, file=sys.stderr)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
