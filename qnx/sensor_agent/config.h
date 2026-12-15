/* Clustral SentinelRT - shared configuration and application context.
 * ALL SENSOR DATA IS SYNTHETIC. Thresholds are demo values, NOT validated
 * engineering limits. This is not a certified safety controller. */
#ifndef SENTINEL_CONFIG_H
#define SENTINEL_CONFIG_H
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <time.h>

#define SCHEMA_VERSION "1.0"
#define SOURCE_LABEL   "synthetic_qnx_sensor"
#define LINE_MAX_LEN   640

typedef enum { SCEN_NORMAL = 0, SCEN_DEGRADING = 1, SCEN_CRITICAL = 2 } scenario_t;
typedef enum { HEALTH_OK = 0, HEALTH_DEGRADED = 1, HEALTH_FAULT = 2 } health_t;

typedef struct {
    char device_id[48];
    char host[64];
    int port;
    int interval_ms;       /* sampling period */
    scenario_t scenario;
    long max_samples;      /* 0 = run until signalled */
    unsigned seed;
    long run_id;           /* process start time (UTC epoch s): disambiguates sequence restarts */
    int stall_ms;          /* TEST HOOK: stall monitor thread once at sample 20 */
    int use_rt_priority;   /* attempt SCHED_FIFO priorities */
    int sample_q_cap;      /* acquisition -> monitor */
    int out_q_cap;         /* monitor -> publisher (bounded buffer during outage) */
    /* demo thresholds (synthetic) */
    double vib_warn, vib_crit, temp_warn, temp_crit, cur_warn, cur_crit, enc_warn, enc_crit;
} app_config_t;

typedef struct {
    uint64_t seq;
    int64_t mono_ms;       /* CLOCK_MONOTONIC, for elapsed/deadlines */
    time_t utc;            /* wall clock, for correlation */
    double vib, temp, cur, power, rpm, enc;
    int valid;             /* 1 = all channels in plausible range */
} sample_t;

typedef struct { char s[LINE_MAX_LEN]; } line_t;

/* Bounded thread-safe queue. Policy: when full, DROP OLDEST and count it
 * (acquisition and monitoring must never block on the network). */
typedef struct {
    pthread_mutex_t mu; pthread_cond_t cv;
    unsigned char *buf; size_t isz; int cap, head, count;
    uint64_t dropped;
} bqueue_t;
int  bq_init(bqueue_t *q, size_t item_size, int cap);
void bq_destroy(bqueue_t *q);
int  bq_push(bqueue_t *q, const void *item);            /* returns 1 if oldest dropped */
int  bq_peek_timed(bqueue_t *q, void *out, int ms);     /* copy head, keep it; 0 ok, -1 timeout */
void bq_drop_head(bqueue_t *q);
int  bq_pop_timed(bqueue_t *q, void *out, int ms);      /* 0 ok, -1 timeout */
int  bq_count(bqueue_t *q);
uint64_t bq_dropped(bqueue_t *q);

typedef struct app_ctx {
    app_config_t cfg;
    bqueue_t q_samples, q_out;
    atomic_int running, acq_done, mon_done;
    atomic_ullong hb_sensor, hb_monitor, hb_pub;
    atomic_ullong missed_deadlines, last_seq, sent_lines, sample_count;
    atomic_int health, connected;
} app_ctx_t;

int64_t now_mono_ms(void);
void    log_msg(const char *fmt, ...);
void    format_utc(time_t t, char *out, size_t n);
void    try_set_priority(const app_ctx_t *c, int prio, const char *who);
/* enqueue helper: builds nothing, just pushes a line to the out queue */
void    emit_line(app_ctx_t *c, const char *line);
const char *scenario_name(scenario_t s);
const char *health_name(int h);
#endif
