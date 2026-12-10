# VAYUMARG 3.0 — System Architecture & Component Specification

**Document ID:** `DOC-ARCH-001`  
**Classification:** System Architecture Specification  
**Milestone:** P1.3I-R Authoritative Reconciliation & Safe Handoff  
**Last Updated:** 2026-11-15  
**Governing Branch:** `chore/v3-p13i-knowledge-consolidation` (base: `45406f8`)  

---

## 1. System Overview & Core Tenets

VAYUMARG 3.0 is a specialized meteorological decision-support and forecasting platform tailored for Tropical Cyclones in the North Indian Ocean (Bay of Bengal and Arabian Sea basins). The system architecture is guided by four foundational principles:

1. **Decoupled Analytical Modules:** Module A (Satellite-based current-state classification and nowcasting) and Module B (Synoptic track and multi-step forecasting) are physically and logically decoupled. **Module B does not depend on Module A outputs.**
2. **Meteorological Convention Fidelity:** IMD 3-minute sustained winds, JTWC/IBTrACS 1-minute sustained winds, and satellite brightness temperatures are preserved in their native units without unvalidated ad-hoc scalings.
3. **Dual Storage Tiering:** Relational metadata, storm entities, observation revisions, and audit trails live in PostgreSQL/PostGIS; dense multi-channel satellite arrays (HDF5) reside in an immutable filesystem raster store indexed by SHA-256 cryptographic manifests.
4. **Reproducible Scientific Verification:** All model evaluations are executed through deterministic, causal verification pipelines (Suite B Earth-fixed) preventing target oracle leakage.

---

## 2. End-to-End System Architecture

```mermaid
flowchart TD
    subgraph DataSources["External Data Sources"]
        IMD["IMD RSMC New Delhi (3-min MSW)"]
        JTWC["JTWC / IBTrACS (1-min MSW)"]
        MOSDAC["ISRO MOSDAC (INSAT-3DR HDF5)"]
    end

    subgraph Ingestion["Ingestion & Data Foundation Layer"]
        IngestMgr["Ingestion & Transaction Manager"]
        QCVal["Quality & Convention Validator"]
        DB[(PostgreSQL 16 + PostGIS 3.4)]
        RasterStore["HDF5 Satellite Store (/data/raw)"]
        ManifestReg["Cryptographic Manifests (/data/manifests)"]
    end

    subgraph ModuleA["Module A: Current-State & Nowcasting"]
        SatEngine["Multichannel Crop Engine (64x64)"]
        ConvLSTM["Spatiotemporal ConvLSTM Nowcaster (3h Tb)"]
        SatCNN["ResNet-18 Present-State Classifier (6 Bins)"]
        ModAContract["Module A Contract Output (Native 1-min)"]
    end

    subgraph ModuleB["Module B: Synoptic Track Forecasting"]
        TrackPrep["Historical Fix Sequence Preprocessor"]
        ConstMotion["B1: Geodesic Constant Motion Baseline"]
        TrackGRU["B2: 2-Layer Track-GRU Predictor (Drifts)"]
        HybridModel["Hybrid Residual Model (+6h, +12h, +24h)"]
        ModBContract["Module B ForecastAdapterResponse"]
    end

    subgraph Serving["API & Orchestration Layer"]
        FastAPI["FastAPI Modular Application Server"]
        Contracts["Pydantic Shared Export Contracts"]
        EvalEngine["Evaluation & Benchmark Engine (Suite B)"]
    end

    subgraph UI["Frontend User Experience"]
        ReactApp["React 18 + Vite + TypeScript Dashboard"]
        TrackMap["Leaflet / NIO Basemap Geo-Renderer"]
        ModelLab["AI Model Lab & Benchmark Explorer"]
    end

    MOSDAC --> IngestMgr
    IMD --> IngestMgr
    JTWC --> IngestMgr
    IngestMgr --> QCVal
    QCVal --> DB
    QCVal --> RasterStore
    QCVal --> ManifestReg

    RasterStore --> SatEngine
    SatEngine --> ConvLSTM
    SatEngine --> SatCNN
    ConvLSTM --> ModAContract
    SatCNN --> ModAContract

    DB --> TrackPrep
    TrackPrep --> ConstMotion
    TrackPrep --> TrackGRU
    TrackPrep --> HybridModel
    ConstMotion --> ModBContract
    TrackGRU --> ModBContract
    HybridModel --> ModBContract

    ModAContract --> FastAPI
    ModBContract --> FastAPI
    FastAPI --> Contracts
    Contracts --> ReactApp
    Contracts --> TrackMap
    Contracts --> ModelLab
    EvalEngine -.-> ModelLab
```

---

## 3. Data Ingestion & Storage Architecture

### 3.1 Relational Store (`PostgreSQL 16 + PostGIS 3.4`)
- **`storms`**: Canonical cyclone identities keyed by immutable UUIDs. Handles unnamed cyclones, depression stages, and basin transitions (`BOB`, `ARB`, `NIO`).
- **`storm_aliases`**: Unique mapping across agency namespaces (`UNIQUE(source_agency, agency_storm_id)`).
- **`observations`**: Temporal track fixes (`observation_time_utc`, coordinates, pressure, central pressure, MSW, agency source, wind averaging period).
- **`data_issues`**: Audit log recording convention mismatches, coordinate anomalies, and missing values.

### 3.2 Raster Asset Storage (`data/raw/` & `data/processed/`)
- Satellite granules are preserved as authentic Level-1B HDF5 files downloaded from ISRO MOSDAC.
- Supported imager bands:
  - `TIR-1` (Thermal Infrared 1, $10.8\,\mu\text{m}$, 4 km resolution)
  - `TIR-2` (Thermal Infrared 2, $12.0\,\mu\text{m}$, 4 km resolution)
  - `MIR` (Middle Infrared, $3.9\,\mu\text{m}$, 4 km resolution)
  - `WV` (Water Vapor, $6.9\,\mu\text{m}$, 8 km resolution)
- **Scanning Modes:** Standard `FULL_DISK` ($\approx 25$–$27\text{ min}$) and sector `RAPID_SCAN` ($\approx \mathbf{4\text{ min } 17\text{ s}}$ duration).
- **Manifests:** Stored in `data/manifests/` detailing relative path, byte length, SHA-256 hash, acquisition mode, and scan duration.

---

## 4. Module A Specification: Present-State Intensity & 3-Hour Nowcasting

Module A combines two decoupled models:
1. **Spatiotemporal Nowcaster (`satellite_convlstm_best.pt`):**
   - Inputs: 3-frame sequence ($T_0-6\text{h}, T_0-3\text{h}, T_0$) of $64 \times 64 \times 1$ normalized brightness temperature fields ($[0, 1]$ scaled between $180\text{ K}$ and $310\text{ K}$).
   - Outputs: 1-frame predicted field ($T_0+3\text{h}$) of shape $64 \times 64 \times 1$ plus auxiliary native 1-minute wind scalar.
   - Evaluated strictly under Suite B (Earth-fixed bounding box anchored to $T_0$ position).
2. **Present-State Intensity Classifier (`satellite_cnn_best.pt`):**
   - Backbone: Modified ResNet-18 IR Single-Channel (trained on NASA GOES Clean IR subset).
   - Inputs: Single-frame $T_0$ infrared image (interpolated/resized to $128 \times 128$).
   - Outputs:
     - Continuous native 1-minute wind speed (knots).
     - Discrete classification across **6 experimental native 1-minute wind bins** (Bin 0 to Bin 5).
   - Discrepancy Flag: When regression output conflicts with category bin, service flags a dual-head discrepancy.

---

## 5. Module B Specification: Synoptic Track & Intensity Forecasting

- **Primary Entry Point:** `src/vayumarg/module_b/forecast_adapter.py` (`ForecastAdapter`)
- **Supported Forecast Horizons:** **+6h, +12h, and +24h** only. Horizons beyond 24h (+48h, +72h) are **unsupported**.
- **Model Modes:**
  - `B0_PERSISTENCE`: Stationary position baseline.
  - `B1_CONSTANT_MOTION`: Geodesic forward extrapolation from recent fixes (statistically beats unconstrained GRU).
  - `B2_LEARNED_GRU` (`track_gru_best.pt`, 141K params): 2-layer GRU displacement predictor. Exhibits unconstrained drift.
  - `TRACK_HYBRID_RESIDUAL` (`track_hybrid_residual_best.pt`, 18K params): Bounded neural residual applied to geodesic constant-motion extrapolation. Outperforms pure constant motion by +5.7% to +12.4% on test window benchmarks.
- **Intensity Forecast:** Hybrid model auxiliary wind head is **untrained**; persistence of intensity is the verified standard.
- **No Extraneous Claims:** Does not output central pressure, category probability distributions, or CLIPER uncertainty ellipses.
- **Independence Invariant:** Ingests strictly historical best-track temporal fixes; zero reliance on satellite imagery or Module A outputs.

---

## 6. Shared Contracts & Frontend Overview

- **FastAPI Endpoints (`src/vayumarg/api/`):**
  - `GET /api/v1/storms`: Canonical storm listing.
  - `GET /api/v1/storms/{id}/track`: Historical track observations.
  - `POST /api/v1/module-a/predict`: Present-state CNN intensity + ConvLSTM nowcasting.
  - `POST /api/v1/module-b/forecast`: Causal track forecast rollout (+6h, +12h, +24h).
- **TypeScript Parity:** Pydantic models in `src/vayumarg/contracts/export.py` mirror TypeScript interfaces in `frontend/src/types.ts`.
- **Frontend Stack:** React 18, Vite, TypeScript, Leaflet (`OverviewScreen`, `SatelliteScreen`, `ForecastLabScreen`, `AIModelLabScreen`, `DatasetExplorerScreen`).
