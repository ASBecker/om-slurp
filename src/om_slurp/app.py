"""GTK4 Application class for om-slurp."""
import sys

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gio, GLib

from .core.config import Config
from .core.color import Color
from .core.picker import ScreenPicker
from .services.clipboard import ClipboardService


class OmSlurpApplication(Gtk.Application):
    """Main GTK4 application for om-slurp color picker."""

    def __init__(self):
        super().__init__(
            application_id="com.github.anton.om-slurp",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )

        # Core services
        self.config = Config.load()
        self.picker = ScreenPicker()
        self.clipboard = ClipboardService()

        # Current state
        self.current_color: Color | None = None
        self.win = None

        # Command line options
        self.add_main_option(
            "pick",
            ord("p"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Pick a color immediately",
            None,
        )

    def do_startup(self):
        """Called when application starts."""
        Gtk.Application.do_startup(self)
        self._setup_actions()

    def _setup_actions(self):
        """Register application-level actions."""
        # Pick action
        pick_action = Gio.SimpleAction.new("pick", None)
        pick_action.connect("activate", self._on_pick)
        self.add_action(pick_action)

        # Quit action
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)

        # Keyboard shortcuts
        self.set_accels_for_action("app.pick", ["<Control>p"])
        self.set_accels_for_action("app.quit", ["<Control>q"])

    def do_activate(self):
        """Called when application is activated."""
        if not self.win:
            from .windows.main_window import MainWindow
            self.win = MainWindow(application=self)
        self.win.present()

    def do_command_line(self, command_line):
        """Handle command line arguments."""
        options = command_line.get_options_dict()

        if options.contains("pick"):
            # Pick mode: activate, pick, then quit
            self.activate()
            GLib.idle_add(self._pick_and_quit)
        else:
            self.activate()

        return 0

    def _pick_and_quit(self):
        """Pick a color and quit (for --pick mode)."""
        self._on_pick(None, None)
        # Keep window visible briefly to show result
        GLib.timeout_add(1500, self.quit)
        return False

    def _on_pick(self, action, param):
        """Handle pick action - capture color from screen."""
        try:
            color = self.picker.pick_color_interactive()
            if color:
                self.current_color = color
                self.config.add_recent_color(color.hex)
                self.config.save()

                if self.config.auto_copy:
                    self.clipboard.copy_color(color, self.config.default_format)

                if self.win:
                    self.win.set_current_color(color)

        except Exception as e:
            print(f"Error picking color: {e}", file=sys.stderr)

    def set_format(self, fmt: str):
        """Change the default color format."""
        if fmt in self.config.available_formats:
            self.config.default_format = fmt
            self.config.save()

            # Re-copy current color in new format
            if self.current_color and self.config.auto_copy:
                self.clipboard.copy_color(self.current_color, fmt)
