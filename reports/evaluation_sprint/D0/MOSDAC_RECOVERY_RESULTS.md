# VAYUMARG 3.0 — MOSDAC Acquisition Recovery & Prioritization Results (Gates D0.2–D0.4)

**Generated (UTC):** 2026-11-28  
**Product:** `3RIMG_L1C_SGP` (INSAT-3DR L1C Mercator Sector)  
**Target Pilot Catalog:** OCKHI (2017), TITLI (2018), KYARR (2019) — 1,599 unique granules (66.556 GiB provider estimate)

---

## 1. Gate D0.2: Physical Reconciliation of the 1,599-Granule Catalog

| Storm | Catalog Total | Verified Present | Missing | Corrupt | Incomplete (`.part`) | Duplicate | Missing Provider Budget |
|---|---:|---:|---:|---:|---:|---:|---:|
| **OCKHI** | 172 | 20 | 152 | 0 | 0 | 0 | 11,871.2 MB (11.593 GiB) |
| **TITLI** | 976 | 20 | 956 | 0 | 0 | 0 | 31,643.6 MB (30.902 GiB) |
| **KYARR** | 451 | 20 | 431 | 0 | 0 | 0 | 21,420.7 MB (20.919 GiB) |
| **Total** | **1,599** | **60** | **1,539** | **0** | **0** | **0** | **64,935.5 MB (63.414 GiB)** |

Additionally, two other INSAT-3DR `3RIMG_L1C_SGP` cohorts exist on disk:
- **`p15d_a` (`data/raw/satellite/insat/p15d_a`):** 112 / 112 verified granules (7.399 GiB) across 8 storms (`TAUKTAE, GATI, NIVAR, MANDOUS, HAMOON, MIDHILI, DANA, FENGAL`).
- **`p15e_1` (`data/raw/satellite/insat/p15e_1`):** 32 verified + 1 `.part` (`3RIMG_04NOV2019_2058_L1C_SGP_V01R00.h5.part`) before D0 recovery; **35 / 112 verified** after D0 recovery batch.

---

## 2. Gate D0.3: Downloader Repair & Verification

Implemented in [`scripts/d0/mosdac_batch_acquire.py`](file:///c:/Users/astra/Desktop/Project/Vayumarg/scripts/d0/mosdac_batch_acquire.py):
- **BUG 1 (Empty Date Interval):** Fixed via `generate_date_range(utc)` producing `start < end` (`YYYY-MM-DD` to next day).
- **BUG 2 (`src == dest` Self-Deletion):** Guarded via `safe_move_if_needed(src, dest)` (`if src_r != dest_r:`).
- **Auth Failure Fast-Stop:** `PermissionError` aborts immediately without retry loops.
- **`.part` Safety & Atomic Completion:** `.part`/`.tmp` files are never treated as valid; HTTP Range resume is applied via `SecureMOSDACDownloader`, and post-download HDF5 + 6-channel verification + SHA-256 + checkpointing run after every batch.

---

## 3. Gate D0.4: Scientific Value Analysis & Controlled Acquisition

### Scientific Value Breakdown of the 1,539 Missing Granules
1. **Tier 1 (`TIER_1_SYNOPTIC_BEST_TRACK`):** **65 granules (~3.281 GiB)** — 18 OCKHI, 23 TITLI, 24 KYARR — covering 100% of remaining 3-hourly IBTrACS synoptic fixes within ±45 min.
2. **Tier 2 (`TIER_2_HOURLY_DENSE`):** **134 granules (~7.059 GiB)** — 44 OCKHI, 41 TITLI, 49 KYARR — distinct hourly slots (≥50 min apart).
3. **Tier 3 (`TIER_3_SUBHOURLY_REDUNDANT`):** **1,340 granules (~53.073 GiB)** — sub-hourly rapid-scan duplicates (<45 min spacing), including **892 rapid-scan TITLI granules (28.833 GiB)** that would severely imbalance storm representation if downloaded blindly.

### Live Verification Run (`p15e_1` Recovery Batch)
- Resumed and completed the interrupted `.part` file `3RIMG_04NOV2019_2058_L1C_SGP_V01R00.h5` (32.2 MiB, 138.22s, 6/6 channels verified).
- Acquired and verified `3RIMG_05NOV2019_1458_L1C_SGP_V01R00.h5` (33.1 MiB, 141.54s, 6/6 channels verified).
- Acquired and verified `3RIMG_05NOV2019_2358_L1C_SGP_V01R00.h5` (35.2 MiB, 142.77s, 6/6 channels verified).
- **Total recovered in live batch:** 3 granules, 0.098 GiB (100.5 MiB), 0 failures, 27 existing verified files skipped cleanly.
- **Remaining queues ready for resumable background execution:** `p15e_1` (77 granules, ~4.6 GiB) and `p15b_prioritized_queue.json` Tier 1 (65 synoptic granules, ~3.28 GiB).
