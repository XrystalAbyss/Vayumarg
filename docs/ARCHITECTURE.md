# VAYUMARG 3.0 — SYSTEM ARCHITECTURE

## 1. Architectural Blueprint

```mermaid
graph TD
    subgraph Data Layer
        INSAT["INSAT-3D/3DR/3DS L1B/L1C Archive"]
        TCIR["TCIR Indian Ocean Dataset"]
        IBTRACS["IBTrACS / IMD Best Tracks"]
        CATALOG[("SQLite File Catalog (file_catalog.db)")]
    end

    subgraph Module A - Satellite Vision & Nowcasting
        PREPROC["Radiometric Calibration & Solar Zenith Normalization"]
        CROP["Centered Geodesic Cropping Engine"]
        CNN["Multispectral CycloneCNN (Native 1-min Intensity)"]
        CONVLSTM["Spatiotemporal ConvLSTM (+3h Convective Nowcast)"]
    end

    subgraph Module B - Causal Track & Synoptic Forecasting
        GEO["Geodesic Bearing & Haversine Feature Engineering"]
        GRU["Gated Recurrent Unit (Track GRU)"]
        HYBRID["Advective Persistence & Physics Residual Fusion"]
        INTENSITY["Intensity Trend Modeling (+6h, +12h, +24h)"]
    end

    subgraph Application & Serving Layer
        API["FastAPI Modular Backend Service"]
        ROUTERS["Routers: /storms, /satellite, /replay, /datamodule"]
        UI["Vite + React + TypeScript + Cesium 3D Explorer"]
    end

    INSAT --> PREPROC --> CROP --> CNN & CONVLSTM
    TCIR --> CNN
    IBTRACS --> GEO --> GRU & HYBRID --> INTENSITY
    CNN & CONVLSTM --> API
    GRU & HYBRID & INTENSITY --> API
    CATALOG --> API
    API --> UI
```

---

## 2. Core Architectural Principles

1. **Strict Decoupling of Forecasting and Vision:**
   Module A provides satellite-derived current-state diagnostics. Module B provides forward track and intensity projections using causal meteorological history. Module B never depends on Module A outputs.
2. **Defensive Radiometric Processing:**
   All satellite observations undergo radiometric calibration, ISRO sensor floor clamping (179.86 K floor), and solar zenith angle corrections before model ingestion.
3. **Causal Spatiotemporal Anchoring:**
   Nowcasting and forecasting models strictly enforce causality boundaries: no input data with timestamps greater than issue time $T_0$ is permitted. Evaluation is conducted under Earth-fixed coordinates (Suite B).
