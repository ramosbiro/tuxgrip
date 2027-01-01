import argparse
import sys
import time
import webbrowser

from . import APP_ID, __version__, devices, server

TABS = ("live", "settings", "gyro", "calibration", "about")


def fit(window, width, height):
    """The window never opens larger than the screen: what does not fit, with its title and the bar of the desktop, opens
    maximized, that is the size the desktop itself knows."""
    from gi.repository import Gdk
    display = Gdk.Display.get_default()
    screens = [display.get_monitor(i).get_geometry() for i in range(display.get_n_monitors())] if display else []
    if screens:
        screen = min(screens, key=lambda one: one.width * one.height)
        most = screen.width - 24, screen.height - 110
        if width > most[0] or height > most[1]:
            window.maximize()
        width, height = min(width, most[0]), min(height, most[1])
    window.set_default_size(width, height)


def _window(address):
    """A window of our own when WebKitGTK is around. Returns False when it is not."""
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("WebKit2", "4.1")
        from gi.repository import Gio, GLib, Gtk, WebKit2
    except (ImportError, ValueError):
        return False
    application = Gtk.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)

    def show(_application):
        windows = application.get_windows()
        if windows:
            windows[0].present()
            return
        window = Gtk.ApplicationWindow(application=application, title="TuxJoy", icon_name=APP_ID)
        fit(window, 1180, 760)
        view = WebKit2.WebView()
        view.get_settings().set_enable_developer_extras(False)

        def decide(_view, decision, kind):
            """Links to the outside open in the browser."""
            if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION, WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
                target = decision.get_navigation_action().get_request().get_uri()
                if not target.startswith(address.partition("#")[0]):
                    decision.ignore()
                    Gio.AppInfo.launch_default_for_uri_async(target, None, None, None)
                    return True
            return False
        view.connect("decide-policy", decide)
        view.load_uri(address)
        window.add(view)
        window.show_all()

    def turn(_action, value):
        """The page that the icon in the notification area asked for, in the window that is already open."""
        windows, name = application.get_windows(), value.unpack()
        if windows and name in TABS:
            words, view = f"open('{name}')", windows[0].get_child()
            view.evaluate_javascript(words, -1, None, None, None, None, None) if hasattr(view, "evaluate_javascript") else view.run_javascript(words, None, None, None)
    tab = Gio.SimpleAction.new("tab", GLib.VariantType.new("s"))
    tab.connect("activate", turn)
    application.add_action(tab)
    application.connect("activate", show)
    application.run([])
    return True


def _tray():
    """The icon in the notification area: a touch opens the window, and the menu goes straight to a page."""
    from . import tray

    def menu(start, leave):
        def to(name):
            return lambda: (tray.ask_window("tab", name), start()) if tray.window_open() else start("--tab", name)
        return [*((tray.text(name), to(name), None) for name in TABS if name != "about"), None, ("TuxJoy", start, None), (tray.text("leave"), leave, None)]
    return tray.run(menu)


def main():
    parser = argparse.ArgumentParser(prog="tuxjoy", description="Settings, live test and calibration for the controllers of Linux handhelds.")
    parser.add_argument("--browser", action="store_true", help="open in the web browser instead of a window")
    parser.add_argument("--demo", metavar="MODEL", nargs="?", const="legion-go", help="show a simulated device")
    parser.add_argument("--tab", choices=TABS, help="open at this page")
    parser.add_argument("--tray", action="store_true", help="show the icon in the notification area")
    parser.add_argument("--doctor", action="store_true", help="print what a bug report needs")
    parser.add_argument("--version", action="version", version=f"TuxJoy {__version__}")
    options = parser.parse_args()
    if options.tray:
        return _tray()
    profile = devices.detect()
    if options.doctor:
        from . import settings
        print(f"TuxJoy {__version__}")
        for key, value in devices.computer().items():
            print(f"{key:16} {value}")
        print(f"{'profile':16} {profile['id'] if profile else 'none: this model is not supported yet'}")
        if profile:
            state = settings.state(profile)
            print(f"{'driver':16} {'found' if state['connected'] else 'NOT FOUND. ' + profile['driver']}")
            missing = [name for name, entry in state["settings"].items() if entry["value"] is None]
            print(f"{'not offered':16} {', '.join(missing) or 'nothing'}")
        return 0
    address = server.start(profile)
    asked = "&".join(f"{name}={value}" for name, value in (("demo", options.demo), ("tab", options.tab)) if value)
    if asked:
        address = address.replace("/#", f"/?{asked}#")
    if options.browser or not _window(address):
        print(address)
        webbrowser.open(address)
        while True:
            time.sleep(3600)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        pass
