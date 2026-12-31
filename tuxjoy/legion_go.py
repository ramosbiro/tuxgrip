"""Input report of the first Legion Go (hidraw, interface 2, report 0x04).

The meaning of each bit and the scale of the gyroscope follow the reverse
engineering of the InputPlumber project (GPL-3.0); this is a separate implementation.
"""
import struct

from .orientation import Orientation

SIZE = 64
# least significant bit first
BUTTONS = {
    18: ("DPadRight", "DPadLeft", "DPadDown", "DPadUp", "RightStick", "LeftStick", "QuickAccess", "Guide"),
    19: ("RightTriggerBtn", "RightBumper", "LeftTriggerBtn", "LeftBumper", "North", "West", "East", "South"),
    20: ("Start", "Select", "RightPaddle2", "RightPaddle3", "M1", "RightPaddle1", "LeftPaddle2", "LeftPaddle1"),
    21: (None, None, None, None, None, None, None, "Wheel"),
}


def is_input(report):
    """Other 0x04 reports are answers to settings and would zero the sticks."""
    return len(report) >= 60 and report[0] == 0x04 and report[2] == 0x74


def _axis(raw):
    value = (raw - 128) / 127
    return 0.0 if abs(value) < .03 else round(max(-1, value), 3)


def _stick(report, x, y, trigger, leak):
    """A trigger pressed to the end pulls the stick next to it a little: hardware crosstalk, measured up to `leak`."""
    sx, sy = _axis(report[x]), _axis(report[y])
    return (0.0, 0.0) if trigger > .3 and abs(sx) < leak and abs(sy) < leak else (sx, sy)


class Reader:
    def __init__(self):
        self.left, self.right, self._wheel = Orientation(), Orientation(), 0

    def zero(self):
        self.left.zero()
        self.right.zero()

    def decode(self, report, now):
        """One report as the page wants it, or None when it is not input."""
        if not is_input(report):
            return None
        buttons = {name: 1 for byte, names in BUTTONS.items() for bit, name in enumerate(names) if name and report[byte] >> bit & 1}
        lt, rt = round(report[22] / 255, 3), round(report[23] / 255, 3)
        lx, ly = _stick(report, 14, 15, lt, .12)
        rx, ry = _stick(report, 16, 17, rt, .06)
        wheel = report[25] - 128 if report[25] else 0
        if 64 <= wheel <= 127:
            wheel -= 128
        # only the first value after a rest counts: an echo in the other direction may follow
        turned, self._wheel = 0 if self._wheel and wheel else wheel, wheel
        tx, ty = struct.unpack_from(">HH", report, 26)
        touch = None
        if tx or ty:
            touch = [round(tx / 500 - 1, 3), round(ty / 500 - 1, 3)]
            buttons["TouchpadTouch"] = 1
        left, right = struct.unpack_from(">6h", report, 35), struct.unpack_from(">6h", report, 48)
        # axes measured by moving the device: both sensors agree as one rigid body
        gyro = {"L": self.left.step((-left[0], left[2], left[1]), (-left[3], left[5], left[4]), now),
                "R": self.right.step((-right[1], right[2], -right[0]), (-right[4], right[5], -right[3]), now)}
        return {"b": buttons, "LT": lt, "RT": rt, "LX": lx, "LY": ly, "RX": rx, "RY": ry, "wheel": turned, "touch": touch, "gyro": gyro}
