#ifndef SENTINEL_MON_H
#define SENTINEL_MON_H
#include "config.h"
#define NCH 5   /* vib, temp, cur, enc, rpm */
#define RATE_K 10
#define BASE_N 30
#define PERSIST 3
typedef struct {
    int nbase; double bsum[NCH], bsq[NCH], bmean[NCH], bstd[NCH];
    double hist[NCH][RATE_K]; int hcount;
    int pers[3][NCH]; int active[3][NCH];   /* 0 threshold,1 baseline,2 rate */
    int crit_active[NCH]; int stale_active; int invalid_active; int protective_latched;
} monitor_t;
void monitor_init(monitor_t *m);
/* Evaluate one sample; appends JSON event lines via emit. Returns number of events. */
int  monitor_eval(monitor_t *m, app_ctx_t *c, const sample_t *s);
void format_telemetry(const app_ctx_t *c, const sample_t *s, char *out, size_t n);
void *monitor_thread(void *arg);  /* Thread B */
#endif
