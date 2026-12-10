# VAYUMARG 4.0 — Project Technical Facts

**Status:** `F1_EVIDENCE_PACKAGE_READY`  
**Frozen Release Tag:** `v4.0.0-research-demo-rc1` (`aba90f3bc3baab9e923e678e80c3a140e7bcb721`)  
**Frozen Commit:** `b843ed0c934433ab7e1f7d92715dec6d06d5c967`  
**Branch:** `research/v4-scientific-baselines`  
**Scope:** Local Scientific Research & Demonstration Application (`HUMAN_ACCEPTANCE_DEFERRED`; no public production release; no operational forecasting certification).

---

## 1. Final System Purpose
VAYUMARG 4.0 is an AI/ML decision-support research and demonstration platform for **North Indian Ocean (NIO)** tropical cyclone analysis and forecasting (Bay of Bengal `BOB` and Arabian Sea `ARB`), combining geostationary satellite intensity/nowcast modelling (**Module A**) with causal historical track and wind intensity forecasting (**Module B**) and a unified scientific data/audit module ([AGENTS.md](../../AGENTS.md), [SCIENTIFIC_CONTRACTS.md](../../docs/SCIENTIFIC_CONTRACTS.md)).

---

## 2. Implemented Capabilities vs. Proposed / Deferred Functionality

| Area | Implemented & Verified (`v4.0.0-research-demo-rc1`) | Not Implemented / Deferred / Out of Scope |
|---|---|---|
| **Module A (Satellite Vision)** | Single-frame intensity inference (`satellite_cnn_best.pt` ResNet-18 IR; experimental `M3_A1`/`M3_A3`, M4B `ExpB`/`ExpC` 3-seed ensembles); spatiotemporal +3h cloud-field nowcasting (`satellite_convlstm_best.pt`); INSAT-3DR L1C (`3RIMG_L1C_SGP`) vs L1B (`3RIMG_L1B_STD`) compatibility enforcement (`422` rejection on incompatible inputs). | Real-time operational MOSDAC ingestion; operational Dvorak certification; promotion of `ExpB`/`ExpC` to production defaults (rejected in [M5B_FINAL_REPORT.md](../../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md)). |
| **Module B (Track & Intensity)** | Causal +6h, +12h, +24h track forecasting (`B0_Persistence`, `B1_Constant_Motion`, `B2_Learned_GRU`, `B3_Hybrid_Residual` champion) and wind forecasting (`w0_persistence`, experimental `imd_lgbm`, `imd_compact_gru`, `EXP-W1` causal GRU, `W2_CLIPER_Ridge`). Strictly decoupled from Module A outputs. | +48h and +72h forecast horizons (explicitly unsupported and rejected per [SCIENTIFIC_CONTRACTS.md](../../docs/SCIENTIFIC_CONTRACTS.md)); NWP environmental steering-flow assimilation; operational real-time advisories. |
| **Data & Replay Platform** | FastAPI backend (`10` routers in [server.py](../../src/vayumarg/api/server.py)); React + Vite + CesiumJS frontend; PostgreSQL/PostGIS (`vayumarg-postgis` on `127.0.0.1:5433`, `1,860` storms); Data Module (`10` subviews, `6` dataset profiles); Historical Replay (`BIPARJOY`, `REMAL`, `TAUKTAE`, etc.); Satellite Laboratory; `DataResolver` for local/external `D:\VAYUMARG_ARCHIVE\`/private HF resolution. | Public cloud deployment; multi-user authentication; automated live operational cyclone monitoring. |
| **Human Acceptance** | Automated regression (`731 passed, 21 skipped, 0 failed`), live API & Playwright browser checks passed ([FINAL_BROWSER_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/FINAL_BROWSER_ACCEPTANCE.json)). | Final human acceptance sign-off (`HUMAN_ACCEPTANCE_DEFERRED` per [E3E_FINAL_HANDOFF.md](../../reports/evaluation_sprint/E3E_FINAL/E3E_FINAL_HANDOFF.md)). |

---

## 3. Core Software & Scientific Stack

- **Backend:** Python `3.12.10`, FastAPI, PyTorch `2.6.0+cu124` (CUDA `12.4`, verified on NVIDIA GeForce RTX 4050 Laptop GPU and CPU), LightGBM, `h5py`, `psycopg`, `pytest 9.2.0` ([CURRENT_STATE.md](../../docs/CURRENT_STATE.md), [FINAL_FULL_REGRESSION.json](../../reports/evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json)).
- **Frontend:** React + TypeScript + Vite (`vite v8.3.5` build verified in [DATA_MODULE_AUDIT.md](../../reports/evaluation_sprint/E3E_DATA/DATA_MODULE_AUDIT.md)), CesiumJS 3D globe ([CesiumEarthGlobe.tsx](../../frontend/src/components/CesiumEarthGlobe.tsx)).
- **Database:** Dockerized PostgreSQL + PostGIS (`vayumarg-db` / `vayumarg-postgis`, `PostGIS 3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`) bound to `127.0.0.1:5433` ([POSTGRESQL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/POSTGRESQL_ACCEPTANCE.json)).
- **Storage & Archival:** `C:` canonical repo footprint `8.485 GB` (`8,485,235,714` bytes excl. `.git`), external archive `D:\VAYUMARG_ARCHIVE\` (`2,563` `hf_research` + `350` restricted `mosdac_raw` files), and private Hugging Face repository `XrystalAbyss/Vayumarg-Research-Archive` pinned at `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` ([STORAGE_FINAL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/STORAGE_FINAL_ACCEPTANCE.json)).

---

## 4. Module Decoupling & Scientific Invariants

1. **Module Decoupling:** Module B (Track & Intensity) never consumes Module A (Satellite Vision) outputs ([AGENTS.md](../../AGENTS.md)).
2. **Wind Averaging Provenance:** Native Module A & JTWC/IBTrACS `USA_WIND` outputs are **1-minute sustained wind (knots)**; IMD `NEWDELHI_WIND` is **3-minute sustained wind (knots)**. Applying the `0.88` (1-to-10 min) factor is prohibited; cross-agency comparisons are classified as `NOT_DIRECTLY_COMPARABLE` ([SCIENTIFIC_CONTRACTS.md](../../docs/SCIENTIFIC_CONTRACTS.md)).
3. **Causal Evaluation (Suite B):** Spatial nowcasting is evaluated strictly on Earth-fixed coordinates centered at $T_0$ (**Suite B**); oracle target-centered **Suite A** is rejected ([SCIENTIFIC_CONTRACTS.md](../../docs/SCIENTIFIC_CONTRACTS.md)).
4. **Checkpoint Immutability:** All 49 tracked checkpoints (`42` in [MODEL_REGISTRY.json](../../reports/consolidation/U2/MODEL_REGISTRY.json) + `6` M4B + `1` M3) are SHA-256 verified and unchanged ([MODEL_AND_EVIDENCE_INTEGRITY.json](../../reports/evaluation_sprint/E3E_FINAL/MODEL_AND_EVIDENCE_INTEGRITY.json)).
