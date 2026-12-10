# VAYUMARG 4.0 — External Evaluation Sprint E2 Execution Report

**Generated (UTC):** 2026-11-28  
**Final Status:** `E2_INTEGRATION_READY_FOR_USER_ACCEPTANCE`

---

## Summary of Implemented Integration & Verification

1. **Gate 1 — Trained Artifact Validation:** Verified all **17** M1/M2 candidate checkpoints (`SHA-256`, CPU + CUDA forward pass, exact input shapes) in `MODEL_RUNTIME_BENCHMARKS.json`, while preserving all production checkpoints in `models/vayumarg/`.
2. **Gate 2 — Satellite Intensity Integration:** Integrated `a1_resnet18_ir1` and `a3_resnet18_ir1_wv` via `src/vayumarg/ml/experimental_e2.py` (`ExperimentalSatelliteRunner`) and `POST /v1/analysis` + `ReplayService.get_replay_step`, preserving production `satellite_cnn_best.pt` as default. Verified Kelvin calibration (`coregistered/TIR-1`, `coregistered/WV`), missing-pixel checks, and `JTWC_1min` vs `IMD_3min` separation.
3. **Gate 3 — Future Wind Integration:** Integrated `imd_lgbm` and `imd_compact_gru` (`ExperimentalWindRunner`) into `POST /v1/forecast` and `ReplayService.get_replay_step`, retaining `w0_persistence` as default and enforcing strict `IMD` 3-minute agency compatibility.
4. **Gate 4 — Track + Wind Composition:** Retained `B3` (`track_hybrid_residual_best.pt`) as track champion with `w0_persistence` default and opt-in `imd_lgbm` / `imd_compact_gru` comparisons.
5. **Gate 5 — Real Historical Replays:** Executed and recorded `REMAL` (verifying scan-end causal shield: `18:02Z` rejected as `FUTURE_FRAME_REJECTED` before `+27 min` scan completion, `18:30Z` accepted), `BIPARJOY` (`a1_resnet18_ir1`: `59.3 kt`, `a3_resnet18_ir1_wv`: `56.4 kt`), and `TAUKTAE` (missing-satellite graceful `NO_CAUSAL_SATELLITE_FRAME` while Module B succeeds).
6. **Gate 6 — Reliability, Build & Windows Launcher:** `frontend` build (`tsc -b && vite build`) passed in 27.64s; 32 existing API/module tests + 4 E2 reliability tests passed; Windows launcher (`demo\Launch-Vayumarg-Demo.ps1`) verified with 4 Playwright screenshots.
