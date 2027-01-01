"""Serves the page to this computer only, and only to whoever has the token of this run."""
import http.server
import json
import os
import secrets
import select
import socketserver
import subprocess
import sys
import threading
import time

from . import __version__, devices, legion_go, settings

try:
    from . import tray
except ImportError:  # without PyGObject the page opens in the browser, and there is no icon
    tray = None

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml"}
READERS = {"legion_go": legion_go}
HELPER = "/usr/libexec/tuxjoy-helper"
RATE = 1 / 60   # seconds between updates of the page when only the sensors changed


def helper_command(*arguments):
    if os.geteuid() == 0:
        return [sys.executable, "-m", "tuxjoy.helper", *arguments]
    return ["pkexec", HELPER, *arguments]


class Controller:
    def __init__(self, profile):
        self.profile, self.reader = profile, None

    def set(self, name, value):
        value = settings.check(self.profile, name, value)
        try:
            settings.write(self.profile, name, value)
        except PermissionError:
            done = subprocess.run(helper_command("set", name, value), capture_output=True, text=True, timeout=60)
            if done.returncode:
                raise OSError(done.stderr.strip() or "not allowed")

    def events(self):
        """Yields what the page draws, or None now and then to notice that nobody listens any more."""
        module = READERS[self.profile["reader"]]
        self.reader = module.Reader()
        source = subprocess.Popen(helper_command("read"), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        sent, before = 0, None
        try:
            while True:
                if not select.select([source.stdout], [], [], 2)[0]:
                    yield None
                    continue
                report = source.stdout.read(module.SIZE)
                if len(report) < module.SIZE:
                    yield {"error": "not_found"}
                    return
                now = time.monotonic()
                event = self.reader.decode(report, now)
                if event:
                    now_pressed = {key: value for key, value in event.items() if key != "gyro"}
                    if now_pressed != before or now - sent >= RATE:
                        sent, before = now, now_pressed
                        yield event
        finally:
            source.stdout.close()  # root's process cannot be killed from here; it ends by itself without a reader
            threading.Thread(target=source.wait, daemon=True).start()

    def zero(self):
        if self.reader:
            self.reader.zero()


class Handler(http.server.BaseHTTPRequestHandler):
    controller, token, port = None, secrets.token_urlsafe(24), 0

    def log_message(self, *_arguments):
        pass

    def _send(self, code, content, kind="application/json"):
        content = content if isinstance(content, bytes) else json.dumps(content).encode()
        self.send_response(code)
        for name, value in (("Content-Type", kind), ("Content-Length", str(len(content))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                            ("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(content)

    def _allowed(self):
        """A page from another site can reach this port, but knows neither the token nor may it use our name."""
        local = self.headers.get("Host") in (f"127.0.0.1:{self.port}", f"localhost:{self.port}")
        given = self.headers.get("X-Token") or self.path.partition("token=")[2]
        return local and secrets.compare_digest(given.encode(), self.token.encode())

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path.startswith("/api/"):
            if not self._allowed():
                return self._send(403, {"error": "token"})
            return self._events() if path == "/api/events" else self._state() if path == "/api/state" else self._send(404, {})
        name = path.lstrip("/") or "index.html"
        folder = devices.FOLDER if name.endswith(".svg") else WEB
        if "/" in name or os.path.splitext(name)[1] not in TYPES or not os.path.exists(os.path.join(folder, name)):
            return self._send(404, {})
        with open(os.path.join(folder, name), "rb") as file:
            self._send(200, file.read(), TYPES[os.path.splitext(name)[1]])

    def _state(self):
        controller = self.controller
        base = {"version": __version__, "computer": devices.computer(), **({"tray": tray.enabled(), "gnome": tray.needs_extension()} if tray else {})}
        if controller:
            profile = controller.profile
            base.update(settings.state(profile), device={key: profile[key] for key in ("id", "name", "maker", "drawing", "driver")})
        self._send(200, base)

    def _events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        if not self.controller:
            return
        events = self.controller.events()
        try:
            for event in events:
                self.wfile.write(b": still here\n\n" if event is None else f"data: {json.dumps(event)}\n\n".encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            events.close()

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(min(size, 2000))
        if not self._allowed() or not self.controller:
            return self._send(403, {"error": "token"})
        if self.path == "/api/tray" and tray:
            tray.enable(body == b"true")
            return self._send(200, {"ok": True})
        if self.path == "/api/zero":
            self.controller.zero()
            return self._send(200, {"ok": True})
        try:
            wanted = json.loads(body)
            self.controller.set(wanted["name"], wanted["value"])
            self._send(200, {"ok": True})
        except (settings.Refused, KeyError, TypeError, ValueError) as error:
            self._send(400, {"error": str(error)})
        except (OSError, subprocess.SubprocessError) as error:
            self._send(500, {"error": str(error)})


class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def start(profile):
    """Returns the address of the page, token included."""
    Handler.controller = Controller(profile) if profile else None
    server = _Server(("127.0.0.1", 0), Handler)  # any free port
    Handler.port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{Handler.port}/#{Handler.token}"
