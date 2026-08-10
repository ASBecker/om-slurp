#include <QTemporaryDir>
#include <QtTest>

#include "backend.h"
#include "color.h"

using omacopi::Color;

class TestOmacopi : public QObject {
    Q_OBJECT

private slots:
    void initTestCase();

    // Color
    void hexRoundTrip();
    void fromHexVariants();
    void fromHexInvalid();
    void formatOutputs();
    void hslConversion_data();
    void hslConversion();
    void hsvConversion();
    void cmykConversion_data();
    void cmykConversion();

    // Config / backend
    void configDefaults();
    void configLoadValues();
    void configUnknownKeysIgnored();
    void configClamping();
    void configInvalidJson();
    void configSaveRoundTrip();
    void recentColors();
    void omarchyThemeColors();

private:
    // Keeps every Backend in this test away from the real ~/.config
    // and ~/.local/state.
    QTemporaryDir m_fakeHome;
};

void TestOmacopi::initTestCase() {
    QVERIFY(m_fakeHome.isValid());
    qputenv("HOME", m_fakeHome.path().toUtf8());
}

void TestOmacopi::hexRoundTrip() {
    const Color c(255, 128, 64);
    QCOMPARE(c.hex(), QStringLiteral("#FF8040"));
    QCOMPARE(c.hexNoHash(), QStringLiteral("FF8040"));
    QCOMPARE(Color(1, 2, 3).hex(), QStringLiteral("#010203"));
    QCOMPARE(Color(0, 0, 0).hex(), QStringLiteral("#000000"));
    QCOMPARE(Color(255, 255, 255).hex(), QStringLiteral("#FFFFFF"));
}

void TestOmacopi::fromHexVariants() {
    for (const QString &input : {QStringLiteral("#FF8000"),
                                 QStringLiteral("FF8000"),
                                 QStringLiteral("ff8000")}) {
        const Color c = Color::fromHex(input);
        QVERIFY(c.isValid());
        QCOMPARE(c.r(), 255);
        QCOMPARE(c.g(), 128);
        QCOMPARE(c.b(), 0);
    }
}

void TestOmacopi::fromHexInvalid() {
    QVERIFY(!Color::fromHex(QStringLiteral("#FFF")).isValid());
    QVERIFY(!Color::fromHex(QStringLiteral("GGGGGG")).isValid());
    QVERIFY(!Color::fromHex(QString()).isValid());
    QVERIFY(!Color::fromHex(QStringLiteral("#FF80001")).isValid());
}

void TestOmacopi::formatOutputs() {
    const Color c(255, 128, 64);
    QCOMPARE(c.formatAs("hex"), QStringLiteral("#FF8040"));
    QCOMPARE(c.formatAs("hex_no_hash"), QStringLiteral("FF8040"));
    QCOMPARE(c.formatAs("rgb"), QStringLiteral("rgb(255, 128, 64)"));
    QCOMPARE(c.formatAs("rgb_css"), QStringLiteral("255, 128, 64"));
    QCOMPARE(Color(255, 128, 0).formatAs("rgb_float"),
             QStringLiteral("rgb(1.000, 0.502, 0.000)"));

    const Color red(255, 0, 0);
    QCOMPARE(red.formatAs("hsl"), QStringLiteral("hsl(0, 100%, 50%)"));
    QCOMPARE(red.formatAs("hsv"), QStringLiteral("hsv(0, 100%, 100%)"));
    QCOMPARE(red.formatAs("cmyk"), QStringLiteral("cmyk(0%, 100%, 100%, 0%)"));

    // Unknown formats fall back to hex instead of raising.
    QCOMPARE(c.formatAs("bogus"), QStringLiteral("#FF8040"));
}

void TestOmacopi::hslConversion_data() {
    QTest::addColumn<int>("r");
    QTest::addColumn<int>("g");
    QTest::addColumn<int>("b");
    QTest::addColumn<double>("h");
    QTest::addColumn<double>("s");
    QTest::addColumn<double>("l");

    QTest::newRow("red") << 255 << 0 << 0 << 0.0 << 100.0 << 50.0;
    QTest::newRow("green") << 0 << 255 << 0 << 120.0 << 100.0 << 50.0;
    QTest::newRow("blue") << 0 << 0 << 255 << 240.0 << 100.0 << 50.0;
    QTest::newRow("white") << 255 << 255 << 255 << 0.0 << 0.0 << 100.0;
    QTest::newRow("black") << 0 << 0 << 0 << 0.0 << 0.0 << 0.0;
    QTest::newRow("gray") << 128 << 128 << 128 << 0.0 << 0.0 << 50.2;
}

void TestOmacopi::hslConversion() {
    QFETCH(int, r);
    QFETCH(int, g);
    QFETCH(int, b);
    QFETCH(double, h);
    QFETCH(double, s);
    QFETCH(double, l);

    const omacopi::Hsl hsl = Color(r, g, b).hsl();
    QVERIFY(qAbs(hsl.h - h) < 0.5);
    QVERIFY(qAbs(hsl.s - s) < 0.5);
    QVERIFY(qAbs(hsl.l - l) < 0.5);
}

void TestOmacopi::hsvConversion() {
    const omacopi::Hsv orange = Color(255, 128, 0).hsv();
    QVERIFY(qAbs(orange.h - 30.1) < 0.5);
    QVERIFY(qAbs(orange.s - 100.0) < 0.5);
    QVERIFY(qAbs(orange.v - 100.0) < 0.5);

    const omacopi::Hsv gray = Color(128, 128, 128).hsv();
    QVERIFY(qAbs(gray.s - 0.0) < 0.5);
    QVERIFY(qAbs(gray.v - 50.2) < 0.5);
}

void TestOmacopi::cmykConversion_data() {
    QTest::addColumn<int>("r");
    QTest::addColumn<int>("g");
    QTest::addColumn<int>("b");
    QTest::addColumn<double>("c");
    QTest::addColumn<double>("m");
    QTest::addColumn<double>("y");
    QTest::addColumn<double>("k");

    QTest::newRow("black") << 0 << 0 << 0 << 0.0 << 0.0 << 0.0 << 100.0;
    QTest::newRow("white") << 255 << 255 << 255 << 0.0 << 0.0 << 0.0 << 0.0;
    QTest::newRow("red") << 255 << 0 << 0 << 0.0 << 100.0 << 100.0 << 0.0;
    QTest::newRow("cyan") << 0 << 255 << 255 << 100.0 << 0.0 << 0.0 << 0.0;
}

void TestOmacopi::cmykConversion() {
    QFETCH(int, r);
    QFETCH(int, g);
    QFETCH(int, b);
    QFETCH(double, c);
    QFETCH(double, m);
    QFETCH(double, y);
    QFETCH(double, k);

    const omacopi::Cmyk cmyk = Color(r, g, b).cmyk();
    QVERIFY(qAbs(cmyk.c - c) < 0.5);
    QVERIFY(qAbs(cmyk.m - m) < 0.5);
    QVERIFY(qAbs(cmyk.y - y) < 0.5);
    QVERIFY(qAbs(cmyk.k - k) < 0.5);
}

void TestOmacopi::configDefaults() {
    Backend backend;
    QCOMPARE(backend.defaultFormat(), QStringLiteral("hex"));
    QCOMPARE(backend.magnifierZoom(), 8);
    QCOMPARE(backend.magnifierSize(), 11);
    QCOMPARE(backend.maxRecent(), 20);
    QVERIFY(backend.autoCopy());
    QVERIFY(backend.recentColors().isEmpty());
    QVERIFY(!backend.hasColor());
}

void TestOmacopi::configLoadValues() {
    Backend backend;
    backend.applyConfigJson(R"({
        "default_format": "hsl",
        "magnifier_zoom": 12,
        "recent_colors": ["#FF0000", "#00FF00"],
        "auto_copy": false
    })");
    QCOMPARE(backend.defaultFormat(), QStringLiteral("hsl"));
    QCOMPARE(backend.magnifierZoom(), 12);
    QCOMPARE(backend.recentColors(),
             QStringList({QStringLiteral("#FF0000"), QStringLiteral("#00FF00")}));
    QVERIFY(!backend.autoCopy());
}

void TestOmacopi::configUnknownKeysIgnored() {
    Backend backend;
    backend.applyConfigJson(R"({
        "default_format": "rgb",
        "recent_colors": ["#FF0000"],
        "some_future_key": 42
    })");
    QCOMPARE(backend.defaultFormat(), QStringLiteral("rgb"));
    QCOMPARE(backend.recentColors(), QStringList(QStringLiteral("#FF0000")));
}

void TestOmacopi::configClamping() {
    Backend backend;
    backend.applyConfigJson(R"({
        "default_format": "not_a_format",
        "magnifier_zoom": 999,
        "magnifier_size": 10
    })");
    QCOMPARE(backend.defaultFormat(), QStringLiteral("hex"));
    QCOMPARE(backend.magnifierZoom(), 32);
    QCOMPARE(backend.magnifierSize(), 11);  // even sizes become odd

    Backend backend2;
    backend2.applyConfigJson(R"({"magnifier_zoom": "huge"})");
    QCOMPARE(backend2.magnifierZoom(), 8);  // wrong type falls back
}

void TestOmacopi::configInvalidJson() {
    Backend backend;
    backend.applyConfigJson("{not json!");
    QCOMPARE(backend.defaultFormat(), QStringLiteral("hex"));
    backend.applyConfigJson("[1, 2, 3]");
    QCOMPARE(backend.defaultFormat(), QStringLiteral("hex"));
}

void TestOmacopi::configSaveRoundTrip() {
    const QString path = m_fakeHome.path()
        + QStringLiteral("/deep/nested/settings.json");

    Backend backend;
    backend.applyConfigJson(R"({"default_format": "rgb", "recent_colors": ["#FF0000"]})");
    backend.saveConfig(path);
    QVERIFY(QFile::exists(path));

    Backend loaded;
    loaded.loadConfig(path);
    QCOMPARE(loaded.defaultFormat(), QStringLiteral("rgb"));
    QCOMPARE(loaded.recentColors(), QStringList(QStringLiteral("#FF0000")));
}

void TestOmacopi::recentColors() {
    Backend backend;
    backend.addRecentColor(QStringLiteral("ff0000"));
    QCOMPARE(backend.recentColors(), QStringList(QStringLiteral("#FF0000")));

    backend.addRecentColor(QStringLiteral("#00FF00"));
    backend.addRecentColor(QStringLiteral("#FF0000"));  // duplicate moves to front
    QCOMPARE(backend.recentColors(),
             QStringList({QStringLiteral("#FF0000"), QStringLiteral("#00FF00")}));

    backend.applyConfigJson(R"({"max_recent": 3})");
    for (int i = 0; i < 5; ++i)
        backend.addRecentColor(QStringLiteral("#00000%1").arg(i));
    QCOMPARE(backend.recentColors().size(), 3);
    QCOMPARE(backend.recentColors().first(), QStringLiteral("#000004"));
}

void TestOmacopi::omarchyThemeColors() {
    const QString themeDir = m_fakeHome.path()
        + QStringLiteral("/.local/state/omarchy/current/theme");
    QVERIFY(QDir().mkpath(themeDir));
    QFile file(themeDir + QStringLiteral("/colors.toml"));
    QVERIFY(file.open(QIODevice::WriteOnly));
    file.write("mode = \"dark\"\n"
               "background = \"#1a1b26\"\n"
               "foreground = '#c0caf5'\n"
               "accent = \"#7aa2f7\"\n"
               "# a comment\n"
               "selection = \"#283457\"\n");
    file.close();

    Backend backend;
    QCOMPARE(backend.themeBackground(), QStringLiteral("#1a1b26"));
    QCOMPARE(backend.themeForeground(), QStringLiteral("#c0caf5"));
    QCOMPARE(backend.themeAccent(), QStringLiteral("#7aa2f7"));
    QCOMPARE(backend.themeSelection(), QStringLiteral("#283457"));
    QVERIFY(backend.darkMode());
}

QTEST_GUILESS_MAIN(TestOmacopi)
#include "tst_omacopi.moc"
