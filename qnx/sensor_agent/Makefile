# Two explicit build modes:
#   make host   -> Linux gcc DEV FALLBACK binary (NOT QNX; never counts as QNX evidence)
#   make qnx QNX_VARIANT=<variant from `qcc -V`>  -> real QNX binary via qcc
SRCS := main.c sensor_simulator.c anomaly_monitor.c telemetry_client.c watchdog.c
HDRS := $(wildcard *.h)
WARN := -Wall -Wextra -O2 -std=gnu11

host: build/host/sentinel_agent_HOSTDEV
build/host/sentinel_agent_HOSTDEV: $(SRCS) $(HDRS)
	@mkdir -p build/host
	gcc $(WARN) -o $@ $(SRCS) -lpthread -lm

qnx: build/qnx/sentinel_agent
build/qnx/sentinel_agent: $(SRCS) $(HDRS)
	@test -n "$(QNX_VARIANT)" || (echo "QNX_VARIANT not set; pick one from 'qcc -V' (no default is assumed)"; exit 2)
	@command -v qcc >/dev/null || (echo "qcc not found: source qnxsdp-env.sh first"; exit 2)
	@mkdir -p build/qnx
	qcc -V$(QNX_VARIANT) $(WARN) -o $@ $(SRCS) -lsocket -lm

clean:
	rm -rf build
.PHONY: host qnx clean
