# VAYUMARG 4.0 — Phase S1-R Private Repository & Pilot Verification

**Status:** `S1_R_PRIVATE_REPO_AND_PILOT_VERIFIED`  
**Base Commit:** `18be2046c8742acae725f874b8c39df2df0437ab`  
**Date (UTC):** `2026-12-06`

---

## 1. Authenticated Account & Private Repository Verification
- **Authentication Method:** Saved CLI authentication via `huggingface_hub.get_token()` (no `HF_TOKEN` env var required).
- **Authenticated User:** `XrystalAbyss`
- **Repository:** `XrystalAbyss/Vayumarg-Research-Archive` (`repo_type="dataset"`)
- **URL:** `https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive`
- **API Visibility Evidence:** `private_verified = true`, `gated = false`, `disabled = false`, initial `sha = 83ce24efa57ee78eff83c3af0e7f8f09a212faed`.

---

## 2. Pilot Upload & Verified On-Demand Restoration

Three manifest-approved, nonrestricted files were uploaded and restored into an isolated simulated-missing workspace via `DataResolver`:

| Relative Path | Retention Category | Size (bytes) | Pinned Revision | Restored SHA-256 Verified |
|---|---|---|---|---|
| `data/processed/satellite/tcir_io_metadata.csv` | `RESEARCH_ON_DEMAND` | `223,727` | `138c023d1f2ae3ea456a52c3b75b20d6b7d9c3bb` | `bca3eff16c0b0f0d1b7c984376d5c60d4958777f5f31cfa4b81f78df65c9c0ba` |
| `data/processed/satellite/insat_l1c_crops_d0_metadata.csv` | `RESEARCH_ON_DEMAND` | `69,899` | `9e54748eba165f9122b9d608801fa54097818b51` | `0d8a319dd3d70b89c04f6e56c7dc73bdfefe5c40df7e0d7b6fa7bf0149b4375a` |
| `data/raw/satellite/nasa_cyclone/images/nasa_tropical_storm_competition_train_source_gme_361.jpg` | `COLD_ARCHIVE` | `3,419` | `ad5face91e6218ab6c2530c775281abaa41ce388` | `cf249d2abb633a4612bdf2cd7213217b065471ad7615badcb4b9f013c72f8f28` |

- **Operational Note:** `hf_xet` stalled on binary LFS upload under Windows; setting `HF_HUB_DISABLE_XET=1` completed the binary LFS upload in `<1 s`.

---

## 3. Bulk-Upload Readiness Summary (Awaiting Final Authorization)

- **Target Repository:** `XrystalAbyss/Vayumarg-Research-Archive` (`PRIVATE`)
- **Approved File Count:** `2,566` (`3` already uploaded in pilot; `2,563` remaining)
- **Approved Total Bytes:** `21,411,429,865` bytes (`21.411 GB`)
- **Excluded Restricted Count / Bytes:** `350` files, `26,909,034,061` bytes (`26.909 GB`)
- **Excluded Restricted Directories / Files:**
  - `data/raw/satellite/insat/`
  - `data/raw/satellite/insat_real/`
  - `data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5`
  - `data/staging/satellite/mosdac_p12b/`
  - `data/staging/satellite/mosdac_p13b/`
- **Local Originals:** `0` files deleted.

To execute the bulk resumable upload upon authorization:
```powershell
$env:HF_HUB_DISABLE_XET = "1"
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py upload --authorize-upload
```
