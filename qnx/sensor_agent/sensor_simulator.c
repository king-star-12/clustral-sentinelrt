#define _POSIX_C_SOURCE 200809L
#include "sensor_simulator.h"
#include <math.h>
#include <string.h>

/* Stateless hash noise in [-1,1] so output is a pure function of (seed,n,ch). */
static double noise(unsigned seed, uint64_t n, int ch) {
    uint64_t x = n * 6364136223846793005ULL + (uint64_t)ch * 1442695040888963407ULL + seed;
    x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; x ^= x >> 33;
    return ((double)(x & 0xFFFFFF) / 8388607.5) - 1.0;
}
static double ramp(uint64_t n, uint64_t start, uint64_t len, double expo) {
    if (n <= start) return 0.0;
    double t = (double)(n - start) / (double)len;
    if (t > 1.0) t = 1.0;
    return pow(t, expo);
}

void sim_generate(const app_config_t *cfg, uint64_t n, sample_t *o) {
    /* healthy baseline (synthetic) */
    double vib = 4.5, temp = 60.0, cur = 8.0, rpm = 1460.0, enc = 0.04;
    if (cfg->scenario != SCEN_NORMAL) {
        int crit = cfg->scenario == SCEN_CRITICAL;
        uint64_t start = 40, len = crit ? 110 : 220;
        /* each signal moves at a different rate (different exponents/lags) */
        vib  += (crit ? 9.5 : 5.0) * ramp(n, start,      len, 1.0);
        temp += (crit ? 34.0 : 22.0) * ramp(n, start + 15, len, 1.6);
        cur  += (crit ? 9.0 : 4.5) * ramp(n, start + 5,  len, 1.2);
        enc  += (crit ? 0.30 : 0.16) * ramp(n, start + 25, len, 2.0);
        rpm  -= (crit ? 90.0 : 45.0) * ramp(n, start + 10, len, 1.3);
    }
    o->seq = n;
    o->vib  = vib  + 0.15 * noise(cfg->seed, n, 0);
    o->temp = temp + 0.30 * noise(cfg->seed, n, 1);
    o->cur  = cur  + 0.10 * noise(cfg->seed, n, 2);
    o->rpm  = rpm  + 4.0  * noise(cfg->seed, n, 3);
    o->enc  = enc  + 0.005 * noise(cfg->seed, n, 4);
    o->power = o->cur * 17.5;
    o->valid = (o->vib >= 0 && o->vib < 50 && o->temp > -20 && o->temp < 200 &&
                o->cur >= 0 && o->cur < 60 && o->rpm >= 0 && o->rpm < 6000 && o->enc >= 0);
}

static void add_ms(struct timespec *t, long ms) {
    t->tv_sec += ms / 1000; t->tv_nsec += (ms % 1000) * 1000000L;
    if (t->tv_nsec >= 1000000000L) { t->tv_sec++; t->tv_nsec -= 1000000000L; }
}

void *sensor_thread(void *arg) {
    app_ctx_t *c = arg;
    try_set_priority(c, 20, "sensor");
    struct timespec next; clock_gettime(CLOCK_MONOTONIC, &next);
    uint64_t n = 0;
    while (atomic_load(&c->running)) {
        if (c->cfg.max_samples && (long)n >= c->cfg.max_samples) break;
        sample_t s; memset(&s, 0, sizeof s);
        sim_generate(&c->cfg, n, &s);
        s.mono_ms = now_mono_ms(); s.utc = time(NULL);
        if (bq_push(&c->q_samples, &s)) { /* monitor behind: oldest dropped, counted */ }
        atomic_store(&c->last_seq, n);
        atomic_fetch_add(&c->sample_count, 1);
        atomic_fetch_add(&c->hb_sensor, 1);
        n++;
        add_ms(&next, c->cfg.interval_ms);
        /* deadline check: did we already miss the next slot by > half a period? */
        struct timespec now; clock_gettime(CLOCK_MONOTONIC, &now);
        long late = (now.tv_sec - next.tv_sec) * 1000L + (now.tv_nsec - next.tv_nsec) / 1000000L;
        if (late > c->cfg.interval_ms / 2) atomic_fetch_add(&c->missed_deadlines, 1);
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &next, NULL);
    }
    atomic_store(&c->acq_done, 1);
    return NULL;
}
