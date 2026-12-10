<div align="center">

# VAYUMARG 4.0

### North Indian Ocean Tropical Cyclone Intelligence

Retrospective AI/ML research platform for North Indian Ocean (`BOB` & `ARB`) cyclone satellite intensity estimation, spatiotemporal cloud nowcasting, and causal `+6h`/`+12h`/`+24h` track and wind forecasting.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-0F4C81.svg?style=flat-square)](https://www.python.org/)
[![PyTorch 2.6](https://img.shields.io/badge/PyTorch-2.6-1B6CA8.svg?style=flat-square)](https://pytorch.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.162+-0284C7.svg?style=flat-square)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19.3-0EA5E9.svg?style=flat-square)](https://react.dev/)
[![PostGIS 3.4](https://img.shields.io/badge/PostGIS-3.4-0369A1.svg?style=flat-square)](https://postgis.net/)
[![Scope: Research Demo](https://img.shields.io/badge/Scope-Scientific_Research_Demo-334155.svg?style=flat-square)](EVALUATOR_GUIDE.md)
[![Code License: MIT](https://img.shields.io/badge/Code_License-MIT-475569.svg?style=flat-square)](LICENSE)

[![HF Evaluation Dataset](https://img.shields.io/badge/HuggingFace-Evaluation_Dataset-0EA5E9.svg?style=flat-square)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset)
[![HF Research Archive](https://img.shields.io/badge/HuggingFace-Research_Archive-0284C7.svg?style=flat-square)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive)

[Evaluator Guide](EVALUATOR_GUIDE.md) · [Setup](SETUP.md) · [Reproducibility](REPRODUCIBILITY.md) · [Data & Hugging Face](DATA_AVAILABILITY.md) · [Third-Party Notices](THIRD_PARTY_NOTICES.md) · [Limitations](SCIENTIFIC_LIMITATIONS.md) · [Docs Index](docs/README.md)

</div>

---

> [!IMPORTANT]
> **Scientific Research & Non-Operational Disclaimer**
> VAYUMARG 4.0 is an experimental research and retrospective decision-support prototype (`HUMAN_ACCEPTANCE_DEFERRED`). It has **no operational forecasting certification** and must **never** be used for real-time cyclone warnings or disaster response. Official North Indian Ocean tropical cyclone warnings are issued exclusively by the **India Meteorological Department (IMD)** RSMC New Delhi.

---

## Project at a Glance

- **Problem:** North Indian Ocean (`BOB` Bay of Bengal & `ARB` Arabian Sea) cyclones exhibit rapid intensification and short basin transit times while operational `INSAT-3DR` / `INSAT-3DS` imagery differs sensorially from global IR benchmarks (`NASA` / `TCIR`) and agency wind conventions differ (`JTWC` `1-min` vs `IMD` `3-min`).
- **What Is Implemented:** Modular **FastAPI** backend (`10` routers), **React 19 / Vite 8 / CesiumJS** interface, **PostgreSQL 16 + PostGIS** schema (`1,860` IBTrACS storms on `127.0.0.1:5433`), offline case-study replay (`BIPARJOY`, `REMAL`, `TAUKTAE`), `L1C_SGP` vs `L1B_STD` sensor compatibility guards (`HTTP 422`), and a three-tier `DataResolver`.
- **Start Here for Reviewers:** Read [EVALUATOR_GUIDE.md](EVALUATOR_GUIDE.md) for a concise 2-minute walkthrough of what runs on a fresh public clone versus external research storage.

---

## Visual Application Showcase

Verified VAYUMARG UI captures reviewed to exclude restricted ISRO/MOSDAC `INSAT-3DR` pixel imagery and workstation secrets:

| Overview Dashboard (`BIPARJOY`) | Trajectory Projection Lab (`Module B`) |
|:---:|:---:|
| <img src="docs/demo/assets/screenshots/01_atlas_landing_screen.png" alt="VAYUMARG Overview Dashboard" width="100%" /><br/><sub>Arabian Sea track replay (`T <= T0`) and `+24h` `B3` hybrid residual projection.</sub> | <img src="docs/screenshots/forecast_lab_1920x1080.png" alt="VAYUMARG Trajectory Projection Lab" width="100%" /><br/><sub>Causal `+6h`, `+12h`, and `+24h` forecast dispersion verified against subsequent best-track fixes.</sub> |
| **Scientific Model Observatory (`B0–B3`)** | **Data Module Overview (`6` Source Profiles)** |
| <img src="reports/demo/final_presentation_shots/1920-main-modelobs.png" alt="VAYUMARG Model Observatory" width="100%" /><br/><sub>Track error curves across `51` active test storms (`1,216` causal windows).</sub> | <img src="reports/demo/final_presentation_shots/1920-01-data-overview.png" alt="VAYUMARG Data Module Overview" width="100%" /><br/><sub>Six non-summed dataset cohorts (pre-E3E layout preview; E3E Gate 0 syncs M4A/M5B cohorts and live storage status).</sub> |

---

## Three Decoupled Modules

| Module | Core Responsibilities | Inputs & Scientific Contracts |
|---|---|---|
| **Module A — Satellite Vision** | Single-frame intensity (`satellite_cnn` ResNet-18 IR production baseline), nominal `+3h` ConvLSTM spatial nowcasting (`Suite B` Earth-fixed), and experimental `IR1+WV` INSAT-3DR L1C domain transfer (`ExpB`, `ExpC` 3-seed ensembles). | `NASA`/`TCIR` `1-min` & `INSAT-3DR` `3RIMG_L1C_SGP` crops (`TIR1`, `WV`); predicts native **JTWC `1-min` sustained wind (kt)**. |
| **Module B — Track & Wind** | Short-range **`+6h`, `+12h`, `+24h` only** track forecasting (`B0`, `B1` Geodesic, `B2` GRU, `B3` Hybrid Residual) and wind baselines (`W0`, `W2` CLIPER-Ridge, `EXP-W1`, `M3_LightGBM_v2`, `M3_CompactGRU_v2`). **Never consumes Module A outputs.** | `T=8` 3-hourly IBTrACS v04r01 fixes; strictly separates **JTWC `1-min`** vs **IMD `3-min`** labels (`0.88` conversion banned). |
| **Data Module (`#data-module`)** | `10` UI subviews across `6` non-summed dataset profiles, immutable checkpoint SHA-256 registry, and three-tier `DataResolver`. | Exposes `LOCAL_CORE`, `EXTERNAL_ARCHIVED`, `HF_PRIVATE_ARCHIVED` (code status token), and `UNAVAILABLE`. |

```mermaid
flowchart TB
    UI["React 19 + Vite 8 + CesiumJS SPA<br/>Overview · Replay · Sat Lab · Model Obs · Data Module"]
    API["FastAPI Backend (10 Routers)<br/>/v1/* · /api/ml/* · /api/datamodule/* · /api/replay/*"]

    subgraph MA["Module A (Decoupled)"]
        CNN["satellite_cnn / M3_A3 / ExpC<br/>(JTWC 1-min Intensity)"]
        CLSTM["ConvLSTM<br/>(+3h Suite B Field)"]
    end

    subgraph MB["Module B (Strictly Decoupled from Module A)"]
        TRK["Track: B0 / B1 / B2 GRU / B3 Hybrid<br/>(+6h, +12h, +24h Only)"]
        WND["Wind: W0 / W2 CLIPER / EXP-W1 / IMD LGBM & GRU<br/>(1-min & 3-min Kept Separate)"]
    end

    DM["Data Module & Registry<br/>6 Non-Summed Profiles · 49 Checkpoints"]

    subgraph STORAGE["Three-Tier DataResolver + PostGIS"]
        C["1. C: Local Core<br/>(Manifests · Demo Crops · Local Checkpoints)"]
        D["2. External Archive (D:)<br/>(HF Research Mirror + 350 Raw MOSDAC)"]
        HF["3. Hugging Face Datasets<br/>(Permitted Assets Only @ d53be691)"]
        DB[("Docker PostGIS 3.4<br/>127.0.0.1:5433 (Loopback)")]
    end

    UI --> API --> MA & MB & DM & DB
    MA & MB & DM --> C --> D --> HF
```

---

## Verified Research Results

Cohorts differ in storm sets, sensors, and wind averaging periods; **do not merge cross-cohort results into a single leaderboard**. Complete evidence tables live in [VERIFIED_RESULTS_TABLE.md](final_submission/F1/VERIFIED_RESULTS_TABLE.md).

### 1. Module A — Frozen M5B INSAT-3DR L1C Holdout (`5` Unseen Storms, `50` Crops, `1-min` JTWC)
*(Evaluated once in frozen [M5B_FINAL_REPORT.md](reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md))*

| Model | Role | Overall MAE (kt) | RMSE (kt) | Bias (kt) | $\ge 64\text{ kt}$ MAE (`n=21`) | 4 Final-Track Storms (`n=40`) |
|---|---|---:|---:|---:|---:|---:|
| `M3_A3_resnet18_ir1_wv_seed42` | Zero-Shot Baseline | `20.7280` | `25.6898` | `-18.5957` | `31.8569` | `18.9961` |
| `ExpB_ResNet18_IR_WV_PartialFT_Bal` | Experimental (3-Seed) | `18.1254` | `22.3728` | `-10.0117` | `24.8612` | `18.8607` |
| **`ExpC_ResNet18_IR_WV_BoundedFullFT`** | **Experimental Opt-In (NOT Prod)** | **`16.1828`** | **`21.2052`** | `-12.7984` | **`23.2822`** | **`16.0983`** |

> [!WARNING]
> While `ExpC` improves over zero-shot `M3_A3`, it retains **`23.2822 kt` MAE** (`-19.5037 kt` bias) on $\ge 64\text{ kt}$ cyclones across `n=5` test storms (one provisional: `ARNAB`). Operational promotion was explicitly rejected; `satellite_cnn` remains the production baseline (`10.00 kt` MAE on `414` NASA frames).

### 2. Module B — Causal Track (`1,216` Windows, `51` Active Test Storms) & Wind Baselines

| Task / Cohort | Champion / Baseline | `+6h` | `+12h` | `+24h` | Evidence |
|---|---|---:|---:|---:|---|
| **Track Mean Error (km)** | `B3_Hybrid_Residual` (`B1` / `B2` / `B0`) | `33.31` (`35.32` / `42.19` / `97.51`) | `70.62` (`78.27` / `89.77` / `193.84`) | **`158.06`** (`180.49` / `239.35` / `388.47`) | [MODULE_B_BASELINE_RESULTS.json](reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json) |
| **IMD 3-min Wind MAE (kt)** (`59` Test Storms) | `M3_LightGBM_v2` (3-seed) / `M3_CompactGRU_v2` | `3.050` / `3.180` | `5.584` / `5.925` | **`9.260`** / `10.048` | [MODEL_B_RESULTS.json](reports/evaluation_sprint/M3/MODEL_B_RESULTS.json) |
| **JTWC 1-min Wind MAE (kt)** (`V4.2B`, `39` Storms) | `EXP-W1` / `W2_CLIPER_Ridge` / `W0` | `2.49` / `2.74` / `3.33` | `5.10` / `5.25` / `6.55` | `9.91` / **`9.72`** / `12.16` | [WIND_BASELINE_COMPARISON.json](reports/scientific/v4_2b/WIND_BASELINE_COMPARISON.json) |

---

## Quick Start & Reproducibility Tiers

Public GitHub clones include full source code, manifests, lightweight fixtures, and docs (**no** `.pt`/`.pkl` weights or `.h5` datasets):

```bash
# 1. Python dependencies (locked CUDA 12.4 via uv, or portable CPU pip in SETUP.md)
uv sync --locked --extra dev --extra wind
# CPU-only evaluation alternative:
# python -m venv .venv && source .venv/bin/activate
# pip install -e ".[dev,test]" --extra-index-url https://download.pytorch.org/whl/cpu

# 2. Frontend lint & production build
cd frontend && npm ci && npx oxlint src && npm run build && cd ..

# 3. Synthetic PostGIS integration setup (loopback 127.0.0.1:5433)
cp .env.example .env && docker compose up -d vayumarg-db && alembic upgrade head
```

- **Level A / B (Fresh Public Clone):** Code inspection, `153` isolated unit/contract tests, `23` synthetic PostGIS integration tests, and frontend `oxlint` + `vite build`.
- **Level C (Authorized Workstation):** Requires `49` local checkpoints, `18` active INSAT demo crops, `D:\VAYUMARG_ARCHIVE\`, HF Research Archive access, and populated PostGIS (`731/752` local full regression; see [SETUP.md](SETUP.md) & [REPRODUCIBILITY.md](REPRODUCIBILITY.md)).

---

## Datasets, Hugging Face Repositories & Restrictions

| Tier | Location / URL | Role & Contents | Access & Licensing Terms |
|---|---|---|---|
| **1. Public Evaluation Dataset** | **[`XrystalAbyss/Vayumarg-Evaluation-Dataset`](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset)** | Clean open evaluation manifests, NOAA IBTrACS v04r01 NIO CSV, Module B splits, aggregate frozen evaluation reports, and Biparjoy fixture | **Public** (`private=False`); per-source open metadata (`U.S. Public Domain`, `CC-BY-4.0`, `MIT` docs) |
| **2. Full Research Archive** | **[`XrystalAbyss/Vayumarg-Research-Archive`](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive)** | Complete derived research collection (`2,563` files / `21,369,358,031` bytes at revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`): NASA JPGs, TCIR HDF5s, INSAT crops, candidate weights | **Temporarily Public for Academic Review** — subject to strict upstream source & MOSDAC restrictions (**0** raw MOSDAC granules) |
| **3. Raw MOSDAC Granules** | `D:\VAYUMARG_ARCHIVE\mosdac_raw\` *(External Physical Drive Only)* | `350` raw ISRO/MOSDAC `INSAT-3DR` / `INSAT-3DS` `3RIMG_L1B_STD` & `3RIMG_L1C_SGP` HDF5 files (`26,909,034,061` bytes) | **External Local Only** — permanently excluded from GitHub & Hugging Face |

> [!CAUTION]
> **Third-Party Data Rights & ISRO/MOSDAC Policy (Guidelines Section 4):**
> Public visibility of `XrystalAbyss/Vayumarg-Research-Archive` for academic evaluation does **not** grant downstream redistribution or commercial rights over NTU TCIR HDF5 archives (`BoyoChen/TCIR` MIT applies to code only), MOSDAC-derived INSAT-3DR crop HDF5/NumPy arrays, or trained weights. Mandatory ISRO credit line: *"Data Source: MOSDAC/SAC/ISRO, https://mosdac.gov.in"*. Full terms: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

## Version Identity & Verification

- **Version Reconciliation:** Python distribution metadata in [pyproject.toml](pyproject.toml) remains `0.1.0` for editable-install compatibility; the frozen local research baseline is annotated tag `v4.0.0-research-demo-rc1` (`b843ed0`, unpublished locally); the sanitized public GitHub evaluation release tag on `main` is `v4.0.0-eval.1`.
- **Public GitHub Actions CI ([ci.yml](.github/workflows/ci.yml)):** All **`5/5`** jobs (`Public Isolated Unit Tests`, `Scientific Contracts, Causality & Frozen Evidence`, `Frontend Lint & Vite Production Build`, `PostGIS Synthetic Integration Tests`, `Documentation Links & Security Hygiene Checks`) verify clean-clone reproducibility.
- **Full Local Authorized Suite (`E3E-R`):** **`752` collected, `731` passed, `0` failed, `21` skipped** (`293.38s` with populated `vayumarg-postgis` & `D:\VAYUMARG_ARCHIVE\`; `21` skipped are legacy `C:`-path guards).

---

## Documentation Index

| Document | Focus |
|---|---|
| [EVALUATOR_GUIDE.md](EVALUATOR_GUIDE.md) | 2-minute reviewer walkthrough of implemented scope, fresh-clone checks, and frozen metrics |
| [SETUP.md](SETUP.md) & [REPRODUCIBILITY.md](REPRODUCIBILITY.md) | Python (`uv` / CPU `pip`), Frontend build, PostGIS setup, Windows launcher, and public CI test suites |
| [DATA_AVAILABILITY.md](DATA_AVAILABILITY.md) & [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | Non-summed cohorts, `DataResolver`, HF dataset access, and MOSDAC / TCIR / NASA / IBTrACS / IMD rights |
| [SCIENTIFIC_LIMITATIONS.md](SCIENTIFIC_LIMITATIONS.md) & [SECURITY.md](SECURITY.md) | High-intensity bias, sample-size bounds, loopback architecture, and unresolved local DB credential notice |
| [docs/README.md](docs/README.md) & [final_submission/F1/](final_submission/F1/PROJECT_TECHNICAL_FACTS.md) | Full technical evidence index, model cards, and repository contracts |

---

## References, Citation & License

- **Citation File:** [CITATION.cff](CITATION.cff) (`version: 4.0.0-eval.1`)
- **Primary Upstream Datasets:** NOAA/NCEI IBTrACS v04r01 (`DOI: 10.25921/82ty-9e16`; Knapp et al., 2010 `10.1175/2009BAMS2755.1`), IMD RSMC New Delhi (`https://rsmcnewdelhi.imd.gov.in/`), NASA IMPACT (`DOI: 10.34911/rdnt.xs53up`, `CC-BY-4.0`), NTU TCIR (Chen et al., 2018 `10.1145/3219819.3219926`; 2019 `10.1175/WAF-D-18-0136.1`), and ISRO/MOSDAC (`https://mosdac.gov.in`).
- **Contributors & Acknowledgements:** **Ishaan Goyal** ([`@XrystalAbyss`](https://github.com/XrystalAbyss)) and **Team VortexA — SIH 2026**.
- **License:** VAYUMARG original source code and project-authored documentation are licensed under the [MIT License](LICENSE). Third-party assets and weights are excluded per [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
