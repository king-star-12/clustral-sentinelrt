# Testing
`scripts/run_tests.sh` -> `evidence/test-results.md`. Host tests, backend API tests, and integration tests using the Linux HOSTDEV agent (not QNX evidence). `test_qnx_*` tests skip unless `qcc`+`QNX_VARIANT` / `SENTINEL_QNX_SSH` exist; skips are not passes.
