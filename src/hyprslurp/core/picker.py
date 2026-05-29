"""Screen color picking via grim and slurp.

Uses Wayland-compatible tools for screen capture:
- grim: takes screenshots
- slurp: allows region/point selection
"""
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Tuple, Callable

from PIL import Image

from .color import Color


class ScreenCaptureError(Exception):
    """Raised when screen capture fails."""
    pass


class ScreenPicker:
    """Captures screen regions and picks colors using Wayland tools.

    This class provides screen capture functionality compatible with
    Wayland's security model by using external tools (grim, slurp).
    """

    def __init__(
        self,
        grim_path: str = "grim",
        slurp_path: str = "slurp",
    ):
        """Initialize the screen picker.

        Args:
            grim_path: Path to grim executable.
            slurp_path: Path to slurp executable.
        """
        self.grim_path = grim_path
        self.slurp_path = slurp_path

    def get_focused_output(self) -> Optional[str]:
        """Get the name of the focused monitor output via hyprctl.

        Returns:
            Output name (e.g. "eDP-1", "DP-3"), or None if detection fails.
        """
        try:
            result = subprocess.run(
                ["hyprctl", "monitors", "-j"],
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                for mon in json.loads(result.stdout):
                    if mon.get("focused", False):
                        return mon.get("name")
        except Exception:
            pass
        return None

    def capture_full_screen(self) -> Image.Image:
        """Capture the focused monitor's screen.

        On multi-monitor setups, grim without -o captures all monitors
        stitched into one image. The picker can only display one monitor,
        so we must capture only the focused output.

        Returns:
            PIL Image of the screen.

        Raises:
            ScreenCaptureError: If grim fails.
        """
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            temp_path = f.name

        try:
            cmd = [self.grim_path]
            output = self.get_focused_output()
            if output:
                cmd.extend(["-o", output])
            cmd.extend(["-t", "png", temp_path])

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                raise ScreenCaptureError(f"grim failed: {result.stderr}")

            return Image.open(temp_path)
        finally:
            # Clean up temp file after loading image into memory
            path = Path(temp_path)
            if path.exists():
                path.unlink()

    def capture_region(self, geometry: str) -> Image.Image:
        """Capture a specific region of the screen.

        Args:
            geometry: Region in format "x,y widthxheight"

        Returns:
            PIL Image of the region.

        Raises:
            ScreenCaptureError: If grim fails.
        """
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            temp_path = f.name

        try:
            result = subprocess.run(
                [self.grim_path, "-g", geometry, "-t", "png", temp_path],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                raise ScreenCaptureError(f"grim failed: {result.stderr}")

            return Image.open(temp_path)
        finally:
            path = Path(temp_path)
            if path.exists():
                path.unlink()

    def select_point(self) -> Optional[Tuple[int, int]]:
        """Let user select a point on screen using slurp.

        Returns:
            Tuple of (x, y) coordinates, or None if user cancelled.
        """
        result = subprocess.run(
            [self.slurp_path, "-p", "-f", "%x %y"],
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            # User cancelled or slurp failed
            return None

        try:
            parts = result.stdout.strip().split()
            x = int(parts[0])
            y = int(parts[1])
            return (x, y)
        except (ValueError, IndexError):
            return None

    def select_region(self) -> Optional[str]:
        """Let user select a region on screen using slurp.

        Returns:
            Geometry string "x,y widthxheight", or None if cancelled.
        """
        result = subprocess.run(
            [self.slurp_path, "-f", "%x,%y %wx%h"],
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            return None

        return result.stdout.strip()

    def pick_color_at(self, x: int, y: int, screenshot: Image.Image) -> Color:
        """Extract color from screenshot at given coordinates.

        Args:
            x: X coordinate.
            y: Y coordinate.
            screenshot: PIL Image to sample from.

        Returns:
            Color at the specified position.

        Raises:
            ValueError: If coordinates are out of bounds.
        """
        if not (0 <= x < screenshot.width and 0 <= y < screenshot.height):
            raise ValueError(
                f"Coordinates ({x}, {y}) out of bounds for "
                f"image size {screenshot.width}x{screenshot.height}"
            )

        pixel = screenshot.getpixel((x, y))

        # Handle different pixel formats
        if isinstance(pixel, int):
            # Grayscale
            return Color(pixel, pixel, pixel)
        elif len(pixel) >= 3:
            # RGB or RGBA
            return Color(pixel[0], pixel[1], pixel[2])
        else:
            raise ValueError(f"Unexpected pixel format: {pixel}")

    def pick_color_interactive(
        self,
        on_screenshot: Optional[Callable[[Image.Image], None]] = None,
    ) -> Optional[Color]:
        """Full interactive color pick workflow.

        1. Capture full screen
        2. Optionally notify callback (for magnifier)
        3. Let user select point
        4. Extract and return color

        Args:
            on_screenshot: Optional callback called with screenshot,
                          useful for displaying magnifier.

        Returns:
            Selected Color, or None if user cancelled.

        Raises:
            ScreenCaptureError: If screen capture fails.
        """
        # Capture the screen first
        screenshot = self.capture_full_screen()

        # Notify callback if provided
        if on_screenshot:
            on_screenshot(screenshot)

        # Let user select point
        point = self.select_point()
        if point is None:
            return None

        x, y = point
        return self.pick_color_at(x, y, screenshot)

    def get_pixel_region(
        self,
        screenshot: Image.Image,
        center_x: int,
        center_y: int,
        radius: int,
    ) -> list[list[Tuple[int, int, int]]]:
        """Extract a grid of pixels around a center point.

        Useful for magnifier display.

        Args:
            screenshot: Source image.
            center_x: Center X coordinate.
            center_y: Center Y coordinate.
            radius: Number of pixels in each direction from center.

        Returns:
            2D list of RGB tuples, size (2*radius+1) x (2*radius+1).
            Out-of-bounds pixels are returned as (128, 128, 128).
        """
        size = 2 * radius + 1
        grid = []

        for dy in range(-radius, radius + 1):
            row = []
            y = center_y + dy
            for dx in range(-radius, radius + 1):
                x = center_x + dx

                if 0 <= x < screenshot.width and 0 <= y < screenshot.height:
                    pixel = screenshot.getpixel((x, y))
                    if isinstance(pixel, int):
                        row.append((pixel, pixel, pixel))
                    elif len(pixel) >= 3:
                        row.append((pixel[0], pixel[1], pixel[2]))
                    else:
                        row.append((128, 128, 128))
                else:
                    row.append((128, 128, 128))  # Gray for out of bounds

            grid.append(row)

        return grid
