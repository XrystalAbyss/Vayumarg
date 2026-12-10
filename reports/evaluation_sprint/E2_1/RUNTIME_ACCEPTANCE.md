# VAYUMARG 4.0 — Phase E2.1 Runtime Acceptance

**Launcher:** `demo\Launch-Vayumarg-Demo.ps1 -NoBrowser -ForceRestart -Detach`  
**Clean Restarts Executed:** 2 (verified shutdown via `scripts\stop_vayumarg.ps1` + clean startup)

## Verified Runtime Hardening
1. **BIPARJOY Scan-End Causality (Gate 1):** `get_insat_scan_end_utc` resolves `Acquisition_End_Time` from raw `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` (`2023-06-13T00:02:47+00:00 > 2023-06-13T00:00:00+00:00`), rejecting `2358` at `00:00Z` and automatically falling back to `BIPARJOY_20230612_2058_MULTICHANNEL.h5`.
2. **PostgreSQL Offline Startup Hardening (Gate 3):** Lowered circuit-breaker threshold to `1` (`_DB_FAILURE_THRESHOLD = 1`) and added `VAYUMARG_OFFLINE_CACHE_ONLY=1` fast-bypass (`0.02 ms` bypass, `113.28 ms` `demo_cache` storm load).
3. **Interactive Playwright Workflow (Gate 4/5):** Switched live `#replay` UI across `REMAL`, `TAUKTAE`, and `BIPARJOY`, confirming causal shield, B3 track, and averaging convention display.
