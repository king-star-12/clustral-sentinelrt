#ifndef SENTINEL_SIM_H
#define SENTINEL_SIM_H
#include "config.h"
/* Deterministic synthetic motor generator (same seed+scenario => same data). */
void  sim_generate(const app_config_t *cfg, uint64_t n, sample_t *out);
void *sensor_thread(void *arg);   /* Thread A */
#endif
