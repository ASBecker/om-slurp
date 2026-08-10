#include "pickeritem.h"

#include <QPainter>

#include <cmath>

PickerItem::PickerItem(QQuickItem *parent) : QQuickPaintedItem(parent) {
    setOpaquePainting(true);
}

void PickerItem::setBackend(Backend *backend) {
    if (m_backend == backend)
        return;
    m_backend = backend;
    emit backendChanged();
    update();
}

QPoint PickerItem::toNative(qreal x, qreal y) const {
    const QImage &shot = m_backend->screenshot();
    // Round, don't truncate — matters on fractional scales like 1.25.
    const int nx = int(std::lround(x * m_backend->pickScale()));
    const int ny = int(std::lround(y * m_backend->pickScale()));
    return QPoint(qBound(0, nx, shot.width() - 1),
                  qBound(0, ny, shot.height() - 1));
}

void PickerItem::moveCursor(qreal x, qreal y) {
    if (!m_backend || m_backend->screenshot().isNull())
        return;
    m_cursorX = x;
    m_cursorY = y;
    m_native = toNative(x, y);
    update();
}

void PickerItem::pick(qreal x, qreal y) {
    if (!m_backend || m_backend->screenshot().isNull())
        return;
    const QPoint native = toNative(x, y);
    m_backend->pickAtNative(native.x(), native.y());
}

void PickerItem::paint(QPainter *painter) {
    if (!m_backend)
        return;
    const QImage &shot = m_backend->screenshot();
    if (shot.isNull())
        return;

    painter->setRenderHint(QPainter::SmoothPixmapTransform, true);
    painter->drawImage(QRectF(0, 0, width(), height()), shot);
    painter->setRenderHint(QPainter::SmoothPixmapTransform, false);
    painter->setRenderHint(QPainter::Antialiasing, false);

    drawMagnifier(painter);
    drawCrosshair(painter);
}

void PickerItem::drawMagnifier(QPainter *painter) {
    const QImage &shot = m_backend->screenshot();
    const int gridSize = m_backend->magnifierSize();
    const int half = gridSize / 2;

    // Same sizing as the Python version: ~2x cell area = 1.4x linear.
    const int zoom = int(m_backend->magnifierZoom() * 1.4);
    const int magSize = gridSize * zoom;
    const int barHeight = magSize / 3;
    const int totalHeight = magSize + barHeight + 2;

    const int offset = 20;
    int magX = int(m_cursorX) + offset;
    int magY = int(m_cursorY) + offset;

    // Flip to the other side of the cursor when it would leave the screen.
    if (magX + magSize > width())
        magX = int(m_cursorX) - offset - magSize;
    if (magY + totalHeight > height())
        magY = int(m_cursorY) - offset - totalHeight;
    magX = qBound(0, magX, int(width()) - magSize);
    magY = qBound(0, magY, int(height()) - totalHeight);

    painter->fillRect(magX - 2, magY - 2, magSize + 4, magSize + 4,
                      QColor(26, 26, 26));

    const QColor center = shot.pixelColor(m_native);

    for (int dy = -half; dy <= half; ++dy) {
        for (int dx = -half; dx <= half; ++dx) {
            const int px = m_native.x() + dx;
            const int py = m_native.y() + dy;
            QColor cell(64, 64, 64);
            if (px >= 0 && px < shot.width() && py >= 0 && py < shot.height())
                cell = shot.pixelColor(px, py);
            painter->fillRect(magX + (dx + half) * zoom, magY + (dy + half) * zoom,
                              zoom, zoom, cell);
        }
    }

    // Grid lines
    painter->setPen(QPen(QColor(0, 0, 0, 102), 1));
    for (int i = 0; i <= gridSize; ++i) {
        const int pos = i * zoom;
        painter->drawLine(QLineF(magX + pos + 0.5, magY, magX + pos + 0.5, magY + magSize));
        painter->drawLine(QLineF(magX, magY + pos + 0.5, magX + magSize, magY + pos + 0.5));
    }

    // Center pixel highlight
    const int centerX = magX + half * zoom;
    const int centerY = magY + half * zoom;
    painter->setPen(QPen(QColor(255, 255, 255, 230), 2));
    painter->drawRect(centerX + 1, centerY + 1, zoom - 2, zoom - 2);
    painter->setPen(QPen(QColor(0, 0, 0, 204), 1));
    painter->drawRect(QRectF(centerX + 2.5, centerY + 2.5, zoom - 5, zoom - 5));

    // Magnifier border: the omarchy accent color ties the overlay to the theme.
    QColor accent(m_backend->themeAccent());
    if (!accent.isValid())
        accent = QColor(77, 77, 77);
    painter->setPen(QPen(accent, 2));
    painter->drawRect(magX, magY, magSize, magSize);

    // Color preview bar below the magnifier
    const int barY = magY + magSize + 2;
    painter->fillRect(magX - 2, barY - 2, magSize + 4, barHeight + 4,
                      QColor(26, 26, 26));
    painter->fillRect(magX, barY, magSize, barHeight, center);
    painter->setPen(QPen(accent, 2));
    painter->drawRect(magX, barY, magSize, barHeight);
}

void PickerItem::drawCrosshair(QPainter *painter) {
    const qreal cx = m_cursorX;
    const qreal cy = m_cursorY;

    const auto strokes = [&](QPainter *p) {
        p->drawLine(QLineF(cx - 10, cy + 0.5, cx - 3, cy + 0.5));
        p->drawLine(QLineF(cx + 4, cy + 0.5, cx + 11, cy + 0.5));
        p->drawLine(QLineF(cx + 0.5, cy - 10, cx + 0.5, cy - 3));
        p->drawLine(QLineF(cx + 0.5, cy + 4, cx + 0.5, cy + 11));
    };

    painter->setPen(QPen(QColor(0, 0, 0, 153), 3));
    strokes(painter);
    painter->setPen(QPen(QColor(255, 255, 255, 230), 1));
    strokes(painter);
}
