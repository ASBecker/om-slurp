#include <QFont>
#include <QFontDatabase>
#include <QGuiApplication>
#include <QIcon>
#include <QLoggingCategory>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickStyle>
#include <QTimer>
#include <QUrl>

#include <cstdio>
#include <cstring>

#include "backend.h"
#include "layershell.h"
#include "pickeritem.h"
#include "systemtheme.h"

int main(int argc, char *argv[]) {
    bool pickMode = false;
    bool quitAfterPick = false;
    bool showHelp = false;
    bool badOption = false;
    for (int i = 1; i < argc; ++i) {
        const char *arg = argv[i];
        if (!std::strcmp(arg, "--pick")) {
            pickMode = true;
        } else if (!std::strcmp(arg, "--quit")) {
            quitAfterPick = true;
        } else if (!std::strcmp(arg, "--help")) {
            showHelp = true;
        } else if (arg[0] == '-' && arg[1] != '-' && arg[1] != '\0') {
            // Combined short flags, e.g. -pq
            for (const char *c = arg + 1; *c && !badOption; ++c) {
                if (*c == 'p')
                    pickMode = true;
                else if (*c == 'q')
                    quitAfterPick = true;
                else if (*c == 'h')
                    showHelp = true;
                else
                    badOption = true;
            }
        } else {
            badOption = true;
        }
        if (badOption) {
            fprintf(stderr, "omacopi: unknown option '%s' (try --help)\n", arg);
            return 2;
        }
        if (showHelp) {
            printf("Usage: omacopi [OPTIONS]\n"
                   "\n"
                   "GTK-free Qt color picker for Hyprland/Omarchy.\n"
                   "\n"
                   "Options:\n"
                   "  -p, --pick  Pick a color immediately\n"
                   "  -q, --quit  Quit after picking (use with --pick)\n"
                   "  -h, --help  Show this help\n");
            return 0;
        }
    }

    // Qt Quick's OpenGL swapchain currently presents no frames on some
    // Qt 6.11/Hyprland combinations (windows map but stay invisible).
    // The software rasterizer presents plain shm buffers and always
    // works; a picker has no need for GPU compositing. An explicit
    // QSG_RHI_BACKEND from the user still wins.
    if (!qEnvironmentVariableIsSet("QSG_RHI_BACKEND"))
        qputenv("QSG_RHI_BACKEND", "software");

    // Qt 6.10+ tries to register the app ID with the host portal after a
    // portal request already touched the bus, which fails with harmless
    // "Connection already associated" noise on stderr. Hide only that.
    QLoggingCategory::setFilterRules(
        QStringLiteral("qt.qpa.services.warning=false"));

    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("omacopi"));
    // The app_id doubles as the Hyprland windowrule class for `noanim`.
    app.setDesktopFileName(QStringLiteral("omacopi"));
    app.setWindowIcon(QIcon::fromTheme(QStringLiteral("omacopi")));
    app.setOrganizationName(QStringLiteral("Omacopi"));

    QFontDatabase::addApplicationFont(QStringLiteral(":/fonts/iAWriterMonoS-Regular.ttf"));
    QFontDatabase::addApplicationFont(QStringLiteral(":/fonts/iAWriterMonoS-Bold.ttf"));

    QQuickStyle::setStyle(QStringLiteral("Material"));
    qmlRegisterType<PickerItem>("Omacopi", 1, 0, "PickerItem");

    Backend backend(&app);
    backend.setQuitAfterPick(pickMode && quitAfterPick);

    SystemTheme systemTheme(&app);
    backend.setDarkMode(systemTheme.darkMode());
    QObject::connect(&systemTheme, &SystemTheme::darkModeChanged, &backend,
                     &Backend::setDarkMode);

    // Same font-scale plumbing as the other Omarchy Quattro apps.
    const QFont interfaceFont(QStringLiteral("iA Writer Mono S"));
    const qreal basePointSize = interfaceFont.pointSizeF() > 0
        ? interfaceFont.pointSizeF()
        : app.font().pointSizeF();
    const auto applyInterfaceFont = [&app, interfaceFont, basePointSize](qreal textScale) {
        QFont scaled = interfaceFont;
        scaled.setPointSizeF(basePointSize * textScale);
        app.setFont(scaled);
    };
    applyInterfaceFont(systemTheme.textScale());
    backend.setTextScale(systemTheme.textScale());
    QObject::connect(&systemTheme, &SystemTheme::textScaleChanged, &backend,
                     [&backend, applyInterfaceFont](qreal textScale) {
        applyInterfaceFont(textScale);
        backend.setTextScale(textScale);
    });

    QObject::connect(&backend, &Backend::quitRequested, &app,
                     &QGuiApplication::quit, Qt::QueuedConnection);

    LayerShell layerShell(&app);

    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("backend"), &backend);
    engine.rootContext()->setContextProperty(QStringLiteral("layerShell"), &layerShell);
    engine.rootContext()->setContextProperty(QStringLiteral("pickMode"), pickMode);
    engine.load(QUrl(QStringLiteral("qrc:/Main.qml")));
    if (engine.rootObjects().isEmpty()) {
        fprintf(stderr, "Could not load the Omacopi interface.\n");
        return 1;
    }

    if (pickMode)
        QTimer::singleShot(0, &backend, &Backend::startPick);

    return app.exec();
}
