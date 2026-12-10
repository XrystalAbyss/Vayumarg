# VAYUMARG 4.0 — Phase M5A Label-First Scientific Data Expansion Report

**Generated (UTC):** 2026-11-29  
**Final Status:** `M5A_LABEL_QUALIFIED_DATA_READY`

## 1. Gate 1 — M4C Scientific Erratum (`M4C_SCIENTIFIC_ERRATUM.md`)
- Preserved all M4C artifacts unchanged.
- Documented `21/21` valid predictions, `11/21` valid `USA_WIND` ground truth, `10` whitespace `USA_WIND` entries, `77/147` scorable model-comparison rows, `ExpB = 5.328 kt` / `ExpC = 5.503 kt` / `ZeroShot = 7.992 kt`, no statistical superiority, no `>= 64 kt` coverage, and previously exposed status.

## 2. Gate 2–5 — Label-First Storm Selection & Qualified Acquisition
- **Label Audit (`WIND_LABEL_AVAILABILITY.csv`, `STORM_SELECTION_MATRIX.csv`):** Audited IBTrACS v04r01 (`USA_WIND` 1-min and `NEWDELHI_WIND` 3-min kept separate; blanks/whitespace treated as missing).
- **7 Unseen-in-Module-A NIO Storms Selected (`LABEL_IMAGE_MATCHING.json`):**
  - `test` (`5` storms, `50` crops, `21 >= 64 kt`): `ARNAB` (`2026299N16089`, BB, 2026, `modB=False`), `NISARGA` (`2020153N13072`, AS, 2020), `GAJA` (`2018314N12093`, BB, 2018), `MORA` (`2017147N14087`, BB, 2017), `SAGAR` (`2018136N11054`, AS, 2018).
  - `val` (`2` storms, `19` crops, `10 >= 64 kt`): `VARDAH` (`2016341N08092`, BB, 2016), `TITLI` (`2018281N14088`, BB, 2018).
- **Qualified Acquisition (`MOSDAC_ACQUISITION_RESULTS.json`):** `70 / 70` verified `3RIMG_L1C_SGP` granules (`4.447 GiB`, `0` failures) via Range-resumable MOSDAC downloader.

## 3. Gate 6–8 — Scientific Corpus, Pre-Registration & Quality Acceptance
- **Usable Labelled Crops (`NEW_SATELLITE_CORPUS.json`, `INTENSITY_COVERAGE.json`):** **`69 / 69` (`100%` JTWC `USA_WIND` completeness)** across `7` storms (`1` excluded for `high_missingness_0.393`: `3RIMG_08OCT2018_0015_L1C_SGP_V01R00.h5`).
- **Intensity Coverage:** `31` high-intensity (`>= 64 kt`, incl. `3 >= 96 kt`), `28` tropical storm (`34–63 kt`), `10` depression (`< 34 kt`).
- **Evaluation Pre-Registration (`EVALUATION_PRE_REGISTRATION.json`):** Candidates were **not** evaluated on M5A in this phase (`candidates_evaluated_in_m5a = false`). Zero storm leakage against D0 (`17` storms) and M4A (`8` storms).
- **Stability (`DATA_QUALITY_ACCEPTANCE.json`):** Production checkpoints unchanged; `17/17` downloader, date-util, and runtime regression tests passed.
