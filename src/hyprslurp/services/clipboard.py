"""Clipboard integration via wl-copy.

Uses Wayland-compatible clipboard tool for copying text.
"""
import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core.color import Color


class ClipboardError(Exception):
    """Raised when clipboard operation fails."""
    pass


class ClipboardService:
    """Clipboard integration using wl-copy.

    Provides methods to copy text and formatted colors
    to the Wayland clipboard.
    """

    def __init__(self, wl_copy_path: str = "wl-copy"):
        """Initialize clipboard service.

        Args:
            wl_copy_path: Path to wl-copy executable.
        """
        self.wl_copy_path = wl_copy_path

    def copy(self, text: str) -> bool:
        """Copy text to clipboard.

        Args:
            text: Text to copy.

        Returns:
            True if successful, False otherwise.
        """
        try:
            # Use Popen to avoid blocking - wl-copy will persist in background
            process = subprocess.Popen(
                [self.wl_copy_path, text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            # Don't wait for it - wl-copy holds clipboard in background
            return True
        except FileNotFoundError:
            return False
        except Exception:
            return False

    def copy_color(self, color: "Color", fmt: str = "hex") -> bool:
        """Copy color in specified format.

        Args:
            color: Color to copy.
            fmt: Format to use (see Color.format_as).

        Returns:
            True if successful, False otherwise.
        """
        formatted = color.format_as(fmt)
        return self.copy(formatted)
