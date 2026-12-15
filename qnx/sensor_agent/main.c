#define _POSIX_C_SOURCE 200809L
#include "config.h"
#include "sensor_simulator.h"
#include "anomaly_monitor.h"
#include "telemetry_client.h"
#include "watchdog.h"
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/utsname.h>

/* ---------- bounded queue ---------- */
int bq_init(bqueue_t *q, size_t isz, int cap) {
    memset(q, 0, sizeof *q); q->isz = isz; q->cap = cap;
    q->buf = calloc((size_t)cap, isz); if (!q->buf) return -1;
    pthread_condattr_t a; pthread_condattr_init(&a); pthread_condattr_setclock(&a, CLOCK_MONOTONIC);
    pthread_mutex_init(&q->mu, NULL); pthread_cond_init(&q->cv, &a); return 0;
}
void bq_destroy(bqueue_t *q) { free(q->buf); }
int bq_push(bqueue_t *q, const void *item) {
    int dropped = 0; pthread_mutex_lock(&q->mu);
    if (q->count == q->cap) { q->head = (q->head + 1) % q->cap; q->count--; q->dropped++; dropped = 1; }
    memcpy(q->buf + (size_t)((q->head + q->count) % q->cap) * q->isz, item, q->isz); q->count++;
    pthread_cond_signal(&q->cv); pthread_mutex_unlock(&q->mu); return dropped;
}
static int wait_nonempty(bqueue_t *q, int ms) {   /* mutex held */
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    t.tv_sec += ms / 1000; t.tv_nsec += (ms % 1000) * 1000000L;
    if (t.tv_nsec >= 1000000000L) { t.tv_sec++; t.tv_nsec -= 1000000000L; }
    while (q->count == 0) if (pthread_cond_timedwait(&q->cv, &q->mu, &t) != 0) return q->count ? 0 : -1;
    return 0;
}
int bq_peek_timed(bqueue_t *q, void *out, int ms) {
    pthread_mutex_lock(&q->mu); int r = wait_nonempty(q, ms);
    if (r == 0) memcpy(out, q->buf + (size_t)q->head * q->isz, q->isz);
    pthread_mutex_unlock(&q->mu); return r;
}
void bq_drop_head(bqueue_t *q) {
    pthread_mutex_lock(&q->mu); if (q->count) { q->head = (q->head + 1) % q->cap; q->count--; } pthread_mutex_unlock(&q->mu);
}
int bq_pop_timed(bqueue_t *q, void *out, int ms) {
    pthread_mutex_lock(&q->mu); int r = wait_nonempty(q, ms);
    if (r == 0) { memcpy(out, q->buf + (size_t)q->head * q->isz, q->isz); q->head = (q->head + 1) % q->cap; q->count--; }
    pthread_mutex_unlock(&q->mu); return r;
}
int bq_count(bqueue_t *q) { pthread_mutex_lock(&q->mu); int n = q->count; pthread_mutex_unlock(&q->mu); return n; }
uint64_t bq_dropped(bqueue_t *q) { pthread_mutex_lock(&q->mu); uint64_t d = q->dropped; pthread_mutex_unlock(&q->mu); return d; }

/* ---------- helpers ---------- */
static pthread_mutex_t log_mu = PTHREAD_MUTEX_INITIALIZER;
int64_t now_mono_ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (int64_t)t.tv_sec * 1000 + t.tv_nsec / 1000000; }
void log_msg(const char *fmt, ...) {
    char ts[32]; format_utc(time(NULL), ts, sizeof ts);
    pthread_mutex_lock(&log_mu); printf("[%s] ", ts);
    va_list ap; va_start(ap, fmt); vprintf(fmt, ap); va_end(ap); printf("\n"); fflush(stdout);
    pthread_mutex_unlock(&log_mu);
}
void format_utc(time_t t, char *out, size_t n) { struct tm tmv; gmtime_r(&t, &tmv); strftime(out, n, "%Y-%m-%dT%H:%M:%SZ", &tmv); }
void emit_line(app_ctx_t *c, const char *line) {
    line_t l; strncpy(l.s, line, sizeof l.s - 1); l.s[sizeof l.s - 1] = 0;
    bq_push(&c->q_out, &l);
}
const char *scenario_name(scenario_t s) { return s == SCEN_NORMAL ? "normal" : s == SCEN_DEGRADING ? "degrading" : "critical"; }
const char *health_name(int h) { return h == HEALTH_OK ? "healthy" : h == HEALTH_DEGRADED ? "degraded" : "fault"; }
void try_set_priority(const app_ctx_t *c, int prio, const char *who) {
    if (!c->cfg.use_rt_priority) return;
    struct sched_param sp; sp.sched_priority = prio;
    int rc = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp);
    if (rc) log_msg("priority: %s SCHED_FIFO %d failed (rc=%d), continuing at default", who, prio, rc);
    else log_msg("priority: %s SCHED_FIFO %d", who, prio);
}

static app_ctx_t G;
static void on_sig(int s) { (void)s; atomic_store(&G.running, 0); }

static void usage(void) {
    puts("sentinel_agent [--scenario normal|degrading|critical] [--host H] [--port P] [--device ID]\n"
         "               [--interval-ms N] [--max-samples N] [--seed N] [--rt-priorities]\n"
         "               [--out-queue N] [--inject-monitor-stall-ms N]\n"
         "SYNTHETIC DATA ONLY. Demo thresholds are not validated engineering limits.");
}

int main(int argc, char **argv) {
    app_config_t *g = &G.cfg;
    strcpy(g->device_id, "ROBOT-007"); strcpy(g->host, "127.0.0.1"); g->port = 9009;
    g->run_id = (long)time(NULL); g->interval_ms = 500; g->scenario = SCEN_NORMAL; g->seed = 1; g->sample_q_cap = 64; g->out_q_cap = 512;
    g->vib_warn = 7.0; g->vib_crit = 11.0; g->temp_warn = 75.0; g->temp_crit = 90.0;
    g->cur_warn = 11.0; g->cur_crit = 15.0; g->enc_warn = 0.12; g->enc_crit = 0.25;
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i]; const char *v = i + 1 < argc ? argv[i + 1] : NULL;
        if (!strcmp(a, "--help") || !strcmp(a, "-h")) { usage(); return 0; }
        else if (!strcmp(a, "--rt-priorities")) g->use_rt_priority = 1;
        else if (!v) { fprintf(stderr, "missing value for %s\n", a); return 2; }
        else if (!strcmp(a, "--scenario")) { i++;
            if (!strcmp(v, "normal")) g->scenario = SCEN_NORMAL; else if (!strcmp(v, "degrading")) g->scenario = SCEN_DEGRADING;
            else if (!strcmp(v, "critical")) g->scenario = SCEN_CRITICAL; else { fprintf(stderr, "bad scenario\n"); return 2; } }
        else if (!strcmp(a, "--host")) { snprintf(g->host, sizeof g->host, "%s", v); i++; }
        else if (!strcmp(a, "--device")) { snprintf(g->device_id, sizeof g->device_id, "%s", v); i++; }
        else if (!strcmp(a, "--port")) { g->port = atoi(v); i++; }
        else if (!strcmp(a, "--interval-ms")) { g->interval_ms = atoi(v); i++; }
        else if (!strcmp(a, "--max-samples")) { g->max_samples = atol(v); i++; }
        else if (!strcmp(a, "--seed")) { g->seed = (unsigned)atoi(v); i++; }
        else if (!strcmp(a, "--out-queue")) { g->out_q_cap = atoi(v); i++; }
        else if (!strcmp(a, "--inject-monitor-stall-ms")) { g->stall_ms = atoi(v); i++; }
        else { fprintf(stderr, "unknown option %s\n", a); usage(); return 2; }
    }
    if (g->interval_ms < 10 || g->port <= 0 || g->port > 65535 || g->out_q_cap < 1) { fprintf(stderr, "invalid configuration\n"); return 2; }
    struct utsname u; if (uname(&u) == 0) log_msg("OS: %s %s %s %s", u.sysname, u.release, u.version, u.machine);
    log_msg("SentinelRT agent start device=%s scenario=%s target=%s:%d interval=%dms (SYNTHETIC DATA)",
            g->device_id, scenario_name(g->scenario), g->host, g->port, g->interval_ms);
    signal(SIGPIPE, SIG_IGN); signal(SIGINT, on_sig); signal(SIGTERM, on_sig);
    if (bq_init(&G.q_samples, sizeof(sample_t), g->sample_q_cap) || bq_init(&G.q_out, sizeof(line_t), g->out_q_cap)) { fprintf(stderr, "alloc failed\n"); return 1; }
    atomic_store(&G.running, 1);
    pthread_t th[4]; void *(*fn[4])(void *) = {sensor_thread, monitor_thread, publisher_thread, watchdog_thread};
    for (int i = 0; i < 4; i++) if (pthread_create(&th[i], NULL, fn[i], &G)) { fprintf(stderr, "pthread_create failed\n"); return 1; }
    for (int i = 0; i < 3; i++) pthread_join(th[i], NULL);   /* sensor, monitor, publisher */
    atomic_store(&G.running, 0); pthread_join(th[3], NULL);
    log_msg("SentinelRT agent exit samples=%llu sent=%llu out_dropped=%llu sample_dropped=%llu missed_deadlines=%llu",
            (unsigned long long)atomic_load(&G.sample_count), (unsigned long long)atomic_load(&G.sent_lines),
            (unsigned long long)bq_dropped(&G.q_out), (unsigned long long)bq_dropped(&G.q_samples),
            (unsigned long long)atomic_load(&G.missed_deadlines));
    return 0;
}
