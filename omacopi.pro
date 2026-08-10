QT += core gui qml quick quickcontrols2 dbus network

CONFIG += c++17 release
TARGET = omacopi
TEMPLATE = app

LIBS += -lwayland-client -lLayerShellQtInterface

HEADERS += \
    src/backend.h \
    src/color.h \
    src/hyprland.h \
    src/layershell.h \
    src/pickeritem.h \
    src/systemtheme.h \
    src/wl/screencopy.h \
    src/wl/clipboard.h

SOURCES += \
    src/main.cpp \
    src/backend.cpp \
    src/color.cpp \
    src/hyprland.cpp \
    src/layershell.cpp \
    src/pickeritem.cpp \
    src/systemtheme.cpp \
    src/wl/screencopy.cpp \
    src/wl/clipboard.cpp

RESOURCES += src/resources.qrc

# Generate Wayland protocol code from the vendored XML files.
WAYLAND_XML = \
    $$PWD/protocols/wlr-screencopy-unstable-v1.xml \
    $$PWD/protocols/wlr-data-control-unstable-v1.xml

wlheader.name = wayland client header ${QMAKE_FILE_BASE}
wlheader.input = WAYLAND_XML
wlheader.output = wl-gen/${QMAKE_FILE_BASE}-client-protocol.h
wlheader.commands = mkdir -p wl-gen && wayland-scanner client-header ${QMAKE_FILE_IN} ${QMAKE_FILE_OUT}
wlheader.variable_out = HEADERS
QMAKE_EXTRA_COMPILERS += wlheader

wlcode.name = wayland private code ${QMAKE_FILE_BASE}
wlcode.input = WAYLAND_XML
wlcode.output = wl-gen/${QMAKE_FILE_BASE}-protocol.c
wlcode.commands = mkdir -p wl-gen && wayland-scanner private-code ${QMAKE_FILE_IN} ${QMAKE_FILE_OUT}
wlcode.variable_out = SOURCES
wlcode.depends = wl-gen/${QMAKE_FILE_BASE}-client-protocol.h
QMAKE_EXTRA_COMPILERS += wlcode

INCLUDEPATH += $$OUT_PWD/wl-gen
