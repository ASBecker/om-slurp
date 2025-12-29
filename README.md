# om-slurp

A Wayland color picker with magnifier for Hyprland.

## Features

- Screen color picker with magnifier
- Multiple color formats (Hex, RGB, HSL, HSV, CMYK)
- Color history
- Clipboard integration via wl-copy

## Requirements

- Python 3.11+
- GTK4
- grim, slurp (Wayland screen capture)
- wl-clipboard

## Installation

```bash
uv sync
```

## Usage

```bash
# Launch GUI
om-slurp

# Pick color directly (headless)
om-slurp --pick
```

## Hyprland Configuration

Add to `~/.config/hypr/hyprland.conf`:

```conf
bind = $mainMod SHIFT, C, exec, om-slurp --pick
```
