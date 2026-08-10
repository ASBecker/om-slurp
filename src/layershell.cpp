#include "layershell.h"

#include <LayerShellQt/Window>

#include <QWindow>

void LayerShell::setupPickerWindow(QObject *windowObject) const {
    auto *window = qobject_cast<QWindow *>(windowObject);
    if (!window)
        return;

    // On non-Wayland platforms get() only warns and the window stays a
    // normal toplevel, so the picker still works, just as before.
    LayerShellQt::Window *layer = LayerShellQt::Window::get(window);
    if (!layer)
        return;

    // The scope is the layer-shell namespace; the Hyprland layerrule
    // `noanim` in Backend::startPick matches it.
    layer->setScope(QStringLiteral("omacopi"));
    layer->setLayer(LayerShellQt::Window::LayerOverlay);
    layer->setAnchors(LayerShellQt::Window::Anchors(
        LayerShellQt::Window::AnchorTop | LayerShellQt::Window::AnchorBottom
        | LayerShellQt::Window::AnchorLeft | LayerShellQt::Window::AnchorRight));
    // All anchors with desired size 0x0 → the compositor sizes the
    // surface to the full output; -1 ignores other exclusive zones so
    // the frame also covers bars.
    layer->setExclusiveZone(-1);
    layer->setKeyboardInteractivity(
        LayerShellQt::Window::KeyboardInteractivityExclusive);
}
