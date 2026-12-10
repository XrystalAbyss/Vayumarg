# VAYUMARG 4.0 — Phase S1-R Bulk Archive Verification

**Final Status:** `S1_R_BULK_ARCHIVE_VERIFIED`  
**Repository:** `XrystalAbyss/Vayumarg-Research-Archive` (`repo_type="dataset"`, `private=True`, Free Tier Only)  
**URL:** https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive  
**Final Pinned Revision:** `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`  
**Date (UTC):** `2026-12-06`  
**Local Originals Deleted:** `0` (upload only; cleanup requires separate authorization)

---

## 1. Pre-Upload Audit & Exclusions
- **Privacy Verified:** `private=True` checked via `HfApi.repo_info` before every batch.
- **Excluded Restricted Raw MOSDAC (`350` files, `26,909,034,061` bytes / `26.909 GB`):** `data/raw/satellite/insat/`, `data/raw/satellite/insat_real/`, `data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5`, `data/staging/satellite/mosdac_p12b/`, `data/staging/satellite/mosdac_p13b/`.
- **Excluded Database Backup & Placeholders:** `data/backups/vayumarg_pre_f1_1_backup.sql` (`42,071,784` bytes / `42.07 MB`) and `.gitkeep` files.
- **Approved & Uploaded:** `2,563` files (`21,369,360,535` bytes / `21.369 GB` logical).

---

## 2. Upload, Retry & Remote Verification Evidence
- **Xet Workaround:** `HF_HUB_DISABLE_XET=1` set before importing `huggingface_hub`.
- **Retries Recorded (`BULK_UPLOAD_LOG.json`):** `2` transient HTTP upload errors (Batch 1 `model_a_A4_temporal_t3_seed42.pt` and Batch 4 `TCIR-CPAC_IO_SH.h5.tar.gz`), both automatically retried and committed cleanly on attempt 2.
- **Remote Inventory Verification (`verify-remote`):**
  - `missing`: `0`
  - `size_mismatch`: `0`
  - `remote_file_count`: `2,564` (`2,563` archived files + `.gitattributes`)
  - **Actual Account Storage Usage (`usedStorage`):** `21,367,077,605` bytes (`21.367 GB` / `100 GB` Free Tier private limit — ~21.4% used).

---

## 3. Representative `DataResolver` Restore & SHA-256 Verification
Tested in an isolated simulated-missing repository + cache pinned to `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`:

| Relative Path | Size (bytes) | Verified SHA-256 |
|---|---|---|
| `data/processed/satellite/insat_l1c_crops_m5a.h5` | `25,084,459` | `d407c243e60230eb2179c705db65efc0db842759f429a682879bf6fcf4049295` |
| `models/vayumarg/candidates/evaluation/model_a_A4_temporal_t3_seed42.pt` | `45,751,718` | `18e6414f5628ef68cf75771b30d5f1d14471759f5ef1d8456d8f26771f2b59f7` |
| `data/processed/satellite/tcir_io_metadata.csv` | `223,727` | `bca3eff16c0b0f0d1b7c984376d5c60d4958777f5f31cfa4b81f78df65c9c0ba` |
| `data/raw/satellite/nasa_cyclone/images/nasa_tropical_storm_competition_train_source_gme_361.jpg` | `3,419` | `cf249d2abb633a4612bdf2cd7213217b065471ad7615badcb4b9f013c72f8f28` |

- **Restore Failures:** `0`
- **Unit Tests:** `pytest tests/unit/test_storage_resolver_and_migration.py -v` → `13 passed in 1.11s`.

---

## 4. Anticipated Reclaimed Space & Proposed Cleanup Manifest
- **HF-Verified Reclaimable Space (`PROPOSED_CLEANUP_MANIFEST.json`):** `21,369,360,535` bytes (`21.369 GB`, `2,563` files).
- **Offline-Only MOSDAC Raw Corpus (Not in HF):** `26,909,034,061` bytes (`26.909 GB`, `350` files — back up to external drive separately).
- **Cleanup Command (Requires Explicit User Approval):**
  ```powershell
  .venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py cleanup-local --authorize-delete --confirm-backup-verified
  ```
