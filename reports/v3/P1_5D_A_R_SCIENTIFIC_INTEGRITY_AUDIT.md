# P1.5D-A-R — Scientific Integrity Audit (superseding)

Supersedes the intensity-tier table and test-suite wording in `P1_5D_A_EIGHT_STORM_ACQUISITION_REPORT.md`. No raw granule, acquired metadata or best-track record was altered; corrections are confined to derived categorisation and reporting.

## STATUS

- SHA-256 ledger: **VALID** — 172/172 digests are 64 hexadecimal characters and match the immutable bytes on disk.
- IMD intensity classification: **CORRECTED** to the official RSMC New Delhi scale.
- Acceptance: **recommended**, subject to the unresolved baseline test failures being tracked separately (they do not touch this milestone's code).

## GIT HEAD AND BRANCH

- HEAD `0c11d8d` on `feat/v3-p15d-a-insat-acquisition`; `1d7ddba` confirmed as an ancestor.

## GATE 1 — SHA-256 LEDGER AUDIT

- Recomputed from disk: **172/172** granules match their stored digest; **0** problems.
- P1.5D-A: 112/112. P1.5B: 60/60.
- Malformed digests in the JSON ledgers: **0**. Malformed digests in the Markdown report: **0** (of 112 inline digests).

### The six flagged hashes

All six are **correct** in every persisted artefact. The non-hexadecimal characters exist only in the pasted ChatGPT transcript, i.e. in the message transport, not in the repository.

| file | stored SHA-256 (valid 64-hex) | bytes |
|---|---|---|
| 3RIMG_23NOV2020_0215_L1C_SGP_V01R00.h5 | `129d1e1c4e77f8f14f7c8715c83543e337a29e73d49b518b31dd92f6365c2aef` | None |
| 3RIMG_23OCT2023_1707_L1C_SGP_V01R00.h5 | `af5bd0939f626bc0d52466d58ff52f2766a1799e44963419f5baaf2f5d4fdedf` | None |
| 3RIMG_08DEC2022_0054_L1C_SGP_V01R00.h5 | `00ccfb0b2221b8b2275f5779cd41ff8e2ea4be4a281638b1872f8519aa12534a` | None |
| 3RIMG_17NOV2023_0015_L1C_SGP_V01R00.h5 | `5ae95765ba402eaaa2486078f86d06894e3691bb3d2a1ba56a3cbcc75fde8143` | None |
| 3RIMG_17NOV2023_0545_L1C_SGP_V01R00.h5 | `58a954739fd70f074bf210dbf16a11223a246ae752eb3887fd4142e416629f1c` | None |
| 3RIMG_19MAY2021_0845_L1C_SGP_V01R00.h5 | `b9f709b7a371b3259cd335c16044e785e831ccf66947e821b211de8d5c4d1655` | None |

### Identifier matching vs cryptographic matching

- Provider identifier matching: 0 mismatches across 112 granules — the catalog `gId` resolves to the expected filename.
- Cryptographic matching: the check above, recomputed from bytes. A matching `gId` is **not** evidence of byte-level authenticity; the SHA-256 comparison is.
- No provider checksum is published for this product, so no provider digest comparison is possible; the local digest is the canonical record.

## GATE 2 — IMD INTENSITY CLASSIFICATION CORRECTED

The earlier tier table used a non-IMD convention (34-47 kt as 'deep depression', 48-63 kt as 'cyclonic storm', 89-119 kt as 'very severe'). Corrected to the official RSMC New Delhi 3-minute scale:

| wind (kt) | category | grade |
|---|---|---|
| < 17 | Low Pressure Area | LPA |
| 17 - 27 | Depression | D |
| 28 - 33 | Deep Depression | DD |
| 34 - 47 | Cyclonic Storm | CS |
| 48 - 63 | Severe Cyclonic Storm | SCS |
| 64 - 89 | Very Severe Cyclonic Storm | VSCS |
| 90 - 119 | Extremely Severe Cyclonic Storm | ESCS |
| >= 120 | Super Cyclonic Storm | SUCS |

Upper bounds are inclusive; 22 boundary tests pin 17/27/28/33/34/47/48/63/64/89/90/119/120 kt.

**Corrected assertion:** the proposed training cohort *does* reach Severe Cyclonic Storm intensity (3 observations >= 48 kt, 1 >= 64 kt; Hamoon peaks at 65 kt, a Very Severe Cyclonic Storm). The real deficiency is the absence of any **Extremely Severe Cyclonic Storm (90 kt+) example** in training.

## GATE 3 — RAW vs QUALIFIED POPULATIONS

| population | count |
|---|---|
| Raw observations (60 P1.5B + 112 P1.5D-A) | 172 |
| Scientifically qualified four-channel | 166 |
| Partial / invalid four-channel | 6 |
| Independent cyclones | 11 |

These two populations are never merged in the readiness summary below.

### IMD category distribution (corrected)

| category | all 172 raw |
|---|---|
| Depression | 40 |
| Cyclonic Storm | 37 |
| Deep Depression | 35 |
| Very Severe Cyclonic Storm | 25 |
| Severe Cyclonic Storm | 18 |
| Super Cyclonic Storm | 15 |
| Extremely Severe Cyclonic Storm | 2 |

### The six partial crops (retained with reasons)

| source | identifier | reasons |
|---|---|---|
| P1.5B | 3RIMG_08OCT2018_0015_L1C_SGP_V01R00.h5 | PARTIAL_CHANNEL |
| P1.5B | 3RIMG_08OCT2018_0319_L1C_SGP_V01R00.h5 | PARTIAL_CHANNEL |
| P1.5D-A | 3RIMG_15MAY2021_0845_L1C_SGP_V01R00.h5 | PARTIAL_CHANNEL |
| P1.5D-A | 3RIMG_25NOV2020_1732_L1C_SGP_V01R00.h5 | PARTIAL_CHANNEL |
| P1.5D-A | 3RIMG_23OCT2023_1132_L1C_SGP_V01R00.h5 | PARTIAL_CHANNEL |
| P1.5D-A | 3RIMG_23OCT2023_1707_L1C_SGP_V01R00.h5 | PARTIAL_CHANNEL |

## GATE 4 — STORM-DISJOINT PARTITION ASSESSMENT

Historical roles are unchanged; the partition remains `NOT_APPROVED_FOR_MODEL_TRAINING`.

| partition | storms | raw obs | qualified | wind min | wind max | median | >=48 kt | >=64 kt | >=90 kt | >=120 kt |
|---|---|---|---|---|---|---|---|---|---|---|
| training | 3 | 42 | 40 | 20.0 | 65.0 | 30.0 | 3 | 1 | 0 | 0 |
| validation | 2 | 28 | 27 | 20.0 | 65.0 | 35.0 | 7 | 2 | 0 | 0 |
| held-out | 6 | 102 | 99 | 20.0 | 130.0 | 45.0 | 50 | 39 | 17 | 15 |

| partition | storms by peak category | label-offset bins | day/night | basins |
|---|---|---|---|---|
| training | {'Very Severe Cyclonic Storm': 1, 'Severe Cyclonic Storm': 1, 'Cyclonic Storm': 1} | {'30-90min': 20, '0-30min': 12, '90-180min': 10} | 22/20 | {'BOB': 42} |
| validation | {'Very Severe Cyclonic Storm': 1, 'Severe Cyclonic Storm': 1} | {'0-30min': 10, '30-90min': 13, '90-180min': 5} | 14/14 | {'BOB': 28} |
| held-out | {'Extremely Severe Cyclonic Storm': 1, 'Very Severe Cyclonic Storm': 3, 'Severe Cyclonic Storm': 1, 'Super Cyclonic Storm': 1} | {'0-30min': 14, '30-90min': 21, '90-180min': 7} | 20/22 | {'AS': 48, 'BOB': 54} |

### Resolving the 120 kt vs 100 kt inconsistency

- Per-image labels in the held-out group reach **130 kt** with **15 observations at Super Cyclonic Storm intensity**, all from Kyarr.
- The earlier 'held-out reaches only 100 kt' sentence was computed from a storm-peak list drawn only from the P1.5D selection ledger, which contains just the eight new storms and therefore omits Kyarr (130 kt), Ockhi (85 kt) and Titli (80 kt). Both statements traced to their source; the peak list was the defect.
- Storm peaks are not per-image intensities: a storm's peak is a property of the storm, while the per-image range reflects which acquisitions were selected.

## GATE 5 — LABEL PROVENANCE AND TIMING

- 112/112 labels are **nearest original IMD best-track fixes**: intensity method `direct` for all, position method `direct` for all, 0 interpolated, 0 exact-time.
- Offset bins recomputed from the ledger: {'0-30min': 36, '30-90min': 54, '90-180min': 22}.
- Position and intensity offsets are now stored as **separate fields** (`position_offset_seconds`, `intensity_offset_seconds`, `position_match_method`, `intensity_match_method`) plus an `imd_record_key` identifying the source record.
- Wind averaging period is preserved per record (3-minute sustained); IMD 3-minute winds and USA/JTWC 1-minute winds remain separate fields, the latter marked `not_used_as_label`.
- Position interpolation is never used as a wind value: the matcher returns `wind_kt=None` on the interpolation branch.

## GATE 6 — TEST-SUITE RECONCILIATION

| suite | command | result |
|---|---|---|
| milestone | `pytest tests/unit/test_p15d_a_r_integrity.py test_imd_categories.py test_p15d_a_resume.py test_mosdac_security.py test_p15b_batch_recovery.py test_p15d_expansion.py test_p15c_insat_l1c_qual.py` | **88 passed** |
| wider | `pytest tests/unit -q --continue-on-collection-errors --tb=no` | 217 passed, 16 skipped, **37 failed**, **15 collection errors** |

The differing counts in earlier summaries are reconciled as follows:
- '50 targeted tests' — the pre-P1.5D-A-R milestone suites only.
- '14 collection errors' — an undercount from a partial grep; the full run reports **15**.
- '37 executed failures' — real, in earlier-milestone suites (p12e, p13a, p13c, p15a, f2_3r, f2_4). None reference the downloader or P1.5D-A code, and the count is identical before and after this milestone's changes.
- 'no executed test failures' — **incorrect**; that wording has been removed from the report.

Collection-error root causes: 10 x `torch`, 3 x `fastapi`, 1 x `starlette`, plus 1 module that collects cleanly in isolation (a suite-order interaction). No ML framework was installed to force a green result.

## REMAINING SCIENTIFIC BLOCKERS

1. Training and validation cohorts are **100% Bay of Bengal** — no Arabian Sea representation.
2. Training has **zero Extremely Severe Cyclonic Storm (90 kt+) observations**; evaluation is extrapolation in intensity.
3. Only 3 training storms (40 qualified observations) — too few for a defensible split.
4. 37 wider-suite failures remain as unresolved baseline debt (unrelated to this milestone).

## RECOMMENDED NEXT ACQUISITION / EXPERIMENT

- Rebalance the split with owner approval: move at least one Arabian Sea storm and one 90+ kt storm into training, or acquire additional independent NIO cyclones covering AS/BOB x 45-130 kt.
- Priority candidates already acquired but currently held out: Kyarr (130 kt, BOB), Tauktae (100 kt, AS), Ockhi (85 kt, AS), Titli (80 kt, BOB).
- If new acquisition is preferred, target pre-2017 and 2025 NIO seasons for additional independent high-intensity cases rather than more granules of the same three storms.
- Next experiment, once rebalanced: a storm-disjoint baseline trained only on the corrected training cohort, evaluated on the held-out group, with the label-offset bins reported as a sensitivity axis.

## EVIDENCE FILES

- `reports/v3/p15d_a_r_hash_audit.json` — recomputed digests and comparison
- `reports/v3/p15d_a_r_audit_evidence.json` — this audit's machine-readable evidence
- `reports/v3/p15d_a_combined_inventory.json` — corrected categories and partition table

