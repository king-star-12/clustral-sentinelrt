#define _POSIX_C_SOURCE 200809L
#include "watchdog.h"
#include <stdio.h>
#include <string.h>

static void wd_event(app_ctx_t *c, const char *kind, const char *who, double val, const char *detail) {
    char ts[32], line[LINE_MAX_LEN]; time_t t = time(NULL); format_utc(t, ts, sizeof ts);
    snprintf(line, sizeof line,
        "{\"schema_version\":\"" SCHEMA_VERSION "\",\"type\":\"event\",\"device_id\":\"%s\",\"run_id\":%ld,\"sequence\":%llu,"
        "\"timestamp_utc\":\"%s\",\"mono_ms\":%lld,\"source\":\"" SOURCE_LABEL "\",\"event_kind\":\"%s\","
        "\"sensor\":\"%s\",\"value\":%.1f,\"limit\":%d,\"detail\":\"%s\"}\n",
        c->cfg.device_id, c->cfg.run_id, (unsigned long long)atomic_load(&c->last_seq), ts, (long long)now_mono_ms(), kind, who, val, WD_MISS_LIMIT, detail);
    log_msg("WATCHDOG %s %s %s", kind, who, detail);
    emit_line(c, line);
}

/* Deterministic documented response (demo only): mark health DEGRADED on a stalled
 * worker or repeated deadline overruns, record an event, recover when progress resumes.
 * Not a certified safety function. */
void *watchdog_thread(void *arg) {
    app_ctx_t *c = arg;
    try_set_priority(c, 25, "watchdog");
    const char *names[3] = {"sensor_thread", "monitor_thread", "publisher_thread"};
    unsigned long long last[3] = {0}, cur[3]; int miss[3] = {0}, flagged[3] = {0};
    unsigned long long last_missed = 0; int deadline_flagged = 0;
    struct timespec t = {c->cfg.interval_ms / 1000, (c->cfg.interval_ms % 1000) * 1000000L};
    while (atomic_load(&c->running)) {
        nanosleep(&t, NULL);
        cur[0] = atomic_load(&c->hb_sensor); cur[1] = atomic_load(&c->hb_monitor); cur[2] = atomic_load(&c->hb_pub);
        for (int i = 0; i < 3; i++) {
            int done = (i == 0 && atomic_load(&c->acq_done)) || (i == 1 && atomic_load(&c->mon_done));
            if (cur[i] == last[i] && !done) miss[i]++; else miss[i] = 0;
            last[i] = cur[i];
            if (miss[i] >= WD_MISS_LIMIT && !flagged[i]) {
                flagged[i] = 1; atomic_store(&c->health, HEALTH_DEGRADED);
                wd_event(c, "watchdog_heartbeat_missed", names[i], miss[i], "worker made no progress");
            } else if (miss[i] == 0 && flagged[i]) {
                flagged[i] = 0; wd_event(c, "watchdog_recovered", names[i], 0, "worker progress resumed");
            }
        }
        unsigned long long md = atomic_load(&c->missed_deadlines);
        if (md - last_missed >= 3 && !deadline_flagged) {
            deadline_flagged = 1; atomic_store(&c->health, HEALTH_DEGRADED);
            wd_event(c, "watchdog_deadline_overrun", "sensor_thread", (double)md, "repeated sampling deadline overruns");
        }
        if (md == last_missed) deadline_flagged = 0;
        last_missed = md;
        int any = flagged[0] || flagged[1] || flagged[2] || deadline_flagged;
        if (!any && atomic_load(&c->health) == HEALTH_DEGRADED) atomic_store(&c->health, HEALTH_OK);
    }
    return NULL;
}
