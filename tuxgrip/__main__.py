import argparse
import sys
import time
import webbrowser

from . import APP_ID, __version__, devices, server


def _window(address):
    """A window of our own when WebKitGTK is around. Returns False when it is not."""
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("WebKit2", "4.1")
        from gi.repository import Gio, Gtk, WebKit2
    except (ImportError, ValueError):
        return False
    application = Gtk.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)

    def show(_application):
        windows = application.get_windows()
        if windows:
            windows[0].present()
            return
        window = Gtk.ApplicationWindow(application=application, title="TuxGrip", icon_name=APP_ID, default_width=1180, default_height=760)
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
    application.connect("activate", show)
    application.run([])
    return True


def main():
    parser = argparse.ArgumentParser(prog="tuxgrip", description="Settings, live test and calibration for the controllers of Linux handhelds.")
    parser.add_argument("--browser", action="store_true", help="open in the web browser instead of a window")
    parser.add_argument("--demo", metavar="MODEL", nargs="?", const="legion-go", help="show a simulated device")
    parser.add_argument("--doctor", action="store_true", help="print what a bug report needs")
    parser.add_argument("--version", action="version", version=f"TuxGrip {__version__}")
    options = parser.parse_args()
    profile = devices.detect()
    if options.doctor:
        from . import settings
        print(f"TuxGrip {__version__}")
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
    if options.demo:
        address = address.replace("/#", f"/?demo={options.demo}#")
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
