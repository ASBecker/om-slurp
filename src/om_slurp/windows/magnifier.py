"""Floating magnifier window for precise color picking.

Displays a zoomed view of pixels around the cursor position
during color selection.
"""
import gi
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, GLib

from PIL import Image
from typing import Optional, Tuple


class MagnifierWindow(Gtk.Window):
    """Floating window showing zoomed pixels around cursor.

    This window follows the cursor and displays a magnified grid
    of pixels from a screenshot, with the center pixel highlighted.
    """

    def __init__(
        self,
        zoom: int = 8,
        grid_size: int = 11,
        **kwargs
    ):
        """Initialize the magnifier window.

        Args:
            zoom: Pixel magnification factor (default 8).
            grid_size: Number of pixels to show (must be odd, default 11).
            **kwargs: Additional arguments for Gtk.Window.
        """
        super().__init__(**kwargs)

        self.zoom = zoom
        self.grid_size = grid_size

        # Calculate window size
        window_size = grid_size * zoom
        self.set_default_size(window_size, window_size)

        # Window setup for floating behavior
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_deletable(False)

        # Make window float above others
        # Note: actual behavior depends on compositor (Hyprland rules help)
        self.set_modal(False)

        # Drawing area for magnified pixels
        self.drawing_area = Gtk.DrawingArea()
        self.drawing_area.set_draw_func(self._draw)
        self.set_child(self.drawing_area)

        # Current state
        self.screenshot: Optional[Image.Image] = None
        self.cursor_x: int = 0
        self.cursor_y: int = 0

        # Cached pixel data for current position
        self._pixel_grid: Optional[list[list[Tuple[int, int, int]]]] = None

    def update(
        self,
        screenshot: Image.Image,
        cursor_x: int,
        cursor_y: int,
        screen_x: int,
        screen_y: int,
    ):
        """Update magnifier with new position.

        Args:
            screenshot: Screenshot image to sample from.
            cursor_x: X coordinate in screenshot.
            cursor_y: Y coordinate in screenshot.
            screen_x: Screen X position for window placement.
            screen_y: Screen Y position for window placement.
        """
        self.screenshot = screenshot
        self.cursor_x = cursor_x
        self.cursor_y = cursor_y

        # Extract pixel grid for drawing
        self._pixel_grid = self._extract_pixels()

        # Position window near cursor but offset to not cover the pick point
        # Try to position to bottom-right, but flip if near screen edge
        offset = 20
        window_size = self.grid_size * self.zoom

        # Get display size (approximate - we don't have direct access in Wayland)
        # Position to bottom-right by default
        new_x = screen_x + offset
        new_y = screen_y + offset

        # Note: In Wayland, window positioning is compositor-controlled
        # This is a hint that may or may not be respected
        # For Hyprland, use window rules for better control

        self.queue_draw()

    def _extract_pixels(self) -> list[list[Tuple[int, int, int]]]:
        """Extract pixel grid around current cursor position.

        Returns:
            2D list of RGB tuples.
        """
        if self.screenshot is None:
            return []

        half = self.grid_size // 2
        grid = []

        for dy in range(-half, half + 1):
            row = []
            y = self.cursor_y + dy
            for dx in range(-half, half + 1):
                x = self.cursor_x + dx

                if 0 <= x < self.screenshot.width and 0 <= y < self.screenshot.height:
                    pixel = self.screenshot.getpixel((x, y))
                    if isinstance(pixel, int):
                        row.append((pixel, pixel, pixel))
                    elif len(pixel) >= 3:
                        row.append((pixel[0], pixel[1], pixel[2]))
                    else:
                        row.append((64, 64, 64))
                else:
                    # Out of bounds - dark gray
                    row.append((64, 64, 64))

            grid.append(row)

        return grid

    def _draw(self, area, cr, width, height):
        """Draw magnified pixels with grid.

        Args:
            area: Drawing area widget.
            cr: Cairo context.
            width: Drawing area width.
            height: Drawing area height.
        """
        if not self._pixel_grid:
            # No data - fill with gray
            cr.set_source_rgb(0.3, 0.3, 0.3)
            cr.paint()
            return

        half = self.grid_size // 2

        # Draw magnified pixels
        for row_idx, row in enumerate(self._pixel_grid):
            for col_idx, (r, g, b) in enumerate(row):
                # Calculate pixel rectangle
                px = col_idx * self.zoom
                py = row_idx * self.zoom

                # Fill with pixel color
                cr.set_source_rgb(r / 255.0, g / 255.0, b / 255.0)
                cr.rectangle(px, py, self.zoom, self.zoom)
                cr.fill()

        # Draw grid lines
        cr.set_source_rgba(0, 0, 0, 0.3)
        cr.set_line_width(1)

        for i in range(self.grid_size + 1):
            pos = i * self.zoom
            # Vertical line
            cr.move_to(pos + 0.5, 0)
            cr.line_to(pos + 0.5, height)
            # Horizontal line
            cr.move_to(0, pos + 0.5)
            cr.line_to(width, pos + 0.5)

        cr.stroke()

        # Highlight center pixel with thicker white border
        center = half * self.zoom
        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.set_line_width(2)
        cr.rectangle(
            center + 1,
            center + 1,
            self.zoom - 2,
            self.zoom - 2,
        )
        cr.stroke()

        # Inner black border for contrast
        cr.set_source_rgba(0, 0, 0, 0.7)
        cr.set_line_width(1)
        cr.rectangle(
            center + 2.5,
            center + 2.5,
            self.zoom - 5,
            self.zoom - 5,
        )
        cr.stroke()

        # Draw outer border
        cr.set_source_rgb(0.2, 0.2, 0.2)
        cr.set_line_width(2)
        cr.rectangle(1, 1, width - 2, height - 2)
        cr.stroke()

    def get_center_color(self) -> Optional[Tuple[int, int, int]]:
        """Get the color of the center pixel.

        Returns:
            RGB tuple of center pixel, or None if no data.
        """
        if not self._pixel_grid:
            return None

        half = self.grid_size // 2
        return self._pixel_grid[half][half]

    def queue_draw(self):
        """Request a redraw of the magnifier."""
        self.drawing_area.queue_draw()


class MagnifierController:
    """Controller for the magnifier during interactive picking.

    Manages the magnifier window lifecycle and updates during
    the color picking process.
    """

    def __init__(self, config=None):
        """Initialize the controller.

        Args:
            config: Optional Config object for magnifier settings.
        """
        self.config = config
        self.magnifier: Optional[MagnifierWindow] = None
        self.screenshot: Optional[Image.Image] = None

    def start(self, screenshot: Image.Image):
        """Start magnifier session with a screenshot.

        Args:
            screenshot: Screenshot to use for magnification.
        """
        self.screenshot = screenshot

        zoom = 8
        size = 11

        if self.config:
            zoom = self.config.magnifier_zoom
            size = self.config.magnifier_size

        self.magnifier = MagnifierWindow(zoom=zoom, grid_size=size)
        self.magnifier.present()

    def update_position(self, x: int, y: int, screen_x: int, screen_y: int):
        """Update magnifier position.

        Args:
            x: X coordinate in screenshot.
            y: Y coordinate in screenshot.
            screen_x: Screen X position.
            screen_y: Screen Y position.
        """
        if self.magnifier and self.screenshot:
            self.magnifier.update(
                self.screenshot,
                x, y,
                screen_x, screen_y,
            )

    def stop(self):
        """Stop magnifier session and clean up."""
        if self.magnifier:
            self.magnifier.close()
            self.magnifier = None
        self.screenshot = None
