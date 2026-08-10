QT += core gui testlib network
CONFIG += testcase c++17
TEMPLATE = app
TARGET = tst_omacopi

LIBS += -lwayland-client

INCLUDEPATH += ../src

HEADERS += \
    ../src/backend.h \
    ../src/color.h \
    ../src/hyprland.h \
    ../src/wl/screencopy.h \
    ../src/wl/clipboard.h

SOURCES += \
    tst_omacopi.cpp \
    ../src/backend.cpp \
    ../src/color.cpp \
    ../src/hyprland.cpp \
    ../src/wl/screencopy.cpp \
    ../src/wl/clipboard.cpp

WAYLAND_XML = \
    $$PWD/../protocols/wlr-screencopy-unstable-v1.xml \
    $$PWD/../protocols/wlr-data-control-unstable-v1.xml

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
