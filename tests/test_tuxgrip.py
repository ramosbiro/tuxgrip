import http.client
import json
import math
import os
import struct
import tempfile
import unittest
from unittest import mock

from tuxgrip import devices, legion_go, server, settings
from tuxgrip.orientation import Orientation


def fake_tree(folder, profile):
    """A driver made of plain files."""
    files = {"device/rumble_intensity_index": "off low medium high", "effect_index": "monocolor breathe chroma rainbow", "device/fps_mode_dpi_index": "500 800", "device/touchpad/vibration_intensity_index": "off low"}
    files.update({entry["path"]: "" for entry in profile["settings"].values()})
    files.update({"device/rumble_intensity": "low", "multi_intensity": "10 20 30", "device/firmware_version": "1.2"})
    for path, content in files.items():
        path = os.path.join(folder, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            file.write(content)


def report(**changes):
    data = bytearray(64)
    data[0], data[2] = 0x04, 0x74
    data[14:18] = b"\x80" * 4
    data[25] = 0x80
    for index, value in changes.items():
        data[int(index[1:])] = value
    return bytes(data)


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.profile = dict(next(p for p in devices.profiles() if p["id"] == "legion-go"), root=self.folder)
        fake_tree(self.folder, self.profile)


class DevicesTest(Base):
    def test_profiles_are_complete(self):
        for profile in devices.profiles():
            self.assertTrue(os.path.exists(os.path.join(devices.FOLDER, profile["drawing"])), profile["id"])
            self.assertIn(profile["reader"], server.READERS)
            for name, setting in profile["settings"].items():
                self.assertIn(setting["kind"], ("switch", "choice", "color", "range", "calibration"), name)
                self.assertFalse(setting["path"].startswith("/") or ".." in setting["path"], name)

    def test_detection(self):
        for product, expected in (("83E1", "legion-go"), ("83N6", None)):
            for name, text in (("sys_vendor", "LENOVO"), ("product_name", product)):
                with open(os.path.join(self.folder, name), "w", encoding="utf-8") as file:
                    file.write(text + "\n")
            found = devices.detect(self.folder)
            self.assertEqual(found and found["id"], expected)


class SettingsTest(Base):
    def test_good_values_are_written(self):
        for name, value in (("rumble", "high"), ("light_color", "100 0 55"), ("light_brightness", "40"), ("left_gyro", "true"), ("left_calibrate_stick", "start")):
            settings.write(self.profile, name, value)
            self.assertEqual(devices.read(settings.path_of(self.profile, name)), value)

    def test_everything_else_is_refused(self):
        for name, value in (("rumble", "huge"), ("light_color", "100 0"), ("light_color", "300 0 0"), ("light_brightness", "101"), ("light_brightness", "-1"), ("left_gyro", "1; reboot"),
                            ("left_calibrate_stick", "erase"), ("../../etc/passwd", "x"), ("rumble", "low\nhigh"), ("nothing", "true")):
            with self.assertRaises(settings.Refused, msg=(name, value)):
                settings.write(self.profile, name, value)

    def test_missing_settings_come_empty(self):
        os.remove(settings.path_of(self.profile, "mouse_dpi"))
        state = settings.state(self.profile)
        self.assertIsNone(state["settings"]["mouse_dpi"]["value"])
        self.assertEqual((state["settings"]["rumble"]["value"], state["facts"]["firmware_base"]), ("low", "1.2"))


class ReaderTest(unittest.TestCase):
    def test_buttons_sticks_and_triggers(self):
        event = legion_go.Reader().decode(report(b19=0x80, b14=255, b15=0, b22=255), 0)
        self.assertEqual(event["b"], {"South": 1})
        self.assertEqual((event["LX"], event["LY"], event["LT"], event["RX"]), (1.0, -1, 1.0, 0.0))

    def test_a_squeezed_trigger_does_not_move_the_stick(self):
        self.assertEqual(legion_go.Reader().decode(report(b15=117, b22=255), 0)["LY"], 0.0)
        self.assertNotEqual(legion_go.Reader().decode(report(b15=117), 0)["LY"], 0.0)

    def test_the_wheel_ignores_its_echo(self):
        reader = legion_go.Reader()
        self.assertEqual([reader.decode(report(b25=v), i)["wheel"] for i, v in enumerate((0x80, 0x81, 0xFF, 0x80, 0xFF))], [0, 1, 0, 0, -1])

    def test_other_reports_are_ignored(self):
        self.assertIsNone(legion_go.Reader().decode(report(b2=0x10), 0))


class OrientationTest(unittest.TestCase):
    def turn(self, gyro, seconds, accel=(0, 0, 4096)):
        o, now = Orientation(), 0.0
        while now < 1:
            o.step((0, 0, 4096), (5, -3, 2), now)  # at rest, with some drift
            now += .01
        for _ in range(round(seconds / .01)):
            found = o.step(accel, tuple(g + d for g, d in zip(gyro, (5, -3, 2))), now)
            now += .01
        return found

    def test_at_rest_nothing_moves(self):
        found = self.turn((0, 0, 0), 5)
        self.assertTrue(all(abs(found[k]) < .2 for k in ("pitch", "roll", "yaw")), found)

    def test_a_quarter_turn(self):
        found = self.turn((0, 0, 90 / .07), 1)  # 90 degrees per second around the vertical
        self.assertAlmostEqual(abs(found["yaw"]), 90, delta=1.5)
        self.assertLess(math.hypot(found["pitch"], found["roll"]), 1)


class ServerTest(Base):
    def setUp(self):
        super().setUp()
        address = server.start(self.profile)
        self.port, self.token = int(address.split(":")[2].split("/")[0]), address.split("#")[1]

    def ask(self, path, body=None, token=None, host=None):
        link = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        link.request("POST" if body is not None else "GET", path, body, {"X-Token": token or "", "Host": host or f"127.0.0.1:{self.port}"})
        answer = link.getresponse()
        content = answer.read()
        link.close()
        return answer.status, content

    def test_only_with_the_token_and_our_name(self):
        self.assertEqual(self.ask("/api/state")[0], 403)
        self.assertEqual(self.ask("/api/state", token=self.token, host="evil.example")[0], 403)
        status, content = self.ask("/api/state", token=self.token)
        self.assertEqual((status, json.loads(content)["device"]["name"]), (200, "Legion Go"))
        self.assertEqual(self.ask("/api/set", b'{"name":"rumble","value":"high"}')[0], 403)

    def test_setting(self):
        self.assertEqual(self.ask("/api/set", b'{"name":"rumble","value":"high"}', self.token)[0], 200)
        self.assertEqual(devices.read(settings.path_of(self.profile, "rumble")), "high")
        for bad in (b'{"name":"rumble","value":"x"}', b"[]", b"junk"):
            self.assertEqual(self.ask("/api/set", bad, self.token)[0], 400)

    def test_files(self):
        self.assertEqual([self.ask(p)[0] for p in ("/", "/app.js", "/legion-go.svg", "/../server.py", "/server.py", "/legion-go.json")], [200, 200, 200, 404, 404, 404])

    def test_events_flow_from_the_controller(self):
        stream = os.path.join(self.folder, "stream")
        with open(stream, "wb") as file:
            file.write(report(b19=0x80) + report(b19=0) + struct.pack("64x"))
        with mock.patch.object(server, "helper_command", lambda *a: ["cat", stream]):
            events = [e for e in server.Controller(self.profile).events() if e]
        self.assertEqual([e.get("b", e.get("error")) for e in events], [{"South": 1}, {}, "not_found"])


if __name__ == "__main__":
    unittest.main()
