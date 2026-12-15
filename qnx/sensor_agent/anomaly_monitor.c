#define _POSIX_C_SOURCE 200809L
#include "anomaly_monitor.h"
#include <math.h>
#include <stdio.h>
#include <string.h>

static const char *CH_NAME[NCH] = {"vibration_mm_s","temperature_c","current_a","encoder_deviation","rpm"};
static const char *KIND[3] = {"threshold", "baseline_deviation", "rate_of_change"};
/* per-channel rate limits per RATE_K samples and baseline sigma floors (synthetic demo values) */
static const double RATE_LIM[NCH] = {1.2, 3.0, 1.2, 0.03, 40.0};
static const double STD_FLOOR[NCH] = {0.10, 0.20, 0.08, 0.004, 3.0};
#define BASE_SIGMA 6.0

void monitor_init(monitor_t *m) { memset(m, 0, sizeof *m); }

static void event(app_ctx_t *c, const sample_t *s, const char *kind, const char *sensor,
                  double value, double limit, const char *detail) {
    char ts[32], line[LINE_MAX_LEN];
    format_utc(s->utc, ts, sizeof ts);
    snprintf(line, sizeof line,
        "{\"schema_version\":\"" SCHEMA_VERSION "\",\"type\":\"event\",\"device_id\":\"%s\",\"run_id\":%ld,"
        "\"sequence\":%llu,\"timestamp_utc\":\"%s\",\"mono_ms\":%lld,\"source\":\"" SOURCE_LABEL "\","
        "\"event_kind\":\"%s\",\"sensor\":\"%s\",\"value\":%.4f,\"limit\":%.4f,\"detail\":\"%s\"}\n",
        c->cfg.device_id, c->cfg.run_id, (unsigned long long)s->seq, ts, (long long)s->mono_ms, kind, sensor, value, limit, detail);
    log_msg("LOCAL EVENT seq=%llu kind=%s sensor=%s value=%.3f limit=%.3f %s",
            (unsigned long long)s->seq, kind, sensor, value, limit, detail);
    emit_line(c, line);
}

void format_telemetry(const app_ctx_t *c, const sample_t *s, char *out, size_t n) {
    char ts[32]; format_utc(s->utc, ts, sizeof ts);
    snprintf(out, n,
        "{\"schema_version\":\"" SCHEMA_VERSION "\",\"type\":\"telemetry\",\"device_id\":\"%s\",\"run_id\":%ld,"
        "\"sequence\":%llu,\"timestamp_utc\":\"%s\",\"mono_ms\":%lld,\"source\":\"" SOURCE_LABEL "\","
        "\"synthetic\":true,\"vibration_mm_s\":%.3f,\"temperature_c\":%.2f,\"current_a\":%.3f,"
        "\"power_w\":%.2f,\"rpm\":%.1f,\"encoder_deviation\":%.4f,\"sensor_valid\":%s,"
        "\"application_health\":\"%s\",\"missed_deadlines\":%llu,\"scenario\":\"%s\"}\n",
        c->cfg.device_id, c->cfg.run_id, (unsigned long long)s->seq, ts, (long long)s->mono_ms, s->vib, s->temp, s->cur,
        s->power, s->rpm, s->enc, s->valid ? "true" : "false", health_name(atomic_load(&c->health)),
        (unsigned long long)atomic_load(&c->missed_deadlines), scenario_name(c->cfg.scenario));
}

/* condition tracker with persistence: fires once on activation, clears on recovery */
static int track(monitor_t *m, int type, int ch, int cond) {
    if (cond) { if (m->pers[type][ch] < PERSIST) m->pers[type][ch]++; }
    else { m->pers[type][ch] = 0; m->active[type][ch] = 0; }
    if (m->pers[type][ch] >= PERSIST && !m->active[type][ch]) { m->active[type][ch] = 1; return 1; }
    return 0;
}

int monitor_eval(monitor_t *m, app_ctx_t *c, const sample_t *s) {
    int n = 0; char d[128];
    m->stale_active = 0;
    if (!s->valid) {
        if (!m->invalid_active) { m->invalid_active = 1; event(c, s, "invalid_sensor", "all", 0, 0, "sample out of plausible range"); n++; }
        return n;   /* never learn/compare invalid data */
    }
    m->invalid_active = 0;
    double v[NCH] = {s->vib, s->temp, s->cur, s->enc, s->rpm};
    const app_config_t *g = &c->cfg;
    double warn[4] = {g->vib_warn, g->temp_warn, g->cur_warn, g->enc_warn};
    double crit[4] = {g->vib_crit, g->temp_crit, g->cur_crit, g->enc_crit};
    /* learn baseline from the first BASE_N valid samples */
    if (m->nbase < BASE_N) {
        for (int i = 0; i < NCH; i++) { m->bsum[i] += v[i]; m->bsq[i] += v[i] * v[i]; }
        if (++m->nbase == BASE_N) for (int i = 0; i < NCH; i++) {
            m->bmean[i] = m->bsum[i] / BASE_N;
            double var = m->bsq[i] / BASE_N - m->bmean[i] * m->bmean[i];
            m->bstd[i] = sqrt(var > 0 ? var : 0);
            if (m->bstd[i] < STD_FLOOR[i]) m->bstd[i] = STD_FLOOR[i];
        }
    }
    for (int i = 0; i < NCH; i++) {
        /* 1. thresholds (warn + critical), 4 channels */
        if (i < 4) {
            if (track(m, 0, i, v[i] >= warn[i])) {
                snprintf(d, sizeof d, "warn threshold exceeded for %d samples", PERSIST);
                event(c, s, "threshold_warn", CH_NAME[i], v[i], warn[i], d); n++;
            }
            int cr = v[i] >= crit[i];
            if (cr && !m->crit_active[i]) {
                m->crit_active[i] = 1;
                event(c, s, "threshold_critical", CH_NAME[i], v[i], crit[i], "critical threshold crossed"); n++;
                if (!m->protective_latched) {
                    m->protective_latched = 1;
                    event(c, s, "protective_action_simulated", CH_NAME[i], v[i], crit[i],
                          "SIMULATION ONLY: demo response recorded; no hardware actuated"); n++;
                    atomic_store(&c->health, HEALTH_FAULT);
                }
            } else if (!cr) m->crit_active[i] = 0;
        }
        /* 2. deviation from frozen baseline */
        if (m->nbase >= BASE_N) {
            double z = fabs(v[i] - m->bmean[i]) / m->bstd[i];
            if (track(m, 1, i, z > BASE_SIGMA)) {
                snprintf(d, sizeof d, "baseline mean=%.3f std=%.3f z=%.1f", m->bmean[i], m->bstd[i], z);
                event(c, s, "baseline_deviation", CH_NAME[i], v[i], m->bmean[i], d); n++;
            }
        }
        /* 3. rate of change over RATE_K samples */
        if (m->hcount >= RATE_K) {
            double dv = fabs(v[i] - m->hist[i][m->hcount % RATE_K]);
            if (track(m, 2, i, dv > RATE_LIM[i])) {
                snprintf(d, sizeof d, "change %.3f over %d samples", dv, RATE_K);
                event(c, s, "rate_of_change", CH_NAME[i], dv, RATE_LIM[i], d); n++;
            }
        }
        m->hist[i][m->hcount % RATE_K] = v[i];
    }
    m->hcount++;
    (void)KIND;
    return n;
}

void *monitor_thread(void *arg) {
    app_ctx_t *c = arg; monitor_t m; monitor_init(&m);
    try_set_priority(c, 18, "monitor");
    int stale = 0;
    for (;;) {
        sample_t s;
        if (bq_pop_timed(&c->q_samples, &s, c->cfg.interval_ms * 3) != 0) {
            atomic_fetch_add(&c->hb_monitor, 1);
            if (atomic_load(&c->acq_done) && bq_count(&c->q_samples) == 0) break;
            if (!stale) { /* no sample for 3 periods */
                stale = 1; sample_t z; memset(&z, 0, sizeof z);
                z.seq = atomic_load(&c->last_seq); z.utc = time(NULL); z.mono_ms = now_mono_ms();
                event(c, &z, "stale_data", "all", 0, c->cfg.interval_ms * 3, "no samples within 3 sampling periods");
                atomic_store(&c->health, HEALTH_DEGRADED);
            }
            continue;
        }
        stale = 0;
        monitor_eval(&m, c, &s);
        if (c->cfg.stall_ms && s.seq == 20) { log_msg("TEST HOOK: stalling monitor %dms", c->cfg.stall_ms); struct timespec st = {c->cfg.stall_ms/1000, (c->cfg.stall_ms%1000)*1000000L}; nanosleep(&st, NULL); }
        char line[LINE_MAX_LEN];
        format_telemetry(c, &s, line, sizeof line);
        emit_line(c, line);
        atomic_fetch_add(&c->hb_monitor, 1);
    }
    atomic_store(&c->mon_done, 1);
    return NULL;
}
