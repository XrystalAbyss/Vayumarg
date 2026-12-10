# VAYUMARG 4.0 — PHASE V4.2A: REMAINING PRODUCT & SCIENTIFIC GAPS

**System:** VAYUMARG 4.0  
**Phase:** V4.2A Product Integration & Historical Cyclone Replay  
**Author:** Antigravity (Gemini 3.8 Flash), Sole Local Engineering Agent  
**Audience:** ChatGPT Plus (Scientific Design Director), Hermes Free (Audit Agent)  

---

## 1. Overview & Purpose

Phase V4.2A successfully established a transparent, decoupled, and causal API and UI contract for historical cyclone replay and multi-horizon forecasting. In accordance with strict scientific integrity, this document details known empirical limitations, unaddressed domain shifts, and product enhancements reserved for Phase V4.3 and beyond.

---

## 2. Inventory of Scientific & Engineering Gaps

### 2.1 Sensor Domain Shift in Vision Intensity Estimation (Module A)
- **Current State**: The active Module A checkpoint (`satellite_cnn_best.pt`) is a ResNet-18 trained on 8-bit normalized single-channel Infrared imagery from NOAA GOES-16 (Band 13, 10.3 µm) and Himawari-8 (Band 13, 10.4 µm).
- **Limitation**: When evaluated on ISRO INSAT-3DR/3DS Level-1B Imager data (TIR-1, 10.8 µm), it experiences a central wavelength shift ($\Delta\lambda \approx 0.5\text{ µm}$) and a physical calibration mismatch (179.86 K lower brightness temperature truncation floor in INSAT Level-1B LUT).
- **Required Next Step (Phase V4.3)**: Implement fine-tuning or zero-shot domain adaptation utilizing the multi-channel TCIR dataset (Kelvin-calibrated IR, WV, and Visible) or ISRO MOSDAC Level-1B calibrated brightness temperature arrays, paired with official 3-minute IMD best-track labels.

### 2.2 Decoupled Wind Intensity in Hybrid Residual Model (Module B)
- **Current State**: Module B model B3 (`track_hybrid_residual`) utilizes a neural residual displacement network to predict $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$ track coordinates relative to a geodesic baseline. However, its intensity output falls back to B0 stationary persistence (`b0_persistence`) because the neural wind head has not been jointly trained or validated with bounded physical constraints.
- **Limitation**: While B3 achieves superior track accuracy ($158.06\text{ km}$ vs $180.53\text{ km}$ at $+24\text{h}$ across 1,216 test windows), its intensity forecast is static.
- **Required Next Step (Phase V4.3)**: Formulate and train a joint physics-informed track and intensity head (such as the curvature-constrained EXP-B1 architecture) that models pressure deepening, translation speed acceleration, and thermodynamic MPI (Maximum Potential Intensity) limits.

### 2.3 Probabilistic Uncertainty Quantification & Strike Cones
- **Current State**: VAYUMARG provides multi-model deterministic comparisons (B0, B1, B2, B3) side-by-side with fixed circular geometric uncertainty buffers ($38\text{ km}$ at $+6\text{h}$, $88\text{ km}$ at $+12\text{h}$, $172\text{ km}$ at $+24\text{h}$).
- **Limitation**: These buffers are empirical standard deviations from historical test partitions. They do not constitute a calibrated Monte Carlo ensemble, strike probability distribution, or wind radii swath (R34, R50, R64).
- **Required Next Step (Phase V4.4)**: Develop an autoregressive probabilistic ensemble generator that produces calibrated track probability cones and sector-specific strike exceedance probabilities.

### 2.4 Offline Local Database vs Persistent PostgreSQL Backend
- **Current State**: When PostgreSQL/PostGIS is unreachable, the system transparently falls back to an offline demo cache (`data/demo_cache/`) and local JSON/HDF5 catalogs.
- **Limitation**: While this guarantees 100% offline uptime and zero crashes during local demonstration, dynamic ingestion of real-time MOSDAC granules requires active PostgreSQL write connections.
- **Required Next Step**: Add automated local SQLite/SpatiaLite fallback caching that persists ad-hoc test runs without requiring external daemon management.

---

## 3. Product Roadmap & Phasing Plan

```
Phase V4.1 (Closed):
  - Forensic NASA Label Audit & Split Lineage
  - Ban on 0.88 / 0.94 Universal Scalar Factors
  - Strict Causal Leakage Audit & EXP-B1 Curvature Baseline

Phase V4.2A (Current - Completed):
  - Full Scientific Provenance Exposure across API and UI
  - Strict Decoupling of Track and Intensity Contracts
  - End-to-End Historical Cyclone Replay (Remal, Biparjoy, Tauktae)
  - Zero Checkpoint Mutation & Complete Frontend Production Build

Phase V4.3 (Next Planned Milestone):
  - Multi-Spectral INSAT/TCIR Radiometric Calibration
  - Physics-Informed Joint Track & Intensity Architecture Training
  - Expansion of Curated Replay Catalog to 10 North Indian Ocean Storms
```

---

## 4. Conclusion

Phase V4.2A resolves all immediate product contract ambiguities, protects against unscientific cross-domain claims, and provides an authentic, verifiable cyclone replay tool. The remaining gaps identified above are logged as formal development tasks for future research phases.
