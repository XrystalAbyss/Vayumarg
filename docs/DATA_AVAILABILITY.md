# VAYUMARG 4.0 — Data Availability, Provenance & Hugging Face Access

VAYUMARG 4.0 separates source code and lightweight cryptographic/split manifests (tracked in this Git repository) from multi-gigabyte research corpora and restricted satellite granules.

---

## 1. Hugging Face Repositories (`Vayumarg-Evaluation-Dataset` & `Vayumarg-Research-Archive`)

- **Public Evaluation Dataset (`https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset`):**
  - **Visibility:** Public (`repo_type="dataset"`, `private=False`) — canonical open evaluation package (`metadata/`, `splits/`, `evaluation/`, `examples/`, and NOAA NCEI IBTrACS v04r01 NIO records).
- **Full Research Archive (`https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive`):**
  - **Pinned Verified Data Revision:** `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` (`README.md` card at `a857cf0d5265fe77abb6dc50661322e8a2a3a752`).
  - **Archived Contents:** **`2,563` research files** (`21,369,358,031` logical bytes; `2,554` LFS entries SHA-256 verified).
  - **Visibility & Rights Notice:** Temporarily set to public by the maintainer for academic review. **Public visibility does NOT grant third-party redistribution or commercial licenses** over NTU TCIR HDF5 archives (`20.23 GB`), calibrated INSAT-3DR L1C crops (`insat_l1c_crops_*.h5`), INSAT-3DR L1B ConvLSTM `.npy` arrays, or mixed-source candidate checkpoints (see [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)).

---

## 2. Dataset Availability Matrix (`DataResolver` Status Badges)

The Data Module classifies every dataset family using live lightweight checks:

| Status | Meaning | Typical Cohorts / Assets |
|---|---|---|
| `LOCAL_CORE` | Available locally in the canonical workspace | Tracked manifests (`data/manifests/`), IBTrACS/IMD CSVs, `49` local checkpoints + `18` demo INSAT crops on authorized research workstations |
| `EXTERNAL_ARCHIVED` | Present on verified external archive `D:\VAYUMARG_ARCHIVE\` | `2,563` `hf_research` files (`21.369 GB`) + `350` restricted raw MOSDAC granules (`26.909 GB`) |
| `HF_PRIVATE_ARCHIVED` | Status badge identifier returned by `DataResolver` for assets hosted in `XrystalAbyss/Vayumarg-Research-Archive` (`d53be691...`, currently public for academic review) | Permitted TCIR, NASA JPGs, processed INSAT crops, candidate checkpoints, and Module B split CSVs when `D:` is disconnected |
| `UNAVAILABLE` | Neither locally present nor retrievable remotely | Restricted raw ISRO/MOSDAC granules when `D:` is disconnected, or unpermitted/missing paths |

---

## 3. Exact Dataset Inventories (Do Not Sum Overlapping Cohorts)

| Cohort / Dataset | Source & Provenance | Samples & Storms | Wind Label Standard | Authoritative Source |
|---|---|---|---|---|
| **NASA Cyclone Benchmark** | DrivenData / NASA IMPACT (GOES-16/Himawari-8 8-bit IR) | `414` test frames (`5` test / `25` total storms); `2,425` ConvLSTM seqs | JTWC `1-min` (kt) | [MODEL_REGISTRY.json](../reports/consolidation/U2/MODEL_REGISTRY.json) |
| **DATASET_A_TCIR** | TCIR IO Archive (`tcir_io_clean.h5`) | `3,204` usable frames (`75` storms; `381` $\ge 64\text{ kt}$) | JTWC `1-min` (kt) | [TRAINING_CORPUS_SUMMARY.json](../reports/evaluation_sprint/D0/TRAINING_CORPUS_SUMMARY.json) |
| **DATASET_A_INSAT (D0)** | ISRO MOSDAC `3RIMG_L1C_SGP` | `203` usable crops (`17` storms; `204` matched from `207` scanned) | Separate `IMD_3min` (`194`) & `JTWC_1min` (`201`) | [TRAINING_CORPUS_SUMMARY.json](../reports/evaluation_sprint/D0/TRAINING_CORPUS_SUMMARY.json) |
| **M4A Adaptation** | ISRO MOSDAC `3RIMG_L1C_SGP` (`56` new granules) | `55` calibrated crops (`8` new storms; `27/7/21`) | Separate `IMD_3min` & `JTWC_1min` | [M4A_FINAL_REPORT.md](../reports/evaluation_sprint/M4A/M4A_FINAL_REPORT.md) |
| **M4B Development Pool** | D0 `train+val` (`14`) + M4A `train+val` (`5`) | `180` crops (`19` development storms, 3-fold storm-grouped CV) | JTWC `1-min` (`USA_WIND`) | [M4B_FINAL_REPORT.md](../reports/evaluation_sprint/M4B/M4B_FINAL_REPORT.md) |
| **M5A / M5B Evaluation** | ISRO MOSDAC `3RIMG_L1C_SGP` (`70` new granules) | `69` usable crops (`7` storms); **M5B frozen test:** `50` crops (`5` storms, `21` $\ge 64\text{ kt}$) | JTWC `1-min` (`69/69` = 100%) | [M5A_FINAL_REPORT.md](../reports/evaluation_sprint/M5A/M5A_FINAL_REPORT.md), [M5B_FINAL_REPORT.md](../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md) |
| **DATASET_B_IMD** | NOAA IBTrACS v04r01 (`NEWDELHI_WIND`) | `8,590` sequences (`393` storms; `9,467` obs / `405` storms in v4.3b audit) | IMD `3-min` (kt) | [TRAINING_CORPUS_SUMMARY.json](../reports/evaluation_sprint/D0/TRAINING_CORPUS_SUMMARY.json), [IMD_WIND_DATASET_SUMMARY.json](../reports/scientific/v4_3b/IMD_WIND_DATASET_SUMMARY.json) |
| **Module B Track (`B0–B3`)** | NOAA IBTrACS v04r01 (1980–2024) | `1,216` test windows (`51` active / `72` partition storms) | Geodesic `dx/dy` (km) | [MODULE_B_BASELINE_RESULTS.json](../reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json) |
| **Module B Wind (`V4.2B`)** | NOAA IBTrACS v04r01 (`USA_WIND`) | `9,130` 3-hourly windows (`261` storms) | JTWC `1-min` (kt) | [WIND_DATASET_READINESS.json](../reports/scientific/v4_2b/WIND_DATASET_READINESS.json) |

Full table: [final_submission/F1/DATASET_AND_SPLITS_TABLE.md](../final_submission/F1/DATASET_AND_SPLITS_TABLE.md).

---

## 4. `DataResolver` Architecture & On-Demand Python Retrieval

Implemented in [src/vayumarg/data/resolver.py](../src/vayumarg/data/resolver.py), assets resolve strictly in priority order:

```text
1. C: Local Core  -->  2. D:\VAYUMARG_ARCHIVE\  -->  3. HF Research Archive (permitted prefixes only)  -->  4. OfflineAssetUnavailableError
```

*(Runtime `DataResolver` status tokens (`HF_PRIVATE_ARCHIVED`, etc.) and file-compatibility checks in `src/vayumarg/data/resolver.py` are preserved unchanged.)*

### Restricted Asset Rules & Model Checkpoints
- **Raw MOSDAC Boundary (`RESTRICTED_MOSDAC_PREFIXES`):** `350` raw ISRO/MOSDAC files (`26,909,034,061` bytes) reside **exclusively** on `D:\VAYUMARG_ARCHIVE\mosdac_raw\`. They are never uploaded to GitHub or Hugging Face, and `DataResolver` permanently blocks HF downloads for restricted MOSDAC prefixes.
- **Model Checkpoints:** On authorized local research workstations, `49` verified checkpoints (`42` production/registry + `6` M4B finalists + `1` M3 reference) are retained locally or resolved from `D:\`, while `43` non-production candidate files (`.pt`/`.pkl`) reside in the Hugging Face Research Archive. Public GitHub contains **zero** binary model weights.

### Selective Retrieval Example (`hf_hub_download` + SHA-256 Check)

No authentication token is required while the Hugging Face repositories remain temporarily open for evaluation (or use `hf auth login` / `HF_TOKEN` when accessing private archives):

```python
import hashlib
from huggingface_hub import hf_hub_download

REPO_ID = "XrystalAbyss/Vayumarg-Research-Archive"
DATA_REVISION = "d53be691a4fffbaaf4a75f4d336162b1dbfa2a24"
FILENAME = "data/processed/satellite/insat_l1c_crops_d0_metadata.csv"
EXPECTED_SHA256 = "0d8a319dd3d70b89c04f6e56c7dc73bdfefe5c40df7e0d7b6fa7bf0149b4375a"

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

assert h.hexdigest() == EXPECTED_SHA256
print(f"Verified asset ready: {local_path}")
```

*(Note: Larger HDF5 files such as `data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5` are ~`14.95 GB`; prefer `D:\VAYUMARG_ARCHIVE\hf_research\` when mounted to avoid multi-gigabyte cache downloads.)*

---

## 5. Reproduction Levels & Rights Notice

- **Level A (Public Source Inspection):** Read code, manifests, scientific contracts, and `final_submission/F1/`.
- **Level B (Public Lightweight CI Tests):** Runs `153` isolated unit/contract tests + `23` synthetic PostGIS tests + frontend lint/build with zero private data.
- **Level C (Full Research Environment):** Local `49` checkpoints + `D:\VAYUMARG_ARCHIVE\` + Hugging Face Research Archive + populated PostGIS (`1,860` storms).
- **Licensing Boundary:** VAYUMARG's [MIT License](../LICENSE) covers only source code and project-authored documentation; third-party datasets, derived INSAT imagery, and trained model weights remain governed by upstream provider terms ([THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)).
