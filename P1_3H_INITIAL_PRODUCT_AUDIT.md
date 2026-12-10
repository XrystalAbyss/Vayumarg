# VAYUMARG 3.0 — P1.3H INITIAL PRODUCT AUDIT
## Unified Prototype Integration, Historical Cyclone Replay & Internal Evaluation Release

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3H Phase 0 Reconnaissance & Product Audit  
**Author:** Full-Stack Integration Lead, Scientific Software Architect & Release Engineer  
**Branch:** `feat/v3-p13h-unified-prototype`  
**Base Commit:** `08c1ea8` (P1.3C Two-Cyclone Benchmark Base)  
**Isolated Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`  

---

## 1. Executive Summary & Audit Mandate

As the sole Integration and Release Owner for the fourth parallel session (`P1.3H`), this audit establishes an empirical inventory of Vayumarg's existing technical stack, API surface, geospatial visualization capabilities, machine learning interfaces, offline fixtures, and execution scripts.

In strict compliance with project governance:
- **Zero modification** to the primary PostgreSQL/PostGIS database (`port 5433`).
- **Zero modification or overwriting** of P1.3D/E/F files in their independent worktrees.
- **Dedicated isolated worktree** established at `C:\Users\astra\Desktop\Project\Vayumarg-p13h` on branch `feat/v3-p13h-unified-prototype` branching from accepted base commit `08c1ea8`.
- **Zero fabrication** of model inferences, ground-truth observations, or baseline metrics.
- **Scientific honesty prioritized over interface aesthetics**: ConvLSTM is recognized strictly as an experimental 3-hour spatiotemporal nowcasting diagnostic, not an operational 24-hour track forecaster.

---

## 2. Technical Stack & Environment Inventory

| Subsystem | Technology / Library | Version / Specification | Status in Repository |
|---|---|---|---|
| **Python Runtime** | CPython (Windows 64-bit) | 3.12.10 | Available via virtual environment `.venv` |
| **Backend Framework** | FastAPI + Uvicorn | FastAPI 0.115+, Starlette, Pydantic v2 | Fully operational modular application |
| **Geospatial / Scientific** | NumPy, Pandas, H5Py, Pillow, SciPy | NumPy 2.x, H5Py 3.12+ | Installed and verified in runtime |
| **Database ORM & Driver** | SQLAlchemy, GeoAlchemy2, psycopg2 | PostgreSQL 16.4 / PostGIS 3.4.3 | Configured with dual-mode fallback to `data/demo_cache` |
| **Frontend Framework** | React 19 + TypeScript + Vite | React 19.0.0, Vite 6.0+, TailwindCSS | Build artifacts in `frontend/dist`, source in `frontend/src` |
| **Map & Geospatial UI** | Custom Leaflet-free SVG Canvas (`TrackMap.tsx`) | Vector NIO coastline basemap GeoJSON (`nio_basemap.json`) | Standalone, lightweight, zero external map-tile dependency |
| **Icons & Design** | Lucide React | v0.468+ | Integrated across navigation, telemetry, and status bars |
| **Windows Launcher** | PowerShell 5.1/7+ (`start_vayumarg.ps1`), Batch (`start_vayumarg.bat`) | Full health probing, port conflict resolution, graceful PID management | Fully functional and production-grade |

---

## 3. Systematic Component & Feature Classification

Every existing capability is categorized as `WORKING`, `PARTIAL`, `BROKEN`, `MISSING`, or `UNVERIFIED`.  
Each proposed task is explicitly annotated as `REUSE`, `REPAIR`, `ADAPTATION`, or `NEW`.

### 3.1 Backend Services & API Endpoints

| Endpoint / Subsystem | Current State | Audit Findings | Proposed Action | Implementation Type |
|---|---|---|---|---|
| `GET /api/health` | `WORKING` | Reports operational status, UTC time, DB connection mode, satellite crops count. | Reuse directly; adapt for unified `/v1/health` contract. | `REUSE / ADAPTATION` |
| `GET /api/summary` | `WORKING` | High-level dataset summary, canonical storm count (1860), track obs (104,374). | Retain for platform dashboard metric cards. | `REUSE` |
| `GET /api/storms` | `WORKING` | Queries storm registry with search, basin, and season filters. Falls back cleanly to demo cache when DB is offline. | Retain; support `/v1/storms` alias. | `REUSE / ADAPTATION` |
| `GET /api/storms/{id}` | `WORKING` | Full profile by SID or name with chronological fixes. Dual-keyed (`canonical_sid` and `storm_sid`). | Preserve; map to `/v1/storms/{id}` contract. | `REUSE / ADAPTATION` |
| `GET /api/storms/{id}/track` | `WORKING` | Agency-filtered track (IMD/JTWC) with GeoJSON features and leakage shield (`up_to_time_utc`). | Core building block for historical replay. | `REUSE` |
| `POST /api/forecast/generate` | `WORKING` | Constant-Velocity Geodesic Extrapolation (+6h, +12h, +24h) with strict temporal leakage shield. | Keep as primary baseline engine B1; wrap under `/v1/forecast`. | `REUSE / ADAPTATION` |
| `POST /api/forecast/verify` | `WORKING` | Hindsight verification against retrospective ground-truth fixes (> issue time). Calculates haversine track error and wind error. | Retain for evaluation interface. | `REUSE` |
| `GET /api/satellite/crops` | `WORKING` | Lists verified Level-1B INSAT crops (17 files across Biparjoy, Amphan, Fani, Remal, Dana). | Integrate into replay satellite view. | `REUSE` |
| `GET /api/satellite/crops/{filename}/channel/{ch}` | `WORKING` | Renders dynamic false-color / grayscale thermal IR array to PNG with contrast stretching. | Replay satellite viewer pipeline. | `REUSE` |
| `POST /api/ml/infer/satellite_cnn` | `PARTIAL` | ResNet-18 intensity inference on authentic crops. Operates in 1-min wind space; lacks dynamic timestamp pairing with historical track fixes. | Adapt into Module A adapter with explicit epistemic state. | `ADAPTATION` |
| `POST /api/ml/infer/convlstm` | `PARTIAL` | Spatiotemporal next-frame brightness temperature prediction. Research diagnostic only ($T=3 \rightarrow t+1$). | Retain in Model Lab, but strictly isolate from operational track forecast. | `ADAPTATION` |
| `POST /v1/analysis` (Module A Contract) | `MISSING` | Unified specification for present-state classification requested by P1.3H mandate. | Implement versioned adapter endpoint adhering to `NOV27_RELEASE_CONTRACT.md`. | `NEW` |
| `POST /v1/forecast` (Module B Contract) | `MISSING` | Unified multi-horizon track & intensity forecast endpoint supporting B0, B1, and model adapters. | Implement versioned adapter endpoint adhering to `NOV27_RELEASE_CONTRACT.md`. | `NEW` |
| `GET /api/replay/timeline` | `MISSING` | Deterministic replay step orchestrator synchronizing track, satellite, forecast, and verification. | Implement dedicated Replay Engine router and service. | `NEW` |

### 3.2 Frontend & Dashboard Components

| Component / Screen | Current State | Audit Findings | Proposed Action | Implementation Type |
|---|---|---|---|---|
| `App.tsx` & Routing | `WORKING` | Hash-based tab navigation (`#overview`, `#satellite`, `#dataset`, `#forecast`, `#lab`, `#methodology`). | Add dedicated `#replay` Historical Cyclone Replay route as primary vertical slice. | `ADAPTATION` |
| `TrackMap.tsx` | `WORKING` | Custom SVG canvas with North Indian Ocean coastline, historical tracks, forecast cones, verification markers, and coordinate readouts. Zero external map tile dependencies (works 100% offline). | Reuse and extend with interactive replay scrubber, issue-time pin, and step controls. | `REUSE / ADAPTATION` |
| `SatelliteScreen.tsx` | `WORKING` | Multi-channel viewer (TIR-1, TIR-2, WV, MIR) with colormaps, histogram analytics, and Dvorak BD enhancement. | Embed compact, high-efficiency satellite inspector directly into Replay workspace. | `REUSE / ADAPTATION` |
| `ForecastLabScreen.tsx` | `WORKING` | Issue-time picker, geodesic forecast execution, forecast table, and hindsight error metrics card. | Extract core logic into reusable Replay panels while preserving standalone lab. | `REUSE` |
| `AIModelLabScreen.tsx` | `WORKING` | Checkpoint checksum verifier, CNN intensity runner, ConvLSTM sequence evaluator. | Clarify epistemic labels (3h nowcasting vs 24h synoptic track). | `ADAPTATION` |
| `HistoricalReplayWorkspace` | `MISSING` | Unified single-screen research workspace fulfilling Gate G1: cyclone selector, time scrubber, track map, satellite frame, Module A panel, Module B panel, and retrospective verification cards. | Develop clean, light-first scientific dashboard component. | `NEW` |

### 3.3 Authentic Data & Assets Audit

| Asset | Location / Details | Count / Size | Status | Audit Findings |
|---|---|---|---|---|
| **INSAT HDF5 Crops** | `data/processed/satellite/crops/*.h5` | 17 files (~11 MB) | `WORKING` | Full 4-frame sequences available for AMPHAN (2020) and BIPARJOY (2023). 1-frame for FANI, REMAL, DANA. |
| **Demo Cache** | `data/demo_cache/` | 4 JSON manifests, 4 storm directories | `WORKING` | Fully offline-capable mock/cache containing 104,374 fixes, 4 target storms (Biparjoy, Amphan, Remal, Dana). |
| **Model Checkpoints** | `models/vayumarg/` | 4 `.pt` files (~141 MB) | `WORKING` | All 4 checkpoints present with verified SHA-256 hashes: `satellite_cnn_best.pt`, `satellite_convlstm_best.pt`, `track_gru_best.pt`, `track_hybrid_residual_best.pt`. |
| **P1.3F Replay Manifests** | `data/manifests/p13f_*_replay.json` (in P1.3F tree) | 2 JSON files | `READY` | Authentic evaluation replay sequences for Amphan and Biparjoy generated by Module B owner. |

---

## 4. Key Architectural & Scientific Risks Identified

1. **Wind Standard Conflation Risk:**
   - JTWC / NASA benchmarks use **1-minute** sustained wind.
   - IMD operational best-track uses **3-minute** sustained wind.
   - P1.3D confirmed that applying a historical $0.88$ factor to convert 1-min to 3-min is scientifically false ($0.88$ is for 10-minute).
   - **Resolution:** The integration contract enforces explicit wind averaging attributes (`averaging_period: "1-min"` vs `"3-min"`). Comparisons across mismatched averaging periods are explicitly tagged as `NOT_DIRECTLY_COMPARABLE` or accompanied by turbulence ratio bounds ($[0.93, 0.95]$).

2. **Temporal Leakage in Replay:**
   - Any forecast issued at time $T$ must NEVER consume track fixes or satellite imagery timestamped $> T$.
   - **Resolution:** The replay service enforces strict SQL/JSON filtering `timestamp <= issue_time_utc`. Future observations are strictly sequestered in the verification payload.

3. **Offline Reliability for Internal Evaluation:**
   - External dependencies (map tile CDNs, remote APIs) would jeopardize the November 27 university evaluation.
   - **Resolution:** Vayumarg's existing architecture already contains offline SVG NIO basemaps and local HDF5/JSON caches. The Windows launcher starts reliably offline.

---

## 5. Phase 0 Conclusions & Next Steps

The repository possesses a functional, high-quality foundation. Rather than an exploratory rewrite, P1.3H will execute an **additive, contract-driven integration**:
1. Formally establish `docs/coordination/NOV27_RELEASE_CONTRACT.md` (Phase 1).
2. Construct the deterministic `Historical Replay Engine` (Phase 2).
3. Build the unified scientific dashboard screen and connect Module A/B adapters (Phases 3 & 4).
4. Validate with automated integration tests against Gate G1 criteria (Gate deadline: November 18).
