#pragma once

#include <QString>

// Talks to the Hyprland IPC socket directly; replaces the hyprctl
// subprocess the Python version used.
namespace omacopi::hyprland {

struct Monitor {
    QString name;
    double scale = 1.0;
    // Logical position of the monitor in the global layout.
    int x = 0;
    int y = 0;
    bool valid = false;
};

struct CursorPos {
    // Logical (scaled) global coordinates.
    double x = 0;
    double y = 0;
    bool valid = false;
};

// Focused monitor from "j/monitors". Returns an invalid Monitor when
// Hyprland is not running or the reply cannot be parsed.
Monitor focusedMonitor();

// Global cursor position from "j/cursorpos".
CursorPos cursorPos();

// Sends a config keyword, e.g. layerrule("no_anim on, ...").
// Best-effort: failures are ignored (picking still works, just animated).
void addLayerRule(const QString &rule);

} // namespace omacopi::hyprland
