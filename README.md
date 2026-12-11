<div align="center">

# VAYUMARG 4.0

AI/ML research platform for North Indian Ocean tropical cyclone intensity estimation, nowcasting, and short-range track and wind forecasting.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-0F4C81?style=flat-square)](https://www.python.org/)
[![Code License: MIT](https://img.shields.io/badge/Code_License-MIT-475569?style=flat-square)](LICENSE)
[![HF Evaluation Dataset](https://img.shields.io/badge/HuggingFace-Evaluation_Dataset-0EA5E9?style=flat-square)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset)
[![HF Research Archive](https://img.shields.io/badge/HuggingFace-Research_Archive-0284C7?style=flat-square)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive)

[Start Here](docs/START_HERE.md) · [Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md) · [Datasets](docs/DATA_AVAILABILITY.md) · [Results](final_submission/F1/VERIFIED_RESULTS_TABLE.md) · [Reproducibility](docs/REPRODUCIBILITY.md) · [Limitations](docs/SCIENTIFIC_LIMITATIONS.md)

</div>

---

<p align="center">
  <img src="docs/demo/assets/screenshots/01_atlas_landing_screen.png" alt="VAYUMARG 4.0 Overview Dashboard" width="92%" />
  <br/>
  <sub>VAYUMARG Overview Dashboard showing Arabian Sea track replay (T &le; T0) and +24h B3 hybrid track projection for Cyclone Biparjoy.</sub>
</p>

---

## Overview

Tropical cyclones in the Bay of Bengal (`BOB`) and Arabian Sea (`ARB`) exhibit rapid intensification and short basin transit times, while operational `INSAT-3DR` / `INSAT-3DS` imagery differs sensorially from global IR benchmarks (`NASA`, `TCIR`) and agency wind standards differ (`JTWC` 1-min vs. `IMD` 3-min).

VAYUMARG 4.0 provides a retrospective research and decision-support workbench built on a **FastAPI** backend, **React 19 / CesiumJS** interface, **PostgreSQL 16 + PostGIS** spatial store, and three-tier `DataResolver` under strict causal and convention-isolation safeguards.

---

## Three Decoupled Modules

- **Module A — Satellite Vision:** Production ResNet-18 IR intensity baseline (`satellite_cnn`), `+3h` Earth-fixed ConvLSTM nowcasting (`Suite B`), and experimental `IR1+WV` INSAT-3DR L1C domain transfer (`ExpB`, `ExpC`). Enforces `3RIMG_L1C_SGP` vs. `3RIMG_L1B_STD` compatibility (`HTTP 422`) and outputs native **JTWC 1-min** sustained wind (kt).
- **Module B — Track & Wind:** Causal `+6h`, `+12h`, and `+24h` trajectory baselines (`B0`–`B3` Hybrid Residual) and wind models (`W0`, `W2` CLIPER-Ridge, `EXP-W1`, `M3_LightGBM_v2`, `M3_CompactGRU_v2`). Strictly decoupled from Module A; keeps **JTWC 1-min** and **IMD 3-min** winds separate (`0.88` conversion prohibited).
- **Data Module:** 10 UI subviews across 6 non-summed dataset profiles, immutable SHA-256 checkpoint registry (`49` verified local checkpoints), and live storage provenance (`LOCAL_CORE`, `EXTERNAL_ARCHIVED`, `HF_PRIVATE_ARCHIVED` code token, `UNAVAILABLE`).

---

## Verified Research Highlights

- **M5B Unseen INSAT-3DR Transfer (5 storms, 50 crops, 1-min JTWC):** Experimental 3-seed ensemble `ExpC` achieved `16.1828 kt` MAE vs. `18.1254 kt` (`ExpB`) and `20.7280 kt` (zero-shot `M3_A3`), but retains `23.2822 kt` MAE (`-19.50 kt` bias) on &ge;64 kt storms and remains non-production ([M5B Report](reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md)).
- **Causal Track Forecasting (51 unseen storms, 1,216 windows):** `B3_Hybrid_Residual` reached `33.31 km` (`+6h`), `70.62 km` (`+12h`), and `158.06 km` (`+24h`) mean error ([Module B Results](reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json)).
- **Wind Forecasting Baselines:** `M3_LightGBM_v2` achieved `9.260 kt` MAE at `+24h` on `59` IMD 3-min test storms ([M3 Results](reports/evaluation_sprint/M3/MODEL_B_RESULTS.json)); `W2_CLIPER_Ridge` achieved `9.72 kt` MAE at `+24h` on `39` `V4.2B` 1-min storms ([Wind Comparison](reports/scientific/v4_2b/WIND_BASELINE_COMPARISON.json)).
- **Independent Verification:** All `5/5` public GitHub Actions CI jobs pass on a clean clone; full authorized local regression (`v4.0.0-research-demo-rc1`) passed `731/752` (`0` failed, `21` skipped legacy `C:` path guards).

---

## Architecture

VAYUMARG separates frontend visualization (`React 19` + `CesiumJS`), `10` FastAPI routers, decoupled Module A and Module B engines, loopback PostGIS (`127.0.0.1:5433`), and three-tier `DataResolver` storage (`C: Local Core` &rarr; `D:\VAYUMARG_ARCHIVE\` &rarr; Hugging Face).

See [docs/architecture/SYSTEM_ARCHITECTURE.md](docs/architecture/SYSTEM_ARCHITECTURE.md) for system diagrams and database schemas.

---

## Quick Start

Fresh public clones include full source code, manifests, lightweight fixtures, and documentation (no binary `.pt`/`.pkl` weights or `.h5` archives):

```bash
# Python environment (locked CUDA 12.4 via uv, or CPU pip in docs/SETUP.md)
uv sync --locked --extra dev --extra wind

# Frontend lint and production build
cd frontend && npm ci && npx oxlint src && npm run build && cd ..

# Synthetic PostGIS database for integration tests (127.0.0.1:5433)
cp .env.example .env && docker compose up -d vayumarg-db && alembic upgrade head
```

---

## Public Hugging Face Datasets

- **Evaluation Dataset (Recommended):** [XrystalAbyss/Vayumarg-Evaluation-Dataset](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset) — public evaluation manifests, NOAA IBTrACS v04r01 NIO tracks, storm-disjoint Module B splits, frozen aggregate reports, and replay fixtures.
- **Full Research Archive (Temporarily Public for Academic Review):** [XrystalAbyss/Vayumarg-Research-Archive](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive) — `2,563` archived research files (`21.37 GB`, revision `d53be691...`); governed by upstream third-party and MOSDAC restrictions (`0` raw MOSDAC granules).
- **External-Only Raw MOSDAC:** `350` raw ISRO/MOSDAC granules (`26.909 GB`) reside solely on external local storage (`D:\VAYUMARG_ARCHIVE\mosdac_raw\`) and are never hosted on GitHub or Hugging Face. Mandatory credit: *Data Source: MOSDAC/SAC/ISRO, https://mosdac.gov.in*.

---

## Evaluator Navigation

| Topic | Guide |
|---|---|
| **Start Here** | [docs/START_HERE.md](docs/START_HERE.md) &middot; [docs/SETUP.md](docs/SETUP.md) |
| **System Architecture** | [docs/architecture/SYSTEM_ARCHITECTURE.md](docs/architecture/SYSTEM_ARCHITECTURE.md) |
| **Scientific Methods** | [docs/SCIENTIFIC_CONTRACTS.md](docs/SCIENTIFIC_CONTRACTS.md) &middot; [Model Summary](final_submission/F1/MODEL_ARCHITECTURE_SUMMARY.md) |
| **Datasets & Hugging Face** | [docs/DATA_AVAILABILITY.md](docs/DATA_AVAILABILITY.md) &middot; [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |
| **Model Results** | [Verified Results Table](final_submission/F1/VERIFIED_RESULTS_TABLE.md) &middot; [Evidence Index](reports/README.md) |
| **Reproducibility** | [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) &middot; [CI Workflow](.github/workflows/ci.yml) |
| **Research Limitations** | [docs/SCIENTIFIC_LIMITATIONS.md](docs/SCIENTIFIC_LIMITATIONS.md) &middot; [SECURITY.md](SECURITY.md) |

---

## Limitations, Governance & Citation

- **Non-Operational Status:** VAYUMARG 4.0 (`v4.0.0-eval.1` public evaluation release; `v4.0.0-research-demo-rc1` frozen local baseline; `0.1.0` Python package metadata) carries **no operational forecasting certification**. Official North Indian Ocean cyclone warnings are issued exclusively by IMD RSMC New Delhi.
- **Data Rights & License:** Original source code and authored documentation are licensed under the [MIT License](LICENSE). Third-party datasets (NOAA IBTrACS, NASA CC-BY-4.0, NTU TCIR, ISRO/MOSDAC, IMD) and trained weights are excluded per [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- **Citation:** See [CITATION.cff](CITATION.cff). Contributors: Ishaan Goyal (`@XrystalAbyss`) and Team VortexA — SIH 2026.
