#include "screencopy.h"

#include <QVector>

#include <cstring>
#include <poll.h>
#include <sys/mman.h>
#include <unistd.h>

#include <wayland-client.h>
#include "wlr-screencopy-unstable-v1-client-protocol.h"

namespace omacopi::wl {

namespace {
constexpr int DISPATCH_TIMEOUT_MS = 5000;

struct OutputEntry {
    wl_output *output = nullptr;
    QString name;
};

struct Capture {
    wl_shm *shm = nullptr;
    zwlr_screencopy_manager_v1 *manager = nullptr;
    QVector<OutputEntry> outputs;

    // Frame state
    uint32_t format = 0;
    uint32_t width = 0;
    uint32_t height = 0;
    uint32_t stride = 0;
    bool haveShmBuffer = false;
    bool bufferDone = false;
    bool yInvert = false;
    bool ready = false;
    bool failed = false;

    wl_buffer *buffer = nullptr;
    void *data = MAP_FAILED;
    size_t dataSize = 0;
};

void outputName(void *data, wl_output *, const char *name) {
    auto *entry = static_cast<OutputEntry *>(data);
    entry->name = QString::fromUtf8(name);
}

void outputIgnoreGeometry(void *, wl_output *, int32_t, int32_t, int32_t,
                          int32_t, int32_t, const char *, const char *, int32_t) {}
void outputIgnoreMode(void *, wl_output *, uint32_t, int32_t, int32_t, int32_t) {}
void outputIgnoreDone(void *, wl_output *) {}
void outputIgnoreScale(void *, wl_output *, int32_t) {}
void outputIgnoreDescription(void *, wl_output *, const char *) {}

const wl_output_listener OUTPUT_LISTENER = {
    outputIgnoreGeometry,
    outputIgnoreMode,
    outputIgnoreDone,
    outputIgnoreScale,
    outputName,
    outputIgnoreDescription,
};

void registryGlobal(void *data, wl_registry *registry, uint32_t id,
                    const char *interface, uint32_t version) {
    auto *cap = static_cast<Capture *>(data);
    if (std::strcmp(interface, wl_shm_interface.name) == 0) {
        cap->shm = static_cast<wl_shm *>(
            wl_registry_bind(registry, id, &wl_shm_interface, 1));
    } else if (std::strcmp(interface, zwlr_screencopy_manager_v1_interface.name) == 0) {
        const uint32_t v = std::min(version, 3u);
        cap->manager = static_cast<zwlr_screencopy_manager_v1 *>(
            wl_registry_bind(registry, id, &zwlr_screencopy_manager_v1_interface, v));
    } else if (std::strcmp(interface, wl_output_interface.name) == 0) {
        // Version 4 delivers the output name; older compositors are not
        // supported by Hyprland targets anyway.
        const uint32_t v = std::min(version, 4u);
        auto *output = static_cast<wl_output *>(
            wl_registry_bind(registry, id, &wl_output_interface, v));
        cap->outputs.append({output, QString()});
    }
}

void registryGlobalRemove(void *, wl_registry *, uint32_t) {}

const wl_registry_listener REGISTRY_LISTENER = {registryGlobal, registryGlobalRemove};

void frameBuffer(void *data, zwlr_screencopy_frame_v1 *, uint32_t format,
                 uint32_t width, uint32_t height, uint32_t stride) {
    auto *cap = static_cast<Capture *>(data);
    // Prefer a format QImage can wrap directly; keep the first offer
    // otherwise (multiple buffer events are possible since v3).
    const bool preferred = format == WL_SHM_FORMAT_XRGB8888
        || format == WL_SHM_FORMAT_ARGB8888;
    if (!cap->haveShmBuffer || preferred) {
        cap->format = format;
        cap->width = width;
        cap->height = height;
        cap->stride = stride;
        cap->haveShmBuffer = true;
    }
}

void frameFlags(void *data, zwlr_screencopy_frame_v1 *, uint32_t flags) {
    auto *cap = static_cast<Capture *>(data);
    cap->yInvert = flags & ZWLR_SCREENCOPY_FRAME_V1_FLAGS_Y_INVERT;
}

void frameReady(void *data, zwlr_screencopy_frame_v1 *, uint32_t, uint32_t, uint32_t) {
    static_cast<Capture *>(data)->ready = true;
}

void frameFailed(void *data, zwlr_screencopy_frame_v1 *) {
    static_cast<Capture *>(data)->failed = true;
}

void frameDamage(void *, zwlr_screencopy_frame_v1 *, uint32_t, uint32_t, uint32_t, uint32_t) {}
void frameLinuxDmabuf(void *, zwlr_screencopy_frame_v1 *, uint32_t, uint32_t, uint32_t) {}

void frameBufferDone(void *data, zwlr_screencopy_frame_v1 *) {
    static_cast<Capture *>(data)->bufferDone = true;
}

const zwlr_screencopy_frame_v1_listener FRAME_LISTENER = {
    frameBuffer,
    frameFlags,
    frameReady,
    frameFailed,
    frameDamage,
    frameLinuxDmabuf,
    frameBufferDone,
};

// Dispatches events until predicate() or a timeout/protocol error.
template <typename Predicate>
bool dispatchUntil(wl_display *display, Predicate predicate) {
    while (!predicate()) {
        if (wl_display_flush(display) < 0 && errno != EAGAIN)
            return false;

        pollfd pfd = {wl_display_get_fd(display), POLLIN, 0};
        const int rc = poll(&pfd, 1, DISPATCH_TIMEOUT_MS);
        if (rc <= 0)
            return false;
        if (wl_display_dispatch(display) < 0)
            return false;
    }
    return true;
}

bool createShmBuffer(wl_display *display, Capture *cap) {
    cap->dataSize = size_t(cap->stride) * cap->height;
    const int fd = memfd_create("omacopi-screencopy", MFD_CLOEXEC);
    if (fd < 0)
        return false;
    if (ftruncate(fd, off_t(cap->dataSize)) < 0) {
        close(fd);
        return false;
    }

    cap->data = mmap(nullptr, cap->dataSize, PROT_READ | PROT_WRITE,
                     MAP_SHARED, fd, 0);
    if (cap->data == MAP_FAILED) {
        close(fd);
        return false;
    }

    wl_shm_pool *pool = wl_shm_create_pool(cap->shm, fd, int32_t(cap->dataSize));
    cap->buffer = wl_shm_pool_create_buffer(
        pool, 0, int32_t(cap->width), int32_t(cap->height),
        int32_t(cap->stride), cap->format);
    wl_shm_pool_destroy(pool);
    close(fd);
    Q_UNUSED(display);
    return cap->buffer != nullptr;
}

QImage::Format imageFormat(uint32_t shmFormat) {
    switch (shmFormat) {
    case WL_SHM_FORMAT_XRGB8888: return QImage::Format_RGB32;
    case WL_SHM_FORMAT_ARGB8888: return QImage::Format_ARGB32;
    case WL_SHM_FORMAT_XBGR8888: return QImage::Format_RGBX8888;
    case WL_SHM_FORMAT_ABGR8888: return QImage::Format_RGBA8888;
    default: return QImage::Format_Invalid;
    }
}

void fail(QString *error, const QString &message) {
    if (error)
        *error = message;
}
}

QImage captureOutput(const QString &outputName, QString *error) {
    wl_display *display = wl_display_connect(nullptr);
    if (!display) {
        fail(error, QStringLiteral("could not connect to the Wayland display"));
        return QImage();
    }

    Capture cap;
    QImage result;
    zwlr_screencopy_frame_v1 *frame = nullptr;

    wl_registry *registry = wl_display_get_registry(display);
    wl_registry_add_listener(registry, &REGISTRY_LISTENER, &cap);
    wl_display_roundtrip(display);  // globals

    for (OutputEntry &entry : cap.outputs)
        wl_output_add_listener(entry.output, &OUTPUT_LISTENER, &entry);
    wl_display_roundtrip(display);  // output names

    do {
        if (!cap.manager) {
            fail(error, QStringLiteral(
                "compositor has no zwlr_screencopy_manager_v1 support"));
            break;
        }
        if (!cap.shm || cap.outputs.isEmpty()) {
            fail(error, QStringLiteral("no wl_shm or no outputs advertised"));
            break;
        }

        wl_output *target = cap.outputs.first().output;
        for (const OutputEntry &entry : cap.outputs) {
            if (!outputName.isEmpty() && entry.name == outputName) {
                target = entry.output;
                break;
            }
        }

        frame = zwlr_screencopy_manager_v1_capture_output(cap.manager, 0, target);
        zwlr_screencopy_frame_v1_add_listener(frame, &FRAME_LISTENER, &cap);

        // Version 3 signals buffer_done after all buffer offers; before
        // that, the single buffer event is the signal.
        const bool hasBufferDone =
            zwlr_screencopy_manager_v1_get_version(cap.manager) >= 3;
        const bool offersIn = dispatchUntil(display, [&] {
            return cap.failed
                || (hasBufferDone ? cap.bufferDone : cap.haveShmBuffer);
        });
        if (!offersIn || cap.failed || !cap.haveShmBuffer) {
            fail(error, QStringLiteral("screencopy buffer negotiation failed"));
            break;
        }

        if (imageFormat(cap.format) == QImage::Format_Invalid) {
            fail(error, QStringLiteral("unsupported shm format %1").arg(cap.format));
            break;
        }
        if (!createShmBuffer(display, &cap)) {
            fail(error, QStringLiteral("could not create shared-memory buffer"));
            break;
        }

        zwlr_screencopy_frame_v1_copy(frame, cap.buffer);
        if (!dispatchUntil(display, [&] { return cap.ready || cap.failed; })
                || cap.failed) {
            fail(error, QStringLiteral("screencopy copy failed"));
            break;
        }

        const QImage view(static_cast<const uchar *>(cap.data),
                          int(cap.width), int(cap.height), qsizetype(cap.stride),
                          imageFormat(cap.format));
        // Detach from the mmap before teardown; mirrored() also detaches.
        result = cap.yInvert ? view.flipped(Qt::Vertical) : view.copy();
    } while (false);

    if (frame)
        zwlr_screencopy_frame_v1_destroy(frame);
    if (cap.buffer)
        wl_buffer_destroy(cap.buffer);
    if (cap.data != MAP_FAILED)
        munmap(cap.data, cap.dataSize);
    for (const OutputEntry &entry : cap.outputs)
        wl_output_destroy(entry.output);
    if (cap.manager)
        zwlr_screencopy_manager_v1_destroy(cap.manager);
    if (cap.shm)
        wl_shm_destroy(cap.shm);
    wl_registry_destroy(registry);
    wl_display_disconnect(display);

    return result;
}

} // namespace omacopi::wl
