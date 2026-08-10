#pragma once

#include <QImage>
#include <QString>

// Captures one output through zwlr_screencopy_manager_v1 on a private
// Wayland connection; replaces the grim subprocess and the PNG decode.
namespace omacopi::wl {

// Captures the output with the given name (e.g. "DP-1") at native
// resolution. An empty name captures the first advertised output.
// Returns a null QImage on failure and stores a reason in *error.
QImage captureOutput(const QString &outputName, QString *error = nullptr);

} // namespace omacopi::wl
