"""GTK4 Application class for hyprslurp."""
import sys

import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gio, GLib

from .core.config import Config
from .core.color import Color
from .core.picker import ScreenPicker
from .services.clipboard import ClipboardService


class HyprslurpApplication(Gtk.Application):
    """Main GTK4 application for hyprslurp color picker."""

    def __init__(self):
        super().__init__(
            application_id="com.github.anton.hyprslurp",
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )

        # Core services
        self.config = Config.load()
        self.picker = ScreenPicker()
        self.clipboard = ClipboardService()

        # Current state
        self.current_color: Color | None = None
        self.win = None
        self.picker_window = None
        self._pick_mode = False  # --pick command line mode
        self._quit_after_pick = False  # --quit flag

        # Command line options
        self.add_main_option(
            "pick",
            ord("p"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Pick a color immediately",
            None,
        )
        self.add_main_option(
            "quit",
            ord("q"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Quit after picking (use with --pick)",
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
            # Pick mode: pick immediately
            self._pick_mode = True
            self._quit_after_pick = options.contains("quit")
            self.activate()
            # Hide main window in pick mode
            if self.win:
                self.win.hide()
            GLib.idle_add(self._start_pick)
        else:
            self.activate()

        return 0

    def _start_pick(self):
        """Start the picking process."""
        self._on_pick(None, None)
        return False

    def _on_pick(self, action, param):
        """Handle pick action - show fullscreen picker with magnifier."""
        try:
            # Take screenshot first
            screenshot = self.picker.capture_full_screen()

            # Hide main window during pick
            if self.win:
                self.win.hide()

            # Show fullscreen picker with magnifier
            from .windows.picker_window import PickerWindow

            self.picker_window = PickerWindow(
                screenshot=screenshot,
                on_pick=self._on_color_picked,
                on_cancel=self._on_pick_cancelled,
                zoom=self.config.magnifier_zoom,
                grid_size=self.config.magnifier_size,
                application=self,
            )
            self.picker_window.present()

        except Exception as e:
            print(f"Error starting picker: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            # Show main window again on error
            if self.win:
                self.win.present()

    def _on_color_picked(self, picker_window, x: int, y: int):
        """Handle color pick from picker window."""
        try:
            # Get color from screenshot
            color = self.picker.pick_color_at(x, y, picker_window.screenshot)

            # Close picker window
            picker_window.close()
            self.picker_window = None

            # Store and process the color
            self.current_color = color
            self.config.add_recent_color(color.hex)
            self.config.save()

            if self.config.auto_copy:
                self.clipboard.copy_color(color, self.config.default_format)

            # Update main window
            if self.win:
                self.win.set_current_color(color)

            # In pick mode with -q flag, quit after brief delay
            if self._pick_mode and self._quit_after_pick:
                print(f"Picked: {color.format_as(self.config.default_format)}")
                GLib.timeout_add(100, self.quit)
            else:
                # Show main window
                if self.win:
                    self.win.set_visible(True)
                    self.win.present()

        except Exception as e:
            print(f"Error picking color: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            if self.win:
                self.win.set_visible(True)
                self.win.present()

    def _on_pick_cancelled(self, picker_window):
        """Handle pick cancellation."""
        picker_window.close()
        self.picker_window = None

        if self._pick_mode and self._quit_after_pick:
            # Quit if in pick mode with -q flag
            self.quit()
        elif self.win:
            # Show main window
            self.win.set_visible(True)
            self.win.present()

    def set_format(self, fmt: str):
        """Change the default color format."""
        if fmt in self.config.available_formats:
            self.config.default_format = fmt
            self.config.save()

            # Re-copy current color in new format
            if self.current_color and self.config.auto_copy:
                self.clipboard.copy_color(self.current_color, fmt)
