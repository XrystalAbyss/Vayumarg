<div align="center">

# VAYUMARG 4.0

### North Indian Ocean Cyclone Intelligence

AI/ML research and retrospective decision-support platform for North Indian Ocean tropical cyclone intensity estimation, spatiotemporal nowcasting, and causal short-range track and wind forecasting.

[![Python 3.12](https://img.shields.io/badge/Python-3.12-0F4C81.svg?style=flat-square)](https://www.python.org/)
[![PyTorch 2.6](https://img.shields.io/badge/PyTorch-2.6-1B6CA8.svg?style=flat-square)](https://pytorch.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.162+-0284C7.svg?style=flat-square)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19.3-0EA5E9.svg?style=flat-square)](https://react.dev/)
[![PostGIS 3.4](https://img.shields.io/badge/PostGIS-3.4-0369A1.svg?style=flat-square)](https://postgis.net/)
[![Scope: Research Demo](https://img.shields.io/badge/Scope-Scientific_Research_Demo-334155.svg?style=flat-square)](REPRODUCIBILITY.md)
[![Code License: MIT](https://img.shields.io/badge/Code_License-MIT-475569.svg?style=flat-square)](LICENSE)

[![HF Evaluation Dataset](https://img.shields.io/badge/HuggingFace-Public_Evaluation_Dataset-0EA5E9.svg?style=flat-square)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset)
[![HF Research Archive](https://img.shields.io/badge/HuggingFace-Full_Research_Archive-0284C7.svg?style=flat-square)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive)

[Documentation Index](docs/README.md) · [Setup Guide](SETUP.md) · [Reproducibility](REPRODUCIBILITY.md) · [Data & Hugging Face](DATA_AVAILABILITY.md) · [Evaluation Dataset (HF)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset) · [Research Archive (HF)](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive) · [Limitations](SCIENTIFIC_LIMITATIONS.md) · [Evidence Package](final_submission/F1/PROJECT_TECHNICAL_FACTS.md)

</div>

---

> [!IMPORTANT]
> **Scientific Research & Non-Operational Disclaimer**
> VAYUMARG 4.0 (`v4.0.0-research-demo-rc1`, `HUMAN_ACCEPTANCE_DEFERRED`) is an experimental research and retrospective demonstration platform. It carries **no operational forecasting certification** and must **never** be used for real-time cyclone warning issuance or disaster management. Official tropical cyclone bulletins and warnings for the North Indian Ocean are issued exclusively by the **India Meteorological Department (IMD)** RSMC New Delhi.

---

## Visual Application Showcase

All previews below are verified captures from the VAYUMARG interface reviewed to exclude restricted ISRO/MOSDAC INSAT-3DR pixel imagery and personal workstation metadata. Satellite Laboratory imagery canvases containing ISRO INSAT-3DR brightness-temperature crops remain local/external only.

| Overview Dashboard (`BIPARJOY`) | Trajectory Projection Lab (`Module B`) |
|:---:|:---:|
| <img src="docs/demo/assets/screenshots/01_atlas_landing_screen.png" alt="VAYUMARG Overview Dashboard" width="100%" /><br/><sub>Atlas landing view showing Arabian Sea track trajectory and `+24h` `B3` hybrid projection.</sub> | <img src="docs/screenshots/forecast_lab_1920x1080.png" alt="VAYUMARG Trajectory Projection Lab" width="100%" /><br/><sub>Causal track projection (`T <= T0`) across `+6h`, `+12h`, and `+24h` horizons with cone dispersion.</sub> |
| **Scientific Model Evaluation (`Model Observatory`)** | **Data Module (`6` Dataset Families Overview)** |
| <img src="reports/demo/final_presentation_shots/1920-main-modelobs.png" alt="VAYUMARG Model Observatory" width="100%" /><br/><sub>Frozen `B0–B3` track error curves across `51` active unseen storms (`1,216` windows).</sub> | <img src="reports/demo/final_system_audit/1920-01-overview.png" alt="VAYUMARG Data Module Overview" width="100%" /><br/><sub>Pre-E3E Data Module layout comparing source cohorts; E3E Gate 0 adds M4A/M5B cohorts and live storage badges.</sub> |
| **AI Model Lab (`SHA-256` Release Ledger)** | **Scientific Protocol (`T <= T0` Framework)** |
| <img src="docs/screenshots/ai_model_lab_release_ledger.png" alt="VAYUMARG AI Model Lab Ledger" width="100%" /><br/><sub>Immutable checkpoint registry verification and cross-domain INSAT telemetry ledger.</sub> | <img src="reports/demo/final_presentation_shots/1920-main-evidence.png" alt="VAYUMARG Scientific Evidence Framework" width="100%" /><br/><sub>Interactive scientific methodology view enforcing zero lookahead leakage and convention locks.</sub> |

---

## Project at a Glance

Tropical cyclones in the **North Indian Ocean (`BOB` Bay of Bengal and `ARB` Arabian Sea)** present severe coastal hazards driven by rapid intensification, monsoonal asymmetry, and short basin transit times. VAYUMARG 4.0 provides an auditable engineering workbench to test vision-based intensity models alongside kinematic trajectory baselines under strict causality and wind-convention controls.

- **Implemented Capabilities:** End-to-end FastAPI backend (`10` modular routers), React/Vite/CesiumJS 3D/2D Studio, PostgreSQL/PostGIS (`1,860` IBTrACS storms on `127.0.0.1:5433`), offline demonstration replay (`BIPARJOY`, `REMAL`, `TAUKTAE`), INSAT `3RIMG_L1C_SGP` vs `3RIMG_L1B_STD` compatibility gating (`HTTP 422`), and a three-tier `DataResolver`.
- **Scope Classification:** Retrospective research and demonstration release candidate (`v4.0.0-research-demo-rc1`, `HUMAN_ACCEPTANCE_DEFERRED`)—not an operational ingestion or advisory pipeline.

---

## Three Decoupled Modules

| Module | Core Responsibilities | Primary Inputs & Output Contracts |
|---|---|---|
| **Module A — Satellite Vision** | Single-frame TC intensity estimation (`satellite_cnn` ResNet-18 IR production baseline), nominal `+3h` ConvLSTM cloud-field nowcasting (Suite B Earth-fixed), and experimental TCIR-to-INSAT L1C transfer (`ExpB`, `ExpC` 3-seed ensembles). | NASA/TCIR `1-min` & INSAT `3RIMG_L1C_SGP` crops (`TIR1`, `WV`); outputs native **JTWC `1-min` sustained wind (kt)**. |
| **Module B — Track & Wind** | Short-range **`+6h`, `+12h`, `+24h` only** trajectory prediction (`B0`, `B1` Geodesic, `B2` Track GRU, `B3` Hybrid Residual champion) and wind baselines (`W0`, `W2` CLIPER, `EXP-W1`, `M3_LightGBM_v2`, `M3_CompactGRU_v2`). **Never consumes Module A outputs.** | `T=8` 3-hourly IBTrACS v04r01 kinematic fixes; preserves **JTWC `1-min`** vs **IMD `3-min`** labels separately (`0.88` factor prohibited). |
| **Data Module (`#data-module`)** | `10` synchronized UI subviews and `6` dataset profiles (`nasa_tropical_cyclone`, `tcir`, `ibtracs`, `insat3dr_l1c`, `imd_rsmc`, `module_b_windows`) tracking non-summed cohorts, splits, EDA, and live storage provenance. | `LOCAL_CORE`, `EXTERNAL_ARCHIVED`, `HF_PRIVATE_ARCHIVED`, and `UNAVAILABLE` resolution statuses. |

---

## System Architecture

```mermaid
flowchart TB
    UI["React 19 + Vite 8 + CesiumJS SPA<br/>Overview · Replay · Sat Lab · Model Obs · Data Module (10 subviews)"]
    API["FastAPI Backend (10 Routers)<br/>/v1/* · /api/ml/* · /api/datamodule/* · /api/replay/*"]

    subgraph MA["Module A (Decoupled)"]
        CNN["satellite_cnn / M3_A3 / ExpC<br/>(JTWC 1-min Intensity)"]
        CLSTM["ConvLSTM<br/>(+3h Suite B Field)"]
    end

    subgraph MB["Module B (Strictly Decoupled from Module A)"]
        TRK["Track: B0 / B1 Geodesic / B2 GRU / B3 Hybrid<br/>(+6h, +12h, +24h Only)"]
        WND["Wind: W0 / W2 CLIPER / EXP-W1 / IMD LGBM & GRU<br/>(1-min & 3-min Kept Separate)"]
    end

    DM["Data Module & Registries<br/>6 Profiles · Non-Summed Cohorts · 49 SHA-256 Checkpoints"]

    subgraph STORAGE["Three-Tier DataResolver + PostGIS"]
        C["1. C: Local Core<br/>(Manifests · Demo Crops · Local Checkpoints)"]
        D["2. External Archive (D:)<br/>(2,563 HF Research + 350 Raw MOSDAC)"]
        HF["3. Private Hugging Face<br/>(Permitted Assets Only @ d53be691)"]
        DB[("Docker PostGIS 3.4<br/>127.0.0.1:5433 (Loopback Only)")]
    end

    UI --> API
    API --> MA
    API --> MB
    API --> DM
    API --> DB
    MA --> C
    MB --> C
    DM --> C
    C -->|if absent locally| D
    D -->|if HF-permitted & disconnected| HF
```

---

## Verified Research Results

Evaluation cohorts differ in storm sets, sensors, and wind averaging standards; **cross-cohort numbers must not be summed or merged into a single leaderboard**. Complete frozen tables reside in [final_submission/F1/VERIFIED_RESULTS_TABLE.md](final_submission/F1/VERIFIED_RESULTS_TABLE.md).

### 1. Module A — Frozen M5B INSAT-3DR L1C Holdout (`5` Unseen Storms, `50` Crops, `1-min` JTWC)
*(Evaluated once in frozen [M5B_FINAL_REPORT.md](reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md); not rerun or used for tuning)*

| Model | Cohort | Overall MAE (kt) | RMSE (kt) | Bias (kt) | $\ge 64\text{ kt}$ MAE (`n=21`) | 4 Final-Track Storms MAE (`n=40`) | Status |
|---|---|---:|---:|---:|---:|---:|---|
| `M3_A3_resnet18_ir1_wv_seed42` | Zero-Shot TCIR -> INSAT | `20.7280` | `25.6898` | `-18.5957` | `31.8569` | `18.9961` | Research Baseline |
| `ExpB_ResNet18_IR_WV_PartialFT_Bal` | 3-Seed Ensemble | `18.1254` | `22.3728` | `-10.0117` | `24.8612` | `18.8607` | Experimental (Rejected for Prod) |
| **`ExpC_ResNet18_IR_WV_BoundedFullFT`** | **3-Seed Ensemble** | **`16.1828`** | **`21.2052`** | `-12.7984` | **`23.2822`** | **`16.0983`** | **Experimental Opt-In (NOT Production)** |

> [!WARNING]
> While `ExpC` improved over zero-shot `M3_A3` on both the 5-storm and 4-storm cohorts, it retains **`23.2822 kt` MAE** (`-19.5037 kt` negative bias) on $\ge 64\text{ kt}$ cyclones. Immediate promotion of `ExpB` or `ExpC` was explicitly rejected; `satellite_cnn` remains the production baseline (`10.00 kt` MAE on `414` NASA test frames; `7.572`–`8.250 kt` MAE for `M3` models on `427` TCIR test frames).

### 2. Module B — Causal Track (`1,216` Windows, `51` Active Test Storms) & Wind Baselines

| Task / Cohort | Champion / Baseline | `+6h` | `+12h` | `+24h` | Reference |
|---|---|---:|---:|---:|---|
| **Track Mean Error (km)** | `B3_Hybrid_Residual` (`B1` Geodesic / `B2` GRU / `B0` Pers.) | `33.31` (`35.32` / `42.19` / `97.51`) | `70.62` (`78.27` / `89.77` / `193.84`) | **`158.06`** (`180.49` / `239.35` / `388.47`) | [MODULE_B_BASELINE_RESULTS.json](reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json) |
| **IMD 3-min Wind MAE (kt)** (`59` Test Storms) | `M3_LightGBM_v2` (3-seed ens) / `M3_CompactGRU_v2` | `3.050` / `3.180` | `5.584` / `5.925` | **`9.260`** / `10.048` | [MODEL_B_RESULTS.json](reports/evaluation_sprint/M3/MODEL_B_RESULTS.json) |
| **JTWC 1-min Wind MAE (kt)** (`V4.2B`, `39` Storms) | `EXP-W1` (Seed 100) / `W2_CLIPER_Ridge` / `W0_Persistence` | `2.49` / `2.74` / `3.33` | `5.10` / `5.25` / `6.55` | `9.91` / **`9.72`** / `12.16` | [WIND_BASELINE_COMPARISON.json](reports/scientific/v4_2b/WIND_BASELINE_COMPARISON.json) |

---

## Quick Start & Reproducibility Tiers

Public GitHub clones contain source code, configurations, manifests, and lightweight fixtures (**not** binary model weights or multi-gigabyte HDF5 datasets):

1. **Level A — Source & Evidence Inspection:** Works immediately from `git clone`.
2. **Level B — Publicly Reproducible Tests & Build:** Runs `153` isolated unit/scientific-contract/docs checks, `23` synthetic PostGIS integration checks, and frontend `oxlint` + `vite build`. **All `731` full-suite local tests do NOT run on a fresh public clone.**
3. **Level C — Full Authorized Research Environment:** Requires `49` local verified checkpoints, `18` active demo INSAT crops, `D:\VAYUMARG_ARCHIVE\`, private HF access, and populated PostGIS (`127.0.0.1:5433`).

```bash
# 1. Python setup (locked CUDA 12.4 via uv, OR portable CPU pip for evaluation — see SETUP.md)
uv sync --locked --extra dev --extra wind
# CPU-only clean venv alternative:
# python -m venv .venv && source .venv/bin/activate
# pip install -e ".[dev,test]" --extra-index-url https://download.pytorch.org/whl/cpu

# 2. Frontend build & lint
cd frontend && npm ci && npx oxlint src && npm run build && cd ..

# 3. Docker PostGIS (optional for synthetic DB integration; binds 127.0.0.1:5433)
cp .env.example .env && docker compose up -d vayumarg-db && alembic upgrade head
```

On an authorized Windows research machine (Level C), launch and stop the integrated studio with:
```powershell
.\start_vayumarg.ps1 -NoBrowser -Detach
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\stop_vayumarg.ps1 -Port 8000
```

---

## Datasets, Provenance & Hugging Face Repositories

VAYUMARG 4.0 research and evaluation data are organized across two complementary Hugging Face dataset repositories plus external-only raw satellite storage:

| Resource | Hugging Face / Storage Link | Role & Contents | Access & Governance Status |
|---|---|---|---|
| **1. Public Evaluation Dataset** *(Recommended for Evaluators)* | **[`XrystalAbyss/Vayumarg-Evaluation-Dataset`](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset)** | Clean public evaluation resource containing metadata, IBTrACS v04r01 NIO tracks, storm-disjoint Module B splits, frozen aggregate evaluation manifests (`M5B`, `P1.3E`, `P1.3F`, `V4.2B`, `V4.2D`), and public examples | **Public** (`private=False`); primary open evaluation resource (`U.S. Public Domain` / `MIT` metadata & `CC-BY-4.0` assets) |
| **2. Full Research Archive** | **[`XrystalAbyss/Vayumarg-Research-Archive`](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive)** | Complete derived research collection (`2,563` files / `21,369,358,031` bytes at pinned revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`): NASA CC-BY-4.0 frames, TCIR HDF5 archives (`20.23 GB`), INSAT-3DR L1C crop HDF5s, ConvLSTM `.npy` tensors, and `43` candidate checkpoints | **Temporarily Public for Academic Evaluation** (subject to strict third-party source terms and non-commercial / MOSDAC restrictions; `0` raw MOSDAC granules hosted) |
| **3. Raw MOSDAC Satellite Granules** | `D:\VAYUMARG_ARCHIVE\mosdac_raw\` *(External Physical Drive Only)* | `350` raw ISRO/MOSDAC `INSAT-3DR` / `INSAT-3DS` `3RIMG_L1B_STD` & `3RIMG_L1C_SGP` HDF5 granules (`26,909,034,061` bytes) | **Strictly External / Never Hosted** on Hugging Face or GitHub |

- **Temporary Academic Visibility Notice:** The owner has temporarily made `XrystalAbyss/Vayumarg-Research-Archive` public alongside `XrystalAbyss/Vayumarg-Evaluation-Dataset` for academic evaluation. Third-party datasets, NTU TCIR HDF5 packages, calibrated INSAT-3DR crops, and mixed-source candidate weights remain governed by their upstream source restrictions and are excluded from the repository MIT code license.
- **On-Demand Resolution (`DataResolver`):** Resolves `C: Local Core -> D:\VAYUMARG_ARCHIVE -> Hugging Face (permitted assets only) -> OfflineAssetUnavailableError`. See [DATA_AVAILABILITY.md](DATA_AVAILABILITY.md) for dataset inventories, cohort separation rules, and checkpoint provenance.

### Original Data Providers, Provenance & Licenses

| Data Provider & Dataset | Scope in VAYUMARG | Provenance & Primary Reference | Distribution Terms & Status |
|---|---|---|---|
| **NOAA / NCEI IBTrACS v04r01** | North Indian Ocean best-track coordinates, `USA_WIND` (`1-min`), `NEWDELHI_WIND` (`3-min`) | `ibtracs.NI.list.v04r01.csv` (`DOI: 10.25921/82ty-9e16`); Knapp et al. (2010), `DOI: 10.1175/2009BAMS2755.1` | **U.S. Government Public Domain** (academic citation required; track & wind split manifests tracked locally) |
| **India Meteorological Department (IMD)** | RSMC New Delhi `3-min` sustained wind observations & basin classifications | Regional Specialised Meteorological Centre – Tropical Cyclones, New Delhi (`https://rsmcnewdelhi.imd.gov.in/`) | Preserved strictly as `IMD_3min` in Module B (`0.88` conversion banned); source citation required |
| **NASA IMPACT / Radiant MLHub** | `2,500` GOES-IR tropical cyclone frames (`366x366` `.jpg`, Atlantic/East Pacific) | Tropical Cyclone Wind Estimation Competition Dataset v1.0 (`DOI: 10.34911/rdnt.xs53up`) | **CC-BY-4.0** (`PUBLIC_APPROVED`; archived in HF revision `d53be691...`) |
| **NTU TCIR Benchmark** (`BoyoChen/TCIR`) | `3,204` Indian Ocean 4-channel frames (`IR1`, `WV`, `VIS`, `PMW`) extracted from `TCIR-CPAC_IO_SH.h5` | Chen et al. (2018) `DOI: 10.1145/3219819.3219926`; Chen et al. (2019) `DOI: 10.1175/WAF-D-18-0136.1` (NOAA GridSat & CMORPH) | GitHub MIT license covers software code only; HDF5 data redistribution unverified (temporarily accessible in Research Archive for academic review only) |
| **ISRO / MOSDAC** (`INSAT-3DR` / `3DS`) | `350` raw `L1B_STD` / `L1C_SGP` granules (`26.909 GB`) + calibrated INSAT crop HDF5s & previews | MOSDAC / Space Applications Centre (SAC) / ISRO (`https://mosdac.gov.in`) | **Strictly Restricted** (`PRIVATE_RESTRICTED`) — see MOSDAC rules below |

### MOSDAC Redistribution Restrictions (Guidelines Section 4)

- **Raw Products External-Only:** Under **MOSDAC Data Dissemination Guidelines (Section 4)**, users are prohibited from reselling or redistributing raw satellite data products acquired from MOSDAC absent an explicit formal agreement with SAC/ISRO. All **`350` raw MOSDAC granules (`26,909,034,061` bytes)** reside **exclusively on physical external storage (`D:\VAYUMARG_ARCHIVE\mosdac_raw\`)** and are permanently excluded from Hugging Face and GitHub.
- **Calibrated INSAT Crops & Previews Restricted:** Derived calibrated INSAT-3DR crop HDF5 archives (`insat_l1c_crops_{d0,m4a_v2,m5a}.h5`), L1B ConvLSTM `.npy` arrays, and `34` rendered INSAT thermal thumbnail previews remain withheld from public GitHub distribution.
- **Mandatory Attribution:** Any academic reference to INSAT-3DR/3DS experimental evaluations carries the mandatory MOSDAC credit line: *"Data Source: MOSDAC/SAC/ISRO, https://mosdac.gov.in"*.

---

## Research Methodology & Scientific Verification

- **Scientific Contracts:** Enforced in [docs/SCIENTIFIC_CONTRACTS.md](docs/SCIENTIFIC_CONTRACTS.md) — storm-disjoint splitting, `1-min` vs `3-min` separation (`0.88` factor banned), Suite B Earth-fixed nowcasting, `+6h/+12h/+24h` horizon cap, and `L1C_SGP` vs `L1B_STD` gating.
- **Model Cards:** Detailed architectures, Optuna/HPO settings, losses, and SHA-256 hashes are compiled in [final_submission/F1/MODEL_ARCHITECTURE_SUMMARY.md](final_submission/F1/MODEL_ARCHITECTURE_SUMMARY.md).

### Independent Verification Suites (Reported Separately)
- **Public Clean-Clone CI (`release/v4-github-evaluation`, [PUBLIC_CI_TEST_PLAN.md](reports/publication/G1/PUBLIC_CI_TEST_PLAN.md)):**
  - `153` isolated unit, causality, storage-contract, and docs checks passed (`0` failed) inside a clean exported clone (`VAYUMARG_EXTERNAL_ARCHIVE_ROOT` unset/absent, zero `.pt`/`.h5`/`.env`).
  - `23` synthetic PostGIS schema, safety, and provenance integration tests passed (`12.24s`) against `postgis/postgis:16-3.4` (`127.0.0.1:5433`).
  - Frontend `npm ci`, `npx oxlint src` (`0` errors), `npm run build` (`3,682` modules), OpenAPI semantic diff, and Layers `E1`/`E2` parity checks passed.
- **Full Authorized Local Acceptance (`v4.0.0-research-demo-rc1`, `b843ed0`, Level C):**
  - **`.venv\Scripts\pytest.exe tests/ -q`:** **`752` collected, `731` passed, `0` failed, `21` skipped** (`293.38s`) against populated PostGIS (`1,860` storms), `49` verified checkpoints, and `D:\VAYUMARG_ARCHIVE\` ([FINAL_FULL_REGRESSION.json](reports/evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json)). The `21` skipped tests are explicit guards for legacy `C:` pilot paths offloaded in S1-E.

---

## Documentation Index

| Document | Audience | Purpose |
|---|---|---|
| [docs/README.md](docs/README.md) | All Evaluators | Role-based navigation index (Academic, Technical, Research) |
| [SETUP.md](SETUP.md) | Technical Reviewers | Environment installation (`uv` / CPU `pip`), Docker PostGIS (`5433`), Windows launcher |
| [REPRODUCIBILITY.md](REPRODUCIBILITY.md) | Reviewers & Researchers | Level B public test commands & model-free M5B metric reproduction |
| [DATA_AVAILABILITY.md](DATA_AVAILABILITY.md) | Researchers | Non-summed cohorts, availability statuses, `hf_hub_download` guide, MOSDAC rules |
| [SCIENTIFIC_LIMITATIONS.md](SCIENTIFIC_LIMITATIONS.md) | All Evaluators | High-intensity error, sample-size limits, agency bias, non-operational status |
| [SECURITY.md](SECURITY.md) & [CONTRIBUTING.md](CONTRIBUTING.md) | Maintainers & Contributors | Loopback controls, historical credential disclosure, PR verification checklist |
| [final_submission/F1/](final_submission/F1/PROJECT_TECHNICAL_FACTS.md) | Academic Evaluators | Complete 8-document technical evidence package & claim-to-report map |

---

## Limitations & Scientific Disclaimer

1. **No Operational Certification:** Research/demonstration prototype only; unsuitable for real-time cyclone warnings or emergency response.
2. **Retrospective Setting:** All results reflect historical archives; live operational satellite/track latency and NWP steering fields are unintegrated.
3. **High-Intensity Underprediction:** `ExpC` has `23.2822 kt` MAE (`-19.5037 kt` bias) on `>= 64 kt` cyclones across `5` M5B storms; `>=30 kt/24h` rapid intensification errors exceed `31 kt` at `+24h` in Module B IMD wind models.
4. **Agency & Sensor Boundaries:** `1-min` vs `3-min` winds are non-comparable without spectra; INSAT `TIR1` LUT clamps at `179.86 K` and `WV` (`8 km` native) is resampled to `4 km`.

See [SCIENTIFIC_LIMITATIONS.md](SCIENTIFIC_LIMITATIONS.md) for the complete register.

---

## References & Citation

- **Citation File:** See [CITATION.cff](CITATION.cff).
- **Published Datasets & Standards:**
  - Knapp, K. R., et al. — NOAA/NCEI **International Best Track Archive for Climate Stewardship (IBTrACS) v04r01**.
  - Chen, B., Chen, B.-F., & Lin, H.-T. — **TCIR: Tropical Cyclone Image-to-Intensity Regression** benchmark dataset.
  - **NASA Tropical Cyclone Wind Estimation Competition** (DrivenData / NASA IMPACT / NOAA GOES-16 & Himawari-8 IR).
  - **ISRO MOSDAC** `INSAT-3DR` / `INSAT-3DS` Imager (`3RIMG_L1C_SGP` / `3RIMG_L1B_STD`) & **IMD RSMC New Delhi** best-track classifications.

```bibtex
@software{vayumarg_2026_v4,
  author       = {Goyal, Ishaan and {Team VortexA - SIH 2026}},
  title        = {VAYUMARG 4.0: North Indian Ocean Cyclone Intelligence Research Platform},
  version      = {4.0.0-research-demo-rc1},
  year         = {2026},
  url          = {https://github.com/XrystalAbyss/Vayumarg}
}
```

---

## Contributors, Acknowledgements & License

- **Contributors Recorded in Repository Metadata:** **Ishaan Goyal** ([`@XrystalAbyss`](https://github.com/XrystalAbyss)) and **Team VortexA — SIH 2026**.
- **Acknowledgements:** NOAA/NCEI (IBTrACS v04r01), India Meteorological Department (RSMC New Delhi), ISRO/MOSDAC, National Taiwan University (TCIR), and NASA IMPACT / DrivenData.
- **License:** VAYUMARG source code and project-authored documentation are licensed under the [MIT License](LICENSE). Third-party datasets, satellite products, and trained model weights remain governed by their original providers and are excluded from the MIT grant.
