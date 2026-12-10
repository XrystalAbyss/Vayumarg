# VAYUMARG 4.0 — M4C Scientific Erratum

**Generated (UTC):** 2026-11-29  
**Reference Frozen M4C Commit:** `8c561609e7f883553a55e6ce706e1e19e336ad83`  
**Status:** All M4C artifacts in `reports/evaluation_sprint/M4C/` are preserved unchanged.

## 1. Accounting & Denominator Clarification
- **Images & Predictions:** `21 / 21` holdout INSAT crops (`7` each for `MICHAUNG`, `SHAKHTI`, `MONTHA`) produced valid model predictions (`0` inference failures).
- **Ground-Truth Completeness:** Only `11 / 21` crops had valid `USA_WIND` (JTWC 1-minute) ground truth in `ibtracs_ni_v04r01.csv` (`MICHAUNG`: `7/7`, `SHAKHTI`: `3/7`, `MONTHA`: `1/7`).
- **Why 10 Crops Lacked `USA_WIND`:** In IBTrACS v04r01, `10` matched synoptic rows (`SHAKHTI`: `4`, `MONTHA`: `6`) contained whitespace-only `" "` entries in the `USA_WIND` column. Following strict provenance rules, blank/whitespace strings were treated as missing (`MISSING_GROUND_TRUTH`) and never filled via interpolation or `NEWDELHI_WIND` substitution.
- **Scorable Prediction Rows:** `77 / 147` rows in `HOLDOUT_PER_SAMPLE_PREDICTIONS.csv` (`11` GT crops $\times$ `7` model checkpoints: `3` ExpB + `3` ExpC + `1` M3-A3 zero-shot) were scorable. These `77` rows represent **model-output comparisons across checkpoints**, NOT `77` independent cyclone observations.

## 2. Reported M4C Holdout Metrics (Previously Exposed Cohort)
- **`ExpB_ResNet18_IR_WV_PartialFT_Bal` (3-seed ens):** Storm-equal MAE **`5.328 kt`** (`6.021 kt` sample MAE)
- **`ExpC_ResNet18_IR_WV_BoundedFullFT` (3-seed ens):** Storm-equal MAE **`5.503 kt`** (`5.352 kt` sample MAE)
- **`M3_A3_resnet18_ir1_wv_seed42` (Zero-Shot):** Storm-equal MAE **`7.992 kt`** (`6.766 kt` sample MAE)

## 3. Explicit Scientific Limitations
1. **No Demonstrated Statistical Superiority:** With `n = 3` storms (`n = 11` GT crops, exploratory 95% CI `[-6.231, 0.829] kt` for `ExpB - ZeroShot`), results do not establish statistical significance.
2. **No High-Intensity Test Coverage:** `0 / 11` scorable holdout crops had `USA_WIND >= 64 kt` (`NOT_ESTIMABLE`).
3. **No Operational Certification:** Results are retrospective hindcast comparisons on an unseen-satellite (Module A) cohort; all 3 storms appeared in Module B IBTrACS sequences.
4. **Previously Exposed Cohort:** M4C results are now exposed and must never be reused as a fresh untouched test set.
