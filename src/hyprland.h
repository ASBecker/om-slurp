#pragma once

#include <QString>

// Talks to the Hyprland IPC socket directly; replaces the hyprctl
// subprocess the Python version used.
namespace omacopi::hyprland {

struct Monitor {
    QString name;
    double scale = 1.0;
    bool valid = false;
};

// Focused monitor from "j/monitors". Returns an invalid Monitor when
// Hyprland is not running or the reply cannot be parsed.
Monitor focusedMonitor();

// Sends a config keyword, e.g. windowrule("noanim, class:^(omacopi)$").
// Best-effort: failures are ignored (picking still works, just animated).
void addWindowRule(const QString &rule);

} // namespace omacopi::hyprland
