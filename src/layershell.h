#pragma once

#include <QObject>

// Turns the picker window into a wlr-layer-shell surface on the overlay
// layer. The frozen frame then maps without a fullscreen transition and
// stacks above bars and other overlay surfaces, so their pixels are
// pickable. Kept out of the test build: it links LayerShellQt.
class LayerShell : public QObject {
    Q_OBJECT

public:
    using QObject::QObject;

    // Call after the window object exists but before it is shown; the
    // layer-shell role must be attached before the wl surface commits.
    Q_INVOKABLE void setupPickerWindow(QObject *window) const;
};
