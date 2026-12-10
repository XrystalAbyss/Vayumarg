# VAYUMARG 4.0 — Model Governance Errata (Phase E2.2 Gate 7)

This erratum documents factual governance corrections for Phase M1/M2 without rewriting historical reports:

1. **Module A (`A1_resnet18_ir1` vs `A3_resnet18_ir1_wv`):**
   - On the identical 427-frame / 11-storm TCIR test cohort, the 3-seed paired difference (`A1 - A3`) is `+0.004 kt` (2,000-resample storm-cluster 95% CI `[-0.998, +0.936] kt`).
   - **Governance Finding:** `A1` and `A3` are closely matched; **no paired superiority is established**.

2. **Module B (`CompactGRU` vs `LightGBM`):**
   - **Optuna Validation Selection:** `CompactGRU` achieved the best reported Optuna validation 3-horizon mean MAE (`5.335 kt` vs `LightGBM` `5.402 kt`).
   - **Frozen Test Results (identical eligible issuances per horizon):**
     - `+6h` (`n=1,194`, 59 storms): `CompactGRU` (`2.955 kt`) significantly outperforms `LightGBM` (`3.144 kt`, `-0.188 kt`, 95% CI `[-0.313, -0.059]`).
     - `+12h` (`n=1,044`, 49 storms): `LightGBM` (`5.563 kt`) vs `CompactGRU` (`5.861 kt`, diff `+0.298 kt`, CI `[-0.092, +0.704]`, not significant).
     - `+24h` (`n=918`, 53 storms): `LightGBM` (`8.863 kt`) outperforms `CompactGRU` (`9.983 kt`, diff `+1.120 kt`, CI `[+0.086, +2.109]`).
   - **3-Seed Determinism Note:** `LightGBM` seeds `42`, `123`, and `777` produced **identical predictions** (`max_abs_diff = 0.0 kt`) because row/column subsampling were `1.0`. It must not be cited as a multi-seed variance reduction winner.
   - **3-Horizon Mean Calculation:** Computed as the unweighted mean of the per-horizon MAEs (`(+6h + +12h + +24h) / 3`), where each horizon has its own eligible sample count (`1,194`, `1,044`, `918`).
   - **HPO Budget:** 32 Optuna trials for Module A (4 families × 8 trials) + 30 Optuna trials for Module B (3 families × 10 trials) = **62 total trials** (32 completed without pruning).
   - **Production Status:** No experimental candidate is promoted to production; `satellite_cnn_best.pt`, `track_gru_best.pt`, and `track_hybrid_residual_best.pt` remain unchanged.
