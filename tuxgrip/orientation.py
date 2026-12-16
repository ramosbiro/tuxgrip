"""Orientation from a gyroscope and an accelerometer (Mahony filter).

Body axes: x to the right, y into the screen, z up. The drift of the gyroscope is
measured while the device rests, right after zero(), and refined whenever it rests again.
"""
import math

SCALE = .07 * math.pi / 180   # radians per second and unit
PULL = .8                     # how fast the accelerometer corrects the tilt, per second
REST = .8                     # seconds of rest to measure the drift
GRAVITY = 4096                # units


def _length(v):
    return math.sqrt(sum(x * x for x in v)) or 1


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _orthonormal(r):
    """Gram-Schmidt on the columns, so that rounding errors do not pile up."""
    x = [r[i][0] for i in range(3)]
    size = _length(x)
    x = [v / size for v in x]
    y = [r[i][1] for i in range(3)]
    along = _dot(x, y)
    y = [y[i] - along * x[i] for i in range(3)]
    size = _length(y)
    y = [v / size for v in y]
    z = _cross(x, y)
    return [[x[i], y[i], z[i]] for i in range(3)]


class Orientation:
    def __init__(self):
        self.zero()

    def zero(self):
        self._r = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
        self._up, self._drift, self._samples = None, [0.0] * 3, []
        self._start = self._last = None
        self._turned, self._yaw = 0.0, None

    def step(self, accel, gyro, now):
        if self._start is None:
            self._start = self._last = now
        dt, self._last = min(.05, now - self._last), now
        size = _length(accel)
        if now - self._start < REST:
            self._samples.append(gyro)
            self._up = [x / size for x in accel]
            return None
        if self._samples:
            self._drift = [sum(column) / len(self._samples) for column in zip(*self._samples)]
            self._samples = []
        if max(abs(g - d) for g, d in zip(gyro, self._drift)) < 12:
            self._drift = [d * .995 + g * .005 for g, d in zip(gyro, self._drift)]
        speed = [(g - d) * SCALE for g, d in zip(gyro, self._drift)]
        r, up = self._r, self._up
        if abs(size / GRAVITY - 1) < .35:  # shaken, the accelerometer is no plumb line
            error = _cross([x / size for x in accel], [sum(r[k][i] * up[k] for k in range(3)) for i in range(3)])
            speed = [s + PULL * e for s, e in zip(speed, error)]
        x, y, z = (s * dt for s in speed)
        turn = [[1, -z, y], [z, 1, -x], [-y, x, 1]]
        r = self._r = _orthonormal([[sum(r[i][k] * turn[k][j] for k in range(3)) for j in range(3)] for i in range(3)])
        # around the true vertical, not around the axis of a tilted device
        right = [r[i][0] for i in range(3)]
        flat, start = [right[i] - _dot(right, up) * up[i] for i in range(3)], [(i == 0) - up[0] * up[i] for i in range(3)]
        yaw = math.degrees(math.atan2(_dot(_cross(start, flat), up), _dot(start, flat)))
        if self._yaw is not None:
            self._turned += (yaw - self._yaw + 180) % 360 - 180
        self._yaw = yaw
        return {"pitch": round(math.degrees(math.atan2(r[1][2], r[2][2])), 1), "roll": round(math.degrees(math.atan2(r[0][2], r[2][2])), 1), "yaw": round(-self._turned, 1)}
