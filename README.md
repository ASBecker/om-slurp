# Omacopi

A GTK4 color picker for Wayland with magnifier, designed for Hyprland/Omarchy.

> Formerly known as **hyprslurp**. Settings from `~/.config/hyprslurp/` are
> picked up automatically the first time Omacopi runs.

## Features

- Fullscreen color picker with real-time magnifier overlay
- Multi-monitor support (captures the focused monitor)
- HiDPI display support (auto-detects scale factor)
- Multiple color formats: Hex, RGB, HSL, HSV, CMYK
- Color history (recent picks saved)
- Auto-copy to clipboard via wl-copy
- Keyboard shortcut friendly

## Requirements

**System packages:**
- GTK4
- grim (Wayland screenshot)
- wl-clipboard (wl-copy)

**Python:**
- Python 3.11+
- PyGObject
- Pillow

On Arch Linux:
```bash
sudo pacman -S gtk4 python-gobject grim wl-clipboard python-pillow
```

## Installation

```bash
git clone https://github.com/ASBecker/omacopi.git
cd omacopi

# Install system-wide (recommended)
pipx install .

# Or with uv
uv tool install .

# Or for development
uv sync
```

This installs `omacopi` to `~/.local/bin/`. Make sure it's in your `$PATH`.

## Usage

```bash
# Launch with GUI
omacopi

# Pick color and show window
omacopi --pick

# Pick color and quit immediately
omacopi -pq
```

### Command Line Options

| Option | Short | Description |
|--------|-------|-------------|
| `--pick` | `-p` | Start picking immediately |
| `--quit` | `-q` | Quit after picking (use with --pick) |

While picking: left-click picks, right-click or Escape cancels.

## Hyprland Configuration

Add a keybinding to `~/.config/hypr/hyprland.conf` (pick one):

```conf
# Pick color and quit immediately
bind = $mainMod SHIFT, C, exec, omacopi -pq

# Or: pick color and show window with history
# bind = $mainMod SHIFT, C, exec, omacopi --pick
```

## Configuration

Settings are stored in `~/.config/omacopi/settings.json`:

```json
{
  "default_format": "hex",
  "auto_copy": true,
  "magnifier_zoom": 8,
  "magnifier_size": 11,
  "recent_colors": []
}
```

## How It Works

1. Detects the focused monitor and takes a screenshot using `grim`
2. Displays it fullscreen with a magnifier overlay following the cursor
3. Click to pick a color, Escape to cancel
4. Color is copied to clipboard and saved to history

## License

MIT License - see [LICENSE](LICENSE) for details.
