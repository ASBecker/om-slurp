"""Application configuration with JSON persistence.

Handles settings storage and color history.
"""
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Optional


DEFAULT_CONFIG_DIR = Path.home() / ".config" / "hyprslurp"
DEFAULT_CONFIG_FILE = DEFAULT_CONFIG_DIR / "settings.json"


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

        Args:
            path: Config file path. Defaults to ~/.config/hyprslurp/settings.json

        Returns:
            Config instance with loaded or default values.
        """
        if path is None:
            path = DEFAULT_CONFIG_FILE

        if not path.exists():
            return cls()

        try:
            with open(path, "r") as f:
                data = json.load(f)
            return cls(**data)
        except (json.JSONDecodeError, TypeError, KeyError):
            # Return defaults on invalid config
            return cls()

    def save(self, path: Optional[Path] = None) -> None:
        """Save configuration to file.

        Args:
            path: Config file path. Defaults to ~/.config/hyprslurp/settings.json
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
        return [
            "hex",
            "hex_no_hash",
            "rgb",
            "rgb_float",
            "rgb_css",
            "hsl",
            "hsv",
            "cmyk",
        ]

    def validate(self) -> List[str]:
        """Validate configuration values.

        Returns:
            List of validation error messages (empty if valid).
        """
        errors = []

        if self.default_format not in self.available_formats:
            errors.append(f"Invalid default_format: {self.default_format}")

        if self.magnifier_zoom < 1 or self.magnifier_zoom > 32:
            errors.append(f"magnifier_zoom must be 1-32, got {self.magnifier_zoom}")

        if self.magnifier_size < 3 or self.magnifier_size > 51:
            errors.append(f"magnifier_size must be 3-51, got {self.magnifier_size}")

        if self.magnifier_size % 2 == 0:
            errors.append(f"magnifier_size must be odd, got {self.magnifier_size}")

        if self.max_recent < 1 or self.max_recent > 100:
            errors.append(f"max_recent must be 1-100, got {self.max_recent}")

        return errors
