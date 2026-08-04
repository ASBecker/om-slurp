"""Tests for the ScreenPicker class."""
import json
from io import BytesIO

import pytest
from PIL import Image

from omacopi.core.picker import ScreenPicker, ScreenCaptureError, pixel_rgb
from omacopi.core.color import Color

MULTI_MONITOR_JSON = json.dumps([
    {"name": "eDP-1", "width": 2880, "height": 1920, "x": 0, "y": 0, "scale": 2.0, "focused": False},
    {"name": "DP-3", "width": 1920, "height": 1200, "x": 1440, "y": 0, "scale": 1.0, "focused": True},
])


@pytest.fixture
def picker():
    """Create a ScreenPicker instance."""
    return ScreenPicker()


@pytest.fixture
def sample_image() -> Image.Image:
    """Create a test image with known colors."""
    img = Image.new("RGB", (100, 100), (128, 128, 128))  # Gray background

    # Add specific test pixels
    img.putpixel((0, 0), (255, 0, 0))       # Red at origin
    img.putpixel((50, 50), (0, 255, 0))     # Green at center
    img.putpixel((99, 99), (0, 0, 255))     # Blue at corner
    img.putpixel((10, 10), (255, 255, 255)) # White
    img.putpixel((20, 20), (0, 0, 0))       # Black
    return img


def png_bytes(img: Image.Image) -> bytes:
    """Encode a PIL image as PNG bytes (what grim writes to stdout)."""
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class TestGetFocusedMonitor:
    """Test get_focused_monitor() method."""

    def test_returns_focused_monitor(self, fp, picker):
        fp.register(["hyprctl", "monitors", "-j"], stdout=MULTI_MONITOR_JSON)

        mon = picker.get_focused_monitor()
        assert mon["name"] == "DP-3"
        assert mon["scale"] == 1.0

    def test_returns_none_without_hyprctl(self, fp, picker):
        # No hyprctl registered — the subprocess call fails
        assert picker.get_focused_monitor() is None

    def test_returns_none_on_error(self, fp, picker):
        fp.register(["hyprctl", "monitors", "-j"], returncode=1)
        assert picker.get_focused_monitor() is None

    def test_returns_none_when_nothing_focused(self, fp, picker):
        monitors = json.dumps([{"name": "eDP-1", "focused": False}])
        fp.register(["hyprctl", "monitors", "-j"], stdout=monitors)
        assert picker.get_focused_monitor() is None


class TestCaptureFullScreen:
    """Test capture_full_screen() method (grim streaming PNG to stdout)."""

    def test_captures_without_output(self, fp, picker, sample_image):
        fp.register(
            [picker.grim_path, "-t", "png", "-"],
            stdout=png_bytes(sample_image),
        )

        result = picker.capture_full_screen()
        assert isinstance(result, Image.Image)
        assert result.size == (100, 100)
        assert result.getpixel((50, 50)) == (0, 255, 0)

    def test_captures_specific_output(self, fp, picker, sample_image):
        """When an output name is given, grim must be called with -o."""
        fp.register(
            [picker.grim_path, "-o", "DP-3", "-t", "png", "-"],
            stdout=png_bytes(sample_image),
        )

        result = picker.capture_full_screen("DP-3")
        assert isinstance(result, Image.Image)

    def test_raises_on_grim_failure(self, fp, picker):
        fp.register(
            [picker.grim_path, "-t", "png", "-"],
            returncode=1,
            stderr=b"Failed to connect to compositor",
        )

        with pytest.raises(ScreenCaptureError, match="grim failed"):
            picker.capture_full_screen()

    def test_raises_on_garbage_output(self, fp, picker):
        fp.register(
            [picker.grim_path, "-t", "png", "-"],
            stdout=b"not a png",
        )

        with pytest.raises(ScreenCaptureError, match="decode"):
            picker.capture_full_screen()


class TestPixelRgb:
    """Test pixel_rgb() normalization."""

    def test_rgb_tuple(self):
        assert pixel_rgb((10, 20, 30)) == (10, 20, 30)

    def test_rgba_tuple(self):
        assert pixel_rgb((10, 20, 30, 255)) == (10, 20, 30)

    def test_grayscale_int(self):
        assert pixel_rgb(128) == (128, 128, 128)

    def test_unexpected_format_raises(self):
        with pytest.raises(ValueError, match="pixel format"):
            pixel_rgb((1, 2))


class TestPickColorAt:
    """Test pick_color_at() method."""

    def test_extracts_red(self, picker, sample_image):
        color = picker.pick_color_at(0, 0, sample_image)
        assert color == Color(255, 0, 0)

    def test_extracts_green(self, picker, sample_image):
        color = picker.pick_color_at(50, 50, sample_image)
        assert color == Color(0, 255, 0)

    def test_extracts_blue(self, picker, sample_image):
        color = picker.pick_color_at(99, 99, sample_image)
        assert color == Color(0, 0, 255)

    def test_extracts_background(self, picker, sample_image):
        color = picker.pick_color_at(5, 5, sample_image)
        assert color == Color(128, 128, 128)

    def test_out_of_bounds_raises(self, picker, sample_image):
        with pytest.raises(ValueError, match="out of bounds"):
            picker.pick_color_at(100, 100, sample_image)

    def test_negative_coords_raises(self, picker, sample_image):
        with pytest.raises(ValueError, match="out of bounds"):
            picker.pick_color_at(-1, 0, sample_image)

    def test_rgba_image(self, picker):
        img = Image.new("RGBA", (10, 10), (100, 150, 200, 255))
        color = picker.pick_color_at(5, 5, img)
        assert color == Color(100, 150, 200)

    def test_grayscale_image(self, picker):
        img = Image.new("L", (10, 10), 128)
        color = picker.pick_color_at(5, 5, img)
        assert color == Color(128, 128, 128)
