---
pretty_name: "VAYUMARG 4.0 — Private Research Archive"
tags:
  - tropical-cyclones
  - meteorology
  - satellite-imagery
  - north-indian-ocean
  - scientific-reproducibility
  - hdf5
  - research-archive
---

# VAYUMARG 4.0 — Private Research Archive

> **Access:** Strictly private Hugging Face dataset repository (`XrystalAbyss/Vayumarg-Research-Archive`) maintained solely for VAYUMARG 4.0 research reproducibility and selective file restoration. **Not a public benchmark, public dataset release, operational cyclone-warning service, or blanket redistribution grant.**

---

## 1. Overview

This repository stores **cold-archived research assets** from **VAYUMARG 4.0**, a retrospective tropical-cyclone analysis and forecasting research/demonstration system focused on the North Indian Ocean (Bay of Bengal `BOB` and Arabian Sea `ARB`). VAYUMARG 4.0 separates satellite-based intensity/nowcast modelling (**Module A**) from historical track and wind forecasting (**Module B**).

This repository is an **archive of heterogeneous research files** stored under their original project-relative paths for selective restoration—**not** a single uniformly structured `load_dataset()` table or a complete copy of all VAYUMARG production/demo runtime dependencies.

---

## 2. Private Archive Status

- **Repository:** `XrystalAbyss/Vayumarg-Research-Archive`
- **Repository Type:** `dataset`
- **Visibility:** **Strictly Private** (`private=True`)
- **Access Control:** Authenticated Hugging Face access by the repository owner is required. No collaborators or public access permissions are granted.
- **Data Scope:** Contains only the `2,563` manifest-approved research files from S1-R/S1-D/S1-E. It intentionally excludes restricted raw ISRO/MOSDAC granules, credentials, local runtime databases, and the 49 production/finalist/baseline checkpoints required locally on `C:` (or resolved via `D:\VAYUMARG_ARCHIVE\`).

---

## 3. Verified Archive Statistics

| Metric | Verified Value |
|---|---|
| Verified Data Snapshot Revision | `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` |
| Archived Research Files | **2,563** (excluding `.gitattributes` and this `README.md`) |
| Total Logical Size (Research Files) | **21,369,358,031 bytes** (~**21.369 GB**) |
| LFS-Tracked Entries | **2,554** (all SHA-256 & size verified against remote metadata) |
| Restricted Raw MOSDAC Files Excluded | **350 files** (**26,909,034,061 bytes**, stored only on `D:\VAYUMARG_ARCHIVE\mosdac_raw\`) |

> **Versioning note:** Publishing or updating `README.md` advances the repository `HEAD` commit while leaving the pinned data snapshot (`d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`) and all `2,563` archived research files byte-identical.

---

## 4. Repository Directory Structure

Files preserve their original VAYUMARG project-relative paths:

| Directory / Path Prefix | File Count | Contents |
|---|---:|---|
| `data/raw/satellite/` | `2,502` | NASA Cyclone Competition imagery (`2,500` `.jpg` + metadata/manifest), `TCIR-CPAC_IO_SH.h5` (~14.95 GB), and `.gz` archive |
| `models/vayumarg/candidates/` | `43` | Non-production experimental candidate checkpoints (`37` `.pt`, `6` `.pkl`) |
| `data/processed/satellite/` | `7` | Processed HDF5 crop/corpus archives and metadata CSVs (`tcir_io_clean.h5`, `insat_l1c_crops_d0.h5`, `insat_l1c_crops_m4a_v2.h5`, `insat_l1c_crops_m5a.h5`, etc.) |
| `data/derived/` | `4` | AMPHAN ConvLSTM input/ground-truth/prediction `.npy` tensors |
| `data/processed/datasets_d0/` | `3` | D0 storm-disjoint split CSVs |
| `data/processed/datasets_m4a/` | `2` | M4A split CSVs |
| `data/interim/` | `1` | `tcir_nio_pilot.h5` |
| `data/processed/datasets_m5a/` | `1` | `dataset_a_insat_m5a_splits.csv` |

---

## 5. Dataset Families and Sources

1. **TCIR (Tropical Cyclone for Image-to-intensity Regression):** Global/Indian Ocean geostationary infrared/water-vapor/visible/PMW imagery (`2003–2016` IO subset: `3,204` usable labelled frames across `75` storms in `tcir_io_clean.h5`), paired with **JTWC 1-minute sustained wind** labels (`kt`).
2. **NASA Tropical Cyclone Wind Estimation Competition Assets:** Historical 8-bit longwave IR imagery (`2,500` `.jpg` files) across `25` storms with **NOAA/JTWC 1-minute sustained wind** labels.
3. **Processed INSAT-3DR L1C Crops (`3RIMG_L1C_SGP` derivatives):** Calibrated `201×201` Mercator 4 km crops and metadata CSVs across D0, M4A, and M5A cohorts. **Raw INSAT-3DR L1B/L1C granules (`350` files, `26.909 GB`) are NOT stored here.**
4. **Experimental Candidate Checkpoints & Derived Tensors:** Non-production `.pt`/`.pkl` research candidates and AMPHAN `.npy` tensors preserved for reproducibility.

---

## 6. Data Collection and Processing

- **TCIR Preprocessing:** Filtered to Indian Ocean storms (`75` storms, `3,204` usable frames after dropping `1` all-NaN `IR1` sample) with storm-disjoint splits (`train/val/test`).
- **INSAT-3DR L1C Processing:** `3RIMG_L1C_SGP` granules (Mercator 4 km grid) calibrated via embedded 1024-entry lookup tables (`*_TEMP` in Kelvin; `TIR1` enforces a `179.86 K` cold floor; native `8 km` `WV` resampled onto `4 km`), matched within `<= 90 min` of IBTrACS v04r01 best-track fixes.
- **Label Provenance Separation:** `USA_WIND` (**JTWC 1-minute sustained**) and `NEWDELHI_WIND` (**IMD 3-minute sustained**) are kept strictly separate; the `0.88` (1-to-10 min) factor is never applied.

---

## 7. Scientific Cohorts and Splits

These cohorts are **distinct project subsets** and must **never be summed** as additive independent samples:

| Cohort | Storms | Samples / Unit | Storm-Disjoint Split | Wind Label Standard |
|---|---:|---|---|---|
| **DATASET_A_TCIR (D0)** | `75` | `3,204` usable frames | `53` train (`2,310`) / `11` val (`467`) / `11` test (`427`) | JTWC `1-min` (kt) |
| **DATASET_A_INSAT (D0)** | `17` | `203` usable crops (`204` matched from `207` scanned) | `12` train / `2` val / `3` test (`LUBAN`, `KYARR`, `MOCHA`) | Separate `IMD_3min` (`194`) & `JTWC_1min` (`201`) |
| **M4A Adaptation** | `8` | `55` calibrated crops (`25` $T=3$ seqs) | `27` train (`4` storms) / `7` val (`1`) / `21` test (`3`: `MICHAUNG`, `SHAKHTI`, `MONTHA`) | Separate `IMD_3min` & `JTWC_1min` |
| **M4B Development Pool** | `19` | `180` crops (D0 `train+val` + M4A `train+val`) | 3-fold storm-grouped CV (D0 & M4A test storms excluded) | JTWC `1-min` (`USA_WIND`) |
| **M5A / M5B Evaluation** | `7` (`5` M5B test) | `69` usable crops (`50` M5B test, `21` $\ge 64\text{ kt}$) | `2` val (`19`: `VARDAH`, `TITLI`) / **`5` M5B test (`50`: `ARNAB` prov., `NISARGA`, `GAJA`, `MORA`, `SAGAR`)** | JTWC `1-min` (`69/69` = 100%) |

- **Protected M5B Context:** M5B is a frozen retrospective evaluation (`5` storms, `50` crops). Do **not** use M5B to tune, select, or retrain models. On M5B, reported Module A MAE was **`20.7280 kt`** (`M3_A3` zero-shot), **`18.1254 kt`** (`ExpB` 3-seed ens), and **`16.1828 kt`** (`ExpC` 3-seed ens), with `ExpC` $\ge 64\text{ kt}$ MAE **`23.2822 kt`**. `ExpC` remains **experimental** and was **rejected for production promotion**.

---

## 8. File Formats and Data Schema

- **`.h5` (HDF5, `6` files):** Multichannel satellite tensors and metadata (e.g., `tcir_io_clean.h5` `matrix` `[3205, 201, 201, 4]`; `insat_l1c_crops_m5a.h5` `[69, 201, 201, 6]` with `TIR1` at index `0` and `WV` at index `2`).
- **`.jpg` (`2,500` files):** Single-channel 8-bit grayscale IR cyclone frames (NASA Cyclone Competition).
- **`.csv` (`9` files):** Storm-disjoint split indices, IBTrACS-matched timestamps, and wind labels.
- **`.pt` / `.pkl` (`43` files):** PyTorch (`37`) and scikit-learn/LightGBM (`6`) experimental candidate checkpoints.
- **`.npy` (`4` files):** NumPy float32 tensors for AMPHAN ConvLSTM verification.

---

## 9. Provenance and Integrity

- Every uploaded file is indexed in the local VAYUMARG S1-R/S1-D/S1-E SHA-256 manifests (`2,563` files, `21,369,358,031` bytes, `2,554` LFS SHA-256 digests verified).
- The `2,563` archived files have a verified local mirror on `D:\VAYUMARG_ARCHIVE\hf_research\`, while the `350` restricted raw MOSDAC files (`26,909,034,061` bytes) reside exclusively on `D:\VAYUMARG_ARCHIVE\mosdac_raw\`.

---

## 10. How to Access with Python

Use `huggingface_hub.hf_hub_download` with local Hugging Face authentication (e.g., `hf auth login` or `HF_TOKEN` environment variable—**never** hardcode tokens), `repo_type="dataset"`, the pinned data revision, individual-file retrieval, and SHA-256 verification:

```python
import hashlib
from huggingface_hub import hf_hub_download

REPO_ID = "XrystalAbyss/Vayumarg-Research-Archive"
DATA_REVISION = "d53be691a4fffbaaf4a75f4d336162b1dbfa2a24"
FILENAME = "data/processed/satellite/insat_l1c_crops_d0.h5"
EXPECTED_SHA256 = "d8c1965d1aae49783fd7c814949f8bf2b18beaed25b5b3377799d866ab6a3dcc"

local_path = hf_hub_download(
    repo_id=REPO_ID,
    repo_type="dataset",
    revision=DATA_REVISION,
    filename=FILENAME,
)

h = hashlib.sha256()
with open(local_path, "rb") as f:
    for chunk in iter(lambda: f.read(1024 * 1024), b""):
        h.update(chunk)

assert h.hexdigest() == EXPECTED_SHA256, f"SHA-256 mismatch for {FILENAME}"
print(f"Verified path: {local_path}")
```

> **Large File & Cache Warning:** `data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5` is approximately **14.95 GB**. Standard HDF5 readers require a full local file path, so selective downloads use substantial temporary cache/disk space. Prefer the local external archive (`D:\VAYUMARG_ARCHIVE\hf_research\`) when attached.

---

## 11. On-Demand `DataResolver` Integration

VAYUMARG's `DataResolver` (`src/vayumarg/data/resolver.py`) resolves assets in strict priority order:
1. **Local Core (`C:`):** Checks the canonical repository path first.
2. **External Archive (`D:\VAYUMARG_ARCHIVE\`):** Auto-detects `ARCHIVE_IDENTITY.json` across mounted drives (`D`–`Z`) and resolves both `hf_research` and `mosdac_raw`.
3. **Private Hugging Face (`XrystalAbyss/Vayumarg-Research-Archive`):** Fetches only manifest-approved non-MOSDAC files at pinned revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` into a bounded local cache (`data/.on_demand_cache`) with mandatory SHA-256 verification. Restricted MOSDAC prefixes (`RESTRICTED_MOSDAC_PREFIXES`) are blocked from HF resolution.

---

## 12. Licensing and Source Permissions

**No blanket open-source or Creative Commons license (MIT, Apache-2.0, CC-BY, etc.) is assigned to this mixed-source archive.**

- **Source-Specific Rights:** Assets originate from multiple providers (TCIR / NTU, NASA Tropical Cyclone Wind Estimation Competition, ISRO/MOSDAC INSAT-3DR derivatives, and IBTrACS/JTWC/IMD metadata). Each source retains its own governing terms and provenance constraints.
- **Derived INSAT Materials:** Excluding raw MOSDAC granules does **not** automatically authorize public redistribution of derived INSAT crops or features; derived INSAT assets remain restricted to private archival recovery and internal research.
- **Private Access != Redistribution Grant:** Repository visibility (`private=True`) restricts access to the authenticated owner and does not grant third-party redistribution or commercial rights.

---

## 13. Scientific Limitations

- **Retrospective Setting Only:** Evaluated on historical archives (`RETROSPECTIVE_HINDCAST`); real-time operational availability and chronological forward generalization are unverified.
- **Wind Convention Gap:** `1-min` JTWC/NASA/TCIR winds and `3-min` IMD winds are `NOT_DIRECTLY_COMPARABLE` (the `0.88` factor is invalid).
- **L1B vs. L1C Geometry:** Experimental L1C runners require `3RIMG_L1C_SGP` and reject `3RIMG_L1B_STD`.
- **High-Intensity Underprediction:** `ExpC` exhibits `-12.7984 kt` overall bias and `23.2822 kt` MAE (`-19.5037 kt` bias) at `>= 64 kt` on M5B (`n=5` storms, exploratory sample size).
- **Experimental Status:** `ExpB`, `ExpC`, and archived `models/vayumarg/candidates/` weights are non-production research artifacts.

---

## 14. Reproducibility and Versioning

- **Frozen Application Tag:** `v4.0.0-research-demo-rc1` (commit `b843ed0c934433ab7e1f7d92715dec6d06d5c967` on `research/v4-scientific-baselines`).
- **Application Regression:** `752` collected, `731` passed, `0` failed, `21` skipped (environment guards for offloaded `C:` paths) with `vayumarg-postgis` (`127.0.0.1:5433`) and `D:\VAYUMARG_ARCHIVE\`.
- **Pinned Data Snapshot:** All `DataResolver` remote fetches pin `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` and validate against recorded SHA-256 digests.

---

## 15. Intended Use and Restrictions

- **Intended Use:** Academic technical reporting, archival recovery, and offline retrospective research/demonstration within VAYUMARG 4.0.
- **Prohibited Uses:** Real-time operational tropical cyclone forecasting, emergency management, public advisory issuance, or unauthorized redistribution of underlying satellite/agency datasets.
