import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts
import QtQuick.Window
import Omacopi

ApplicationWindow {
    id: mainWindow

    title: "Omacopi"
    width: 360
    height: 460
    visible: !pickMode
    color: backend.themeBackground

    Material.theme: backend.darkMode ? Material.Dark : Material.Light
    Material.accent: backend.themeAccent
    Material.background: backend.themeBackground
    Material.foreground: backend.themeForeground

    function findScreen(name) {
        const screens = Qt.application.screens
        for (let i = 0; i < screens.length; ++i) {
            if (screens[i].name === name)
                return screens[i]
        }
        return mainWindow.screen
    }

    // The picker window is created fresh for every pick, already in
    // fullscreen state. Toggling a pre-existing hidden window to
    // fullscreen leaves the surface without a presented frame on some
    // Qt/Hyprland combinations — created-as-fullscreen always shows.
    property var pickerWindow: null

    Connections {
        target: backend
        function onPickStarted() {
            mainWindow.visible = false
            mainWindow.pickerWindow = pickerComponent.createObject(null, {
                screen: mainWindow.findScreen(backend.pickOutputName)
            })
        }
        function onPickFinished(showMainWindow) {
            if (mainWindow.pickerWindow) {
                mainWindow.pickerWindow.visible = false
                mainWindow.pickerWindow.destroy()
                mainWindow.pickerWindow = null
            }
            if (showMainWindow) {
                mainWindow.visible = true
                mainWindow.raise()
                mainWindow.requestActivate()
            }
        }
        function onQuitRequested() {
            Qt.quit()
        }
    }

    Shortcut { sequence: "Ctrl+P"; onActivated: backend.startPick() }
    Shortcut { sequence: "Ctrl+Q"; onActivated: Qt.quit() }

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 12
            spacing: 12

            Button {
                text: "Pick"
                highlighted: true
                onClicked: backend.startPick()
                ToolTip.visible: hovered
                ToolTip.text: "Pick color from screen (Ctrl+P)"
            }

            Item { Layout.fillWidth: true }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 120
            color: backend.hasColor ? backend.currentHex : "#cccccc"
            border.color: Qt.alpha(backend.themeForeground, 0.4)
            border.width: 1
        }

        TextEdit {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 12
            Layout.bottomMargin: 12
            text: backend.hasColor ? backend.formattedColor : "No color selected"
            color: backend.themeForeground
            selectionColor: backend.themeSelection
            readOnly: true
            selectByMouse: true
            font.family: "iA Writer Mono S"
            font.pointSize: 12
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.leftMargin: 12
            Layout.rightMargin: 12
            Layout.bottomMargin: 12
            spacing: 8

            Label {
                text: "Format:"
                color: backend.themeForeground
            }

            ComboBox {
                Layout.fillWidth: true
                model: backend.formats
                currentIndex: backend.formats.indexOf(backend.defaultFormat)
                onActivated: index => backend.defaultFormat = backend.formats[index]
            }

            Button {
                text: "Copy"
                enabled: backend.hasColor
                onClicked: backend.copyCurrent()
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 1
            color: Qt.alpha(backend.themeForeground, 0.2)
        }

        Label {
            Layout.leftMargin: 12
            Layout.topMargin: 12
            text: "Recent Colors"
            color: backend.themeForeground
        }

        Flow {
            Layout.fillWidth: true
            Layout.margins: 12
            spacing: 6

            Repeater {
                model: backend.recentColors

                Rectangle {
                    width: 28
                    height: 28
                    color: modelData
                    border.color: swatchArea.containsMouse
                        ? backend.themeAccent
                        : Qt.alpha(backend.themeForeground, 0.4)
                    border.width: 1

                    ToolTip.visible: swatchArea.containsMouse
                    ToolTip.text: modelData

                    MouseArea {
                        id: swatchArea
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: backend.selectRecent(modelData)
                    }
                }
            }
        }

        Item { Layout.fillHeight: true }
    }

    Component {
        id: pickerComponent

        Window {
            id: picker

            // No transient parent: Wayland never maps a window whose
            // transient parent is hidden, which it is in pick mode.
            transientParent: null
            flags: Qt.FramelessWindowHint
            visibility: Window.FullScreen
            visible: true
            color: "black"

            PickerItem {
                id: pickerItem
                anchors.fill: parent
                appBackend: backend
            }

            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.CrossCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onPositionChanged: mouse => pickerItem.moveCursor(mouse.x, mouse.y)
                onPressed: mouse => {
                    if (mouse.button === Qt.LeftButton)
                        pickerItem.pick(mouse.x, mouse.y)
                    else
                        backend.cancelPick()
                }
            }

            Shortcut {
                sequence: "Escape"
                onActivated: backend.cancelPick()
            }
        }
    }
}
