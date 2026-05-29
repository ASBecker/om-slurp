"""Color representation with format conversions.

Uses colorsys for HSL/HSV conversions and custom formulas for CMYK.
All internal storage is RGB (0-255 integers).
"""
import colorsys
import re
from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Color:
    """Immutable color with conversion methods.

    Stores color as RGB integers (0-255). Provides conversion to/from
    various color formats including Hex, HSL, HSV, and CMYK.
    """
    r: int  # 0-255
    g: int  # 0-255
    b: int  # 0-255

    def __post_init__(self):
        """Validate RGB values are in valid range."""
        for value, name in [(self.r, 'r'), (self.g, 'g'), (self.b, 'b')]:
            if not isinstance(value, int):
                raise TypeError(f"{name} must be an integer, got {type(value).__name__}")
            if not 0 <= value <= 255:
                raise ValueError(f"{name} must be 0-255, got {value}")

    # Factory methods

    @classmethod
    def from_hex(cls, hex_str: str) -> "Color":
        """Create Color from hex string (with or without #)."""
        hex_str = hex_str.lstrip('#')
        if not re.match(r'^[0-9A-Fa-f]{6}$', hex_str):
            raise ValueError(f"Invalid hex color: {hex_str}")
        r = int(hex_str[0:2], 16)
        g = int(hex_str[2:4], 16)
        b = int(hex_str[4:6], 16)
        return cls(r, g, b)

    @classmethod
    def from_rgb_float(cls, r: float, g: float, b: float) -> "Color":
        """Create Color from RGB floats (0.0-1.0)."""
        return cls(
            int(round(r * 255)),
            int(round(g * 255)),
            int(round(b * 255)),
        )

    @classmethod
    def from_hsl(cls, h: float, s: float, l: float) -> "Color":
        """Create Color from HSL values.

        Args:
            h: Hue (0-360)
            s: Saturation (0-100)
            l: Lightness (0-100)
        """
        # Convert to colorsys format (0-1)
        h_norm = (h % 360) / 360.0
        s_norm = max(0, min(100, s)) / 100.0
        l_norm = max(0, min(100, l)) / 100.0

        r, g, b = colorsys.hls_to_rgb(h_norm, l_norm, s_norm)
        return cls.from_rgb_float(r, g, b)

    @classmethod
    def from_hsv(cls, h: float, s: float, v: float) -> "Color":
        """Create Color from HSV values.

        Args:
            h: Hue (0-360)
            s: Saturation (0-100)
            v: Value (0-100)
        """
        h_norm = (h % 360) / 360.0
        s_norm = max(0, min(100, s)) / 100.0
        v_norm = max(0, min(100, v)) / 100.0

        r, g, b = colorsys.hsv_to_rgb(h_norm, s_norm, v_norm)
        return cls.from_rgb_float(r, g, b)

    @classmethod
    def from_cmyk(cls, c: float, m: float, y: float, k: float) -> "Color":
        """Create Color from CMYK values (0-100 each)."""
        c = max(0, min(100, c)) / 100.0
        m = max(0, min(100, m)) / 100.0
        y = max(0, min(100, y)) / 100.0
        k = max(0, min(100, k)) / 100.0

        r = 255 * (1 - c) * (1 - k)
        g = 255 * (1 - m) * (1 - k)
        b = 255 * (1 - y) * (1 - k)

        return cls(int(round(r)), int(round(g)), int(round(b)))

    # Conversion properties

    @property
    def hex(self) -> str:
        """Color as hex string with # prefix."""
        return f"#{self.r:02X}{self.g:02X}{self.b:02X}"

    @property
    def hex_no_hash(self) -> str:
        """Color as hex string without # prefix."""
        return f"{self.r:02X}{self.g:02X}{self.b:02X}"

    @property
    def rgb_tuple(self) -> Tuple[int, int, int]:
        """Color as RGB tuple (0-255)."""
        return (self.r, self.g, self.b)

    @property
    def rgb_float(self) -> Tuple[float, float, float]:
        """Color as RGB tuple (0.0-1.0)."""
        return (self.r / 255.0, self.g / 255.0, self.b / 255.0)

    @property
    def hsl(self) -> Tuple[float, float, float]:
        """Color as HSL tuple (H: 0-360, S: 0-100, L: 0-100)."""
        r, g, b = self.rgb_float
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        return (h * 360, s * 100, l * 100)

    @property
    def hsv(self) -> Tuple[float, float, float]:
        """Color as HSV tuple (H: 0-360, S: 0-100, V: 0-100)."""
        r, g, b = self.rgb_float
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        return (h * 360, s * 100, v * 100)

    @property
    def cmyk(self) -> Tuple[float, float, float, float]:
        """Color as CMYK tuple (0-100 each)."""
        r, g, b = self.rgb_float

        # Handle black
        k = 1 - max(r, g, b)
        if k == 1:
            return (0.0, 0.0, 0.0, 100.0)

        c = (1 - r - k) / (1 - k)
        m = (1 - g - k) / (1 - k)
        y = (1 - b - k) / (1 - k)

        return (c * 100, m * 100, y * 100, k * 100)

    # Format output

    def format_as(self, fmt: str) -> str:
        """Format color as string for clipboard.

        Args:
            fmt: Format name - one of:
                - "hex": #RRGGBB
                - "hex_no_hash": RRGGBB
                - "rgb": rgb(R, G, B)
                - "rgb_float": rgb(0.0, 0.0, 0.0)
                - "rgb_css": R, G, B
                - "hsl": hsl(H, S%, L%)
                - "hsv": hsv(H, S%, V%)
                - "cmyk": cmyk(C%, M%, Y%, K%)

        Returns:
            Formatted color string.

        Raises:
            ValueError: If format is unknown.
        """
        if fmt == "hex":
            return self.hex
        elif fmt == "hex_no_hash":
            return self.hex_no_hash
        elif fmt == "rgb":
            return f"rgb({self.r}, {self.g}, {self.b})"
        elif fmt == "rgb_float":
            r, g, b = self.rgb_float
            return f"rgb({r:.3f}, {g:.3f}, {b:.3f})"
        elif fmt == "rgb_css":
            return f"{self.r}, {self.g}, {self.b}"
        elif fmt == "hsl":
            h, s, l = self.hsl
            return f"hsl({h:.0f}, {s:.0f}%, {l:.0f}%)"
        elif fmt == "hsv":
            h, s, v = self.hsv
            return f"hsv({h:.0f}, {s:.0f}%, {v:.0f}%)"
        elif fmt == "cmyk":
            c, m, y, k = self.cmyk
            return f"cmyk({c:.0f}%, {m:.0f}%, {y:.0f}%, {k:.0f}%)"
        else:
            raise ValueError(f"Unknown format: {fmt}")

    def __str__(self) -> str:
        """Default string representation is hex."""
        return self.hex

    def __repr__(self) -> str:
        return f"Color(r={self.r}, g={self.g}, b={self.b})"
