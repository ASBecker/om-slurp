#include "clipboard.h"

#include <QByteArray>

#include <cerrno>
#include <cstring>
#include <poll.h>
#include <sys/wait.h>
#include <unistd.h>

#include <wayland-client.h>
#include "wlr-data-control-unstable-v1-client-protocol.h"

namespace omacopi::wl {

namespace {
struct Offer {
    QByteArray text;
    wl_seat *seat = nullptr;
    zwlr_data_control_manager_v1 *manager = nullptr;
    bool cancelled = false;
};

void registryGlobal(void *data, wl_registry *registry, uint32_t id,
                    const char *interface, uint32_t /*version*/) {
    auto *offer = static_cast<Offer *>(data);
    if (std::strcmp(interface, wl_seat_interface.name) == 0) {
        if (!offer->seat)
            offer->seat = static_cast<wl_seat *>(
                wl_registry_bind(registry, id, &wl_seat_interface, 1));
    } else if (std::strcmp(interface, zwlr_data_control_manager_v1_interface.name) == 0) {
        offer->manager = static_cast<zwlr_data_control_manager_v1 *>(
            wl_registry_bind(registry, id, &zwlr_data_control_manager_v1_interface, 1));
    }
}

void registryGlobalRemove(void *, wl_registry *, uint32_t) {}

const wl_registry_listener REGISTRY_LISTENER = {registryGlobal, registryGlobalRemove};

void sourceSend(void *data, zwlr_data_control_source_v1 *, const char * /*mime*/,
                int32_t fd) {
    const auto *offer = static_cast<const Offer *>(data);
    const char *bytes = offer->text.constData();
    size_t remaining = size_t(offer->text.size());
    while (remaining > 0) {
        const ssize_t written = write(fd, bytes, remaining);
        if (written <= 0) {
            if (written < 0 && (errno == EINTR || errno == EAGAIN))
                continue;
            break;
        }
        bytes += written;
        remaining -= size_t(written);
    }
    close(fd);
}

void sourceCancelled(void *data, zwlr_data_control_source_v1 *) {
    static_cast<Offer *>(data)->cancelled = true;
}

const zwlr_data_control_source_v1_listener SOURCE_LISTENER = {
    sourceSend,
    sourceCancelled,
};

// Runs in the detached child. Opens a fresh connection (never shares
// the parent's), publishes the selection, and serves paste requests
// until another client replaces the selection.
void serveSelection(const QByteArray &text) {
    wl_display *display = wl_display_connect(nullptr);
    if (!display)
        _exit(1);

    Offer offer;
    offer.text = text;

    wl_registry *registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &REGISTRY_LISTENER, &offer);
    wl_display_roundtrip(display);

    if (!offer.manager || !offer.seat)
        _exit(1);

    zwlr_data_control_source_v1 *source =
        zwlr_data_control_manager_v1_create_data_source(offer.manager);
    zwlr_data_control_source_v1_add_listener(source, &SOURCE_LISTENER, &offer);
    zwlr_data_control_source_v1_offer(source, "text/plain;charset=utf-8");
    zwlr_data_control_source_v1_offer(source, "text/plain");
    zwlr_data_control_source_v1_offer(source, "UTF8_STRING");

    zwlr_data_control_device_v1 *device =
        zwlr_data_control_manager_v1_get_data_device(offer.manager, offer.seat);
    zwlr_data_control_device_v1_set_selection(device, source);

    while (!offer.cancelled) {
        if (wl_display_flush(display) < 0 && errno != EAGAIN)
            break;
        pollfd pfd = {wl_display_get_fd(display), POLLIN, 0};
        if (poll(&pfd, 1, -1) < 0 && errno != EINTR)
            break;
        if ((pfd.revents & POLLIN) && wl_display_dispatch(display) < 0)
            break;
    }
    _exit(0);
}
}

bool copyToClipboard(const QString &text) {
    const QByteArray bytes = text.toUtf8();

    // Double fork: the grandchild is reparented to init, so the GUI
    // process never has to reap it.
    const pid_t child = fork();
    if (child < 0)
        return false;

    if (child == 0) {
        setsid();
        const pid_t grandchild = fork();
        if (grandchild != 0)
            _exit(grandchild < 0 ? 1 : 0);
        serveSelection(bytes);  // never returns
    }

    int status = 0;
    waitpid(child, &status, 0);
    return WIFEXITED(status) && WEXITSTATUS(status) == 0;
}

} // namespace omacopi::wl
