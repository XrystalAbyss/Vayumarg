# VAYUMARG 4.0 — S1 Storage Migration Plan

## 1. Current Footprint & Reclaimable Breakdown
- **Total Canonical Repository (excl. `.git`):** `56,724,651,758` bytes (`56.725 GB`)
- **Hugging Face Private Archive Eligible (`RESEARCH_ON_DEMAND` + `COLD_ARCHIVE`):** `21,411,429,865` bytes (`21.411 GB`, `2,566` files)
  - `RESEARCH_ON_DEMAND`: `20.373 GB` (`14` files: TCIR raw/processed + derived INSAT crops)
  - `COLD_ARCHIVE`: `1.038 GB` (`2,552` files: NASA Cyclone, unselected candidate checkpoints, `data/backups/`, `data/interim/`)
- **Restricted Do-Not-Upload (`RESTRICTED_DO_NOT_UPLOAD`):** `26,909,034,061` bytes (`26.909 GB`, `350` files — raw ISRO MOSDAC L1B/L1C granules)
- **Regenerable Local Cleanup (`REGENERABLE`):** `156,830,712` bytes (`0.157 GB`, `753` files — `archive/`, `logs/`, `.part`, caches)
- **Core + Demo Local (`CORE_LOCAL` + `DEMO_LOCAL` + `.venv` + `frontend/`):** `~8.25 GB` residual local footprint (`49` verified checkpoints, `18` demo crops incl. `ASANI` L1C_SGP, `BIPARJOY`, `REMAL`, IBTrACS CSV, manifests, indexes, `.venv`, `frontend/`).

## 2. Proposed Hugging Face Private Archive Layout
- **Repository:** `<authenticated-HF-username>/Vayumarg-Research-Archive` (`repo_type="dataset"`, `private=True`, Free Tier `100 GB` private limit)
- **Logical Paths Preserved:**
  - `data/raw/satellite/tcir/...` (`19.392 GB`)
  - `data/processed/satellite/tcir_io_clean.h5` (`0.834 GB`)
  - `data/processed/satellite/insat_l1c_crops_*.h5` (`0.146 GB`)
  - `data/raw/satellite/nasa_cyclone/...` & `data/processed/satellite/nasa_cyclone/...` (`0.048 GB`)
  - `models/vayumarg/vision/candidates/...` & unselected `models/vayumarg/candidates/...`
  - `data/backups/...`, `data/interim/...`

## 3. Gated Execution Sequence (Requires User Authorization)
1. Install `huggingface_hub` in `.venv` and set `$env:HF_TOKEN` (restricted token, never committed).
2. Run `preflight --create-repo` to create `Vayumarg-Research-Archive` with `private=True` and verify `private=True` via HF API.
3. Run `upload --authorize-upload` to perform resumable uploads and record `remote_revision` in `STORAGE_HASH_MANIFEST.json`.
4. Run `verify-remote` and test selective restoration of multiple files via `restore`.
5. Back up `26.909 GB` of raw MOSDAC granules (`RESTRICTED_DO_NOT_UPLOAD`) to a user-owned offline external drive and verify SHA-256.
6. Only after both remote verification and independent backup verification, run `cleanup-local --authorize-delete --confirm-backup-verified`.
