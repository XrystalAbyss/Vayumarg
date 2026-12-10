# VAYUMARG 4.0 — Phase S1 Final Report

**Local Preflight Status:** `S1_STORAGE_PREFLIGHT_READY`  
**Live Hugging Face Upload / Visibility Status:** `AWAITING_USER_HF_TOKEN_AND_UPLOAD_AUTHORIZATION` (`HF_TOKEN` not present and `huggingface_hub` not installed in `.venv`; zero files uploaded or deleted)  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `0c6ad4540ba9fc75ea465ea7cef8bc42b5b96ed8`  
**Date (UTC):** `2026-12-06`

---

## 1. Exact Current Occupied & Reclaimable Storage

- **Total Canonical Repository (excl. `.git`):** `56,724,651,758` bytes (`56.725 GB`)
- **HF Private Archive Eligible (`RESEARCH_ON_DEMAND` + `COLD_ARCHIVE`):** `21,411,429,865` bytes (`21.411 GB`, `2,566` files)
- **Restricted Raw MOSDAC (`RESTRICTED_DO_NOT_UPLOAD`):** `26,909,034,061` bytes (`26.909 GB`, `350` files — offline external backup only)
- **Regenerable Local Cleanup (`REGENERABLE`):** `156,830,712` bytes (`0.157 GB`, `753` files)
- **Total Reclaimable (HF offload + offline MOSDAC offload + regenerable cleanup):** `48,477,294,638` bytes (`48.477 GB`)
- **Expected Residual Local Footprint:** `~8.25 GB` (`2.666 GB` `CORE_LOCAL` + `0.014 GB` `DEMO_LOCAL` + `5.131 GB` `.venv` + `0.319 GB` `frontend/` + source/reports)
- **SHA-256 Duplicates Detected:** `36` groups (`47,478,049` bytes wasted)

---

## 2. Cloud Provider & Legal/Terms Summary (`STORAGE_PROVIDER_DECISION.md`)

- **Selected Provider:** Hugging Face Hub private dataset (`<authenticated-HF-username>/Vayumarg-Research-Archive`, `private=True`, Free Tier `100 GB` private limit).
- **Cannot Be Hosted in Cloud (Even Private):** `26.909 GB` of raw ISRO MOSDAC L1B/L1C granules (`data/raw/satellite/insat/`, `insat_real/`, `3RIMG_*.h5`, `data/staging/satellite/mosdac_*`), because MOSDAC/SAC/ISRO terms prohibit third-party redistribution of raw standard products without a formal SAC/ISRO agreement.

---

## 3. On-Demand Resolver & Compatibility Tests

- **Implementation:** [resolver.py](file:///c:/Users/astra/Desktop/Project/Vayumarg/src/vayumarg/data/resolver.py) (`DataResolver`: local-first, `.part` atomic download, SHA-256 verification, LRU bounded cache with `pin()` protection, path-traversal guard, clear `OfflineAssetUnavailableError`).
- **Migration CLI:** [hf_private_archive.py](file:///c:/Users/astra/Desktop/Project/Vayumarg/scripts/storage_migration/hf_private_archive.py) (`preflight`, `upload`, `verify-remote`, `restore`, `cache-status`, `cache-evict`, `cleanup-local`).
- **Tests:** `pytest tests/unit/test_storage_resolver_and_migration.py -v` → **`13 passed in 0.80s`** (`0` failures).

---

## 4. Deliverables (`reports/storage_migration/S1/`)

- `STORAGE_INVENTORY.csv`
- `RUNTIME_DEPENDENCY_MAP.json`
- `RECLAIMABLE_SPACE.json`
- `STORAGE_PROVIDER_DECISION.md`
- `STORAGE_HASH_MANIFEST.json`
- `MIGRATION_PLAN.md`
- `RESTORE_RUNBOOK.md`
- `S1_FINAL_REPORT.md`
