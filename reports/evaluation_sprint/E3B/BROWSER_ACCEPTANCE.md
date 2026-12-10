# E3B Browser Acceptance Report

**URLs Tested:** `http://127.0.0.1:8000/#satellite-laboratory` and `http://127.0.0.1:8000/#replay`  
**Tooling:** Playwright Chromium (`playwright` MCP)  
**Console Errors / Warnings (after fix & restart):** `0 errors, 0 warnings`

## Defects Found & Fixed During Live Browser Acceptance

1. **`POST /api/v1/analysis` 404 in `frontend/src/api.ts`:**
   - `runV1SatelliteAnalysis` initially called `${API_BASE}/v1/analysis` (`/api/v1/analysis`), which returned `404 Not Found` because the V1 router is mounted at `/v1/analysis`.
   - Fixed in `frontend/src/api.ts` to call `/v1/analysis`, rebuilt `frontend/dist`, restarted the server cleanly via `start_vayumarg.ps1 -ForceRestart`, and verified `0 errors, 0 warnings` in Playwright.

## Verified Interactive Workflows

1. **Satellite Laboratory — Production Baseline Default (`satellite_cnn`):**
   - `Module A Intensity (JTWC 1-min)` defaults to `satellite_cnn (Production Default · TIR-1)` with badge `PRODUCTION_BASELINE`.
   - On `BIPARJOY_20230612_2358_MULTICHANNEL.h5`, rendered `Estimated Wind: 80.3 kt (JTWC_1min)`, `Executed Model: satellite_cnn`, `single_checkpoint · RETROSPECTIVE_ARCHIVAL_ANALYSIS`, `Confidence Interval: UNAVAILABLE_UNCALIBRATED`.
   - Screenshot: `reports/evaluation_sprint/E3B/screenshots/01_satlab_production_default.png`

2. **Satellite Laboratory — Opt-In Experimental Candidate (`ExpC_ResNet18_IR_WV_BoundedFullFT`):**
   - Selecting `ExpC_ResNet18_IR_WV_BoundedFullFT (Experimental Opt-In · IR+WV 3-Seed)` updated badge to `EXPERIMENTAL_CANDIDATE`.
   - Rendered `Estimated Wind: 41.1 kt (JTWC_1min)`, `Executed Model: ExpC_ResNet18_IR_WV_BoundedFullFT`, `arithmetic_mean_3_seeds · RETROSPECTIVE_ARCHIVAL_ANALYSIS`, `UNAVAILABLE_UNCALIBRATED`.
   - Displayed concise M5B research metadata (`16.18 kt MAE` overall, `23.28 kt MAE` at `>=64 kt`, 5 storms / 50 observations, `ARNAB` provisional, retrospective only, historical MAE not a calibrated confidence interval) and collapsible `Scientific Guide & Conventions`.
   - Screenshot: `reports/evaluation_sprint/E3B/screenshots/02_satlab_expc_optin.png`

3. **Historical Replay (`#replay`):**
   - Verified `#replay` (`BIPARJOY`, `B3`) loaded cleanly with `0 errors, 0 warnings`.
   - Screenshot: `reports/evaluation_sprint/E3B/screenshots/03_replay_biparjoy_b3.png`
