# VAYUMARG 4.0 — S1-D Final Space Recovery Plan

**Cleanup Executed:** `False` (`0` local files deleted on `C:\`)  
**External Archive:** `D:\VAYUMARG_ARCHIVE\` (`Volume{9ea64e8a-9fa7-4978-ab29-9c444513850c}`, `WDC WD50 00LPLX-75ZNTT0`, NTFS)

---

## 1. Storage Accounting Summary

| Category | Files | Bytes | GB | Redundancy After `C:` Cleanup |
|---|---:|---:|---:|---|
| **Current `C:` Repo (excl. `.git`)** | ~44,400 | `56,724,651,758` | `56.725 GB` | Local SSD |
| **A. HF + `D:` Verified (`hf_research`)** | `2,563` | `21,369,358,031` | `21.369 GB` | **Dual-verified:** Private HF (`d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`) + `D:\VAYUMARG_ARCHIVE\hf_research\` |
| **B. `D:` Verified Raw MOSDAC (`mosdac_raw`)** | `350` | `26,909,034,061` | `26.909 GB` | **SINGLE COPY ON `D:` ONLY** — `D:\VAYUMARG_ARCHIVE\mosdac_raw\` will be the **only verified copy** after `C:` cleanup (never uploaded to HF/GitHub) |
| **Total Safely Copied & Verified to `D:`** | **`2,913`** | **`48,278,392,092`** | **`48.278 GB`** | `0` copy failures, `0` SHA-256 mismatches |
| **Expected Remaining `C:` Footprint** | — | **`~8,446,259,666`** | **`~8.446 GB`** | `49` verified checkpoints, `18` demo crops (`ASANI`, `BIPARJOY`, `REMAL`), IBTrACS CSV, manifests, `.venv/`, `frontend/`, source/reports |

---

## 2. Reconciled HF vs Local Difference
- HF remote `remote_total_bytes`: `21,369,360,535` bytes (`2,564` files)
- Local `FINAL_CLEANUP_MANIFEST.json`: `21,369,358,031` bytes (`2,563` files)
- **Exact Difference (`2,504` bytes, `1` file):** Hugging Face Hub's `.gitattributes` file (`2,504` bytes). All `2,563` research files match byte-for-byte.

---

## 3. Separate Explicit Cleanup Authorization Required
No `C:` files have been deleted. To execute cleanup after reviewing this plan, explicitly authorize either or both manifests:
1. **Manifest A (`D_VERIFIED_HF_CLEANUP_MANIFEST.json` — `2,563` files, `21.369 GB`):** Dual-verified on HF + `D:`.
2. **Manifest B (`D_VERIFIED_MOSDAC_CLEANUP_MANIFEST.json` — `350` files, `26.909 GB`):** Single verified copy on `D:` only.
