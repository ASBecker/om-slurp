#pragma once

#include <QString>
#include <QStringList>

// Immutable RGB color (0-255 per channel) with format conversions.
// Mirrors the Python core/color.py module.
namespace omacopi {

// All formats understood by Color::formatAs(). Single source of truth
// for config validation and the format dropdown.
const QStringList &formats();

struct Hsl { double h, s, l; };   // H: 0-360, S/L: 0-100
struct Hsv { double h, s, v; };   // H: 0-360, S/V: 0-100
struct Cmyk { double c, m, y, k; };  // 0-100 each

class Color {
public:
    Color() = default;
    Color(int r, int g, int b);

    // Parses "#RRGGBB" or "RRGGBB". Returns an invalid Color on bad input.
    static Color fromHex(const QString &hex);

    bool isValid() const { return m_valid; }
    int r() const { return m_r; }
    int g() const { return m_g; }
    int b() const { return m_b; }

    QString hex() const;         // #RRGGBB
    QString hexNoHash() const;   // RRGGBB
    Hsl hsl() const;
    Hsv hsv() const;
    Cmyk cmyk() const;

    // fmt is one of formats(); unknown formats fall back to hex.
    QString formatAs(const QString &fmt) const;

    bool operator==(const Color &other) const {
        return m_valid == other.m_valid && m_r == other.m_r
            && m_g == other.m_g && m_b == other.m_b;
    }

private:
    int m_r = 0, m_g = 0, m_b = 0;
    bool m_valid = false;
};

} // namespace omacopi
