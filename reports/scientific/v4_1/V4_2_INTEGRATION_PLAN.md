# VAYUMARG 4.2 — APPLICATION INTEGRATION & NEXT PHASE PLAN
**Authority:** Vayumarg Scientific Contract V4.1  
**Authors:** Antigravity (Gemini 3.8 Flash), Local Engineering Agent  
**Date:** November 22, 2026  
**Status:** `ARCHITECTURAL_BLUEPRINT`

---

## 1. Overview and Engineering Scope

Phase V4.1 has established the exact empirical boundaries of our scientific models:
1. **Module A (Vision):** ResNet-18 IR regressor outputs native 1-minute sustained wind (10.00 kt MAE on global test set). Direct mapping to IMD 3-minute categories is banned.
2. **Module B (Track):** Hybrid residual forecasting (`B3`) beats constant linear motion by +22.5 km at +24h lead (158.06 km vs 180.49 km), but currently relies on naive persistence for wind intensity.

Phase V4.2 will transition these validated scientific realities into the production API and frontend without disrupting existing UI design.

---

## 2. API Contract Specifications (Phase V4.2)

### 2.1 Decoupled Response Contracts
Every JSON payload returned by `/v1/analysis` (Module A) and `/v1/forecast` (Module B) must enforce the following explicit provenance metadata:

```json
{
  "request_id": "c1f7a04b-8e54-46b5-9257-238d7a1845fe",
  "storm_identifier": "BIPARJOY",
  "observation_time_utc": "2023-06-11T06:00:00Z",
  "epistemic_status": "MODEL_PREDICTION",
  "provenance": {
    "model_id": "vayumarg-satellite-cnn-v1",
    "checkpoint_version": "satellite_cnn_best.pt",
    "checkpoint_sha256": "4b68427ef0558b355d09f79b29cbdf44da99b9cfecb1da090333ce540fd85974",
    "input_sensor": "INSAT-3DR Imager TIR-1",
    "training_ground_truth": "NOAA ATCF Best Track (1-minute sustained wind)"
  },
  "intensity": {
    "value": 74.2,
    "unit": "knots",
    "averaging_period": "1-min",
    "category_classification": "NOT_COMPARABLE_TO_IMD",
    "scientific_disclaimer": "Predicted wind reflects native 1-minute sustained standard. Cannot be directly converted to IMD 3-minute operational categories."
  }
}
```

### 2.2 Replay & Hindcasting Epistemic Tagging
- If a route returns retrospective ground truth from best-track archives (e.g. for demonstration or calibration), the payload must explicitly label:
  `"epistemic_status": "RETROSPECTIVE_BEST_TRACK_REANALYSIS"`
- If a route returns a forecast generated with history $t \le T_0$:
  `"epistemic_status": "CAUSAL_HINDCAST_FORECAST"`
- Under no circumstances shall demo or cached data be represented as "LIVE_OPERATIONAL_FEED".

---

## 3. Frontend Visual Contract (Non-Disruptive Integration)

1. **Wind Averaging Badge:**  
   In the Satellite Lab and Trajectory Studio, append a clean metadata badge next to all wind displays:
   - For JTWC/NASA metrics: `[1-min JTWC/NHC Standard]`
   - For IMD observations: `[3-min IMD RSMC Standard]`
2. **IMD Category Shield:**  
   When viewing Module A vision predictions, suppress IMD category pills unless accompanied by the disclaimer: `"Model predicts native 1-minute wind; IMD categories strictly require 3-minute averaging"`.
3. **Trajectory Studio Visualization:**  
   - Retain B0 (Persistence), B1 (Constant Motion), and B3 (Hybrid Residual) toggles.
   - Display 95% uncertainty ellipses based on empirical test residuals:
     - +6h: $\pm 33$ km
     - +12h: $\pm 70$ km
     - +24h: $\pm 158$ km

---

## 4. Modeling Roadmap for Phase V4.2

1. **Module A (TCIR Multi-Channel Ingestion):**
   - Extract paired TIR-1 (10.8 µm) and WV (6.7 µm) arrays from `data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5`.
   - Train dual-input ResNet-18 with physical Kelvin inputs on 8,740 global cyclone records.
2. **Module B (Unified Track & Intensity Candidate):**
   - Combine the curvature-constrained hybrid displacement head from `EXP-B1` with a trained recurrent intensity trend head.
   - Target: +24h track error $< 150.0$ km AND wind MAE $< 10.0$ kt.
