"""Fullscreen picker window with integrated magnifier.

Displays a screenshot fullscreen and shows a magnifier overlay
that follows the cursor for precise color picking.
"""
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf

from PIL import Image
from typing import Optional, Callable
import io


class PickerWindow(Gtk.Window):
    """Fullscreen window for color picking with magnifier.

    Displays a screenshot fullscreen. User moves mouse to select
    a pixel, with a magnifier overlay showing zoomed pixels.
    Click to pick, Escape to cancel.
    """

    def __init__(
        self,
        screenshot: Image.Image,
        on_pick: Callable[["PickerWindow", int, int], None],
        on_cancel: Callable[["PickerWindow"], None],
        zoom: int = 8,
        grid_size: int = 11,
        **kwargs
    ):
        """Initialize picker window.

        Args:
            screenshot: PIL Image to pick from.
            on_pick: Callback when color is picked (window, x, y).
            on_cancel: Callback when picking is cancelled.
            zoom: Magnifier zoom level.
            grid_size: Magnifier grid size (must be odd).
            **kwargs: Additional Gtk.Window arguments.
        """
        super().__init__(**kwargs)

        self.screenshot = screenshot
        self.on_pick_callback = on_pick
        self.on_cancel_callback = on_cancel
        self.zoom = zoom
        self.grid_size = grid_size

        # Current cursor position
        self.cursor_x = 0
        self.cursor_y = 0

        # Convert PIL image to GdkPixbuf for display
        self.pixbuf = self._pil_to_pixbuf(screenshot)

        # Window setup - fullscreen, no decorations
        self.set_decorated(False)
        self.fullscreen()

        # Set cursor to crosshair
        self.set_cursor(Gdk.Cursor.new_from_name("crosshair", None))

        # Main drawing area
        self.drawing_area = Gtk.DrawingArea()
        self.drawing_area.set_draw_func(self._draw)
        self.set_child(self.drawing_area)

        # Event controllers
        # Motion tracking
        motion_ctrl = Gtk.EventControllerMotion.new()
        motion_ctrl.connect("motion", self._on_motion)
        self.add_controller(motion_ctrl)

        # Click handling
        click_ctrl = Gtk.GestureClick.new()
        click_ctrl.connect("pressed", self._on_click)
        self.add_controller(click_ctrl)

        # Keyboard handling (Escape to cancel)
        key_ctrl = Gtk.EventControllerKey.new()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_ctrl)

    def _pil_to_pixbuf(self, pil_image: Image.Image) -> GdkPixbuf.Pixbuf:
        """Convert PIL Image to GdkPixbuf."""
        # Ensure RGB mode
        if pil_image.mode != "RGB":
            pil_image = pil_image.convert("RGB")

        # Save to bytes
        data = pil_image.tobytes()
        w, h = pil_image.size

        return GdkPixbuf.Pixbuf.new_from_data(
            data,
            GdkPixbuf.Colorspace.RGB,
            False,  # no alpha
            8,      # bits per sample
            w, h,
            w * 3,  # rowstride
        )

    def _on_motion(self, controller, x, y):
        """Handle mouse motion."""
        # Clamp to image bounds
        self.cursor_x = max(0, min(int(x), self.screenshot.width - 1))
        self.cursor_y = max(0, min(int(y), self.screenshot.height - 1))
        self.drawing_area.queue_draw()

    def _on_click(self, gesture, n_press, x, y):
        """Handle mouse click - pick color."""
        px = max(0, min(int(x), self.screenshot.width - 1))
        py = max(0, min(int(y), self.screenshot.height - 1))
        self.on_pick_callback(self, px, py)

    def _on_key_pressed(self, controller, keyval, keycode, state):
        """Handle key press."""
        if keyval == Gdk.KEY_Escape:
            self.on_cancel_callback(self)
            return True
        return False

    def _draw(self, area, cr, width, height):
        """Draw the screenshot and magnifier overlay."""
        # Draw screenshot
        Gdk.cairo_set_source_pixbuf(cr, self.pixbuf, 0, 0)
        cr.paint()

        # Draw magnifier
        self._draw_magnifier(cr, width, height)

    def _draw_magnifier(self, cr, width, height):
        """Draw the magnifier overlay near cursor."""
        half = self.grid_size // 2
        mag_size = self.grid_size * self.zoom

        # Position magnifier - offset from cursor
        # Try bottom-right, but flip if near edge
        offset = 20
        mag_x = self.cursor_x + offset
        mag_y = self.cursor_y + offset

        # Flip if would go off screen
        if mag_x + mag_size > width:
            mag_x = self.cursor_x - offset - mag_size
        if mag_y + mag_size > height:
            mag_y = self.cursor_y - offset - mag_size

        # Clamp to screen
        mag_x = max(0, min(mag_x, width - mag_size))
        mag_y = max(0, min(mag_y, height - mag_size))

        # Draw magnifier background
        cr.set_source_rgb(0.1, 0.1, 0.1)
        cr.rectangle(mag_x - 2, mag_y - 2, mag_size + 4, mag_size + 4)
        cr.fill()

        # Draw magnified pixels
        for dy in range(-half, half + 1):
            for dx in range(-half, half + 1):
                px = self.cursor_x + dx
                py = self.cursor_y + dy

                # Get pixel color
                if 0 <= px < self.screenshot.width and 0 <= py < self.screenshot.height:
                    pixel = self.screenshot.getpixel((px, py))
                    if isinstance(pixel, int):
                        r, g, b = pixel, pixel, pixel
                    else:
                        r, g, b = pixel[0], pixel[1], pixel[2]
                else:
                    r, g, b = 64, 64, 64

                # Calculate position in magnifier
                cell_x = mag_x + (dx + half) * self.zoom
                cell_y = mag_y + (dy + half) * self.zoom

                # Draw pixel
                cr.set_source_rgb(r / 255.0, g / 255.0, b / 255.0)
                cr.rectangle(cell_x, cell_y, self.zoom, self.zoom)
                cr.fill()

        # Draw grid lines
        cr.set_source_rgba(0, 0, 0, 0.4)
        cr.set_line_width(1)
        for i in range(self.grid_size + 1):
            pos = i * self.zoom
            # Vertical
            cr.move_to(mag_x + pos + 0.5, mag_y)
            cr.line_to(mag_x + pos + 0.5, mag_y + mag_size)
            # Horizontal
            cr.move_to(mag_x, mag_y + pos + 0.5)
            cr.line_to(mag_x + mag_size, mag_y + pos + 0.5)
        cr.stroke()

        # Highlight center pixel
        center_x = mag_x + half * self.zoom
        center_y = mag_y + half * self.zoom

        # White outer border
        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.set_line_width(2)
        cr.rectangle(center_x + 1, center_y + 1, self.zoom - 2, self.zoom - 2)
        cr.stroke()

        # Black inner border
        cr.set_source_rgba(0, 0, 0, 0.8)
        cr.set_line_width(1)
        cr.rectangle(center_x + 2.5, center_y + 2.5, self.zoom - 5, self.zoom - 5)
        cr.stroke()

        # Draw magnifier border
        cr.set_source_rgb(0.3, 0.3, 0.3)
        cr.set_line_width(2)
        cr.rectangle(mag_x, mag_y, mag_size, mag_size)
        cr.stroke()

        # Draw crosshair at actual cursor position
        cr.set_source_rgba(1, 1, 1, 0.8)
        cr.set_line_width(1)

        # Horizontal line
        cr.move_to(self.cursor_x - 10, self.cursor_y + 0.5)
        cr.line_to(self.cursor_x - 3, self.cursor_y + 0.5)
        cr.move_to(self.cursor_x + 4, self.cursor_y + 0.5)
        cr.line_to(self.cursor_x + 11, self.cursor_y + 0.5)

        # Vertical line
        cr.move_to(self.cursor_x + 0.5, self.cursor_y - 10)
        cr.line_to(self.cursor_x + 0.5, self.cursor_y - 3)
        cr.move_to(self.cursor_x + 0.5, self.cursor_y + 4)
        cr.line_to(self.cursor_x + 0.5, self.cursor_y + 11)

        cr.stroke()

        # Black outline for crosshair
        cr.set_source_rgba(0, 0, 0, 0.6)
        cr.set_line_width(3)

        cr.move_to(self.cursor_x - 10, self.cursor_y + 0.5)
        cr.line_to(self.cursor_x - 3, self.cursor_y + 0.5)
        cr.move_to(self.cursor_x + 4, self.cursor_y + 0.5)
        cr.line_to(self.cursor_x + 11, self.cursor_y + 0.5)
        cr.move_to(self.cursor_x + 0.5, self.cursor_y - 10)
        cr.line_to(self.cursor_x + 0.5, self.cursor_y - 3)
        cr.move_to(self.cursor_x + 0.5, self.cursor_y + 4)
        cr.line_to(self.cursor_x + 0.5, self.cursor_y + 11)

        cr.stroke()

        # Redraw white on top
        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.set_line_width(1)

        cr.move_to(self.cursor_x - 10, self.cursor_y + 0.5)
        cr.line_to(self.cursor_x - 3, self.cursor_y + 0.5)
        cr.move_to(self.cursor_x + 4, self.cursor_y + 0.5)
        cr.line_to(self.cursor_x + 11, self.cursor_y + 0.5)
        cr.move_to(self.cursor_x + 0.5, self.cursor_y - 10)
        cr.line_to(self.cursor_x + 0.5, self.cursor_y - 3)
        cr.move_to(self.cursor_x + 0.5, self.cursor_y + 4)
        cr.line_to(self.cursor_x + 0.5, self.cursor_y + 11)

        cr.stroke()
