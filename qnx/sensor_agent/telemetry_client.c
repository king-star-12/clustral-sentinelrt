#define _POSIX_C_SOURCE 200809L
#include "telemetry_client.h"
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <netinet/in.h>
#include <stdio.h>
#include <string.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <unistd.h>

static int connect_timed(const char *host, int port, int timeout_ms) {
    char ps[16]; snprintf(ps, sizeof ps, "%d", port);
    struct addrinfo hints, *res = NULL; memset(&hints, 0, sizeof hints);
    hints.ai_family = AF_INET; hints.ai_socktype = SOCK_STREAM;
    if (getaddrinfo(host, ps, &hints, &res) != 0 || !res) return -1;
    int fd = socket(res->ai_family, res->ai_socktype, 0);
    if (fd < 0) { freeaddrinfo(res); return -1; }
    int fl = fcntl(fd, F_GETFL, 0); fcntl(fd, F_SETFL, fl | O_NONBLOCK);
    int rc = connect(fd, res->ai_addr, res->ai_addrlen);
    freeaddrinfo(res);
    if (rc < 0 && errno == EINPROGRESS) {
        fd_set w; FD_ZERO(&w); FD_SET(fd, &w);
        struct timeval tv = {timeout_ms / 1000, (timeout_ms % 1000) * 1000};
        if (select(fd + 1, NULL, &w, NULL, &tv) > 0) {
            int err = 0; socklen_t l = sizeof err; getsockopt(fd, SOL_SOCKET, SO_ERROR, &err, &l);
            rc = err ? -1 : 0;
        } else rc = -1;
    }
    if (rc < 0) { close(fd); return -1; }
    fcntl(fd, F_SETFL, fl);
    struct timeval st = {2, 0}; setsockopt(fd, SOL_SOCKET, SO_SNDTIMEO, &st, sizeof st);
    return fd;
}

static int send_all(int fd, const char *p, size_t n) {
    while (n) { ssize_t w = send(fd, p, n, 0); if (w <= 0) return -1; p += w; n -= (size_t)w; }
    return 0;
}

/* Policy: a line is removed from the queue only after a successful send, so a
 * reconnect resends it (at-least-once; backend de-duplicates by sequence).
 * While disconnected the bounded queue drops OLDEST lines and counts them. */
void *publisher_thread(void *arg) {
    app_ctx_t *c = arg;
    try_set_priority(c, 10, "publisher");
    int fd = -1, backoff = 200; const int backoff_max = 5000;
    int64_t flush_deadline = 0;
    for (;;) {
        atomic_fetch_add(&c->hb_pub, 1);
        if (atomic_load(&c->mon_done)) {
            if (bq_count(&c->q_out) == 0) break;
            if (!flush_deadline) flush_deadline = now_mono_ms() + 5000;
            if (now_mono_ms() > flush_deadline) { log_msg("publisher: flush timeout, %d lines unsent", bq_count(&c->q_out)); break; }
        }
        if (fd < 0) {
            fd = connect_timed(c->cfg.host, c->cfg.port, 1000);
            if (fd < 0) {
                atomic_store(&c->connected, 0);
                if (backoff == 200 || backoff == backoff_max) log_msg("publisher: backend %s:%d unreachable, retry in %dms (buffered=%d dropped=%llu)",
                    c->cfg.host, c->cfg.port, backoff, bq_count(&c->q_out), (unsigned long long)bq_dropped(&c->q_out));
                int waited = 0;   /* sleep in slices so the heartbeat keeps moving */
                while (waited < backoff && atomic_load(&c->running)) { struct timespec t = {0, 50000000L}; nanosleep(&t, NULL); waited += 50; atomic_fetch_add(&c->hb_pub, 1); }
                backoff = backoff * 2 > backoff_max ? backoff_max : backoff * 2;
                if (!atomic_load(&c->running) && atomic_load(&c->mon_done)) break;
                continue;
            }
            backoff = 200; atomic_store(&c->connected, 1);
            log_msg("publisher: connected to %s:%d (buffered=%d)", c->cfg.host, c->cfg.port, bq_count(&c->q_out));
        }
        line_t l;
        /* idle wait must stay well under the watchdog deadline (WD_MISS_LIMIT x interval) */
        int idle = c->cfg.interval_ms / 2; if (idle < 5) idle = 5; if (idle > 200) idle = 200;
        if (bq_peek_timed(&c->q_out, &l, idle) != 0) continue;
        if (send_all(fd, l.s, strlen(l.s)) == 0) { bq_drop_head(&c->q_out); atomic_fetch_add(&c->sent_lines, 1); }
        else { log_msg("publisher: send failed, reconnecting"); close(fd); fd = -1; atomic_store(&c->connected, 0); }
    }
    if (fd >= 0) close(fd);
    atomic_store(&c->connected, 0);
    return NULL;
}
