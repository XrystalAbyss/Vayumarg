# P1.5E-0 — High-Intensity Training Cohort Design and Preregistered Acquisition Discovery

Planning milestone. **No download, no training, no production change.**

## STATUS

- Branch `feat/v3-p15e-0-cohort-design` at `ca410e3`.
- Existing archive re-verified: **172 raw / 166 qualified**, 6 partial, 11 cyclones.
- Partition denominators reconciled: every table now states its denominator and the held-out tables count all 102 raw / 99 qualified rows.
- **112 granules preregistered** across 7 newly discovered independent cyclones.
- `ACQUISITION_REQUIRES_OWNER_APPROVAL` · `MODEL_TRAINING_NOT_AUTHORIZED` · partition remains `NOT_APPROVED_FOR_MODEL_TRAINING`.

## GATE 0 — LEDGER DENOMINATOR RECONCILIATION

**Defect found.** The P1.5C QA ledger carries no `daytime` or `label_offset_bin` fields, so the held-out label-offset and day/night tables summed to **42** — they counted only Tauktae, Gati and Dana (the newly acquired held-out granules) and **silently dropped Ockhi, Titli and Kyarr** (60 P1.5B rows). Confirmed against the ledgers.

| population | raw | qualified |
|---|---|---|
| combined | 172 | 166 |
| training | 42 | 40 |
| validation | 28 | 27 |
| held-out | 102 | 99 |

| partition | raw offset bins | qualified offset bins | raw day/night | qualified day/night |
|---|---|---|---|---|
| training | {'30-90min': 20, '0-30min': 12, '90-180min': 10} | {'30-90min': 19, '0-30min': 11, '90-180min': 10} | 22/20 | 21/19 |
| validation | {'0-30min': 10, '30-90min': 13, '90-180min': 5} | {'0-30min': 9, '30-90min': 13, '90-180min': 5} | 14/14 | 14/13 |
| held-out | {'90-180min': 14, '30-90min': 59, '0-30min': 29} | {'90-180min': 13, '30-90min': 59, '0-30min': 27} | 51/51 | 48/51 |

Every bin total now equals its denominator. Original observation records and historical role assignments are untouched; the missing fields are derived in a separate reconciliation file.

**Crop-centre precision vs independent registration.** A crop deliberately centred on an IMD track position proves only that the centroid lands where we aimed. It is *not* independent evidence of the satellite's absolute geolocation accuracy — that requires ground-control points or a crossed-with-an-independent-sensor check, and is not established here.

## PHASE 1 — INDEPENDENT STORM DISCOVERY (official IMD/RSMC archive)

Source: IMD/RSMC New Delhi - Best Tracks Data (1982-2025), sheets 2017-2025. Original IMD 3-minute values; no secondary peak estimates used.

| storm | year | basin | IMD peak (kt) | IMD category | fixes | lifecycle window |
|---|---|---|---|---|---|---|
| MEKUNU | 2018 | AS | 95 | Extremely Severe Cyclonic Storm | 42 | 2018-05-21 … 2018-05-27 |
| MAHA | 2019 | AS | 100 | Extremely Severe Cyclonic Storm | 69 | 2019-10-30 … 2019-11-07 |
| TEJ | 2023 | AS | 90 | Extremely Severe Cyclonic Storm | 4 | 2023-10-20 … 2023-10-23 |
| MOCHA | 2023 | BOB | 115 | Extremely Severe Cyclonic Storm | 7 | 2023-05-09 … 2023-05-15 |

Additional unused candidates identified for balance: MOCHA 2023 BOB 115 kt, MAHA 2019 AS 100 kt, MEKUNU 2018 AS 95 kt, TEJ 2023 AS 95 kt, VAYU 2019 AS 80 kt, LUBAN 2018 AS 75 kt, HIKKA 2019 AS 75 kt, BULBUL 2019 BOB 75 kt, YAAS 2021 BOB 75 kt, GAJA 2018 BOB 70 kt, MORA 2017 BOB 60 kt, NISARGA 2020 AS 60 kt, SHAHEEN 2021 AS 60 kt, SHAKHTI 2025 AS 60 kt.

Fani, Amphan, Biparjoy and Remal were excluded as already used in development diagnostics; Ockhi, Titli, Kyarr, Tauktae, Gati and Dana were not repurposed.

## PHASE 2 — MOSDAC CATALOG VERIFICATION (anonymous, no downloads)

| storm | window | catalog granules | pairable (≤180 min of a fix) | verdict |
|---|---|---|---|---|
| MEKUNU | 2018-05-21…2018-05-27 | 316 | n/a | available |
| MAHA | 2019-10-30…2019-11-07 | 1995 | n/a | available |
| TEJ | 2023-10-20…2023-10-23 | 643 | n/a | available |
| MOCHA | 2023-05-09…2023-05-15 | 1449 | n/a | available |
| VAYU | 2019-06-10…2019-06-17 | 1751 | n/a | available |
| LUBAN | ['2018-10-06T09:00:00Z', '2018-12-10T21:00:00Z'] | - | - | REJECTED: implausible lifecycle window (65 d) - parser bleed |
| HIKKA | 2019-09-22…2019-09-25 | 374 | n/a | available |
| BULBUL | 2019-11-05…2019-11-11 | 1483 | n/a | available |

Product `3RIMG_L1C_SGP` (INSAT-3DR, coverage from 2016-10-03). No pre-October-2016 acquisition is proposed; INSAT-3D is not mixed in.

## PHASE 3 — INTENSITY-BALANCED SELECTION

| storm | basin | selected | label range (kt) | offset bins | day/night |
|---|---|---|---|---|---|
| MEKUNU | AS | 16 | 25–95 | {'0-30min': 16} | 0/16 |
| MAHA | AS | 16 | 30–100 | {'0-30min': 16} | 0/16 |
| TEJ | AS | 16 | 25–90 | {'0-30min': 8, '90-180min': 1, '30-90min': 7} | 0/16 |
| MOCHA | BOB | 16 | 25–115 | {'0-30min': 12, '30-90min': 4} | 0/16 |
| VAYU | AS | 16 | 25–80 | {'0-30min': 16} | 0/16 |
| HIKKA | AS | 16 | 25–75 | {'0-30min': 12, '30-90min': 3, '90-180min': 1} | 0/16 |
| BULBUL | BOB | 16 | 20–75 | {'0-30min': 15, '30-90min': 1} | 0/16 |

Selection is by lifecycle slot (best-offset granule per slot) topped up by intensity coverage, with an explicit reason recorded per granule. A storm's peak is never applied to its images.

## PHASE 4 — PROPOSED PARTITION (planning only)

- Existing roles unchanged: {'training': ['HAMOON', 'MIDHILI', 'FENGAL'], 'validation': ['NIVAR', 'MANDOUS'], 'held_out': ['TAUKTAE', 'GATI', 'DANA', 'OCKHI', 'TITLI', 'KYARR'], 'development_only': ['FANI', 'AMPHAN', 'BIPARJOY', 'REMAL']}
- Proposed training additions: ['MAHA', 'MEKUNU', 'TEJ']
- Proposed validation additions: ['MOCHA', 'VAYU']
- Held-out unchanged: ['TAUKTAE', 'GATI', 'DANA', 'OCKHI', 'TITLI', 'KYARR']

  - MAHA: Arabian Sea, 100 kt peak, 16 pairable observations - adds AS + ESCS coverage
  - MEKUNU: Arabian Sea, 95 kt peak, 42-fix lifecycle - adds AS + ESCS coverage
  - TEJ: Arabian Sea, 90 kt peak, rapid intensification case - adds AS + ESCS coverage
  - MOCHA: Bay of Bengal, 115 kt peak - BOB high-intensity validation, keeps AS/BOB balanced
  - VAYU: Arabian Sea, 80 kt peak, moderate case - AS moderate representation

- With 6 training storms, leave-one-storm-out (LOSO) or grouped 3-fold CV becomes feasible; images within a storm must never be split across folds.
- Observations within one cyclone are strongly correlated (3-hourly fixes, overlapping 1000 km crops). The effective independent sample size is closer to the storm count than to the image count; report storm-clustered confidence intervals.
- Granules are selected per storm window; two storms could share a source scene only if their windows overlap. The proposed windows are disjoint in time, and each crop is derived from its own granule, so no cross-partition reuse of derived files arises.

## PHASE 5 — A0–A3 EXPERIMENT DESIGN (prepared, not executed)

| arm | channels |
|---|---|
| A0 | TIR1 |
| A1 | TIR1 + WV |
| A2 | TIR1 + TIR2 + WV |
| A3 | TIR1 + TIR2 + WV + MIR |

Controls: NASA CNN and TCIR baselines reproduced unchanged as reference points; matched parameter budgets across arms (or matched FLOPs), so a gain cannot be attributed to capacity; identical physical calibration (direct DN -> IMG_*_TEMP LUT) for every arm; WV kept at its native resolution; the resampled representation is never silently substituted; MIR arm is evaluated separately for day and night because of reflected-solar contamination.

Metrics: MAE (kt); RMSE (kt); bias (kt); error per IMD intensity tier; per-storm error; day vs night; Arabian Sea vs Bay of Bengal; label-offset sensitivity (0-30 / 30-90 / 90-180 min); storm-clustered bootstrap confidence intervals.

Risks: intensity-range extrapolation: the training cohort tops out at 100 kt, held-out reaches 130 kt; rare extreme-cyclone observations (15 Super-CS images) are too few for a stable tail estimate; correlated images inflate naive significance; clustered CIs are mandatory; label-offset uncertainty up to 180 min during rapid intensification.

No significance is promised in advance; the frozen NASA and production checkpoints stay frozen.

## PHASE 6 — TESTS AND ENVIRONMENT READINESS

- `pytest tests/unit/test_p15d_a_r_integrity.py test_imd_categories.py test_p15d_a_resume.py test_mosdac_security.py test_p15b_batch_recovery.py test_p15d_expansion.py test_p15c_insat_l1c_qual.py` → **88 passed**.
- `pytest tests/unit/test_p15e_0_reconcile.py` → **7 passed**.
- Wider suite baseline debt: **37 executed failures**, **15 collection errors** (10 torch, 3 fastapi, 1 starlette, 1 suite-order). None touch the downloader or P1.5D-A code. Classified as unresolved baseline debt, not fixed opportunistically.
- Smallest isolated environment for future ML work: a separate venv with numpy/pandas/h5py plus the ML framework, never installed into the production environment.

## PHASE 7 — ACQUISITION BUDGET

- Granules preregistered: **112**
- Estimated transfer: **5.5139 GiB** (5646.3 MB, catalog-mean basis)
- With 1.2× retry allowance: 6.6167 GiB
- Existing archive 7.3994 GiB → combined 12.9133 GiB
- Free space 138.6 GiB → 133.1 GiB after acquisition (reserve 40.0 GiB)

`ACQUISITION_REQUIRES_OWNER_APPROVAL` · `NOT_APPROVED_FOR_MODEL_TRAINING`

## REQUIRED HANDOFF

- **STATUS:** planning complete; discovery, catalog verification and preregistration done.
- **GIT HEAD / BRANCH:** `ca410e3` / `feat/v3-p15e-0-cohort-design`
- **EXISTING DATASET VERIFIED:** 172 raw / 166 qualified / 6 partial / 11 cyclones
- **COMBINED LABEL-OFFSET TABLE RECONCILED:** held-out 102 raw / 99 qualified, bins sum to denominators
- **COMBINED DAY/NIGHT TABLE RECONCILED:** 87/85 raw, 83/83 qualified
- **NEW CYCLONES INVESTIGATED:** MEKUNU, MAHA, TEJ, MOCHA (+ 10 pool storms)
- **NEW CYCLONES WITH VERIFIED MOSDAC AVAILABILITY:** 7 shortlisted
- **NEW 90+ KT TRAINING CANDIDATES:** MAHA (100 kt), MEKUNU (95 kt), TEJ (90 kt)
- **ARABIAN SEA TRAINING CANDIDATES:** MAHA, MEKUNU, TEJ, VAYU
- **PROPOSED GRANULE COUNT:** 112
- **ESTIMATED DOWNLOAD SIZE:** 5.5139 GiB
- **STORM-DISJOINT SPLIT PROPOSAL:** train + MAHA/MEKUNU/TEJ, validation + MOCHA/VAYU, held-out unchanged
- **LABEL TIMING LIMITATIONS:** nearest 3-hourly IMD fixes, 0-180 min offsets, none interpolated
- **A0–A3 EXPERIMENT DESIGN:** prepared, matched-capacity, clustered CIs, not executed
- **TEST RESULTS:** 88 + 7 passed; 37 failures + 15 collection errors as baseline debt
- **BASELINE TEST DEBT:** pre-existing, unrelated modules; not fixed here
- **FILES MODIFIED:** scripts/p15e_0_*.py, tests/unit/test_p15e_0_reconcile.py, reports/v3/p15e_0_*.json
- **LOCAL COMMIT:** `ca410e3` (at generation time)
- **OWNER APPROVAL REQUIRED:** yes — for the acquisition and for any partition change
- **NEXT ACTION:** on approval, acquire the 112 preregistered granules and re-qualify with the validated P1.5C pipeline; then rebalance the split and design the LOSO experiment

