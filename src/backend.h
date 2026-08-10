#pragma once

#include <QFileSystemWatcher>
#include <QImage>
#include <QObject>
#include <QStringList>

#include "color.h"

class Backend : public QObject {
    Q_OBJECT

    Q_PROPERTY(QStringList formats READ formats CONSTANT)
    Q_PROPERTY(QString defaultFormat READ defaultFormat WRITE setDefaultFormat
                   NOTIFY defaultFormatChanged)
    Q_PROPERTY(bool hasColor READ hasColor NOTIFY colorChanged)
    Q_PROPERTY(QString currentHex READ currentHex NOTIFY colorChanged)
    Q_PROPERTY(QString formattedColor READ formattedColor NOTIFY colorChanged)
    Q_PROPERTY(QStringList recentColors READ recentColors NOTIFY recentColorsChanged)
    Q_PROPERTY(int magnifierZoom READ magnifierZoom CONSTANT)
    Q_PROPERTY(int magnifierSize READ magnifierSize CONSTANT)
    Q_PROPERTY(QString pickOutputName READ pickOutputName NOTIFY pickStarted)
    Q_PROPERTY(qreal pickCursorX READ pickCursorX NOTIFY pickStarted)
    Q_PROPERTY(qreal pickCursorY READ pickCursorY NOTIFY pickStarted)
    Q_PROPERTY(bool darkMode READ darkMode NOTIFY darkModeChanged)
    Q_PROPERTY(qreal textScale READ textScale NOTIFY textScaleChanged)
    Q_PROPERTY(QString themeBackground READ themeBackground NOTIFY themeColorsChanged)
    Q_PROPERTY(QString themeForeground READ themeForeground NOTIFY themeColorsChanged)
    Q_PROPERTY(QString themeAccent READ themeAccent NOTIFY themeColorsChanged)
    Q_PROPERTY(QString themeSelection READ themeSelection NOTIFY themeColorsChanged)

public:
    explicit Backend(QObject *parent = nullptr);

    // Config is loaded in the constructor from configPath() (or the
    // legacy hyprslurp path); pass a path override in tests.
    static QString configPath();
    static QString legacyConfigPath();
    void loadConfig(const QString &path);
    void saveConfig(const QString &path = QString()) const;

    QStringList formats() const { return omacopi::formats(); }
    QString defaultFormat() const { return m_defaultFormat; }
    void setDefaultFormat(const QString &format);

    bool hasColor() const { return m_currentColor.isValid(); }
    QString currentHex() const;
    QString formattedColor() const;
    QStringList recentColors() const { return m_recentColors; }
    int magnifierZoom() const { return m_magnifierZoom; }
    int magnifierSize() const { return m_magnifierSize; }
    int maxRecent() const { return m_maxRecent; }
    bool autoCopy() const { return m_autoCopy; }

    QString pickOutputName() const { return m_pickOutputName; }
    const QImage &screenshot() const { return m_screenshot; }
    double pickScale() const { return m_pickScale; }
    qreal pickCursorX() const { return m_pickCursorX; }
    qreal pickCursorY() const { return m_pickCursorY; }

    void setQuitAfterPick(bool quit) { m_quitAfterPick = quit; }

    bool darkMode() const { return m_darkMode; }
    qreal textScale() const { return m_textScale; }
    QString themeBackground() const { return m_themeBackground; }
    QString themeForeground() const { return m_themeForeground; }
    QString themeAccent() const { return m_themeAccent; }
    QString themeSelection() const { return m_themeSelection; }

    // Exposed for tests.
    void addRecentColor(const QString &hexColor);
    void sanitize();
    void applyConfigJson(const QByteArray &json);
    QByteArray configJson() const;

public slots:
    void startPick();
    void cancelPick();
    void pickAtNative(int x, int y);
    void copyCurrent();
    void selectRecent(const QString &hexColor);
    void clearRecent();
    void setDarkMode(bool darkMode);
    void setTextScale(qreal textScale);

signals:
    void defaultFormatChanged();
    void colorChanged();
    void recentColorsChanged();
    void pickStarted();
    void pickFinished(bool showMainWindow);
    void darkModeChanged();
    void textScaleChanged();
    void themeColorsChanged();
    void quitRequested();

private:
    void setCurrentColor(const omacopi::Color &color);
    void copyColor(const omacopi::Color &color) const;
    void finishPick(bool picked);
    void loadOmarchyTheme();
    void watchOmarchyTheme();

    // Config (mirrors the Python settings.json schema)
    QString m_defaultFormat = QStringLiteral("hex");
    int m_magnifierZoom = 8;
    int m_magnifierSize = 11;
    QStringList m_recentColors;
    int m_maxRecent = 20;
    bool m_autoCopy = true;

    omacopi::Color m_currentColor;

    // Pick state
    QImage m_screenshot;
    QString m_pickOutputName;
    double m_pickScale = 1.0;
    qreal m_pickCursorX = 0;
    qreal m_pickCursorY = 0;
    bool m_quitAfterPick = false;
    bool m_layerRuleSet = false;

    // Theme
    bool m_darkMode = true;
    qreal m_textScale = 1.0;
    QString m_themeBackground;
    QString m_themeForeground;
    QString m_themeAccent;
    QString m_themeSelection;
    QFileSystemWatcher m_themeWatcher;
};
