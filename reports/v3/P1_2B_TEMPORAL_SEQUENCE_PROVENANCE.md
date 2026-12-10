# Vayumarg 3.0 — P1.2B Temporal Sequence Provenance: Cyclone BIPARJOY 3-Frame Series

**Milestone**: P1.2B Targeted MOSDAC Source Recovery & First Authentic Temporal Sequence  
**Component**: Spatiotemporal Data Processing  
**Subject**: First Verified Authentic 3-Frame Temporal Satellite Sequence for Cyclone BIPARJOY (2023)  
**Status**: `PROVENANCE_VERIFIED_EXPLORATORY`  

---

## 1. Sequence Architecture

Prior to Milestone P1.2B, Vayumarg possessed only isolated, single-frame satellite granules per storm, making recurrent spatiotemporal architectures (such as `satellite_convlstm_best.pt`) untestable against authentic multi-frame observational data.

Milestone P1.2B has assembled and verified the first **authentic 3-frame spatiotemporal sequence** from genuine ISRO MOSDAC INSAT-3DR observations of Cyclone BIPARJOY over a 6-hour synoptic window on June 12, 2023.

```
[Frame 0: 17:58 UTC] ---> (180 min) ---> [Frame 1: 20:58 UTC] ---> (180 min) ---> [Frame 2: 23:58 UTC]
 IMD: 20.1°N, 67.2°E                      IMD: 20.3°N, 67.2°E                      IMD: 20.6°N, 67.0°E
 VSCS, 85 kts, 962 hPa                    VSCS, 85 kts, 962 hPa                    VSCS, 85 kts, 962 hPa
```

---

## 2. Frame-by-Frame Data Lineage

### Frame 0 ($T_0$ = 17:58 UTC)
- **Granule**: `3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5`
- **Location**: `data/staging/satellite/mosdac_p12b/`
- **Crop**: `data/processed/satellite/crops/BIPARJOY_20230612_1758_MULTICHANNEL.h5`
- **Crop Size / SHA-256**: 744,898 bytes / `7ee0ffa047fe4b3ef3e8838aa6f70623848adfb856815d553dc1bdb72b1d67e5`
- **Center Fix**: `(20.1°N, 67.2°E)` (IMD 18:00 UTC best-track fix)
- **TIR-1 Stats**: Range [179.86 K, 296.52 K], Mean 235.42 K
- **Mask Validity**: 100.0%

### Frame 1 ($T_1$ = 20:58 UTC)
- **Granule**: `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5`
- **Location**: `data/staging/satellite/mosdac_p12b/`
- **Crop**: `data/processed/satellite/crops/BIPARJOY_20230612_2058_MULTICHANNEL.h5`
- **Crop Size / SHA-256**: 701,398 bytes / `b81e2a6266fc65916f78e479bd8cdb651349d163313ec179d6ddce1dc427782b`
- **Center Fix**: `(20.3°N, 67.2°E)` (IMD 21:00 UTC best-track fix)
- **TIR-1 Stats**: Range [179.86 K, 296.02 K], Mean 233.25 K
- **Mask Validity**: 100.0%

### Frame 2 ($T_2$ = 23:58 UTC)
- **Granule**: `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5`
- **Location**: `data/raw/satellite/insat_real/`
- **Crop**: `data/processed/satellite/crops/BIPARJOY_20230612_2358_MULTICHANNEL.h5`
- **Crop Size / SHA-256**: 697,937 bytes / `a4ce1ee39cb21cc016fb7d2cd929d775f31773ef4813d8cfc351f60cac1a835c`
- **Center Fix**: `(20.6°N, 67.0°E)` (IMD 00:00 UTC June 13 best-track fix)
- **TIR-1 Stats**: Range [179.86 K, 296.84 K], Mean 231.40 K
- **Mask Validity**: 100.0%

---

## 3. Spatiotemporal Sequence Tensor: `[3, 1, 64, 64]`

To interface with Vayumarg's baseline ConvLSTM vision architecture, the three consecutive TIR-1 crops were normalized to $[0.0, 1.0]$ brightness temperature scaling and resampled to $64 \times 64$ grid resolution:

| Property | Value |
|---|---|
| **File Location** | `data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_INPUT.h5` |
| **File Size / SHA-256** | 50,464 bytes / `58112d133f5be2e382f0f3bc18f03e0023aa007496d0f044c3e2f191be9d16f3` |
| **Tensor Dimensions** | `[3, 1, 64, 64]` (Time, Channel, Height, Width) |
| **Data Type** | `float32` |
| **Value Range** | Min `0.0000`, Max `0.6899` (no NaNs or infinite values) |
| **Cadence (`time_deltas_minutes`)** | `[180.0, 180.0]` (exactly 3 hours per step) |
| **Scientific Governance Label** | `CROSS_DOMAIN_EXPLORATORY_INFERENCE` |

---

## 4. Scientific Governance & Non-Inflation Rules

1. **Exploratory Status**: This sequence serves to verify that the software pipeline, input formatting, and tensor assembly function end-to-end on multi-frame authentic satellite data.
2. **No Claim of Predictive Accuracy**: Running the baseline ConvLSTM checkpoint against this single sequence is strictly exploratory. It must **not** be cited as validation of improved forecast skill or model accuracy.
3. **Immutability of Baseline Weights**: Checkpoint `satellite_convlstm_best.pt` has not been retrained, fine-tuned, or modified.
