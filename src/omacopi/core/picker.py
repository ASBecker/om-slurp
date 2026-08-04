"""Screen capture and color extraction.

Uses Wayland-compatible tools: hyprctl to find the focused monitor,
grim to screenshot it.
"""
import json
import subprocess
from io import BytesIO
from typing import Optional, Tuple

from PIL import Image

from .color import Color

HYPRCTL_TIMEOUT = 3
GRIM_TIMEOUT = 10


class ScreenCaptureError(Exception):
    """Raised when screen capture fails."""
    pass


def pixel_rgb(pixel) -> Tuple[int, int, int]:
    """Normalize a PIL pixel value (grayscale int, RGB, or RGBA) to an RGB tuple."""
    if isinstance(pixel, int):
        return (pixel, pixel, pixel)
    if len(pixel) >= 3:
        return (pixel[0], pixel[1], pixel[2])
    raise ValueError(f"Unexpected pixel format: {pixel}")


class ScreenPicker:
    """Captures the screen and extracts pixel colors using Wayland tools."""

    def __init__(self, grim_path: str = "grim"):
        """Initialize the screen picker.

        Args:
            grim_path: Path to grim executable.
        """
        self.grim_path = grim_path

    def get_focused_monitor(self) -> Optional[dict]:
        """Get the focused monitor's info from hyprctl.

        Returns:
            The monitor dict (keys include "name" and "scale"),
            or None if detection fails.
        """
        try:
            result = subprocess.run(
                ["hyprctl", "monitors", "-j"],
                capture_output=True,
                text=True,
                timeout=HYPRCTL_TIMEOUT,
            )
            if result.returncode == 0:
                for mon in json.loads(result.stdout):
                    if mon.get("focused", False):
                        return mon
        except Exception:
            pass
        return None

    def capture_full_screen(self, output: Optional[str] = None) -> Image.Image:
        """Capture the screen via grim, streamed over stdout (no temp file).

        On multi-monitor setups, grim without -o captures all monitors
        stitched into one image. The picker can only display one monitor,
        so pass the focused output's name.

        Args:
            output: Monitor name to capture (e.g. "eDP-1"), or None for all.

        Returns:
            PIL Image of the screen, fully loaded into memory.

        Raises:
            ScreenCaptureError: If grim fails, times out, or is missing.
        """
        cmd = [self.grim_path]
        if output:
            cmd.extend(["-o", output])
        cmd.extend(["-t", "png", "-"])

        try:
            result = subprocess.run(cmd, capture_output=True, timeout=GRIM_TIMEOUT)
        except FileNotFoundError:
            raise ScreenCaptureError(
                f"{self.grim_path} not found — is grim installed?"
            )
        except subprocess.TimeoutExpired:
            raise ScreenCaptureError("grim timed out")

        if result.returncode != 0:
            stderr = result.stderr.decode(errors="replace").strip()
            raise ScreenCaptureError(f"grim failed: {stderr}")

        try:
            image = Image.open(BytesIO(result.stdout))
            image.load()
        except Exception as e:
            raise ScreenCaptureError(f"could not decode grim output: {e}")
        return image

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

        r, g, b = pixel_rgb(screenshot.getpixel((x, y)))
        return Color(r, g, b)
