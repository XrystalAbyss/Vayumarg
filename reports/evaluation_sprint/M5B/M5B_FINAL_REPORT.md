# VAYUMARG 4.0 — Phase M5B Final Report

**Status:** `M5B_EVALUATED_FOR_INDEPENDENT_REVIEW`  
**Date:** 2026-11-30  
**Branch:** `research/v4-scientific-baselines`  
**Execution Base HEAD:** `2a6c72ebfa596267ef2af3bff2f39d997cc68f75` (includes E3A acceptance on top of frozen M5A `588e1d5abd1193f70f346883bc1e455133762456` and frozen M4B `a7260f7c9efdb50efb08c841742c15a3cbd15898`)  
**Scope:** `UNSEEN_SATELLITE_MODULE_A_EVALUATION` (non-chronological; ARNAB is also unseen in Module B, while MORA, SAGAR, GAJA, and NISARGA appeared in Module B IBTrACS history).

---

## 1. Cohort & Protocol Integrity (Gates 0–4)

- **Test Cohort:** 50 unique INSAT-3DR L1C crops across 5 unseen Module A cyclones (`ARNAB` `2026299N16089`, `NISARGA` `2020153N13072`, `GAJA` `2018314N12093`, `MORA` `2017147N14087`, `SAGAR` `2018136N11054`; 10 crops each).
- **Label Completeness:** `50/50` valid `USA_WIND` (JTWC 1-min sustained wind, knots); `21` labels `>= 64 kt` (`16` excluding provisional `ARNAB`).
- **Source & Checkpoints:**
  - IBTrACS v04r01 (`data/raw/ibtracs_ni_v04r01.csv`, SHA-256 `6e0dd2dde1f22c4bf03995beb21944bf5976536c747b23ba85c6d300aeab69ff`)
  - M5A HDF5 (`data/processed/satellite/insat_l1c_crops_m5a.h5`, SHA-256 `d407c243e60230eb2179c705db65efc0db842759f429a682879bf6fcf4049295`, shape `[69, 201, 201, 6]`, TIR1 index `0`, WV index `2`)
  - All 6 M4B finalist checkpoints + `M3_A3_resnet18_ir1_wv_seed42` + all 42 `MODEL_REGISTRY.json` checkpoints verified unchanged.
- **Raw Ledger:** `350` prediction rows (`50` crops × `7` checkpoints), `0` inference failures (`prediction_failure_rate = 0.0`).

---

## 2. Ensemble & Baseline Results (Gate 5)

### A. All 5 Storms (50 Crops)

| Model | Storm-Equal MAE (kt) | Sample MAE (kt) | RMSE (kt) | Bias (kt) | Pearson r | >=64 kt MAE (n=21) | CPU Latency (ms/crop) |
|---|---|---|---|---|---|---|---|
| `ExpC_ResNet18_IR_WV_BoundedFullFT` (3-seed ens) | **16.1828** | 16.1828 | 21.2052 | -12.7984 | 0.6639 | 23.2822 | 66.36–67.69 |
| `ExpB_ResNet18_IR_WV_PartialFT_Bal` (3-seed ens) | **18.1254** | 18.1254 | 22.3728 | -10.0117 | 0.5937 | 24.8612 | 64.03–83.82 |
| `M3_A3_resnet18_ir1_wv_seed42` (zero-shot) | **20.7280** | 20.7280 | 25.6898 | -18.5957 | 0.5686 | 31.8569 | 68.51 |

### B. Final/Main-Track-Only 4 Storms (40 Crops, Excl. Provisional `ARNAB`)

| Model | Storm-Equal MAE (kt) | Sample MAE (kt) | RMSE (kt) | Bias (kt) | Pearson r | >=64 kt MAE (n=16) |
|---|---|---|---|---|---|---|
| `ExpC_ResNet18_IR_WV_BoundedFullFT` (3-seed ens) | **16.0983** | 16.0983 | 20.5977 | -12.0664 | 0.5522 | 25.2026 |
| `ExpB_ResNet18_IR_WV_PartialFT_Bal` (3-seed ens) | **18.8607** | 18.8607 | 23.0638 | -10.7676 | 0.4150 | 28.2755 |
| `M3_A3_resnet18_ir1_wv_seed42` (zero-shot) | **18.9961** | 18.9961 | 23.5206 | -16.5573 | 0.4707 | 30.5004 |

---

## 3. Per-Storm Metrics

| Storm | SID | Basin | Track Type | Range (kt) | ExpB MAE | ExpC MAE | Zero-Shot MAE | ExpB Bias | ExpC Bias | Zero-Shot Bias |
|---|---|---|---|---|---|---|---|---|---|---|
| `MORA` | `2017147N14087` | BB | `main` | 25–80 | 22.1676 | 20.5990 | 22.3729 | -20.8622 | -19.5614 | -19.7875 |
| `SAGAR` | `2018136N11054` | AS | `main` | 20–65 | 15.4194 | 13.6570 | 13.2488 | -10.2144 | -11.9875 | -12.4091 |
| `GAJA` | `2018314N12093` | BB | `main` | 30–80 | 13.4293 | 8.0854 | 13.8263 | +10.0415 | +4.0026 | -8.5238 |
| `NISARGA` | `2020153N13072` | AS | `main` | 20–85 | 24.4264 | 22.0516 | 26.5363 | -22.0354 | -20.7192 | -25.5087 |
| `ARNAB` | `2026299N16089` | BB | `PROVISIONAL` | 35–115 | 15.1842 | 16.5211 | 27.6557 | -6.9878 | -15.7263 | -26.7494 |

---

## 4. Paired Comparisons (Storm-Cluster Bootstrap, 2,000 Resamples, Seed 42)

*Convention: `A minus B` (negative = `A` has lower storm-equal MAE). Confidence intervals with `n=5` (or `n=4`) storms are exploratory only.*

| Comparison | Cohort | Observed Diff (kt) | 95% Bootstrap CI (kt) | P(A < B) |
|---|---|---|---|---|
| `ExpB - ZeroShot` | All 5 storms | -2.6026 | [-7.5650, +0.8010] | 0.8670 |
| `ExpB - ExpC` | All 5 storms | +1.9425 | [-0.0008, +3.9134] | 0.0260 |
| `ExpC - ZeroShot` | All 5 storms | -4.5452 | [-7.8983, -1.4432] | 0.9995 |
| `ExpB - ZeroShot` | Final 4 storms | -0.1354 | [-1.6338, +1.5287] | 0.6095 |
| `ExpB - ExpC` | Final 4 storms | +2.7624 | [+1.6655, +4.4485] | 0.0000 |
| `ExpC - ZeroShot` | Final 4 storms | -2.8978 | [-5.1128, -0.6828] | 0.9980 |

---

## 5. Scientific Verdict (Gate 7)

- **`NUMERICALLY_REPRODUCED`:** All 350 per-sample predictions, 3-seed ensemble means, per-storm MAEs, high-intensity (`>=64 kt`) metrics, provisional sensitivities, and 2,000-resample storm-cluster bootstrap intervals were independently reproduced from `M5B_PER_SAMPLE_PREDICTIONS.csv` by `REPRODUCE_M5B_METRICS.py`.
- **`SUPPORTED_EXPLORATORY`:**
  1. **Adaptation vs Zero-Shot:** `ExpC` improved over `M3_A3_resnet18_ir1_wv_seed42` on both the 5-storm cohort (`-4.55 kt`, 95% CI `[-7.90, -1.44]`) and the 4-storm final-track cohort (`-2.90 kt`, 95% CI `[-5.11, -0.68]`). By contrast, `ExpB` improved mainly on provisional `ARNAB` (`-12.47 kt`) and was essentially flat on the 4 final-track storms (`-0.14 kt`, 95% CI `[-1.63, +1.53]`).
  2. **ExpB vs ExpC:** `ExpC` outperformed `ExpB` on all 4 final-track storms (`ExpB - ExpC = +2.76 kt`, 95% CI `[+1.67, +4.45]`), whereas `ExpB` was slightly better on `ARNAB` (`-1.34 kt`).
  3. **High-Intensity Errors (`>=64 kt`):** Errors remain severe (`ExpC` 23.28 kt all / 25.20 kt final-only; `ExpB` 24.86 kt all / 28.28 kt final-only; `Zero-Shot` 31.86 kt all / 30.50 kt final-only) with systematic underprediction bias (`-16.2` to `-20.3 kt` for adapted models).
  4. **Robustness Without Provisional `ARNAB`:** `ExpC`'s advantage over both `Zero-Shot` and `ExpB` persists when excluding `ARNAB`, whereas `ExpB`'s apparent gain over `Zero-Shot` (`-2.60 kt`) collapses (`-0.14 kt`) without `ARNAB`.
- **`UNVERIFIED` / `NOT_ESTIMABLE`:** Operational real-time performance, chronological forward generalization, and statistical significance beyond `n=5` storm clusters remain unverified/not estimable from this cohort.
- **`REJECTED`:** Immediate promotion of `ExpB` or `ExpC` as an operational Module A intensity replacement is **rejected**; `>=64 kt` MAE (~23–28 kt) and negative bias (`-10` to `-13 kt` overall, `-16` to `-20 kt` at `>=64 kt`) are too large for user-facing operational reliance. Production defaults remain unchanged.

---

## 6. Regression Verification (Gate 8)

- Verified all **42** production checkpoints in `MODEL_REGISTRY.json` + `TRUSTED_CHECKSUMS` (`0` mismatches).
- Verified `0` changes in `src/` and `models/` since frozen M5A commit `588e1d5abd1193f70f346883bc1e455133762456`.
- Verified `FastAPI TestClient` `/v1/health`, `/v1/analysis` (`1-min`, `RETROSPECTIVE_HINDCAST`), and `/v1/forecast` (`hybrid_residual`, `imd_lgbm`).
- `pytest tests/unit/test_e2_1_acceptance.py tests/unit/test_e2_2_integrity.py -v` -> **8 passed** in `50.84s`.
