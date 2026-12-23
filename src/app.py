import sys
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio
from . import palette
from .main_window import MainWindow

APP_ID = "io.github.alihaydarsucu.GitHubPuller"

class App(Adw.Application):
    """Main application class"""
    def __init__(self):
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.connect("activate", self._on_activate)

    def _on_activate(self, app):
        # Check if window is already open
        windows = self.get_windows()
        if windows:
            windows[0].present()
            return

        palette.install()
        win = MainWindow(app)
        win.present()

def main():
    """Run the application"""
    app = App()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
