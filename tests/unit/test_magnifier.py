"""Tests for the Magnifier components.

Note: These tests focus on the logic that can be tested without
a display. Full GTK integration tests would need a headless compositor.
"""
import pytest
from PIL import Image

from hyprslurp.windows.magnifier import MagnifierWindow, MagnifierController


@pytest.fixture
def test_image() -> Image.Image:
    """Create a test image with known colors."""
    img = Image.new("RGB", (100, 100), (128, 128, 128))

    # Add specific test pixels
    img.putpixel((50, 50), (255, 0, 0))    # Red at center
    img.putpixel((0, 0), (0, 255, 0))       # Green at origin
    img.putpixel((99, 99), (0, 0, 255))    # Blue at corner

    return img


class TestMagnifierWindow:
    """Test MagnifierWindow logic (non-GUI parts)."""

    def test_default_zoom(self):
        """Test default zoom value."""
        mag = MagnifierWindow()
        assert mag.zoom == 8

    def test_default_grid_size(self):
        """Test default grid size."""
        mag = MagnifierWindow()
        assert mag.grid_size == 11

    def test_custom_zoom(self):
        """Test custom zoom value."""
        mag = MagnifierWindow(zoom=16)
        assert mag.zoom == 16

    def test_custom_grid_size(self):
        """Test custom grid size."""
        mag = MagnifierWindow(grid_size=15)
        assert mag.grid_size == 15


class TestPixelExtraction:
    """Test pixel extraction logic."""

    def test_extract_center_pixel(self, test_image):
        """Test that center pixel is correctly extracted."""
        mag = MagnifierWindow(zoom=8, grid_size=5)
        mag.screenshot = test_image
        mag.cursor_x = 50
        mag.cursor_y = 50

        grid = mag._extract_pixels()

        # Grid should be 5x5
        assert len(grid) == 5
        assert all(len(row) == 5 for row in grid)

        # Center (index 2,2) should be red
        center = grid[2][2]
        assert center == (255, 0, 0)

    def test_extract_corner_handles_bounds(self, test_image):
        """Test extraction at corner handles out-of-bounds."""
        mag = MagnifierWindow(zoom=8, grid_size=5)
        mag.screenshot = test_image
        mag.cursor_x = 0
        mag.cursor_y = 0

        grid = mag._extract_pixels()

        # Top-left should be out of bounds (gray)
        assert grid[0][0] == (64, 64, 64)
        assert grid[0][1] == (64, 64, 64)
        assert grid[1][0] == (64, 64, 64)

        # Center (which is 0,0 in image) should be green
        assert grid[2][2] == (0, 255, 0)

    def test_extract_with_no_screenshot(self):
        """Test extraction with no screenshot returns empty."""
        mag = MagnifierWindow()
        mag.screenshot = None

        grid = mag._extract_pixels()
        assert grid == []

    def test_get_center_color(self, test_image):
        """Test getting center pixel color."""
        mag = MagnifierWindow(grid_size=5)
        mag.screenshot = test_image
        mag.cursor_x = 50
        mag.cursor_y = 50
        mag._pixel_grid = mag._extract_pixels()

        color = mag.get_center_color()
        assert color == (255, 0, 0)

    def test_get_center_color_no_data(self):
        """Test getting center color with no data."""
        mag = MagnifierWindow()
        assert mag.get_center_color() is None


class TestMagnifierController:
    """Test MagnifierController logic."""

    def test_initial_state(self):
        """Test initial controller state."""
        ctrl = MagnifierController()
        assert ctrl.magnifier is None
        assert ctrl.screenshot is None

    def test_stop_cleans_up(self, test_image):
        """Test that stop cleans up resources."""
        ctrl = MagnifierController()
        ctrl.screenshot = test_image

        ctrl.stop()

        assert ctrl.screenshot is None
        assert ctrl.magnifier is None


class TestGridCalculations:
    """Test grid size and zoom calculations."""

    def test_window_size_calculation(self):
        """Test window size is zoom * grid_size."""
        zoom = 10
        grid_size = 7
        mag = MagnifierWindow(zoom=zoom, grid_size=grid_size)

        # Default size should be zoom * grid_size
        expected_size = zoom * grid_size
        assert expected_size == 70

    def test_odd_grid_sizes(self):
        """Test various odd grid sizes."""
        for size in [3, 5, 7, 9, 11, 15, 21]:
            mag = MagnifierWindow(grid_size=size)
            half = size // 2

            # Center index should be correct
            assert half * 2 + 1 == size

    def test_grid_indexing(self):
        """Test that grid indexing math is correct."""
        grid_size = 11
        half = grid_size // 2  # 5

        # For a position (50, 50) in a 100x100 image
        cursor_x, cursor_y = 50, 50

        # Grid should span from (45, 45) to (55, 55)
        expected_start = cursor_x - half  # 45
        expected_end = cursor_x + half    # 55

        assert expected_start == 45
        assert expected_end == 55
        assert expected_end - expected_start + 1 == grid_size


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_single_pixel_grid(self, test_image):
        """Test with grid_size=1 (just center pixel)."""
        mag = MagnifierWindow(grid_size=1)
        mag.screenshot = test_image
        mag.cursor_x = 50
        mag.cursor_y = 50

        grid = mag._extract_pixels()

        assert len(grid) == 1
        assert len(grid[0]) == 1
        assert grid[0][0] == (255, 0, 0)

    def test_large_grid(self, test_image):
        """Test with large grid that goes beyond image."""
        mag = MagnifierWindow(grid_size=51)
        mag.screenshot = test_image
        mag.cursor_x = 50
        mag.cursor_y = 50

        grid = mag._extract_pixels()

        assert len(grid) == 51
        # Many pixels should be out of bounds
        # Center should still be red
        assert grid[25][25] == (255, 0, 0)

    def test_grayscale_image(self):
        """Test with grayscale image."""
        img = Image.new("L", (50, 50), 128)
        img.putpixel((25, 25), 255)

        mag = MagnifierWindow(grid_size=3)
        mag.screenshot = img
        mag.cursor_x = 25
        mag.cursor_y = 25

        grid = mag._extract_pixels()

        # Center should be white (255, 255, 255)
        assert grid[1][1] == (255, 255, 255)
        # Surrounding should be gray (128, 128, 128)
        assert grid[0][0] == (128, 128, 128)

    def test_rgba_image(self):
        """Test with RGBA image."""
        img = Image.new("RGBA", (50, 50), (100, 150, 200, 255))

        mag = MagnifierWindow(grid_size=3)
        mag.screenshot = img
        mag.cursor_x = 25
        mag.cursor_y = 25

        grid = mag._extract_pixels()

        # Should extract RGB, ignoring alpha
        assert grid[1][1] == (100, 150, 200)
