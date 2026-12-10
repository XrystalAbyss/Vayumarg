# VAYUMARG 3.0 — P1.5D
## Independent Cyclone Expansion, Label Fidelity & INSAT Research Cohort Design

**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg_p13e`
**Branch:** `feat/v3-p15d-insat-expansion` (from `7485dbb`)
**Status:** discovery and pre-registration complete. **No download authorised.**

---

## Gate 0 — P1.5C preservation verified

| Check | Result |
|---|---|
| Raw granules present | **60 / 60** |
| SHA-256 recomputed vs frozen ledger | **0 mismatches** |
| Qualified crops traceable to source SHA-256 | **58 / 58** |
| Rejected observations retain explicit reasons | **2** — both `PARTIAL_CHANNEL` |
| Calibration convention preserved | Uniform: `direct DN indexing of IMG_*_TEMP LUT` |
| IMD 3-minute vs USA/JTWC 1-minute winds | Stored in **separate fields**, never merged |
| Package imports | `vayumarg` → `…\Vayumarg_p13e\src` (worktree) |
| Production checkpoints | **No model/checkpoint file changed** |
| Source data rewriting | None |

---

## Phase 1 — Label timing quality (existing 60 P1.5C records)

Every label was re-binned by its true offset from the matched IMD synoptic fix. **No nearest-fix value is presented as an exact-time observation.**

| Offset bin | Count |
|---|---|
| exact (0 min) | **0** |
| 0–30 min | 15 |
| 30–90 min | 38 |
| 90–180 min | 7 |
| > 180 min | 0 |

Offset statistics: min 6.7 min, median 62.6 min, max 165.0 min, mean 61.0 min.
Per storm: OCKHI 8/10/2 · TITLI 3/13/4 · KYARR 4/15/1 (0–30 / 30–90 / 90–180).

**Interpretation.** The IMD/RSMC series is 3-hourly, so the achievable offset is bounded by 1.5 h and **no label is exact-time**. Every P1.5C label is a *nearby original observed fix* — none is interpolated, and none carries a converted or invented value. Because the offset can reach ~2.75 h, **rapid intensification between fixes is not captured**; intensity labels should be treated as ±1.5 h samples, not instantaneous truths. No interpolated value is treated as an independent observation and no future intensity is used as a model input.

---

## Phase 2 — Storm selection (8 independent NIO cyclones)

All eight candidates were confirmed present in the official IMD/RSMC best-track archive; all eight have usable catalog coverage.

| Storm | Year | Basin | Peak (IMD 3-min) | Min P | Records | 24 h change | Grades |
|---|---|---|---|---|---|---|---|
| TAUKTAE | 2021 | Arabian Sea | 100 kt | 950 hPa | 41 | +35 kt | D→ESCS |
| GATI | 2020 | Arabian Sea | 75 kt | 976 hPa | 17 | **+50 kt / 18 h** | D→VSCS |
| NIVAR | 2020 | Bay of Bengal | 65 kt | 982 hPa | 29 | +20 kt | D→VSCS |
| MANDOUS | 2022 | Bay of Bengal | 50 kt | 990 hPa | 28 | +20 kt | D→SCS |
| HAMOON | 2023 | Bay of Bengal | 65 kt | 984 hPa | 30 | +35 kt | D→VSCS |
| MIDHILI | 2023 | Bay of Bengal | 50 kt | 996 hPa | 17 | +20 kt | D→SCS |
| DANA | 2024 | Bay of Bengal | 60 kt | 986 hPa | 28 | +15 kt | D→SCS |
| FENGAL | 2024 | Bay of Bengal | 45 kt | 996 hPa | 41 | +15 kt | D→DD |

Diversity achieved: **2 Arabian Sea / 6 Bay of Bengal**; peak intensities **45–100 kt** (weak through extremely severe); years **2020–2024**; three distinct rapid-intensification cases (Gati, Tauktae, Hamoon); near-land and open-ocean lifecycles; day/night coverage balanced (below).

---

## Phase 3 — Label-first granule selection

For each storm the IMD track was paired with official MOSDAC `3RIMG_L1C_SGP` catalog metadata; **14 acquisitions per storm** were selected deterministically across the lifecycle (112 total).

Catalog availability per storm (real, queried):

| Storm | Catalog granules in window | Label-pairable | Selected |
|---|---|---|---|
| TAUKTAE | 1064 | 990 | 14 |
| GATI | 863 | — | 14 |
| NIVAR | 993 | — | 14 |
| MANDOUS | 967 | — | 14 |
| HAMOON | 947 | — | 14 |
| MIDHILI | 238 | — | 14 |
| DANA | 231 | — | 14 |
| FENGAL | 413 | — | 14 |

Independent spot-check: **6 randomly chosen candidate granules were re-queried against the live MOSDAC catalog and all 6 matched exactly** on gId and identifier.

Candidate label-offset distribution: **0 exact**, 36 in 0–30 min, 54 in 30–90 min, 22 in 90–180 min; median 45 min, max 178 min.
Day/night (local solar time): **58 day / 54 night**.

---

## Phase 4 — Partition design (storm-disjoint)

Partition unit is the **storm, never the granule**. No storm appears in more than one role; `storm_disjointness_conflicts` is empty.

| Role | Storms |
|---|---|
| `candidate_test` (held out) | TAUKTAE, GATI, DANA, OCKHI, TITLI, KYARR |
| `candidate_val` | NIVAR, MANDOUS |
| `candidate_train` | HAMOON, MIDHILI, FENGAL |
| `development_only` | FANI, AMPHAN, BIPARJOY, REMAL |

- OCKHI / TITLI / KYARR retain their **pre-registered** `candidate_test` role (confirmed against `P1_5B_INSAT_DATA_EXPANSION_REPORT.md`, which already listed TAUKTAE, GATI and DANA in that role).
- NIVAR and MANDOUS carry **no** pre-registered role, so proposing them as `candidate_val` disturbs nothing already fixed.
- FANI / AMPHAN / BIPARJOY / REMAL remain development diagnostics.
- **This partition is a proposal and requires owner approval.**
- Honest caveat: the P1.5B storms have informed data-pipeline QA and are therefore not wholly untouched external cases. Genuinely unexamined storms are reserved for final confirmation.
- With 11 total cyclones the independent sample remains small; a path toward **≥ 20 independent storms** is required before any strong generalisation claim.

---

## Phase 5 — Pre-registered acquisition manifest

`reports/v3/p15d_candidate_granule_manifest.json` — versioned, machine-readable, one record per candidate with: product dataset id, granule identity, acquisition UTC, storm name, IMD track source, nearest valid-time reference, temporal offset, offset bin, label class, expected IMD 3-minute wind and grade, storm position, local solar time, selection reason and availability status.

- Product family: **`3RIMG_L1C_SGP`** (unchanged).
- **No network download is authorised by this milestone.** This document stops at the approval gate.

### Storage / transfer budget

| Item | Value |
|---|---|
| Selected granules | **112** |
| Estimated transfer | **6.817 GiB** |
| Estimated on-disk (new) | **6.817 GiB** |
| Existing P1.5C on-disk | 3.125 GiB |
| Combined on-disk | **9.942 GiB** |
| Free space now | **147.2 GiB** |

Budget basis: catalog-reported mean granule size per storm × selected count. MIDHILI, DANA and FENGAL are larger per granule (~86 MB) than TAUKTAE/GATI (~41–52 MB); the per-storm breakdown is in `reports/v3/p15d_storage_transfer_budget.json`.

---

## Phase 6 — Four-channel standard preserved for future downloads

The validated P1.5C pipeline (`src/vayumarg/satellite/insat_l1c.py`) will be reused unchanged:

- Required channels **TIR-1, TIR-2, water vapour, MIR**.
- **Direct DN→LUT calibration**, with source DN, calibrated brightness temperature, invalid masks, physical geolocation, native channel resolution, acquisition timestamp, original SHA-256 and crop provenance all retained.
- **No inverse-LUT convention** will be introduced without physical evidence.
- **No arbitrary daytime-MIR correction.** Solar geometry (`Sun_Elevation`) and time-of-day are preserved so a controlled day/night analysis can be designed (P1.5C measured a **+7.6 K** daytime MIR offset vs **−0.2 K** at night).
- Frozen P1.5C data will not be reprocessed.

---

## Phase 7 — Controlled acceptance plan (post-download, if approved)

Predefined checks: source SHA-256 · HDF5 integrity · channel completeness · calibration plausibility · geolocation validity · cyclone-centre coverage · four-channel crop completeness · IMD label provenance · label-time offset bin · day/night classification · independent-storm identity · partition integrity.

Predefined rejection reasons: `HASH_MISMATCH`, `HDF5_UNREADABLE`, `PARTIAL_CHANNEL`, `INVALID_CALIBRATION`, `INVALID_GEOLOCATION`, `INSUFFICIENT_CROP_COVERAGE`, `LABEL_OFFSET_GT_180MIN`, `DAYTIME_MIR_UNFLAGGED`, `STORM_IDENTITY_CONFLICT`, `PARTITION_LEAKAGE`.

**No successful observation will be asserted before the data is downloaded and measured.**

---

## Phase 8 — Tests

- `tests/unit/test_p15d_expansion.py` — **15 tests pass**.
- Prior P1.5B/P1.5C suites — **51 tests pass**.
- Tests are focused and deterministic (small fixtures), not repeated full-archive processing.
- Two real defects were found and fixed by the P1.5C suite and remain guarded: attribute-vs-dataset validation in `open_granule`, and LUT-less VIS/SWIR handling in `channel_mask`.

---

## Required final report

| Field | Value |
|---|---|
| **STATUS** | Discovery + pre-registration complete; **stopped at the owner approval gate** |
| **P1.5C ARCHIVE VERIFIED** | 60/60 raw granules, 0 SHA mismatches; 58/58 crops traceable; 2 rejections retain reasons; calibration and agency-wind separation preserved; no checkpoint change |
| **LABEL TIMING QA** | **0 exact-time labels**; 15 (0–30 min), 38 (30–90 min), 7 (90–180 min); median 62.6 min, max 165.0 min; no interpolation, no converted winds |
| **STORMS INVESTIGATED** | 8 (Tauktae, Gati, Nivar, Mandous, Hamoon, Midhili, Dana, Fengal) — all confirmed in the IMD/RSMC archive |
| **STORMS SELECTED** | 8 (2 Arabian Sea, 6 Bay of Bengal; peaks 45–100 kt; 2020–2024) |
| **CONFIRMED GRANULE AVAILABILITY** | 112 candidate granules confirmed in the official MOSDAC catalog; 6/6 random spot-checks matched exactly on gId + identifier |
| **SELECTED ACQUISITION TIMES** | 14 per storm, lifecycle-spread; candidate offsets 0 exact / 36 / 54 / 22 across bins; median 45 min, max 178 min; 58 day / 54 night |
| **EXPECTED FOUR-CHANNEL COVERAGE** | **Not yet measurable** — requires download. Catalog confirms the `3RIMG_L1C_SGP` product family; four-channel completeness will be asserted by the Phase 7 acceptance checks |
| **PROPOSED TRAIN/VALIDATION/TEST SPLIT** | train: HAMOON, MIDHILI, FENGAL · val: NIVAR, MANDOUS · held-out test: TAUKTAE, GATI, DANA, OCKHI, TITLI, KYARR · development-only: FANI, AMPHAN, BIPARJOY, REMAL. Storm-disjoint, no conflicts. **Requires owner approval.** |
| **EXACT PROPOSED DOWNLOAD SIZE** | **6.817 GiB** (112 granules, catalog-mean sizing) |
| **DISK BUDGET** | 6.817 GiB new + 3.125 GiB existing = 9.942 GiB combined; 147.2 GiB free |
| **TEST RESULTS** | 15 P1.5D + 51 prior = **66 passing**, 1 non-blocking config warning |
| **FILES MODIFIED** | `src/vayumarg/satellite/insat_l1c.py` (label-timing bins); new `scripts/p15d_*.py`; new `reports/v3/p15d_*.json`; new `tests/unit/test_p15d_expansion.py`; this report |
| **GIT STATUS** | Clean after commit |
| **SCIENTIFIC RISKS** | Only 3 training storms initially; label offsets up to ~3 h miss rapid intensification; daytime MIR solar contamination; sector products leave much of the array as fill; four-channel completeness unverified until download; 11 cyclones is still a small independent sample (target ≥ 20 before strong claims) |
| **OWNER AUTHORIZATION REQUIRED** | **Yes — for the 112-granule / 6.817 GiB download, and for the proposed partition.** Nothing is downloaded by this milestone. |
| **NEXT EXECUTABLE ACTION** | On owner approval: run the existing P1.5C ingestion pipeline over the 112 pre-registered granules, then apply the Phase 7 acceptance checks and re-issue the qualification ledger. |

---

## Artifacts

- `reports/v3/p15d_storm_selection_ledger.json` — per-storm IMD track evidence
- `reports/v3/p15d_candidate_granule_manifest.json` — 112 pre-registered candidate granules
- `reports/v3/p15d_label_timing_qa.json` — offset bins for the existing 60 records
- `reports/v3/p15d_partition_manifest.json` — storm-disjoint partition proposal
- `reports/v3/p15d_storage_transfer_budget.json` — storage/transfer budget
- `scripts/p15d_storm_discovery.py`, `p15d_select.py`, `p15d_label_qa.py`, `p15d_partition.py`, `p15d_budget.py`
- `tests/unit/test_p15d_expansion.py`
