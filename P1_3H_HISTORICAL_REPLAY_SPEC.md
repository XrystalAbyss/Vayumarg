# VAYUMARG 3.0 — P1.3H HISTORICAL REPLAY ENGINE SPECIFICATION
## Deterministic Multi-Cyclone Historical Replay, Causal Telemetry, & Hindsight Verification

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3H Phase 2  
**Author:** Geospatial Visualization Specialist & Integration Lead  
**Branch:** `feat/v3-p13h-unified-prototype`  

---

## 1. Objectives & Replay Workflow

The Historical Replay Engine provides a deterministic, temporal-safe environment allowing researchers, evaluators, and operational meteorologists to step through authentic historical tropical cyclones in the North Indian Ocean basin.

### The 10-Step Operational Replay Sequence:
1. **Storm Selection:** User selects an authentic cyclone event (Primary: `BIPARJOY` 2023 or `AMPHAN` 2020; Secondary: `REMAL` 2024, `FANI` 2019).
2. **Replay Step / Issue Time ($T_0$):** User selects or scrubs to a discrete historical timestamp $T_0$.
3. **Observed Track Ingestion:** The engine extracts historical fixes strictly where $t \le T_0$ (leakage-shielded).
4. **Satellite Asset Association:** Queries available Level-1B INSAT-3DR/3DS multichannel crops nearest to $T_0$ ($|\Delta t| \le 3\text{h}$).
5. **Sensor Provenance Display:** Surfaces satellite sensor, channel, radiometric stats ($T_B$ min/max/mean), and calibration provenance.
6. **Module A Present-State Inference:** When authentic imagery is active at $T_0$, delegates intensity estimation to `satellite_cnn` (ResNet-18) returning native 1-minute wind and mapped category with explicit epistemic state.
7. **Module B Forward Forecast:** Generates multi-horizon (+6h, +12h, +24h) forecast using geodesic motion extrapolation (B1) or learned recurrent models (B2 / Hybrid).
8. **Trajectory Disambiguation:** Forecast points are rendered with distinct visual symbology (dashed orange line, circular error radii) to clearly distinguish them from observed fixes (solid cyan line).
9. **Retrospective Ground-Truth Revelation:** Upon replay progression or user verification toggle, retrospective ground-truth fixes for $t > T_0$ are revealed (dotted purple line with diamond markers).
10. **Numerical Verification:** Displays verified geodesic track errors (km) and intensity discrepancies (kt).

---

## 2. Temporal Safety & Data Path Separation

To eliminate scientific contamination and hindsight bias, the engine maintains three physically and logically isolated data paths:

```
[ Historical Track Database / Cache ]
                 |
        +--------+--------+
        |                 |
  (t <= T_0)          (t > T_0)
        |                 |
 [ Causal History ]  [ Retrospective Fixes ]
        |                 |
 +------+------+          |
 |             |          |
 v             v          v
[Module A]  [Module B]  [Hindsight Evaluator]
(Satellite) (Forecast)   (Verification)
```

1. **Causal History Path ($t \le T_0$):** Input to Module B and track visualizer. Zero future coordinates or intensities are present in this data structure.
2. **Prediction Path ($T_0 + \Delta t$):** Model outputs generated strictly from Causal History.
3. **Verification Path ($t > T_0$):** Retrospective ground-truth fixes queried independently. These are never provided to Module B during inference.

---

## 3. Cyclone Coverage & Case Catalog

| Cyclone | Season | Basin | Authentic Satellite Crops Available | Supported Replay Horizons | Verification Fixes Count | Replay Completeness |
|---|---|---|---|---|---|---|
| **BIPARJOY** | 2023 | Arabian Sea | 4 Level-1B multichannel crops (June 12-13, 2023: 17:58, 20:58, 23:58, 02:58 UTC) | +6h, +12h, +24h | 113 total fixes (IMD best-track) | **FULL VERTICAL SLICE** |
| **AMPHAN** | 2020 | Bay of Bengal | 4 Level-1B multichannel crops (May 19-20, 2020: 17:58, 20:58, 23:58, 02:58 UTC) | +6h, +12h, +24h | 51 total fixes (IMD best-track) | **FULL VERTICAL SLICE** |
| **REMAL** | 2024 | Bay of Bengal | 1 Level-1B multichannel crop (May 26, 2024: 18:02 UTC) | +6h, +12h, +24h | 34 total fixes | **PARTIAL** (Single-frame satellite) |
| **FANI** | 2019 | Bay of Bengal | 1 Level-1B multichannel crop (May 2, 2019: 23:58 UTC) | +6h, +12h, +24h | 48 total fixes | **PARTIAL** (Single-frame satellite) |

---

## 4. Replay State & API Orchestration

The backend exposes `/api/replay/state` and `/api/replay/timeline` to synchronize state deterministically across the frontend workspace:

```
GET /api/replay/timeline?storm_name={name}
-> Returns list of chronological timestamps, flags indicating satellite availability at each step, and default recommended demonstration milestones.

POST /api/replay/step
-> Request: { "storm_name": "BIPARJOY", "issue_time_utc": "2023-06-11T06:00:00Z", "include_verification": true }
-> Returns complete synchronized packet:
   - storm_profile
   - observed_track_up_to_t0
   - active_satellite_frame (null if none within window)
   - module_a_analysis (when satellite frame exists)
   - module_b_forecast (horizons: 6h, 12h, 24h)
   - verification (retrospective observations and geodesic errors)
```

This ensures single-roundtrip deterministic synchronization without race conditions or mismatched timestamps between map, satellite viewer, and forecast cards.
