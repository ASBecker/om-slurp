"""Tests for the Color class."""
import pytest
from hyprslurp.core.color import Color


class TestColorCreation:
    """Test Color instantiation and validation."""

    def test_valid_rgb(self):
        c = Color(255, 128, 0)
        assert c.r == 255
        assert c.g == 128
        assert c.b == 0

    def test_zero_values(self):
        c = Color(0, 0, 0)
        assert c.rgb_tuple == (0, 0, 0)

    def test_max_values(self):
        c = Color(255, 255, 255)
        assert c.rgb_tuple == (255, 255, 255)

    def test_negative_value_raises(self):
        with pytest.raises(ValueError, match="must be 0-255"):
            Color(-1, 0, 0)

    def test_value_over_255_raises(self):
        with pytest.raises(ValueError, match="must be 0-255"):
            Color(256, 0, 0)

    def test_float_value_raises(self):
        with pytest.raises(TypeError, match="must be an integer"):
            Color(255.0, 0, 0)

    def test_immutable(self):
        c = Color(100, 100, 100)
        with pytest.raises(AttributeError):
            c.r = 200


class TestFromHex:
    """Test Color.from_hex() factory method."""

    def test_with_hash(self):
        c = Color.from_hex("#FF8000")
        assert c.rgb_tuple == (255, 128, 0)

    def test_without_hash(self):
        c = Color.from_hex("FF8000")
        assert c.rgb_tuple == (255, 128, 0)

    def test_lowercase(self):
        c = Color.from_hex("#ff8000")
        assert c.rgb_tuple == (255, 128, 0)

    def test_black(self):
        c = Color.from_hex("#000000")
        assert c.rgb_tuple == (0, 0, 0)

    def test_white(self):
        c = Color.from_hex("#FFFFFF")
        assert c.rgb_tuple == (255, 255, 255)

    def test_invalid_length(self):
        with pytest.raises(ValueError, match="Invalid hex color"):
            Color.from_hex("#FFF")

    def test_invalid_characters(self):
        with pytest.raises(ValueError, match="Invalid hex color"):
            Color.from_hex("#GGGGGG")


class TestFromRgbFloat:
    """Test Color.from_rgb_float() factory method."""

    def test_full_values(self):
        c = Color.from_rgb_float(1.0, 0.5, 0.0)
        assert c.r == 255
        assert c.g == 128
        assert c.b == 0

    def test_zero_values(self):
        c = Color.from_rgb_float(0.0, 0.0, 0.0)
        assert c.rgb_tuple == (0, 0, 0)

    def test_rounding(self):
        # 0.502 * 255 = 128.01, should round to 128
        c = Color.from_rgb_float(0.502, 0.502, 0.502)
        assert c.rgb_tuple == (128, 128, 128)


class TestHexConversion:
    """Test RGB to Hex conversion."""

    def test_red(self):
        c = Color(255, 0, 0)
        assert c.hex == "#FF0000"

    def test_green(self):
        c = Color(0, 255, 0)
        assert c.hex == "#00FF00"

    def test_blue(self):
        c = Color(0, 0, 255)
        assert c.hex == "#0000FF"

    def test_black(self):
        c = Color(0, 0, 0)
        assert c.hex == "#000000"

    def test_white(self):
        c = Color(255, 255, 255)
        assert c.hex == "#FFFFFF"

    def test_no_hash(self):
        c = Color(255, 128, 64)
        assert c.hex_no_hash == "FF8040"

    def test_leading_zeros(self):
        c = Color(1, 2, 3)
        assert c.hex == "#010203"


class TestHslConversion:
    """Test RGB <-> HSL conversion."""

    # Reference values: (RGB, HSL)
    HSL_TEST_CASES = [
        ((255, 0, 0), (0, 100, 50)),      # Red
        ((0, 255, 0), (120, 100, 50)),    # Green
        ((0, 0, 255), (240, 100, 50)),    # Blue
        ((255, 255, 0), (60, 100, 50)),   # Yellow
        ((0, 255, 255), (180, 100, 50)),  # Cyan
        ((255, 0, 255), (300, 100, 50)),  # Magenta
        ((255, 255, 255), (0, 0, 100)),   # White (hue undefined, use 0)
        ((0, 0, 0), (0, 0, 0)),           # Black
        ((128, 128, 128), (0, 0, 50.2)),  # Gray
    ]

    @pytest.mark.parametrize("rgb,expected_hsl", HSL_TEST_CASES)
    def test_rgb_to_hsl(self, rgb, expected_hsl):
        c = Color(*rgb)
        h, s, l = c.hsl
        assert h == pytest.approx(expected_hsl[0], abs=0.5)
        assert s == pytest.approx(expected_hsl[1], abs=0.5)
        assert l == pytest.approx(expected_hsl[2], abs=0.5)

    def test_hsl_roundtrip(self):
        """HSL -> RGB -> HSL should preserve values for chromatic colors."""
        original = Color(200, 100, 50)
        h, s, l = original.hsl
        restored = Color.from_hsl(h, s, l)
        # Allow 1 unit tolerance due to rounding
        assert abs(original.r - restored.r) <= 1
        assert abs(original.g - restored.g) <= 1
        assert abs(original.b - restored.b) <= 1


class TestHsvConversion:
    """Test RGB <-> HSV conversion."""

    HSV_TEST_CASES = [
        ((255, 0, 0), (0, 100, 100)),     # Red
        ((0, 255, 0), (120, 100, 100)),   # Green
        ((0, 0, 255), (240, 100, 100)),   # Blue
        ((255, 255, 255), (0, 0, 100)),   # White
        ((0, 0, 0), (0, 0, 0)),           # Black
        ((128, 128, 128), (0, 0, 50.2)),  # Gray
    ]

    @pytest.mark.parametrize("rgb,expected_hsv", HSV_TEST_CASES)
    def test_rgb_to_hsv(self, rgb, expected_hsv):
        c = Color(*rgb)
        h, s, v = c.hsv
        assert h == pytest.approx(expected_hsv[0], abs=0.5)
        assert s == pytest.approx(expected_hsv[1], abs=0.5)
        assert v == pytest.approx(expected_hsv[2], abs=0.5)

    def test_hsv_roundtrip(self):
        """HSV -> RGB -> HSV should preserve values."""
        original = Color(200, 100, 50)
        h, s, v = original.hsv
        restored = Color.from_hsv(h, s, v)
        assert abs(original.r - restored.r) <= 1
        assert abs(original.g - restored.g) <= 1
        assert abs(original.b - restored.b) <= 1


class TestCmykConversion:
    """Test RGB <-> CMYK conversion."""

    CMYK_TEST_CASES = [
        ((255, 0, 0), (0, 100, 100, 0)),    # Red
        ((0, 255, 0), (100, 0, 100, 0)),    # Green
        ((0, 0, 255), (100, 100, 0, 0)),    # Blue
        ((255, 255, 255), (0, 0, 0, 0)),    # White
        ((0, 0, 0), (0, 0, 0, 100)),        # Black
    ]

    @pytest.mark.parametrize("rgb,expected_cmyk", CMYK_TEST_CASES)
    def test_rgb_to_cmyk(self, rgb, expected_cmyk):
        c = Color(*rgb)
        cmyk = c.cmyk
        assert cmyk[0] == pytest.approx(expected_cmyk[0], abs=0.5)
        assert cmyk[1] == pytest.approx(expected_cmyk[1], abs=0.5)
        assert cmyk[2] == pytest.approx(expected_cmyk[2], abs=0.5)
        assert cmyk[3] == pytest.approx(expected_cmyk[3], abs=0.5)

    def test_cmyk_roundtrip(self):
        """CMYK -> RGB -> CMYK should preserve values approximately."""
        original = Color(200, 100, 50)
        c, m, y, k = original.cmyk
        restored = Color.from_cmyk(c, m, y, k)
        assert abs(original.r - restored.r) <= 1
        assert abs(original.g - restored.g) <= 1
        assert abs(original.b - restored.b) <= 1


class TestFormatAs:
    """Test format_as() output strings."""

    def test_hex(self):
        c = Color(255, 128, 64)
        assert c.format_as("hex") == "#FF8040"

    def test_hex_no_hash(self):
        c = Color(255, 128, 64)
        assert c.format_as("hex_no_hash") == "FF8040"

    def test_rgb(self):
        c = Color(255, 128, 64)
        assert c.format_as("rgb") == "rgb(255, 128, 64)"

    def test_rgb_float(self):
        c = Color(255, 128, 0)
        result = c.format_as("rgb_float")
        assert result == "rgb(1.000, 0.502, 0.000)"

    def test_rgb_css(self):
        c = Color(255, 128, 64)
        assert c.format_as("rgb_css") == "255, 128, 64"

    def test_hsl(self):
        c = Color(255, 0, 0)  # Pure red
        assert c.format_as("hsl") == "hsl(0, 100%, 50%)"

    def test_hsv(self):
        c = Color(255, 0, 0)  # Pure red
        assert c.format_as("hsv") == "hsv(0, 100%, 100%)"

    def test_cmyk(self):
        c = Color(255, 0, 0)  # Pure red
        assert c.format_as("cmyk") == "cmyk(0%, 100%, 100%, 0%)"

    def test_unknown_format_raises(self):
        c = Color(255, 0, 0)
        with pytest.raises(ValueError, match="Unknown format"):
            c.format_as("unknown")


class TestStringMethods:
    """Test __str__ and __repr__."""

    def test_str(self):
        c = Color(255, 128, 64)
        assert str(c) == "#FF8040"

    def test_repr(self):
        c = Color(255, 128, 64)
        assert repr(c) == "Color(r=255, g=128, b=64)"


class TestEquality:
    """Test Color equality (dataclass provides this)."""

    def test_equal(self):
        c1 = Color(100, 100, 100)
        c2 = Color(100, 100, 100)
        assert c1 == c2

    def test_not_equal(self):
        c1 = Color(100, 100, 100)
        c2 = Color(100, 100, 101)
        assert c1 != c2

    def test_hashable(self):
        """Colors should be hashable for use in sets/dicts."""
        c1 = Color(100, 100, 100)
        c2 = Color(100, 100, 100)
        s = {c1, c2}
        assert len(s) == 1
