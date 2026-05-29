"""Main application window."""
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, Pango

from ..core.color import Color


class MainWindow(Gtk.ApplicationWindow):
    """Main window with color display and controls."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.set_title("hyprslurp")
        self.set_default_size(350, 400)

        self._setup_ui()

    def _setup_ui(self):
        """Build the UI hierarchy."""
        # Main vertical box
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(main_box)

        # Header bar
        header = Gtk.HeaderBar()
        header.set_show_title_buttons(True)
        self.set_titlebar(header)

        # Pick button in header
        pick_btn = Gtk.Button(label="Pick")
        pick_btn.add_css_class("suggested-action")
        pick_btn.set_action_name("app.pick")
        pick_btn.set_tooltip_text("Pick color from screen (Ctrl+P)")
        header.pack_start(pick_btn)

        # Color preview area (large)
        self.color_preview = Gtk.DrawingArea()
        self.color_preview.set_size_request(-1, 120)
        self.color_preview.set_draw_func(self._draw_color_preview)
        main_box.append(self.color_preview)

        # Color value display
        self.color_label = Gtk.Label(label="No color selected")
        self.color_label.add_css_class("monospace")
        self.color_label.set_selectable(True)
        self.color_label.set_margin_top(12)
        self.color_label.set_margin_bottom(12)
        main_box.append(self.color_label)

        # Format selector
        format_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        format_box.set_margin_start(12)
        format_box.set_margin_end(12)
        format_box.set_margin_bottom(12)
        main_box.append(format_box)

        format_label = Gtk.Label(label="Format:")
        format_box.append(format_label)

        self.format_dropdown = Gtk.DropDown.new_from_strings([
            "hex", "hex_no_hash", "rgb", "rgb_css", "hsl", "hsv", "cmyk"
        ])
        self.format_dropdown.set_hexpand(True)
        self.format_dropdown.connect("notify::selected", self._on_format_changed)
        format_box.append(self.format_dropdown)

        # Copy button
        copy_btn = Gtk.Button(label="Copy")
        copy_btn.connect("clicked", self._on_copy_clicked)
        format_box.append(copy_btn)

        # Separator
        separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        main_box.append(separator)

        # Recent colors section
        recent_label = Gtk.Label(label="Recent Colors")
        recent_label.set_margin_top(12)
        recent_label.set_margin_start(12)
        recent_label.set_halign(Gtk.Align.START)
        main_box.append(recent_label)

        # Recent colors grid
        self.recent_flow = Gtk.FlowBox()
        self.recent_flow.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.recent_flow.set_max_children_per_line(10)
        self.recent_flow.set_min_children_per_line(5)
        self.recent_flow.set_margin_start(12)
        self.recent_flow.set_margin_end(12)
        self.recent_flow.set_margin_top(6)
        self.recent_flow.set_margin_bottom(12)
        self.recent_flow.connect("child-activated", self._on_recent_color_activated)
        main_box.append(self.recent_flow)

        # Set initial format from config
        self._sync_format_dropdown()

        # Load recent colors
        self._update_recent_colors()

    def _draw_color_preview(self, area, cr, width, height):
        """Draw the current color preview."""
        app = self.get_application()
        if app and app.current_color:
            c = app.current_color
            cr.set_source_rgb(c.r / 255.0, c.g / 255.0, c.b / 255.0)
        else:
            # Checkerboard pattern for no color
            cr.set_source_rgb(0.8, 0.8, 0.8)
        cr.paint()

        # Draw border
        cr.set_source_rgb(0.5, 0.5, 0.5)
        cr.set_line_width(1)
        cr.rectangle(0.5, 0.5, width - 1, height - 1)
        cr.stroke()

    def _sync_format_dropdown(self):
        """Sync dropdown with config value."""
        app = self.get_application()
        if not app:
            return

        formats = ["hex", "hex_no_hash", "rgb", "rgb_css", "hsl", "hsv", "cmyk"]
        try:
            idx = formats.index(app.config.default_format)
            self.format_dropdown.set_selected(idx)
        except ValueError:
            self.format_dropdown.set_selected(0)

    def _on_format_changed(self, dropdown, param):
        """Handle format dropdown change."""
        app = self.get_application()
        if not app:
            return

        formats = ["hex", "hex_no_hash", "rgb", "rgb_css", "hsl", "hsv", "cmyk"]
        selected = dropdown.get_selected()
        if 0 <= selected < len(formats):
            app.set_format(formats[selected])
            self._update_color_label()

    def _on_copy_clicked(self, button):
        """Handle copy button click."""
        app = self.get_application()
        if app and app.current_color:
            app.clipboard.copy_color(app.current_color, app.config.default_format)

    def set_current_color(self, color: Color):
        """Update display with new color."""
        self.color_preview.queue_draw()
        self._update_color_label()
        self._update_recent_colors()

    def _update_color_label(self):
        """Update the color value label."""
        app = self.get_application()
        if app and app.current_color:
            formatted = app.current_color.format_as(app.config.default_format)
            self.color_label.set_text(formatted)
        else:
            self.color_label.set_text("No color selected")

    def _update_recent_colors(self):
        """Update the recent colors display."""
        app = self.get_application()
        if not app:
            return

        # Clear existing
        while True:
            child = self.recent_flow.get_first_child()
            if child is None:
                break
            self.recent_flow.remove(child)

        # Add recent colors
        for hex_color in app.config.recent_colors[:20]:
            try:
                color = Color.from_hex(hex_color)
                swatch = self._create_color_swatch(color)
                self.recent_flow.append(swatch)
            except ValueError:
                continue

    def _create_color_swatch(self, color: Color) -> Gtk.DrawingArea:
        """Create a small color swatch widget."""
        swatch = Gtk.DrawingArea()
        swatch.set_size_request(28, 28)
        swatch.set_tooltip_text(color.hex)

        def draw(area, cr, width, height, c=color):
            cr.set_source_rgb(c.r / 255.0, c.g / 255.0, c.b / 255.0)
            cr.rectangle(0, 0, width, height)
            cr.fill()
            # Border
            cr.set_source_rgb(0.3, 0.3, 0.3)
            cr.set_line_width(1)
            cr.rectangle(0.5, 0.5, width - 1, height - 1)
            cr.stroke()

        swatch.set_draw_func(draw)

        # Store color for retrieval on activation
        swatch._hyprslurp_color = color
        return swatch

    def _on_recent_color_activated(self, flowbox, child):
        """Handle click on recent color."""
        app = self.get_application()
        if not app:
            return

        # Get the drawing area from the flow box child
        swatch = child.get_child()
        if hasattr(swatch, '_hyprslurp_color'):
            color = swatch._hyprslurp_color
            app.current_color = color
            self.set_current_color(color)
            if app.config.auto_copy:
                app.clipboard.copy_color(color, app.config.default_format)
