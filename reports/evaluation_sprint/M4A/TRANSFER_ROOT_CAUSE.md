# Phase M4A — Gate 1 & Gate 2: MOSDAC Transfer Root Cause & Protocol Evidence

## 1. Gate 1 Root Cause
- **Observed M3 Failure:** `scripts/d0/mosdac_batch_acquire.py` (via `SecureMOSDACDownloader` + `mdapi.py`) produced 0 completed granules and left 3 `.part` files (`8,388,608`, `10,485,760`, `14,680,064` bytes) while logging `categories=['Download Complete!'] new_files=0` and `empty_download_result`.
- **Live HTTP Probe (`3RIMG_06NOV2019_1458_L1C_SGP_V01R00.h5`, `gId=7807766`):**
  - Token endpoint: `POST /download_api/gettoken` → `200 OK`.
  - Range probe (`Range: bytes=0-1023`): **`206 Partial Content`**, `Accept-Ranges: bytes`, `Content-Range: bytes 0-1023/34755910`, `Last-Modified: Wed, 06 Nov 2019 15:23:38 GMT`.
  - Full GET: **`200 OK`**, `Content-Length: 34755910`, `Connection: Keep-Alive` — completed **`34,755,910 / 34,755,910` bytes in `33.34s`** with zero errors.
- **Root Cause:** Implementation/harness defect in the ephemeral `mdapi.py` wrapper (`_apply_resume_hardening` + per-granule subprocess login/logout + `tqdm`/stream exception handling returning `None` on incomplete `.part` without in-session `206` retry), NOT an unsupported server or authentication failure.

## 2. Gate 2 Verified Granule #1
- **File:** `data/raw/satellite/insat/p15e_1/3RIMG_06NOV2019_1458_L1C_SGP_V01R00.h5`
- **Size:** `34,755,910` bytes
- **SHA-256:** `6e231f0aaceea9aeeaa2c6d8e1af081f66f662da91e8630487ea9e718b6df40e`
- **HDF5 Verification:** `L1C`, `INSAT-3DR`, `IMG`, channels `['IMG_TIR1', 'IMG_TIR2', 'IMG_WV', 'IMG_MIR', 'IMG_VIS', 'IMG_SWIR']`, `Acquisition_Start_Time: 06-NOV-2019T14:58:00`, `Acquisition_End_Time: 06-NOV-2019T15:02:18`.
