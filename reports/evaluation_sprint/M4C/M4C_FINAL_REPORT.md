# VAYUMARG 4.0 — Phase M4C One-Time Independent Satellite Holdout Evaluation

**Generated (UTC):** 2026-11-29  
**Final Verdict:** `M4C_HOLDOUT_EVALUATED_FOR_INDEPENDENT_REVIEW`

## 1. Gate 0 & Gate 1 — Preflight & Frozen Protocol
- **Holdout Unsealed Once:** Verified `HOLDOUT_LOCK.json` (`holdout_evaluated=false` before Gate 2), 6 finalist + M3 parent checkpoint SHA-256s, and `insat_l1c_crops_m4a_v2.h5` SHA-256 (`PRE_EVALUATION_LOCK_VERIFICATION.json`, `FROZEN_EVALUATION_PROTOCOL.json`).
- **Scope:** `UNSEEN_SATELLITE_MODULE_A_HOLDOUT` (`21` crops across `3` storms: `MICHAUNG` `2023334N08088`, `SHAKHTI` `2025275N22068`, `MONTHA` `2025298N11089`, `7` crops each). Not an unseen end-to-end cyclone holdout (all 3 storms appear in Module B IMD corpus).

## 2. Gate 2 & Gate 3 — Holdout Results (`HOLDOUT_METRICS.json`, `HOLDOUT_STORMWISE_RESULTS.json`)
- **Denominator & Failures:** `21` eligible crops; `0` prediction failures; **`11`** crops with `USA_WIND` (JTWC 1-min) ground truth (`MICHAUNG`: `7`, `SHAKHTI`: `3`, `MONTHA`: `1`) and **`10`** with `MISSING_GROUND_TRUTH` (`SHAKHTI`: `4`, `MONTHA`: `6`; no convention mixing). High-intensity (`>= 64 kt`) count = `0` → **`NOT_ESTIMABLE`**.
- **Primary, Secondary & Baseline Results (Arithmetic 3-Seed Ensemble in knots):**
  - **`ExpB_ResNet18_IR_WV_PartialFT_Bal` (3-seed ens):** Storm-equal MAE **`5.328 kt`** | Sample MAE `6.021 kt` | RMSE `6.935 kt` | Bias `+4.708 kt` | $r = 0.8813$
    - Per-seed storm-equal MAE: `seed42 = 4.702 kt`, `seed123 = 6.210 kt`, `seed777 = 6.489 kt`
  - **`ExpC_ResNet18_IR_WV_BoundedFullFT` (3-seed ens):** Storm-equal MAE **`5.503 kt`** | Sample MAE **`5.352 kt`** | RMSE `6.046 kt` | Bias `+1.531 kt` | $r = 0.8405$
    - Per-seed storm-equal MAE: `seed42 = 5.440 kt`, `seed123 = 5.439 kt`, `seed777 = 6.137 kt`
  - **`M3_A3_resnet18_ir1_wv_seed42` (Zero-Shot Baseline):** Storm-equal MAE `7.992 kt` | Sample MAE `6.766 kt` | RMSE `7.854 kt` | Bias `-1.430 kt` | $r = 0.6976$
- **Per-Storm Storm-Equal / Sample MAE (`ExpB` / `ExpC` / `ZeroShot`):**
  - `MICHAUNG` (`2023334N08088`, `n=7`): `6.863` / `6.061` / `6.035 kt`
  - `SHAKHTI` (`2025275N22068`, `n=3`): `4.531` / `3.002` / `7.119 kt`
  - `MONTHA` (`2025298N11089`, `n=1`): `4.590` / `7.446` / `10.821 kt`
- **Paired Differences (`PAIRED_HOLDOUT_COMPARISONS.json`, `ExpB - Comparison`):**
  - `ExpB - ZeroShot`: `-2.663 kt` storm-equal (`-0.745 kt` sample), exploratory 95% CI `[-6.231, 0.829] kt` (`EXPLORATORY_N3_STORMS`).
  - `ExpB - ExpC`: `-0.175 kt` storm-equal (`+0.668 kt` sample), exploratory 95% CI `[-2.856, 1.530] kt`.

## 3. Gate 4 & Gate 5 — Reproducibility & Smoke Tests
- **Model-Free Reproduction (`REPRODUCE_HOLDOUT_METRICS.py`):** Recomputed all metrics from `HOLDOUT_PER_SAMPLE_PREDICTIONS.csv` (`147` rows) without loading models.
- **Application Smoke (`APPLICATION_SMOKE_RESULTS.json`):** `/v1/analysis` `ISSUANCE_AWARE_ANALYSIS` verified (`2058` → `200` `RETROSPECTIVE_HINDCAST`, `ci=null`; `2358` → `422` `FUTURE_FRAME_REJECTED`); all `42` registered checkpoints in `MODEL_REGISTRY.json` verified unchanged.
