#ifndef SENTINEL_CLIENT_H
#define SENTINEL_CLIENT_H
#include "config.h"
void *publisher_thread(void *arg);  /* Thread C: JSON Lines over TCP, reconnect w/ bounded backoff */
#endif
