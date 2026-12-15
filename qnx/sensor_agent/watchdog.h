#ifndef SENTINEL_WD_H
#define SENTINEL_WD_H
#include "config.h"
#define WD_MISS_LIMIT 5   /* consecutive checks without heartbeat progress */
void *watchdog_thread(void *arg);  /* Thread D */
#endif
