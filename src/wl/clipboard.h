#pragma once

#include <QString>

// Sets the Wayland clipboard through zwlr_data_control_v1; replaces
// wl-copy. Forks a detached child that keeps serving the selection
// after the main process exits.
namespace omacopi::wl {

// Returns true when the offer child was started. The child exits by
// itself when another client takes over the selection.
bool copyToClipboard(const QString &text);

} // namespace omacopi::wl
