# Omacopi

A color picker with magnifier for Hyprland/Omarchy, built with C++ and Qt
Quick — in the same style as the Omarchy Quattro apps (Omacalc, Omawrite,
Omacut).

> Formerly a Python/GTK4 app, and before that known as **hyprslurp**.
> Settings from `~/.config/omacopi/` (or the old `~/.config/hyprslurp/`)
> are picked up automatically.

## Features

- Fullscreen color picker with real-time magnifier overlay
- Multi-monitor support (captures the focused monitor)
- HiDPI display support (including fractional scales)
- Multiple color formats: Hex, RGB, HSL, HSV, CMYK
- Color history (recent picks saved)
- Auto-copy to clipboard
- Syncs with Omarchy themes live (`colors.toml`), light/dark aware
- No GTK, no grim, no wl-clipboard: talks Wayland and Hyprland directly

## Requirements

- Qt 6 (`qt6-base`, `qt6-declarative`, `qt6-wayland`)
- `wayland` (libwayland-client)
- A compositor with `zwlr_screencopy_v1` and `zwlr_data_control_v1`
  support (Hyprland, and wlroots compositors in general)
- `wayland` and `wayland-scanner` at build time

On Arch Linux:
```bash
sudo pacman -S qt6-base qt6-declarative qt6-wayland wayland
```

## Installation

```bash
git clone https://github.com/ASBecker/omacopi.git
cd omacopi

# Build
./bin/build

# Install the binary
sudo install -Dm755 build/omacopi /usr/local/bin/omacopi

# Or build an Arch package
cd pkgbuild && makepkg -si
```

## Usage

```bash
# Launch with GUI
omacopi

# Pick a color, print it, copy it, and exit
omacopi -pq

# Pick a color and show the window with history
omacopi --pick
```

In the picker: move the mouse to aim, left-click to pick, right-click or
Escape to cancel.

Hyprland keybinding example:
```conf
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

1. Asks Hyprland (IPC socket) which monitor has focus
2. Captures that monitor at native resolution via `zwlr_screencopy_v1` —
   raw pixels, no PNG round-trip
3. Displays it fullscreen with a magnifier overlay following the cursor
4. Click to pick; the color goes to the clipboard through
   `zwlr_data_control_v1` (a tiny forked holder process keeps the
   clipboard alive after exit, like `wl-copy` does)
5. The UI colors follow the active Omarchy theme
   (`~/.local/state/omarchy/current/theme/colors.toml`) and update live

## Development

```bash
./bin/build   # build the app into build/
./bin/test    # build and run the unit tests
```

The previous Python/GTK4 implementation still lives in `src/omacopi/`
for reference and will be removed once the C++ port has proven itself.

## License

MIT License - see [LICENSE](LICENSE) for details.
`src/systemtheme.*` is adapted from
[Omacalc](https://github.com/omacom-io/omacalc) (MIT, see
[LICENSE-omacalc](LICENSE-omacalc)). The iA Writer Mono S fonts are
under the SIL OFL (see [fonts/OFL.txt](fonts/OFL.txt)).
