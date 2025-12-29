"""Tests for ClipboardService."""
import pytest

from om_slurp.services.clipboard import ClipboardService
from om_slurp.core.color import Color


@pytest.fixture
def clipboard():
    """Create a ClipboardService instance."""
    return ClipboardService()


class TestCopy:
    """Test copy() method."""

    def test_calls_wl_copy(self, fp, clipboard):
        """Test that wl-copy is called correctly."""
        fp.register([clipboard.wl_copy_path, "test text"])

        result = clipboard.copy("test text")
        assert result is True

    def test_returns_false_on_failure(self, fp, clipboard):
        """Test error handling."""
        fp.register(
            [clipboard.wl_copy_path, "test"],
            returncode=1,
        )

        result = clipboard.copy("test")
        assert result is False


class TestCopyColor:
    """Test copy_color() method."""

    def test_copies_hex_format(self, fp, clipboard):
        """Test copying color as hex."""
        color = Color(255, 128, 64)
        fp.register([clipboard.wl_copy_path, "#FF8040"])

        result = clipboard.copy_color(color, "hex")
        assert result is True

    def test_copies_rgb_format(self, fp, clipboard):
        """Test copying color as rgb."""
        color = Color(255, 128, 64)
        fp.register([clipboard.wl_copy_path, "rgb(255, 128, 64)"])

        result = clipboard.copy_color(color, "rgb")
        assert result is True

    def test_copies_hsl_format(self, fp, clipboard):
        """Test copying color as hsl."""
        color = Color(255, 0, 0)  # Pure red
        fp.register([clipboard.wl_copy_path, "hsl(0, 100%, 50%)"])

        result = clipboard.copy_color(color, "hsl")
        assert result is True

    def test_default_format_is_hex(self, fp, clipboard):
        """Test that default format is hex."""
        color = Color(100, 100, 100)
        fp.register([clipboard.wl_copy_path, "#646464"])

        result = clipboard.copy_color(color)
        assert result is True
