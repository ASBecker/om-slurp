"""Tests for Config class."""
import pytest
import json
from pathlib import Path

from omacopi.core.config import Config


@pytest.fixture
def config_path(tmp_path) -> Path:
    """Create a temp config file path."""
    return tmp_path / "settings.json"


class TestConfigDefaults:
    """Test default configuration values."""

    def test_default_format(self):
        config = Config()
        assert config.default_format == "hex"

    def test_default_magnifier_zoom(self):
        config = Config()
        assert config.magnifier_zoom == 8

    def test_default_magnifier_size(self):
        config = Config()
        assert config.magnifier_size == 11

    def test_default_recent_colors_empty(self):
        config = Config()
        assert config.recent_colors == []

    def test_default_auto_copy(self):
        config = Config()
        assert config.auto_copy is True


class TestConfigSaveLoad:
    """Test save() and load() methods."""

    def test_save_creates_file(self, config_path):
        """Test that save creates config file."""
        config = Config()
        config.save(config_path)

        assert config_path.exists()

    def test_save_creates_directory(self, tmp_path):
        """Test that save creates parent directories."""
        deep_path = tmp_path / "nested" / "dir" / "settings.json"
        config = Config()
        config.save(deep_path)

        assert deep_path.exists()

    def test_save_writes_json(self, config_path):
        """Test that saved file is valid JSON."""
        config = Config(default_format="rgb", magnifier_zoom=16)
        config.save(config_path)

        with open(config_path) as f:
            data = json.load(f)

        assert data["default_format"] == "rgb"
        assert data["magnifier_zoom"] == 16

    def test_load_reads_values(self, config_path):
        """Test loading saved config."""
        original = Config(default_format="hsl", magnifier_zoom=12)
        original.save(config_path)

        loaded = Config.load(config_path)

        assert loaded.default_format == "hsl"
        assert loaded.magnifier_zoom == 12

    def test_load_nonexistent_returns_defaults(self, tmp_path):
        """Test loading from nonexistent file returns defaults."""
        path = tmp_path / "nonexistent.json"
        config = Config.load(path)

        assert config.default_format == "hex"

    def test_load_invalid_json_returns_defaults(self, config_path):
        """Test loading invalid JSON returns defaults."""
        config_path.write_text("not valid json")
        config = Config.load(config_path)

        assert config.default_format == "hex"

    def test_load_preserves_recent_colors(self, config_path):
        """Test that recent colors are preserved."""
        original = Config()
        original.recent_colors = ["#FF0000", "#00FF00"]
        original.save(config_path)

        loaded = Config.load(config_path)
        assert loaded.recent_colors == ["#FF0000", "#00FF00"]


class TestRecentColors:
    """Test recent color management."""

    def test_add_recent_color(self):
        """Test adding a color to history."""
        config = Config()
        config.add_recent_color("#FF0000")

        assert "#FF0000" in config.recent_colors

    def test_add_normalizes_case(self):
        """Test that colors are normalized to uppercase."""
        config = Config()
        config.add_recent_color("#ff0000")

        assert "#FF0000" in config.recent_colors

    def test_add_normalizes_hash(self):
        """Test that hash is added if missing."""
        config = Config()
        config.add_recent_color("FF0000")

        assert "#FF0000" in config.recent_colors

    def test_add_moves_duplicate_to_front(self):
        """Test that duplicate colors are moved to front."""
        config = Config()
        config.add_recent_color("#FF0000")
        config.add_recent_color("#00FF00")
        config.add_recent_color("#FF0000")

        assert config.recent_colors[0] == "#FF0000"
        assert config.recent_colors[1] == "#00FF00"
        assert len(config.recent_colors) == 2

    def test_add_respects_max_recent(self):
        """Test that list is trimmed to max_recent."""
        config = Config(max_recent=3)
        for i in range(5):
            config.add_recent_color(f"#{i:06X}")

        assert len(config.recent_colors) == 3
        # Most recent should be last added
        assert config.recent_colors[0] == "#000004"

    def test_clear_recent_colors(self):
        """Test clearing color history."""
        config = Config()
        config.add_recent_color("#FF0000")
        config.add_recent_color("#00FF00")
        config.clear_recent_colors()

        assert config.recent_colors == []


class TestAvailableFormats:
    """Test available_formats property."""

    def test_includes_hex(self):
        config = Config()
        assert "hex" in config.available_formats

    def test_includes_rgb(self):
        config = Config()
        assert "rgb" in config.available_formats

    def test_includes_hsl(self):
        config = Config()
        assert "hsl" in config.available_formats


class TestLoadRobustness:
    """Loading a damaged or foreign config must not lose user data."""

    def test_unknown_keys_are_ignored(self, config_path):
        """A stray key must not reset the whole config (and its history)."""
        config_path.write_text(json.dumps({
            "default_format": "rgb",
            "recent_colors": ["#FF0000"],
            "some_future_setting": 42,
        }))

        config = Config.load(config_path)

        assert config.default_format == "rgb"
        assert config.recent_colors == ["#FF0000"]

    def test_invalid_format_falls_back(self, config_path):
        config_path.write_text(json.dumps({"default_format": "bogus"}))
        assert Config.load(config_path).default_format == "hex"

    def test_zoom_is_clamped(self, config_path):
        config_path.write_text(json.dumps({"magnifier_zoom": 1000}))
        assert Config.load(config_path).magnifier_zoom == 32

    def test_zoom_wrong_type_falls_back(self, config_path):
        config_path.write_text(json.dumps({"magnifier_zoom": "big"}))
        assert Config.load(config_path).magnifier_zoom == 8

    def test_even_size_is_made_odd(self, config_path):
        config_path.write_text(json.dumps({"magnifier_size": 10}))
        assert Config.load(config_path).magnifier_size == 11

    def test_non_list_recent_colors_reset(self, config_path):
        config_path.write_text(json.dumps({"recent_colors": "oops"}))
        assert Config.load(config_path).recent_colors == []

    def test_non_dict_json_returns_defaults(self, config_path):
        config_path.write_text(json.dumps(["not", "a", "dict"]))
        assert Config.load(config_path).default_format == "hex"
