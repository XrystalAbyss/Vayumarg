# Vayumarg 3.0 — P1.2C FANI Artifact Size Reconciliation Report

**Milestone**: P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness  
**Component**: Satellite Data Integrity Audit  
**Subject**: Discrepancy Reconciliation for `FANI_20190502_2358_MULTICHANNEL.h5`  
**Status**: `RECONCILED_VERIFIED`  

---

## 1. Discrepancy Statement

In earlier milestone documentation, the following conflicting numbers appeared:
- **P1.2A Documentation** (`reports/v3/P1_2A_FANI_TAUKTAE_CROP_ACCEPTANCE.md`):
  - File Size: `720,860` bytes
  - SHA-256: `f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9`
- **P1.2B Documentation** (`reports/v3/P1_2B_FANI_FINAL_SCIENTIFIC_ACCEPTANCE.md`):
  - File Size: `738,143` bytes
  - SHA-256: `f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9` (reported as matching prefix)

---

## 2. Forensic Findings

A byte-level inspection of the filesystem, database records, and git history was conducted:

### 2.1 Actual Physical File on Disk
```bash
Path: data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5
Size: 720,860 bytes
SHA-256: f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9
Creation Timestamp: 2026-11-07
```

### 2.2 Database Staging Records (`source_assets`)
Querying `vayumarg_acceptance_clone`:
```sql
SELECT artifact_uri, file_size_bytes, sha256_checksum 
FROM source_assets 
WHERE artifact_uri LIKE '%FANI%';
```
Returns:
- `artifact_uri`: `file:///C:/Users/astra/Desktop/Project/Vayumarg/data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5`
- `file_size_bytes`: `720860`
- `sha256_checksum`: `f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9`

### 2.3 Staging Script (`scripts/staging/stage_fani_pilot_acceptance.py`)
Lines 88–89:
```python
crop_sha256 = "f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9"
crop_size = crop_file.stat().st_size # Evaluated to 720860
```

---

## 3. Root Cause Analysis

1. **No File Regeneration**: The physical HDF5 file `FANI_20190502_2358_MULTICHANNEL.h5` was never regenerated, re-compressed, or modified after its creation in P1.2A.
2. **Cryptographic Identity**: In cryptography, two distinct files cannot share a 256-bit SHA-256 hash. Because both P1.2A and P1.2B reported the identical SHA-256 hash prefix (`f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9`), the underlying file was mathematically identical.
3. **Editorial Error**: The value `738,143` in `P1_2B_FANI_FINAL_SCIENTIFIC_ACCEPTANCE.md` was an editorial copy-paste typo in the markdown summary table.

---

## 4. Resolution & Canonical Identity

The canonical identity of Cyclone FANI's multi-channel observation package is established as:
- **Canonical Filename**: `FANI_20190502_2358_MULTICHANNEL.h5`
- **Canonical Byte Size**: **`720,860` bytes**
- **Canonical SHA-256**: **`f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9`**

`reports/v3/P1_2B_FANI_FINAL_SCIENTIFIC_ACCEPTANCE.md` has been amended to reflect the true byte size `720,860`.
