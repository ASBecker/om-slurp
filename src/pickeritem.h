#pragma once

#include <QQuickPaintedItem>

#include "backend.h"

// Paints the screenshot fullscreen with the magnifier overlay; the QML
// side feeds it cursor positions in logical coordinates.
class PickerItem : public QQuickPaintedItem {
    Q_OBJECT
    // Named appBackend: a property named "backend" would shadow the
    // identically named context property in QML bindings.
    Q_PROPERTY(Backend *appBackend READ backend WRITE setBackend NOTIFY backendChanged)

public:
    explicit PickerItem(QQuickItem *parent = nullptr);

    Backend *backend() const { return m_backend; }
    void setBackend(Backend *backend);

    Q_INVOKABLE void moveCursor(qreal x, qreal y);
    Q_INVOKABLE void pick(qreal x, qreal y);

    void paint(QPainter *painter) override;

signals:
    void backendChanged();

private:
    QPoint toNative(qreal x, qreal y) const;
    void drawMagnifier(QPainter *painter);
    void drawCrosshair(QPainter *painter);

    Backend *m_backend = nullptr;
    qreal m_cursorX = 0;   // logical, for drawing
    qreal m_cursorY = 0;
    QPoint m_native;       // native, for pixel sampling
};
