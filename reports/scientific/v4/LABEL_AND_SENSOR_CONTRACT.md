# Vayumarg 4.0: Scientific Label & Sensor Contract

**System:** VAYUMARG 4.0 (AI/ML Decision Support System for Tropical Cyclone Analysis & Forecasting)  
**Authority:** [docs/SCIENTIFIC_CONTRACTS.md](../../../docs/SCIENTIFIC_CONTRACTS.md) | [AGENTS.md](../../../AGENTS.md)  
**Status:** Frozen Scientific Standard  
**Date:** 2026-11-22  

---

## 1. Core Coordinate, Temporal & Identity Contracts

### 1.1 Cyclone Identification
Every tracked observation and remote-sensing crop must possess a stable, non-colliding identifier:
- **Storm SID (`storm_sid`):** Canonical IBTrACS 13-character identifier formatted as `YYYYDDD[N/S][EE/WW]` (e.g., `2020138N10086` for Super Cyclone AMPHAN).
- **Storm Local Name (`storm_name`):** Normalized uppercase common name assigned by RSMC New Delhi or JTWC (e.g., `AMPHAN`, `REMAL`, `DANA`, `BIPARJOY`, `FANI`).
- **Basin Code (`primary_basin`):** Strictly `BOB` (Bay of Bengal) or `ARB` (Arabian Sea), hierarchically mapped under `NIO` (North Indian Ocean).

### 1.2 Temporal Protocol
- **UTC Enforcement:** All time parameters are strictly UTC ISO 8601 strings formatted as `YYYY-MM-DDTHH:MM:SSZ`. Local standard times (IST, UTC+05:30) are strictly forbidden in ML tensors, schemas, or storage keys.
- **Three-Time Distinction:**
  1. `observation_time_utc`: The exact valid scan time of the physical satellite observation or synoptic fix.
  2. `issue_time_utc`: The forecast initialization moment ($T_0$). All input features must have `observation_time_utc` $\le$ `issue_time_utc`.
  3. `valid_time_utc`: The future forecast projection moment ($T_0 + \Delta t$, where $\Delta t \in \{+6\text{h}, +12\text{h}, +24\text{h}\}$).

---

## 2. Meteorological Wind Averaging & Agency Provenance

### 2.1 The Two Non-Interchangeable Standards
1. **IMD Operational Standard (Regional Specialized Meteorological Centre - New Delhi):**
   - **Convention:** **3-minute sustained wind speed** at 10-meter elevation above surface over unobstructed open water.
   - **Units:** Knots ($\text{kt}$), where $1\text{ kt} = 0.514444\text{ m/s} = 1.852\text{ km/h}$.
   - **Provenance Tag:** `source_agency = "IMD"`.
2. **JTWC / NOAA NHC Standard (Joint Typhoon Warning Center):**
   - **Convention:** **1-minute sustained wind speed** at 10-meter elevation.
   - **Units:** Knots ($\text{kt}$).
   - **Provenance Tag:** `source_agency = "JTWC"` or `"NOAA"`.

### 2.2 Rejection of Conversion Factors (The 0.88 Ban)
> [!CAUTION]
> Under **Rule Zero** and [docs/SCIENTIFIC_CONTRACTS.md](../../../docs/SCIENTIFIC_CONTRACTS.md), **applying a blanket 0.88 conversion factor is prohibited**.
> The ratio $0.88$ represents an empirical conversion between 1-minute and 10-minute winds (WMO guidelines), **not** 1-minute to 3-minute winds. Converting between differing agency averaging periods introduces systemic pseudo-skill and spatial bias.
> Cross-agency intensity evaluations must be reported side-by-side or tagged as `NOT_DIRECTLY_COMPARABLE`.

---

## 3. Official IMD Category Scales & Operational Thresholds

When mapping intensity values to discrete categories for early-warning dissemination, the official IMD operational scale is authoritative:

| Intensity Range (knots) | IMD Meteorological Category | Abbreviation | Operational Significance |
|---|---|---|---|
| $< 17\text{ kt}$ | Low Pressure Area / Well Marked Low | `LPA` / `WML` | Pre-cyclonic disturbance |
| $17\text{--}27\text{ kt}$ | Depression | `D` | Initial cyclonic circulation |
| $28\text{--}33\text{ kt}$ | Deep Depression | `DD` | Pre-cyclonic gale threshold |
| $34\text{--}47\text{ kt}$ | Cyclonic Storm | `CS` | Named system; gale warnings issued |
| $48\text{--}63\text{ kt}$ | Severe Cyclonic Storm | `SCS` | Destructive storm surge onset |
| $64\text{--}89\text{ kt}$ | Very Severe Cyclonic Storm | `VSCS` | Hurricane-equivalent cyclone |
| $90\text{--}119\text{ kt}$ | Extremely Severe Cyclonic Storm | `ESCS` | Catastrophic infrastructure damage |
| $\ge 120\text{ kt}$ | Super Cyclonic Storm | `SuCS` | Maximum operational warning level |

*Note: For the NASA competition benchmark, classifier auxiliary heads were trained on 6 source-native discrete bins ($<28$, $28\text{--}33$, $34\text{--}47$, $48\text{--}63$, $64\text{--}89$, $\ge 90\text{ kt}$). These auxiliary bins do not supersede the official IMD taxonomy.*

---

## 4. Sensor & Input Channel Specifications

### 4.1 NASA Competition Benchmark Dataset
- **Platforms:** GOES-16 ABI Band 13 ($10.3\ \mu\text{m}$), Himawari-8 AHI Band 13 ($10.4\ \mu\text{m}$).
- **Spatial Resolution:** $366 \times 366$ px raw downsampled to $128 \times 128$ px single-channel grayscale array.
- **Normalization Standard:** Float32 tensor scaled to $[0.0, 1.0]$, then normalized with $\mu = 0.45$, $\sigma = 0.22$.

### 4.2 TCIR Multispectral Benchmark Dataset
- **Platforms:** Geostationary constellation (GOES, Meteosat, MTSAT/Himawari).
- **Channels:** Thermal Infrared (`TIR-1`, $10.8\ \mu\text{m}$), Water Vapor (`WV`, $6.9\ \mu\text{m}$), Visible (`VIS`), Passive Microwave (`PMW`).
- **Spatial Resolution:** $128 \times 128$ px centered on storm eye, normalized $[0.0, 1.0]$.

### 4.3 Authentic INSAT-3D/3DR (ISRO MOSDAC)
- **Platforms:** INSAT-3D ($82^\circ\text{E}$ geostationary) and INSAT-3DR ($74^\circ\text{E}$ geostationary).
- **Channels:**
  1. `TIR-1` ($10.8\ \mu\text{m}$, 4 km resolution): Core convective cloud-top brightness temperatures.
  2. `WV` ($6.9\ \mu\text{m}$, 8 km resolution): Upper-tropospheric moisture and outflow dynamics.
  3. `TIR-2` ($12.0\ \mu\text{m}$, 4 km resolution): Split-window atmospheric moisture attenuation correction.
  4. `MIR` ($3.9\ \mu\text{m}$, 4 km resolution): Middle-infrared day/night convective core microphysics.
- **Calibration Status:** Calibrated Level-1B / Level-1C top-of-atmosphere brightness temperature ($T_B$ in Kelvin, $180\text{--}320\text{ K}$) mapped to normalized 8-bit visual and floating-point scientific tensors.

---

## 5. Quality Control & Missingness Protocols

1. **Spacecraft Settle / Line Corruption:** Any granule containing missing scan-lines $> 5\%$ within the central $64 \times 64$ core region is flagged as `DATA_QUALITY_CORRUPT` and omitted from model inputs.
2. **Missing Sensor Channels:** When multi-spectral inference models (e.g. `T1` IR+WV) encounter a missing Water Vapor channel, they must gracefully fall back to the single-channel `T0` (IR-only) model or report `UNAVAILABLE_CHANNEL_WV` rather than imputing unphysical zeros.
3. **Quarantine of Incomplete Files:** No model may read from any file bearing the `.part` extension.
