# VAYUMARG 3.0 — SCIENTIFIC CONTRACTS & METEOROLOGICAL CONVENTIONS

## 1. Wind Averaging Standard & Unit Conventions

| Standard | Averaging Period | Responsible Agencies | Vayumarg Handling |
|:---|:---|:---|:---|
| **WMO / JTWC / Saffir-Simpson** | 1-minute sustained | JTWC, NHC, TCIR reference labels | Native model output space ($V_{1\text{min}}$ in knots) |
| **IMD Standard** | 3-minute sustained | India Meteorological Department (IMD) | Preserved in raw track observations; labeled `IMD_3MIN` |
| **WMO 10-minute Standard** | 10-minute sustained | JMA, BoM, UKMO | Labeled `WMO_10MIN` |

### Invariant: Rejection of the 0.88 Factor
- The widely cited 0.88 conversion factor is mathematically calibrated for **1-minute to 10-minute** wind conversion (Harper et al., 2010), NOT 1-minute to 3-minute.
- Applying 0.88 to convert 1-minute to 3-minute IMD wind is scientifically invalid.
- Direct mathematical conversion between 1-minute and 3-minute wind without high-frequency turbulence power spectra is rejected. Cross-agency evaluations are classified as **`NOT_DIRECTLY_COMPARABLE`**.

---

## 2. Causal Evaluation Standards (Suite A vs. Suite B)

- **Suite A (Oracle Target Leaked):** Crops the future target frame centered on the cyclone's future center coordinates. **REJECTED** for operational verification because it assumes perfect future track knowledge.
- **Suite B (Operational / Causal):** Evaluates nowcasts on an Earth-fixed spatial domain centered at the analysis issue time $T_0$. **MANDATORY** for all reported skill metrics.

---

## 3. Supported Forecast Horizons
- Module B supports operational horizons of **+6 hours, +12 hours, and +24 hours**.
- Forecast horizons beyond +24h (+48h, +72h) are currently unsupported and rejected by the forecast adapter.
- Module A ConvLSTM produces nominal **+3 hours** convective nowcasting fields.
