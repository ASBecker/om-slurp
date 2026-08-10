#include "color.h"

#include <QRegularExpression>

#include <algorithm>
#include <cmath>

namespace omacopi {

const QStringList &formats() {
    static const QStringList list = {
        QStringLiteral("hex"),
        QStringLiteral("hex_no_hash"),
        QStringLiteral("rgb"),
        QStringLiteral("rgb_float"),
        QStringLiteral("rgb_css"),
        QStringLiteral("hsl"),
        QStringLiteral("hsv"),
        QStringLiteral("cmyk"),
    };
    return list;
}

Color::Color(int r, int g, int b)
    : m_r(std::clamp(r, 0, 255)),
      m_g(std::clamp(g, 0, 255)),
      m_b(std::clamp(b, 0, 255)),
      m_valid(true) {}

Color Color::fromHex(const QString &hex) {
    QString s = hex;
    if (s.startsWith(QLatin1Char('#')))
        s.remove(0, 1);

    static const QRegularExpression re(QStringLiteral("^[0-9A-Fa-f]{6}$"));
    if (!re.match(s).hasMatch())
        return Color();

    bool ok = false;
    const int value = s.toInt(&ok, 16);
    if (!ok)
        return Color();

    return Color((value >> 16) & 0xff, (value >> 8) & 0xff, value & 0xff);
}

QString Color::hex() const {
    return QStringLiteral("#") + hexNoHash();
}

QString Color::hexNoHash() const {
    return QStringLiteral("%1%2%3")
        .arg(m_r, 2, 16, QLatin1Char('0'))
        .arg(m_g, 2, 16, QLatin1Char('0'))
        .arg(m_b, 2, 16, QLatin1Char('0'))
        .toUpper();
}

namespace {
struct Norm { double r, g, b, maxc, minc, delta; };

Norm normalized(int ri, int gi, int bi) {
    const double r = ri / 255.0, g = gi / 255.0, b = bi / 255.0;
    const double maxc = std::max({r, g, b});
    const double minc = std::min({r, g, b});
    return {r, g, b, maxc, minc, maxc - minc};
}

double hueOf(const Norm &n) {
    if (n.delta == 0)
        return 0;
    double h;
    if (n.maxc == n.r)
        h = std::fmod((n.g - n.b) / n.delta, 6.0);
    else if (n.maxc == n.g)
        h = (n.b - n.r) / n.delta + 2.0;
    else
        h = (n.r - n.g) / n.delta + 4.0;
    h *= 60.0;
    if (h < 0)
        h += 360.0;
    return h;
}
}

Hsl Color::hsl() const {
    const Norm n = normalized(m_r, m_g, m_b);
    const double l = (n.maxc + n.minc) / 2.0;
    double s = 0;
    if (n.delta != 0)
        s = n.delta / (1.0 - std::abs(2.0 * l - 1.0));
    return {hueOf(n), s * 100.0, l * 100.0};
}

Hsv Color::hsv() const {
    const Norm n = normalized(m_r, m_g, m_b);
    const double s = n.maxc == 0 ? 0 : n.delta / n.maxc;
    return {hueOf(n), s * 100.0, n.maxc * 100.0};
}

Cmyk Color::cmyk() const {
    const Norm n = normalized(m_r, m_g, m_b);
    const double k = 1.0 - n.maxc;
    if (k >= 1.0)
        return {0, 0, 0, 100.0};

    const double c = (1.0 - n.r - k) / (1.0 - k);
    const double m = (1.0 - n.g - k) / (1.0 - k);
    const double y = (1.0 - n.b - k) / (1.0 - k);
    return {c * 100.0, m * 100.0, y * 100.0, k * 100.0};
}

QString Color::formatAs(const QString &fmt) const {
    if (fmt == QLatin1String("hex_no_hash"))
        return hexNoHash();
    if (fmt == QLatin1String("rgb"))
        return QStringLiteral("rgb(%1, %2, %3)").arg(m_r).arg(m_g).arg(m_b);
    if (fmt == QLatin1String("rgb_float"))
        return QStringLiteral("rgb(%1, %2, %3)")
            .arg(m_r / 255.0, 0, 'f', 3)
            .arg(m_g / 255.0, 0, 'f', 3)
            .arg(m_b / 255.0, 0, 'f', 3);
    if (fmt == QLatin1String("rgb_css"))
        return QStringLiteral("%1, %2, %3").arg(m_r).arg(m_g).arg(m_b);
    if (fmt == QLatin1String("hsl")) {
        const Hsl v = hsl();
        return QStringLiteral("hsl(%1, %2%, %3%)")
            .arg(std::lround(v.h)).arg(std::lround(v.s)).arg(std::lround(v.l));
    }
    if (fmt == QLatin1String("hsv")) {
        const Hsv v = hsv();
        return QStringLiteral("hsv(%1, %2%, %3%)")
            .arg(std::lround(v.h)).arg(std::lround(v.s)).arg(std::lround(v.v));
    }
    if (fmt == QLatin1String("cmyk")) {
        const Cmyk v = cmyk();
        return QStringLiteral("cmyk(%1%, %2%, %3%, %4%)")
            .arg(std::lround(v.c)).arg(std::lround(v.m))
            .arg(std::lround(v.y)).arg(std::lround(v.k));
    }
    return hex();
}

} // namespace omacopi
