"""Fullscreen picker window with integrated magnifier.

Displays a screenshot fullscreen and shows a magnifier overlay
that follows the cursor for precise color picking.

Handles HiDPI displays by scaling coordinates appropriately.
"""
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf

from PIL import Image
from typing import Optional, Callable
import subprocess
import json


def get_display_scale() -> float:
    """Get the display scale factor from Hyprland."""
    try:
        result = subprocess.run(
            ["hyprctl", "monitors", "-j"],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            monitors = json.loads(result.stdout)
            for mon in monitors:
                if mon.get("focused", False):
                    return float(mon.get("scale", 1.0))
            # Return first monitor's scale if none focused
            if monitors:
                return float(monitors[0].get("scale", 1.0))
    except Exception:
        pass
    return 1.0


class PickerWindow(Gtk.Window):
    """Fullscreen window for color picking with magnifier.

    Displays a screenshot fullscreen. User moves mouse to select
    a pixel, with a magnifier overlay showing zoomed pixels.
    Click to pick, Escape to cancel.

    Handles HiDPI by scaling the screenshot to logical coordinates
    and mapping mouse coordinates back to native resolution.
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
            screenshot: PIL Image to pick from (at native resolution).
            on_pick: Callback when color is picked (window, x, y) - coords are native.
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

        # Get display scale factor for HiDPI handling
        self.scale_factor = get_display_scale()

        # Calculate logical dimensions
        self.logical_width = int(screenshot.width / self.scale_factor)
        self.logical_height = int(screenshot.height / self.scale_factor)

        # Current cursor position (in NATIVE coordinates for pixel sampling)
        self.cursor_x = 0
        self.cursor_y = 0

        # Current cursor position in logical coordinates (for drawing)
        self.cursor_logical_x = 0
        self.cursor_logical_y = 0

        # Scale screenshot to logical size for display
        self.display_image = screenshot.resize(
            (self.logical_width, self.logical_height),
            Image.Resampling.LANCZOS
        )

        # Convert to pixbuf for display
        self.pixbuf = self._pil_to_pixbuf(self.display_image)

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
        """Handle mouse motion - x, y are in logical coordinates."""
        # Store logical coordinates for drawing
        self.cursor_logical_x = int(x)
        self.cursor_logical_y = int(y)

        # Convert to native coordinates for pixel sampling
        native_x = int(x * self.scale_factor)
        native_y = int(y * self.scale_factor)

        # Clamp to image bounds
        self.cursor_x = max(0, min(native_x, self.screenshot.width - 1))
        self.cursor_y = max(0, min(native_y, self.screenshot.height - 1))

        self.drawing_area.queue_draw()

    def _on_click(self, gesture, n_press, x, y):
        """Handle mouse click - pick color at native coordinates."""
        native_x = int(x * self.scale_factor)
        native_y = int(y * self.scale_factor)

        px = max(0, min(native_x, self.screenshot.width - 1))
        py = max(0, min(native_y, self.screenshot.height - 1))

        self.on_pick_callback(self, px, py)

    def _on_key_pressed(self, controller, keyval, keycode, state):
        """Handle key press."""
        if keyval == Gdk.KEY_Escape:
            self.on_cancel_callback(self)
            return True
        return False

    def _draw(self, area, cr, width, height):
        """Draw the screenshot and magnifier overlay."""
        # Draw scaled screenshot
        Gdk.cairo_set_source_pixbuf(cr, self.pixbuf, 0, 0)
        cr.paint()

        # Draw magnifier (uses logical coordinates for position,
        # but samples from native screenshot for accurate colors)
        self._draw_magnifier(cr, width, height)

    def _draw_magnifier(self, cr, width, height):
        """Draw the magnifier overlay near cursor with color preview bar."""
        half = self.grid_size // 2

        # Use larger pixels (~2x area = 1.4x linear size)
        effective_zoom = int(self.zoom * 1.4)
        mag_size = self.grid_size * effective_zoom

        # Color bar dimensions (same width, 1/3 height)
        bar_height = mag_size // 3
        total_height = mag_size + bar_height + 2  # +2 for gap

        # Position magnifier in logical coordinates
        offset = 20
        mag_x = self.cursor_logical_x + offset
        mag_y = self.cursor_logical_y + offset

        # Flip if would go off screen (account for total height including bar)
        if mag_x + mag_size > width:
            mag_x = self.cursor_logical_x - offset - mag_size
        if mag_y + total_height > height:
            mag_y = self.cursor_logical_y - offset - total_height

        # Clamp to screen
        mag_x = max(0, min(mag_x, width - mag_size))
        mag_y = max(0, min(mag_y, height - total_height))

        # Draw magnifier background
        cr.set_source_rgb(0.1, 0.1, 0.1)
        cr.rectangle(mag_x - 2, mag_y - 2, mag_size + 4, mag_size + 4)
        cr.fill()

        # Get center pixel color for the preview bar
        center_r, center_g, center_b = 128, 128, 128
        if 0 <= self.cursor_x < self.screenshot.width and 0 <= self.cursor_y < self.screenshot.height:
            pixel = self.screenshot.getpixel((self.cursor_x, self.cursor_y))
            if isinstance(pixel, int):
                center_r, center_g, center_b = pixel, pixel, pixel
            else:
                center_r, center_g, center_b = pixel[0], pixel[1], pixel[2]

        # Draw magnified pixels - sample from NATIVE resolution screenshot
        for dy in range(-half, half + 1):
            for dx in range(-half, half + 1):
                # Sample at native coordinates
                px = self.cursor_x + dx
                py = self.cursor_y + dy

                # Get pixel color from native screenshot
                if 0 <= px < self.screenshot.width and 0 <= py < self.screenshot.height:
                    pixel = self.screenshot.getpixel((px, py))
                    if isinstance(pixel, int):
                        r, g, b = pixel, pixel, pixel
                    else:
                        r, g, b = pixel[0], pixel[1], pixel[2]
                else:
                    r, g, b = 64, 64, 64

                # Draw at logical position
                cell_x = mag_x + (dx + half) * effective_zoom
                cell_y = mag_y + (dy + half) * effective_zoom

                cr.set_source_rgb(r / 255.0, g / 255.0, b / 255.0)
                cr.rectangle(cell_x, cell_y, effective_zoom, effective_zoom)
                cr.fill()

        # Draw grid lines
        cr.set_source_rgba(0, 0, 0, 0.4)
        cr.set_line_width(1)
        for i in range(self.grid_size + 1):
            pos = i * effective_zoom
            cr.move_to(mag_x + pos + 0.5, mag_y)
            cr.line_to(mag_x + pos + 0.5, mag_y + mag_size)
            cr.move_to(mag_x, mag_y + pos + 0.5)
            cr.line_to(mag_x + mag_size, mag_y + pos + 0.5)
        cr.stroke()

        # Highlight center pixel
        center_x = mag_x + half * effective_zoom
        center_y = mag_y + half * effective_zoom

        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.set_line_width(2)
        cr.rectangle(center_x + 1, center_y + 1, effective_zoom - 2, effective_zoom - 2)
        cr.stroke()

        cr.set_source_rgba(0, 0, 0, 0.8)
        cr.set_line_width(1)
        cr.rectangle(center_x + 2.5, center_y + 2.5, effective_zoom - 5, effective_zoom - 5)
        cr.stroke()

        # Draw magnifier border
        cr.set_source_rgb(0.3, 0.3, 0.3)
        cr.set_line_width(2)
        cr.rectangle(mag_x, mag_y, mag_size, mag_size)
        cr.stroke()

        # Draw color preview bar below the magnifier
        bar_y = mag_y + mag_size + 2

        # Bar background (dark border)
        cr.set_source_rgb(0.1, 0.1, 0.1)
        cr.rectangle(mag_x - 2, bar_y - 2, mag_size + 4, bar_height + 4)
        cr.fill()

        # Fill with center pixel color
        cr.set_source_rgb(center_r / 255.0, center_g / 255.0, center_b / 255.0)
        cr.rectangle(mag_x, bar_y, mag_size, bar_height)
        cr.fill()

        # Bar border
        cr.set_source_rgb(0.3, 0.3, 0.3)
        cr.set_line_width(2)
        cr.rectangle(mag_x, bar_y, mag_size, bar_height)
        cr.stroke()

        # Draw crosshair at logical cursor position
        cx = self.cursor_logical_x
        cy = self.cursor_logical_y

        # Black outline
        cr.set_source_rgba(0, 0, 0, 0.6)
        cr.set_line_width(3)
        cr.move_to(cx - 10, cy + 0.5)
        cr.line_to(cx - 3, cy + 0.5)
        cr.move_to(cx + 4, cy + 0.5)
        cr.line_to(cx + 11, cy + 0.5)
        cr.move_to(cx + 0.5, cy - 10)
        cr.line_to(cx + 0.5, cy - 3)
        cr.move_to(cx + 0.5, cy + 4)
        cr.line_to(cx + 0.5, cy + 11)
        cr.stroke()

        # White crosshair
        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.set_line_width(1)
        cr.move_to(cx - 10, cy + 0.5)
        cr.line_to(cx - 3, cy + 0.5)
        cr.move_to(cx + 4, cy + 0.5)
        cr.line_to(cx + 11, cy + 0.5)
        cr.move_to(cx + 0.5, cy - 10)
        cr.line_to(cx + 0.5, cy - 3)
        cr.move_to(cx + 0.5, cy + 4)
        cr.line_to(cx + 0.5, cy + 11)
        cr.stroke()
