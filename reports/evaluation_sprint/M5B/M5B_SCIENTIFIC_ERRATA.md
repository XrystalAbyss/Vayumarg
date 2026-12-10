# VAYUMARG 4.0 — Phase M5B Scientific Errata & Provenance Record

**Date:** 2026-11-30  
**Purpose:** Versioned scientific errata for Phase M5B without altering any frozen M5A/M5B evaluation artifacts or prediction ledgers.

## 1. Commit Provenance Sequence

The M5A → E3A → M5B commits on `research/v4-scientific-baselines` form a valid linear commit sequence (not a broken provenance chain):
- **M5A frozen dataset & pre-registration:** `588e1d5abd1193f70f346883bc1e455133762456`
- **E3A application acceptance (M5B execution base):** `2a6c72ebfa596267ef2af3bff2f39d997cc68f75`
- **M5B frozen-candidate 5-storm evaluation results:** `da55360c435c056971320844ca5f40c351e00e2e`

## 2. Scientific Errata & Clarifications

1. **Bias Direction Across Individual Storms:** Overall bias across the 50-crop M5B cohort is negative (`-10.01 kt` for ExpB, `-12.80 kt` for ExpC, `-18.60 kt` for Zero-Shot), reflecting systematic underprediction overall—**not** uniform underprediction on every individual storm. Specifically, **GAJA** (`2018314N12093`) exhibited **positive bias** for both adapted ensembles (`+10.04 kt` for ExpB, `+4.00 kt` for ExpC; `-8.52 kt` for Zero-Shot).
2. **Bootstrap Interpretation:** Storm-cluster bootstrap frequencies (`P(A < B)` across `2,000` resamples) are empirical resampling proportions, **not** Bayesian posterior probabilities.
3. **Sample Size & Statistical Generality:** With `n = 5` independent storm clusters (`n = 4` excluding provisional `ARNAB`), bootstrap confidence intervals are strictly exploratory and do not establish statistical generality across future cyclones.
4. **Prediction Range vs. Observed Range:** Across the 50 M5B test crops, observed `USA_WIND` spans `20.0–115.0 kt` (`35.0–115.0 kt` on `ARNAB`), while `ExpC` 3-seed ensemble predictions span `22.71–115.57 kt` (raw single-seed `ExpC` predictions span `22.53–124.56 kt`; raw 350-row predictions across all models span `21.63–136.21 kt`). Predictions are therefore **not** strictly bounded inside the `35–115 kt` range (or any externally cited `14.4–153.1 kt` range).
5. **Reconciliation of `>=96 kt` Sample Counts:** M5A `INTENSITY_COVERAGE.json` reported `3` crops `>= 96 kt` across the full `69`-crop M5A corpus (val + test, which includes `TITLI` in `val`). Within the `50`-crop M5B **test** split, there are **`2` crops `>= 96 kt`** (both in `ARNAB`).
6. **Basin Attribution Correction:** In all M5B/E3B discussions, **MORA** (`2017147N14087`) is in the **Bay of Bengal (`BB`)**, and **NISARGA** (`2020153N13072`) is in the **Arabian Sea (`AS`)**.
