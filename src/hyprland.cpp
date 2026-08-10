#include "hyprland.h"

#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLocalSocket>
#include <QProcessEnvironment>

namespace omacopi::hyprland {

namespace {
constexpr int TIMEOUT_MS = 3000;

QString socketPath() {
    const QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    const QString runtime = env.value(QStringLiteral("XDG_RUNTIME_DIR"));
    const QString signature = env.value(QStringLiteral("HYPRLAND_INSTANCE_SIGNATURE"));
    if (runtime.isEmpty() || signature.isEmpty())
        return QString();
    return runtime + QStringLiteral("/hypr/") + signature
        + QStringLiteral("/.socket.sock");
}

QByteArray request(const QString &command) {
    const QString path = socketPath();
    if (path.isEmpty())
        return QByteArray();

    QLocalSocket socket;
    socket.connectToServer(path);
    if (!socket.waitForConnected(TIMEOUT_MS))
        return QByteArray();

    socket.write(command.toUtf8());
    if (!socket.waitForBytesWritten(TIMEOUT_MS))
        return QByteArray();

    QByteArray reply;
    // Hyprland closes the connection when the reply is complete.
    while (socket.waitForReadyRead(TIMEOUT_MS))
        reply += socket.readAll();
    reply += socket.readAll();
    return reply;
}
}

Monitor focusedMonitor() {
    Monitor result;

    const QByteArray reply = request(QStringLiteral("j/monitors"));
    if (reply.isEmpty())
        return result;

    const QJsonDocument doc = QJsonDocument::fromJson(reply);
    if (!doc.isArray())
        return result;

    for (const QJsonValue &value : doc.array()) {
        const QJsonObject mon = value.toObject();
        if (!mon.value(QStringLiteral("focused")).toBool())
            continue;
        result.name = mon.value(QStringLiteral("name")).toString();
        result.scale = mon.value(QStringLiteral("scale")).toDouble(1.0);
        if (result.scale <= 0)
            result.scale = 1.0;
        result.x = int(mon.value(QStringLiteral("x")).toDouble());
        result.y = int(mon.value(QStringLiteral("y")).toDouble());
        result.valid = !result.name.isEmpty();
        break;
    }
    return result;
}

CursorPos cursorPos() {
    CursorPos result;

    const QByteArray reply = request(QStringLiteral("j/cursorpos"));
    if (reply.isEmpty())
        return result;

    const QJsonDocument doc = QJsonDocument::fromJson(reply);
    if (!doc.isObject())
        return result;

    const QJsonObject obj = doc.object();
    if (!obj.contains(QStringLiteral("x")) || !obj.contains(QStringLiteral("y")))
        return result;
    result.x = obj.value(QStringLiteral("x")).toDouble();
    result.y = obj.value(QStringLiteral("y")).toDouble();
    result.valid = true;
    return result;
}

void addLayerRule(const QString &rule) {
    request(QStringLiteral("/keyword layerrule ") + rule);
}

} // namespace omacopi::hyprland
