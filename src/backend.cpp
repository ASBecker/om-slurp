#include "backend.h"

#include <QColor>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSaveFile>
#include <QTextStream>

#include <cstdio>

#include "hyprland.h"
#include "wl/clipboard.h"
#include "wl/screencopy.h"

using omacopi::Color;

namespace {
int clampInt(const QJsonValue &value, int lo, int hi, int fallback) {
    if (!value.isDouble())
        return fallback;
    const double d = value.toDouble();
    if (d != double(qint64(d)))
        return fallback;
    return qBound(lo, int(d), hi);
}
}

Backend::Backend(QObject *parent) : QObject(parent) {
    loadConfig(QString());

    loadOmarchyTheme();
    watchOmarchyTheme();
    connect(&m_themeWatcher, &QFileSystemWatcher::fileChanged, this, [this] {
        loadOmarchyTheme();
        watchOmarchyTheme();
    });
    connect(&m_themeWatcher, &QFileSystemWatcher::directoryChanged, this, [this] {
        loadOmarchyTheme();
        watchOmarchyTheme();
    });
}

QString Backend::configPath() {
    return QDir::homePath() + QStringLiteral("/.config/omacopi/settings.json");
}

QString Backend::legacyConfigPath() {
    return QDir::homePath() + QStringLiteral("/.config/hyprslurp/settings.json");
}

void Backend::loadConfig(const QString &path) {
    QString effective = path;
    if (effective.isEmpty()) {
        effective = configPath();
        if (!QFile::exists(effective) && QFile::exists(legacyConfigPath()))
            effective = legacyConfigPath();
    }

    QFile file(effective);
    if (!file.open(QIODevice::ReadOnly))
        return;
    applyConfigJson(file.readAll());
}

void Backend::applyConfigJson(const QByteArray &json) {
    const QJsonDocument doc = QJsonDocument::fromJson(json);
    if (!doc.isObject())
        return;
    const QJsonObject obj = doc.object();

    // Unknown keys are ignored; out-of-range values are clamped in
    // sanitize() so a bad file never wipes the user's history.
    if (obj.value(QStringLiteral("default_format")).isString())
        m_defaultFormat = obj.value(QStringLiteral("default_format")).toString();
    m_magnifierZoom = clampInt(obj.value(QStringLiteral("magnifier_zoom")), 1, 32, 8);
    m_magnifierSize = clampInt(obj.value(QStringLiteral("magnifier_size")), 3, 51, 11);
    m_maxRecent = clampInt(obj.value(QStringLiteral("max_recent")), 1, 100, 20);
    if (obj.value(QStringLiteral("auto_copy")).isBool())
        m_autoCopy = obj.value(QStringLiteral("auto_copy")).toBool();

    m_recentColors.clear();
    for (const QJsonValue &value : obj.value(QStringLiteral("recent_colors")).toArray()) {
        if (value.isString())
            m_recentColors.append(value.toString());
    }

    sanitize();
    emit defaultFormatChanged();
    emit recentColorsChanged();
}

void Backend::sanitize() {
    if (!omacopi::formats().contains(m_defaultFormat))
        m_defaultFormat = QStringLiteral("hex");
    m_magnifierZoom = qBound(1, m_magnifierZoom, 32);
    m_magnifierSize = qBound(3, m_magnifierSize, 51);
    if (m_magnifierSize % 2 == 0)
        m_magnifierSize += 1;  // must be odd so there is a center pixel
    m_maxRecent = qBound(1, m_maxRecent, 100);
    while (m_recentColors.size() > m_maxRecent)
        m_recentColors.removeLast();
}

QByteArray Backend::configJson() const {
    QJsonObject obj;
    obj.insert(QStringLiteral("default_format"), m_defaultFormat);
    obj.insert(QStringLiteral("magnifier_zoom"), m_magnifierZoom);
    obj.insert(QStringLiteral("magnifier_size"), m_magnifierSize);
    obj.insert(QStringLiteral("recent_colors"), QJsonArray::fromStringList(m_recentColors));
    obj.insert(QStringLiteral("max_recent"), m_maxRecent);
    obj.insert(QStringLiteral("auto_copy"), m_autoCopy);
    return QJsonDocument(obj).toJson(QJsonDocument::Indented);
}

void Backend::saveConfig(const QString &path) const {
    const QString effective = path.isEmpty() ? configPath() : path;
    QDir().mkpath(QFileInfo(effective).absolutePath());

    QSaveFile file(effective);
    if (!file.open(QIODevice::WriteOnly))
        return;
    file.write(configJson());
    file.commit();
}

void Backend::setDefaultFormat(const QString &format) {
    if (format == m_defaultFormat || !omacopi::formats().contains(format))
        return;
    m_defaultFormat = format;
    saveConfig();
    emit defaultFormatChanged();
    emit colorChanged();

    // Re-copy the current color in the new format, like the Python app.
    if (m_currentColor.isValid() && m_autoCopy)
        copyColor(m_currentColor);
}

QString Backend::currentHex() const {
    return m_currentColor.isValid() ? m_currentColor.hex() : QString();
}

QString Backend::formattedColor() const {
    return m_currentColor.isValid() ? m_currentColor.formatAs(m_defaultFormat)
                                    : QString();
}

void Backend::addRecentColor(const QString &hexColor) {
    QString normalized = hexColor.toUpper();
    if (!normalized.startsWith(QLatin1Char('#')))
        normalized.prepend(QLatin1Char('#'));

    m_recentColors.removeAll(normalized);
    m_recentColors.prepend(normalized);
    while (m_recentColors.size() > m_maxRecent)
        m_recentColors.removeLast();
    emit recentColorsChanged();
}

void Backend::startPick() {
    // The rule stops Hyprland from animating the layer surface in, so
    // the frozen frame appears without any visible transition. The name
    // matches the layer-shell namespace in LayerShell::setupPickerWindow.
    // Best-effort only: Hyprland 0.56 accepts the keyword but never
    // registers dynamic layerrules with its rule engine, so users also
    // need the static rule documented in the README:
    //   layerrule = no_anim on, match:namespace ^(omacopi)$
    if (!m_layerRuleSet) {
        omacopi::hyprland::addLayerRule(
            QStringLiteral("no_anim on, match:namespace ^(omacopi)$"));
        m_layerRuleSet = true;
    }

    const omacopi::hyprland::Monitor monitor = omacopi::hyprland::focusedMonitor();
    m_pickOutputName = monitor.valid ? monitor.name : QString();
    m_pickScale = monitor.valid ? monitor.scale : 1.0;

    // Start the magnifier at the real cursor position so the overlay is
    // complete from its very first frame (no jump on first mouse move).
    m_pickCursorX = 0;
    m_pickCursorY = 0;
    const omacopi::hyprland::CursorPos cursor = omacopi::hyprland::cursorPos();
    if (monitor.valid && cursor.valid) {
        m_pickCursorX = cursor.x - monitor.x;
        m_pickCursorY = cursor.y - monitor.y;
    }

    QString error;
    m_screenshot = omacopi::wl::captureOutput(m_pickOutputName, &error);
    const QByteArray dumpPath = qgetenv("OMACOPI_DEBUG_DUMP");
    if (!dumpPath.isEmpty() && !m_screenshot.isNull())
        m_screenshot.save(QString::fromLocal8Bit(dumpPath));
    if (m_screenshot.isNull()) {
        fprintf(stderr, "Error starting picker: %s\n", qPrintable(error));
        finishPick(false);
        return;
    }

    emit pickStarted();
}

void Backend::cancelPick() {
    m_screenshot = QImage();
    finishPick(false);
}

void Backend::pickAtNative(int x, int y) {
    if (m_screenshot.isNull() || x < 0 || y < 0
            || x >= m_screenshot.width() || y >= m_screenshot.height()) {
        finishPick(false);
        return;
    }

    const QColor pixel = m_screenshot.pixelColor(x, y);
    m_screenshot = QImage();
    setCurrentColor(Color(pixel.red(), pixel.green(), pixel.blue()));
    finishPick(true);
}

void Backend::finishPick(bool picked) {
    if (m_quitAfterPick) {
        if (picked)
            printf("Picked: %s\n", qPrintable(formattedColor()));
        emit pickFinished(false);
        emit quitRequested();
        return;
    }
    emit pickFinished(true);
}

void Backend::setCurrentColor(const Color &color) {
    m_currentColor = color;
    addRecentColor(color.hex());
    saveConfig();
    if (m_autoCopy)
        copyColor(color);
    emit colorChanged();
}

void Backend::copyColor(const Color &color) const {
    omacopi::wl::copyToClipboard(color.formatAs(m_defaultFormat));
}

void Backend::copyCurrent() {
    if (m_currentColor.isValid())
        copyColor(m_currentColor);
}

void Backend::selectRecent(const QString &hexColor) {
    const Color color = Color::fromHex(hexColor);
    if (!color.isValid())
        return;
    m_currentColor = color;
    if (m_autoCopy)
        copyColor(color);
    emit colorChanged();
}

void Backend::clearRecent() {
    m_recentColors.clear();
    saveConfig();
    emit recentColorsChanged();
}

void Backend::setDarkMode(bool darkMode) {
    if (m_darkMode == darkMode)
        return;
    m_darkMode = darkMode;
    loadOmarchyTheme();
    emit darkModeChanged();
}

void Backend::setTextScale(qreal textScale) {
    if (qFuzzyCompare(m_textScale, textScale))
        return;
    m_textScale = textScale;
    emit textScaleChanged();
}

// Theme loading ported from Omacalc (MIT); see LICENSE-omacalc.
void Backend::loadOmarchyTheme() {
    m_themeBackground = m_darkMode ? QStringLiteral("#101010") : QStringLiteral("#ffffff");
    m_themeForeground = m_darkMode ? QStringLiteral("#eeeeee") : QStringLiteral("#222324");
    m_themeAccent = m_darkMode ? QStringLiteral("#5584aa") : QStringLiteral("#2077b2");
    m_themeSelection = m_darkMode ? QStringLiteral("#186a9a") : QStringLiteral("#2077b2");

    const QString colorsPath = QDir::homePath()
        + QStringLiteral("/.local/state/omarchy/current/theme/colors.toml");
    QString themeMode;
    QFile file(colorsPath);
    if (file.open(QIODevice::ReadOnly | QIODevice::Text)) {
        QTextStream in(&file);
        while (!in.atEnd()) {
            const QString line = in.readLine().trimmed();
            if (line.isEmpty() || line.startsWith(QLatin1Char('#')))
                continue;

            const int equals = line.indexOf(QLatin1Char('='));
            if (equals < 0)
                continue;

            const QString key = line.left(equals).trimmed();
            QString value = line.mid(equals + 1).trimmed();
            if (value.size() >= 2
                    && ((value.front() == QLatin1Char('"') && value.back() == QLatin1Char('"'))
                        || (value.front() == QLatin1Char('\'') && value.back() == QLatin1Char('\''))))
                value = value.mid(1, value.size() - 2);

            if (key == QStringLiteral("mode"))
                themeMode = value;
            else if (key == QStringLiteral("background"))
                m_themeBackground = value;
            else if (key == QStringLiteral("foreground"))
                m_themeForeground = value;
            else if (key == QStringLiteral("accent"))
                m_themeAccent = value;
            else if (key == QStringLiteral("selection"))
                m_themeSelection = value;
        }
    }

    bool themeModeKnown = false;
    bool themeIsDark = m_darkMode;
    if (themeMode == QStringLiteral("dark")) {
        themeIsDark = true;
        themeModeKnown = true;
    } else if (themeMode == QStringLiteral("light")) {
        themeIsDark = false;
        themeModeKnown = true;
    } else {
        const QColor background(m_themeBackground);
        if (background.isValid()) {
            const double luminance = 0.299 * background.redF()
                + 0.587 * background.greenF() + 0.114 * background.blueF();
            themeIsDark = luminance < 0.5;
            themeModeKnown = true;
        }
    }
    if (themeModeKnown && themeIsDark != m_darkMode) {
        m_darkMode = themeIsDark;
        emit darkModeChanged();
    }

    emit themeColorsChanged();
}

void Backend::watchOmarchyTheme() {
    const QStringList watched = m_themeWatcher.files() + m_themeWatcher.directories();
    if (!watched.isEmpty())
        m_themeWatcher.removePaths(watched);

    const QString currentDir = QDir::homePath()
        + QStringLiteral("/.local/state/omarchy/current");
    const QString themeDir = currentDir + QStringLiteral("/theme");
    const QString colorsPath = themeDir + QStringLiteral("/colors.toml");

    if (QDir(currentDir).exists())
        m_themeWatcher.addPath(currentDir);
    if (QDir(themeDir).exists())
        m_themeWatcher.addPath(themeDir);
    if (QFile::exists(colorsPath))
        m_themeWatcher.addPath(colorsPath);
}
