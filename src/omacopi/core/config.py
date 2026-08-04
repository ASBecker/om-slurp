"""Application configuration with JSON persistence.

Handles settings storage and color history.
"""
import json
from dataclasses import dataclass, field, fields, asdict
from pathlib import Path
from typing import List, Optional

from .color import FORMATS

DEFAULT_CONFIG_DIR = Path.home() / ".config" / "omacopi"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "settings.json"

# Pre-rename location (the project used to be called hyprslurp); read as
# a fallback so existing users keep their settings and color history.
LEGACY_CONFIG_FILE = Path.home() / ".config" / "hyprslurp" / "settings.json"


@dataclass
class Config:
    """Application configuration.

    Stores user preferences and color history.
    """
    # Default color format for clipboard
    default_format: str = "hex"

    # Magnifier settings
    magnifier_zoom: int = 8
    magnifier_size: int = 11  # Pixels shown (odd for center)

    # Color history (hex values)
    recent_colors: List[str] = field(default_factory=list)
    max_recent: int = 20

    # Behavior
    auto_copy: bool = True

    @classmethod
    def load(cls, path: Optional[Path] = None) -> "Config":
        """Load configuration from file.

        Unknown keys are ignored (rather than discarding the whole file,
        which would wipe the user's color history on the next save), and
        out-of-range values are clamped back to safe ones.

        Args:
            path: Config file path. Defaults to DEFAULT_CONFIG_FILE.

        Returns:
            Config instance with loaded or default values.
        """
        if path is None:
            path = DEFAULT_CONFIG_FILE
            if not path.exists() and LEGACY_CONFIG_FILE.exists():
                path = LEGACY_CONFIG_FILE

        if not path.exists():
            return cls()

        try:
            with open(path, "r") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            return cls()

        if not isinstance(data, dict):
            return cls()

        known = {f.name for f in fields(cls)}
        config = cls(**{k: v for k, v in data.items() if k in known})
        config._sanitize()
        return config

    def _sanitize(self) -> None:
        """Clamp loaded values into valid ranges, falling back per-field."""
        if self.default_format not in FORMATS:
            self.default_format = "hex"

        self.magnifier_zoom = _clamp_int(self.magnifier_zoom, 1, 32, default=8)
        self.magnifier_size = _clamp_int(self.magnifier_size, 3, 51, default=11)
        if self.magnifier_size % 2 == 0:
            self.magnifier_size += 1  # must be odd so there's a center pixel

        self.max_recent = _clamp_int(self.max_recent, 1, 100, default=20)

        if not isinstance(self.recent_colors, list):
            self.recent_colors = []
        else:
            self.recent_colors = [
                c for c in self.recent_colors if isinstance(c, str)
            ][: self.max_recent]

        self.auto_copy = bool(self.auto_copy)

    def save(self, path: Optional[Path] = None) -> None:
        """Save configuration to file.

        Args:
            path: Config file path. Defaults to DEFAULT_CONFIG_FILE.
        """
        if path is None:
            path = DEFAULT_CONFIG_FILE

        # Ensure directory exists
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w") as f:
            json.dump(asdict(self), f, indent=2)

    def add_recent_color(self, hex_color: str) -> None:
        """Add a color to recent history.

        The color is added to the front of the list.
        Duplicates are removed. List is trimmed to max_recent.

        Args:
            hex_color: Color in hex format (e.g., "#FF0000")
        """
        # Normalize to uppercase with hash
        normalized = hex_color.upper()
        if not normalized.startswith("#"):
            normalized = "#" + normalized

        # Remove if already in list (to move to front)
        if normalized in self.recent_colors:
            self.recent_colors.remove(normalized)

        # Add to front
        self.recent_colors.insert(0, normalized)

        # Trim to max
        self.recent_colors = self.recent_colors[:self.max_recent]

    def clear_recent_colors(self) -> None:
        """Clear all recent colors."""
        self.recent_colors = []

    @property
    def available_formats(self) -> List[str]:
        """List of available color formats."""
        return list(FORMATS)


def _clamp_int(value, lo: int, hi: int, default: int) -> int:
    """Clamp value to [lo, hi]; non-integers fall back to default."""
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(lo, min(hi, value))
