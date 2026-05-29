"""Pytest configuration and shared fixtures."""
import pytest
from pathlib import Path
from PIL import Image


@pytest.fixture
def temp_config_dir(tmp_path) -> Path:
    """Create a temporary config directory."""
    config_dir = tmp_path / ".config" / "hyprslurp"
    config_dir.mkdir(parents=True)
    return config_dir


@pytest.fixture
def sample_screenshot(tmp_path) -> tuple[Path, Image.Image]:
    """Create a test screenshot with various known colors.

    Returns:
        Tuple of (path to saved image, PIL Image object)
    """
    img = Image.new("RGB", (200, 200), (128, 128, 128))

    # Create a gradient background
    for x in range(200):
        for y in range(200):
            if x < 100 and y < 100:
                img.putpixel((x, y), (x * 2, y * 2, 128))

    # Add specific test color spots
    img.putpixel((0, 0), (255, 0, 0))       # Red at origin
    img.putpixel((100, 100), (0, 255, 0))   # Green at center
    img.putpixel((199, 199), (0, 0, 255))   # Blue at corner
    img.putpixel((50, 50), (255, 255, 255)) # White
    img.putpixel((150, 150), (0, 0, 0))     # Black

    path = tmp_path / "screenshot.png"
    img.save(path)
    return path, img
