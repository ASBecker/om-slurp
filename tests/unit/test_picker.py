"""Tests for the ScreenPicker class."""
import json
import pytest
import shutil
from PIL import Image
from pathlib import Path

from hyprslurp.core.picker import ScreenPicker, ScreenCaptureError
from hyprslurp.core.color import Color

MULTI_MONITOR_JSON = json.dumps([
    {"name": "eDP-1", "width": 2880, "height": 1920, "x": 0, "y": 0, "scale": 2.0, "focused": False},
    {"name": "DP-3", "width": 1920, "height": 1200, "x": 1440, "y": 0, "scale": 1.0, "focused": True},
])


@pytest.fixture
def picker():
    """Create a ScreenPicker instance."""
    return ScreenPicker()


@pytest.fixture
def sample_image(tmp_path) -> tuple[Path, Image.Image]:
    """Create a test image with known colors."""
    img = Image.new("RGB", (100, 100), (128, 128, 128))  # Gray background

    # Add specific test pixels
    img.putpixel((0, 0), (255, 0, 0))       # Red at origin
    img.putpixel((50, 50), (0, 255, 0))     # Green at center
    img.putpixel((99, 99), (0, 0, 255))     # Blue at corner
    img.putpixel((10, 10), (255, 255, 255)) # White
    img.putpixel((20, 20), (0, 0, 0))       # Black

    path = tmp_path / "test_screenshot.png"
    img.save(path)
    return path, img


class TestCaptureFullScreen:
    """Test capture_full_screen() method."""

    def test_calls_grim_correctly(self, fp, picker, sample_image):
        """Verify grim is called with correct arguments."""
        path, _ = sample_image

        def copy_test_image(process):
            # Copy our test image to where grim would write
            shutil.copy(path, process.args[-1])

        fp.register(
            [picker.grim_path, "-t", "png", fp.any()],
            callback=copy_test_image,
        )

        result = picker.capture_full_screen()
        assert isinstance(result, Image.Image)
        assert result.size == (100, 100)

    def test_raises_on_grim_failure(self, fp, picker):
        """Test error handling when grim fails."""
        fp.register(
            [picker.grim_path, "-t", "png", fp.any()],
            returncode=1,
            stderr="Failed to connect to compositor",
        )

        with pytest.raises(ScreenCaptureError, match="grim failed"):
            picker.capture_full_screen()


class TestCaptureFullScreenMultiMonitor:
    """Test capture_full_screen() on multi-monitor setups.

    Bug: grim without -o captures all monitors stitched into one image.
    The picker window fullscreens on one monitor and only shows the
    top-left portion, which is always the first monitor (laptop),
    regardless of which monitor the user is actually on.

    Fix: detect the focused monitor and pass -o <name> to grim.
    """

    def test_captures_focused_monitor_only(self, fp, picker, sample_image):
        """On multi-monitor, grim must be called with -o <focused_output>."""
        path, _ = sample_image

        # Mock hyprctl to report DP-3 as focused
        fp.register(
            ["hyprctl", "monitors", "-j"],
            stdout=MULTI_MONITOR_JSON,
        )

        def copy_test_image(process):
            shutil.copy(path, process.args[-1])

        # Expect grim to be called with -o DP-3
        fp.register(
            [picker.grim_path, "-o", "DP-3", "-t", "png", fp.any()],
            callback=copy_test_image,
        )

        result = picker.capture_full_screen()
        assert isinstance(result, Image.Image)

    def test_falls_back_without_hyprctl(self, fp, picker, sample_image):
        """If hyprctl is unavailable, grim captures everything (graceful fallback)."""
        path, _ = sample_image

        def copy_test_image(process):
            shutil.copy(path, process.args[-1])

        # No hyprctl registered — subprocess will raise FileNotFoundError
        # grim should be called without -o
        fp.register(
            [picker.grim_path, "-t", "png", fp.any()],
            callback=copy_test_image,
        )

        result = picker.capture_full_screen()
        assert isinstance(result, Image.Image)


class TestCaptureRegion:
    """Test capture_region() method."""

    def test_calls_grim_with_geometry(self, fp, picker, sample_image):
        """Verify grim is called with geometry argument."""
        path, _ = sample_image
        geometry = "100,100 50x50"

        def copy_test_image(process):
            shutil.copy(path, process.args[-1])

        fp.register(
            [picker.grim_path, "-g", geometry, "-t", "png", fp.any()],
            callback=copy_test_image,
        )

        result = picker.capture_region(geometry)
        assert isinstance(result, Image.Image)


class TestSelectPoint:
    """Test select_point() method."""

    def test_parses_slurp_output(self, fp, picker):
        """Test parsing slurp's coordinate output."""
        fp.register(
            [picker.slurp_path, "-p", "-f", "%x %y"],
            stdout="150 200\n",
        )

        point = picker.select_point()
        assert point == (150, 200)

    def test_returns_none_on_cancel(self, fp, picker):
        """Test handling user cancellation."""
        fp.register(
            [picker.slurp_path, "-p", "-f", "%x %y"],
            returncode=1,
        )

        point = picker.select_point()
        assert point is None

    def test_returns_none_on_invalid_output(self, fp, picker):
        """Test handling malformed slurp output."""
        fp.register(
            [picker.slurp_path, "-p", "-f", "%x %y"],
            stdout="invalid",
        )

        point = picker.select_point()
        assert point is None


class TestSelectRegion:
    """Test select_region() method."""

    def test_parses_region_output(self, fp, picker):
        """Test parsing slurp's region output."""
        fp.register(
            [picker.slurp_path, "-f", "%x,%y %wx%h"],
            stdout="100,200 300x400\n",
        )

        region = picker.select_region()
        assert region == "100,200 300x400"

    def test_returns_none_on_cancel(self, fp, picker):
        """Test handling user cancellation."""
        fp.register(
            [picker.slurp_path, "-f", "%x,%y %wx%h"],
            returncode=1,
        )

        region = picker.select_region()
        assert region is None


class TestPickColorAt:
    """Test pick_color_at() method."""

    def test_extracts_red(self, picker, sample_image):
        """Test extracting red pixel."""
        _, img = sample_image
        color = picker.pick_color_at(0, 0, img)
        assert color == Color(255, 0, 0)

    def test_extracts_green(self, picker, sample_image):
        """Test extracting green pixel."""
        _, img = sample_image
        color = picker.pick_color_at(50, 50, img)
        assert color == Color(0, 255, 0)

    def test_extracts_blue(self, picker, sample_image):
        """Test extracting blue pixel."""
        _, img = sample_image
        color = picker.pick_color_at(99, 99, img)
        assert color == Color(0, 0, 255)

    def test_extracts_background(self, picker, sample_image):
        """Test extracting background gray pixel."""
        _, img = sample_image
        color = picker.pick_color_at(5, 5, img)
        assert color == Color(128, 128, 128)

    def test_out_of_bounds_raises(self, picker, sample_image):
        """Test error on out-of-bounds coordinates."""
        _, img = sample_image
        with pytest.raises(ValueError, match="out of bounds"):
            picker.pick_color_at(100, 100, img)

    def test_negative_coords_raises(self, picker, sample_image):
        """Test error on negative coordinates."""
        _, img = sample_image
        with pytest.raises(ValueError, match="out of bounds"):
            picker.pick_color_at(-1, 0, img)

    def test_rgba_image(self, picker, tmp_path):
        """Test with RGBA image."""
        img = Image.new("RGBA", (10, 10), (100, 150, 200, 255))
        color = picker.pick_color_at(5, 5, img)
        assert color == Color(100, 150, 200)

    def test_grayscale_image(self, picker, tmp_path):
        """Test with grayscale image."""
        img = Image.new("L", (10, 10), 128)
        color = picker.pick_color_at(5, 5, img)
        assert color == Color(128, 128, 128)


class TestPickColorInteractive:
    """Test pick_color_interactive() method."""

    def test_full_workflow(self, fp, picker, sample_image):
        """Test complete interactive pick workflow."""
        path, _ = sample_image

        def copy_test_image(process):
            shutil.copy(path, process.args[-1])

        fp.register(
            [picker.grim_path, "-t", "png", fp.any()],
            callback=copy_test_image,
        )
        fp.register(
            [picker.slurp_path, "-p", "-f", "%x %y"],
            stdout="50 50\n",
        )

        color = picker.pick_color_interactive()
        assert color == Color(0, 255, 0)  # Green at (50, 50)

    def test_returns_none_on_cancel(self, fp, picker, sample_image):
        """Test handling cancelled pick."""
        path, _ = sample_image

        def copy_test_image(process):
            shutil.copy(path, process.args[-1])

        fp.register(
            [picker.grim_path, "-t", "png", fp.any()],
            callback=copy_test_image,
        )
        fp.register(
            [picker.slurp_path, "-p", "-f", "%x %y"],
            returncode=1,
        )

        color = picker.pick_color_interactive()
        assert color is None

    def test_calls_screenshot_callback(self, fp, picker, sample_image):
        """Test that screenshot callback is invoked."""
        path, _ = sample_image
        callback_called = []

        def on_screenshot(img):
            callback_called.append(img)

        def copy_test_image(process):
            shutil.copy(path, process.args[-1])

        fp.register(
            [picker.grim_path, "-t", "png", fp.any()],
            callback=copy_test_image,
        )
        fp.register(
            [picker.slurp_path, "-p", "-f", "%x %y"],
            stdout="50 50\n",
        )

        picker.pick_color_interactive(on_screenshot=on_screenshot)

        assert len(callback_called) == 1
        assert isinstance(callback_called[0], Image.Image)


class TestGetPixelRegion:
    """Test get_pixel_region() method."""

    def test_extracts_correct_size(self, picker, sample_image):
        """Test extracted grid has correct dimensions."""
        _, img = sample_image
        radius = 5
        grid = picker.get_pixel_region(img, 50, 50, radius)

        expected_size = 2 * radius + 1
        assert len(grid) == expected_size
        assert all(len(row) == expected_size for row in grid)

    def test_center_pixel_is_correct(self, picker, sample_image):
        """Test that center pixel matches expected color."""
        _, img = sample_image
        grid = picker.get_pixel_region(img, 50, 50, 2)

        # Center is at index (radius, radius)
        center = grid[2][2]
        assert center == (0, 255, 0)  # Green

    def test_out_of_bounds_returns_gray(self, picker, sample_image):
        """Test that out-of-bounds pixels are gray."""
        _, img = sample_image
        # Pick from corner, so some pixels will be out of bounds
        grid = picker.get_pixel_region(img, 0, 0, 2)

        # Top-left pixels should be gray (out of bounds)
        assert grid[0][0] == (128, 128, 128)
        assert grid[0][1] == (128, 128, 128)
        assert grid[1][0] == (128, 128, 128)

        # Center (which is 0,0 in original) should be red
        assert grid[2][2] == (255, 0, 0)

    def test_single_pixel(self, picker, sample_image):
        """Test extracting single pixel (radius=0)."""
        _, img = sample_image
        grid = picker.get_pixel_region(img, 50, 50, 0)

        assert len(grid) == 1
        assert len(grid[0]) == 1
        assert grid[0][0] == (0, 255, 0)
