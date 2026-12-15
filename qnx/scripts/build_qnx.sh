#!/usr/bin/env bash
# Real QNX cross-build. Requires: source <qnx-install>/qnxsdp-env.sh ; export QNX_VARIANT=<x86_64 variant from 'qcc -V'>
cd "$(dirname "$0")/../sensor_agent" && exec ./build.sh qnx
