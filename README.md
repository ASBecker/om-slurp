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
- `layer-shell-qt` (flash-free picker overlay)
- A compositor with `zwlr_screencopy_v1`, `zwlr_data_control_v1` and
  `zwlr_layer_shell_v1` support (Hyprland, and wlroots compositors in
  general)
- `wayland` and `wayland-scanner` at build time

On Arch Linux:
```bash
sudo pacman -S qt6-base qt6-declarative qt6-wayland wayland layer-shell-qt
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

Add this rule to your Hyprland config so the picker overlay appears
without a fade animation (same pattern Omarchy uses for hyprshot):
```conf
layerrule = no_anim on, match:namespace ^(omacopi)$
```
Omacopi also sets this rule at runtime, but Hyprland 0.56 has a bug:
dynamically added layer rules are accepted and then never applied, so
the static rule is required for now. On Hyprland older than ~0.53 the
rule syntax is `layerrule = noanim, ^(omacopi)$` instead.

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
3. Shows the frozen frame on a `wlr-layer-shell` **overlay** surface —
   it maps with no visible transition and sits above bars and other
   overlays, so their pixels are pickable too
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
