# VAYUMARG 3.0 — Phase D0 Execution Report

**Generated (UTC):** 2026-11-28  
**Canonical Root:** `C:\Users\astra\Desktop\Project\Vayumarg`  
**Status:** `D0_VERIFIED_CORPUS_READY`

---

## Executive Summary

Phase D0 audited the 41.866 GiB canonical workspace, reconciled all 1,599 MOSDAC `3RIMG_L1C_SGP` pilot granules, repaired and verified the resumable MOSDAC downloader against live ISRO MOSDAC servers, extracted a clean 3,205-frame authentic North Indian Ocean TCIR HDF5 cache, calibrated and cropped 207 INSAT-3DR `3RIMG_L1C_SGP` granules into 203 usable storm-centred 6-channel samples, and froze three storm-disjoint versioned training datasets (`DATASET_A_TCIR`, `DATASET_A_INSAT`, `DATASET_B_IMD`).

---

## Gate-by-Gate Summary

| Gate | Deliverable | Outcome |
|---|---|---|
| **D0.1** | `DATA_INVENTORY.json`, `DATA_INVENTORY.md` | 41.866 GiB repo audited; 222.62 GiB free (182.62 GiB usable after 40 GiB reserve); 4 `.part` files identified; 0 corrupt HDF5. |
| **D0.2** | `MOSDAC_ACQUISITION_STATUS.json` | 1,599-granule catalog reconciled: **60 `VERIFIED_PRESENT`** (3.125 GiB), **1,539 `MISSING`** (63.414 GiB). |
| **D0.3** | `scripts/d0/mosdac_batch_acquire.py` | Repaired downloader with `src != dest` guard, non-empty date windows, immediate auth-failure abort, `.part` rejection, Range resume, and per-batch checkpointing. |
| **D0.4** | `p15b_prioritized_queue.json`, `MOSDAC_RECOVERY_RESULTS.md` | Prioritized 65 Tier-1 synoptic granules (3.281 GiB) + 134 Tier-2 hourly granules (7.059 GiB), excluding 1,340 sub-hourly redundant frames (892 TITLI rapid scans). Live 3-granule `p15e_1` recovery batch succeeded (0.098 GiB, 0 failures). |
| **D0.5** | `TCIR_INTEGRITY.json`, `tcir_io_clean.h5` | Validated 13.9205 GiB `TCIR-CPAC_IO_SH.h5` (23,118 frames); extracted 3,205 IO frames (75 storms, 2003–2016) into 0.7768 GiB LZF-compressed cache; excluded `tcir_nio_pilot.h5`. |
| **D0.6** | `INSAT_DATA_READINESS.json`, `insat_l1c_crops_d0.h5` | Distinguished Mercator `L1C_SGP` from curvilinear `L1B_STD`; applied embedded 1024-entry LUTs (`K`, `%`, radiance); extracted 204 IBTrACS-matched 201×201×6 crops across 17 storms. |
| **D0.7** | `TRAINING_CORPUS_SUMMARY.json`, `DATASET_SPLITS.json` | Built & froze storm-disjoint splits for `DATASET_A_TCIR` (3,204 frames / 75 storms), `DATASET_A_INSAT` (203 usable crops / 17 storms), `DATASET_B_IMD` (8,590 sequences / 393 storms). |
| **D0.8** | `tests/unit/test_d0_acceptance.py` | **31 / 31** acceptance & regression tests passed in 30.52s; all production checkpoints SHA-256 verified. |
