# VAYUMARG 4.0 — Phase M3 Execution Report

**Generated (UTC):** 2026-11-29  
**Final Status:** `M3_MODELS_READY_FOR_INDEPENDENT_REVIEW`

## 1. Part A — E2.2R Reproducibility Repairs (`REPRODUCIBILITY_CORRECTIONS.json`)
- **BIPARJOY DB vs Offline Parity:** Resolved the `44` vs `105` IMD 3-min discrepancy. PostgreSQL contained `105` IMD `3-min` rows, `97` JTWC `1-min` rows, and `97` IBTrACS rows, but `validate_and_clean_observations` / `raw_by_key` dropped 61 IMD rows. Prioritizing `IMD` `3-min` rows in `CycloneService.get_storm` restored all `105` IMD rows (`57` causal at `2023-06-13T00:00Z`, ending `85.0 kt`), yielding identical predictions across PostgreSQL and offline demo cache:
  - `imd_lgbm`: `[83.5, 78.5, 77.4]` kt
  - `imd_compact_gru`: `[82.8, 79.0, 67.3]` kt (`67.2` on IBTrACS CSV due to float32 rounding)
- **Other Part A Fixes:** Removed unsafe `torch.load` unrestricted fallback in `SatelliteInferenceEngine._safe_torch_load`, fixed `test_e2_2r_runtime_corrections.py` registry hash checks, removed `P13E_BENCHMARK_GROUND_TRUTH` from normal replay output, fixed `FANI`/`FENGAL`/`TAUKTAE`/`YAAS` SID resolution in `enrich_offline_demo_cache.py`, preferred `MULTICHANNEL` over `TIR1` in `ReplayService`, and enforced `RETROSPECTIVE_HINDCAST` / `ingestion_availability = "UNVERIFIED"`.

## 2. Part B & C — Satellite Data Expansion & Corpus V2 (`ACQUISITION_LEDGER.json`, `SATELLITE_CORPUS_V2.json`)
- **Free Disk Space:** `209.18 GiB` (`169.18 GiB` above 40 GiB reserve).
- **Verified On-Disk Corpus:** `207` INSAT `3RIMG_L1C_SGP` granules (`12.505 GiB`; `203` usable crops / `17` storms) + `3,204` usable TCIR IO frames (`75` storms).
- **M3 MOSDAC Download Attempt:** Attempted `p15e_1` resumption; `0` new granules completed because the MOSDAC server dropped HTTP transfers mid-stream at 8–14 MiB (`3` `.part` files quarantined and excluded from training).

## 3. Part D & E — M3 Training Results (`MODEL_A_RESULTS.json`, `MODEL_B_RESULTS.json`, `PAIRED_MODEL_COMPARISONS.json`)
- **Model A (TCIR 427 test frames / 11 storms):**
  - `M3_A2_efficientnet_b0_ir1` (3-seed ensemble): **`7.572 kt`** MAE (high-intensity `19.404 kt`), improving over `M3_A1_resnet18_ir1` (`8.250 kt`) and `M3_A3_resnet18_ir1_wv` (`7.853 kt`), though storm-cluster 95% CIs cross zero (`[-0.082, 1.258] kt` for `A1 - A2`).
  - `M3_A4`: Causal smoothing of `M3_A1` (`7.568 kt`) outperformed `Temporal ResNet-18+GRU` (`9.976 kt`) on identical `T=3` sequences.
  - `M3_A5` (previously exposed 3-storm INSAT test cohort): Partial fine-tuning (`layer4+fc`) achieved **`15.892 kt`** vs `36.757 kt` zero-shot, `23.918 kt` frozen-head, and `20.415 kt` bounded full FT.
- **Model B (IMD 3-min test cohort):**
  - `M3_Blend_v2`: `+6h = 3.027 kt`, **`+12h = 5.535 kt`** (statistically significant improvement over `M3_LightGBM_v2` `5.614 kt`, 95% CI `[-0.148, -0.008] kt`), `+24h = 9.367 kt`.
  - `M3_LightGBM_v2` (3-seed): `+6h = 3.050 kt`, `+12h = 5.584 kt`, `+24h = 9.260 kt` (M2 `LightGBM` remains stronger at `+24h` at `8.863 kt`, showing that adding 29 correlated motion/lag features without stronger pruning slightly overfits `+24h`).

## 4. Part H — Integration Smoke Tests (`INTEGRATION_SMOKE_TESTS.json`)
- Verified `GET /api/replay/timeline?storm_name=BIPARJOY` (`200`, `113` steps), `POST /api/replay/step` (`B3` + `imd_lgbm` → `[83.5, 78.5, 77.4]`), and `POST /v1/analysis` (`ISSUANCE_AWARE_ANALYSIS` → `200`, `RETROSPECTIVE_HINDCAST`, `49.2 kt`).
