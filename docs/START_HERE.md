# VAYUMARG 4.0 — Evaluator Guide

A concise walkthrough for academic and technical reviewers evaluating VAYUMARG 4.0 directly from a clean public clone.

---

## 1. What VAYUMARG Does

VAYUMARG 4.0 is a retrospective tropical cyclone research and decision-support workbench targeting the **North Indian Ocean (`BOB` Bay of Bengal & `ARB` Arabian Sea)**. It investigates satellite intensity estimation, causal short-range track/wind forecasting, and transparent provenance tracking under strict scientific-causality and agency-convention rules.

**Not Operational:** VAYUMARG is a research/demonstration platform (`HUMAN_ACCEPTANCE_DEFERRED`) with no operational cyclone-warning certification.

---

## 2. Implemented Modules (`src/vayumarg/` & `frontend/src/`)

| Module | Implemented Functionality | Key Guarantees |
|---|---|---|
| **Module A — Satellite Vision** | ResNet-18 IR intensity baseline (`satellite_cnn`), `+3h` ConvLSTM spatial nowcasting, and experimental `IR1+WV` INSAT-3DR L1C domain adaptation (`ExpB`, `ExpC` 3-seed ensembles). | Evaluates spatial nowcasts strictly under **Suite B** (Earth-fixed); enforces `3RIMG_L1C_SGP` vs `3RIMG_L1B_STD` compatibility gating (`HTTP 422`). |
| **Module B — Track & Wind** | Short-range **`+6h`, `+12h`, `+24h` only** trajectory forecasting (`B0` Persistence, `B1` Geodesic, `B2` Track GRU, `B3` Hybrid Residual) and wind baselines (`W0`, `W2` CLIPER-Ridge, `EXP-W1`, `M3_LightGBM_v2`, `M3_CompactGRU_v2`). | **Strictly decoupled from Module A** outputs; keeps **JTWC `1-min`** and **IMD `3-min`** labels separate (`0.88` factor prohibited). |
| **Data Module (`#data-module`)** | `10` UI subviews across `6` non-summed dataset profiles (`nasa_tropical_cyclone`, `tcir`, `ibtracs`, `insat3dr_l1c`, `imd_rsmc`, `module_b_windows`), checkpoint SHA-256 registry, and 3-tier `DataResolver`. | Never merges overlapping storm counts into a single total; fails closed when binaries or external archives are absent. |

---

## 3. What Runs on a Fresh Public Clone vs. External Assets

- **Runs Immediately (`Level A / B`):**
  - Full codebase, scientific contracts ([docs/SCIENTIFIC_CONTRACTS.md](SCIENTIFIC_CONTRACTS.md)), and technical evidence reports ([final_submission/F1/](../final_submission/F1/PROJECT_TECHNICAL_FACTS.md)).
  - **Public Isolated Tests & Hygiene Checks** (`153` unit/scientific-contract/docs checks using lightweight fixtures such as `tests/fixtures/biparjoy_track_fixture.json`).
  - **Synthetic PostGIS Integration (`23` tests)** using `docker compose up -d vayumarg-db` (`postgis/postgis:16-3.4` on `127.0.0.1:5433`).
  - **Frontend Lint & Production Build** (`cd frontend && npm ci && npx oxlint src && npm run build`).
- **Requires External/Authorized Assets (`Level C`):**
  - Live model inference, replay database seeding (`1,860` IBTrACS storms), and raw MOSDAC ingestion require the `49` verified local `.pt`/`.pkl` checkpoints, `18` active INSAT demo crops, and raw ISRO/MOSDAC granules (`D:\VAYUMARG_ARCHIVE\mosdac_raw\`).

---

## 4. Datasets & Public Hugging Face Resources

- **Public Evaluation Dataset:** **[`XrystalAbyss/Vayumarg-Evaluation-Dataset`](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Evaluation-Dataset)** — public evaluation manifests, IBTrACS v04r01 NIO tracks, storm-disjoint splits, frozen aggregate metrics, and `biparjoy_track_fixture.json`.
- **Full Research Archive:** **[`XrystalAbyss/Vayumarg-Research-Archive`](https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive)** — `2,563` archived research files (`21.37 GB`, pinned revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`), temporarily opened for academic review while remaining bound by [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
- **External Only:** `350` raw ISRO/MOSDAC granules (`26.909 GB`) reside solely on external physical storage (`D:\VAYUMARG_ARCHIVE\mosdac_raw\`) and are not uploaded anywhere.

---

## 5. How to Reproduce Public CI Checks Locally

Follow [SETUP.md](SETUP.md) for Python/Frontend/Docker setup, then run the commands in [REPRODUCIBILITY.md](REPRODUCIBILITY.md) (or inspect [.github/workflows/ci.yml](../.github/workflows/ci.yml) for all five verified CI jobs).

---

## 6. Where to Find Frozen Scientific Results

- **Primary Summary Table:** [final_submission/F1/VERIFIED_RESULTS_TABLE.md](../final_submission/F1/VERIFIED_RESULTS_TABLE.md)
- **Frozen M5B INSAT-3DR Transfer Evaluation:** [reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md](../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md) (`ExpC` 5-storm MAE `16.1828 kt`, `>=64 kt` MAE `23.2822 kt`; `ExpB` `18.1254 kt`; zero-shot `M3_A3` `20.7280 kt` — `ExpC` strictly experimental).
- **Frozen Module B Track & Wind Results:** [reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json](../reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json) (`B3` `+24h` `158.06 km`), [reports/evaluation_sprint/M3/MODEL_B_RESULTS.json](../reports/evaluation_sprint/M3/MODEL_B_RESULTS.json) (`M3_LightGBM_v2` `+24h` `9.260 kt` IMD `3-min`), and [reports/scientific/v4_2b/WIND_BASELINE_COMPARISON.json](../reports/scientific/v4_2b/WIND_BASELINE_COMPARISON.json).

---

## 7. How to Cite

Use [CITATION.cff](../CITATION.cff) or the BibTeX entry in [README.md](../README.md#references--citation), alongside the mandatory provider attributions in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
