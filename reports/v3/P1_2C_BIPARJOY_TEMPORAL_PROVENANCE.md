# Vayumarg 3.0 — P1.2C Three-Frame BIPARJOY Temporal Provenance Manifest

**Milestone**: P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness  
**Component**: Spatiotemporal Data Lineage  
**Subject**: Provenance, Timing Structure, and Integrity of Cyclone BIPARJOY 3-Frame Input Series  
**Status**: `THREE_FRAME_PROVENANCE_VERIFIED`  

---

## 1. Sequence Lineage Summary

The input spatiotemporal sequence consists of three distinct, consecutive, authentic ISRO INSAT-3DR Level 1B observations of Cyclone BIPARJOY during its mature Very Severe Cyclonic Storm (VSCS) stage over the Arabian Sea on June 12–13, 2023.

```
[Frame 0: 18:00:38Z Midpoint] ---> 180.03 min ---> [Frame 1: 21:00:40Z Midpoint] ---> 179.97 min ---> [Frame 2: 00:00:38Z Midpoint]
  IMD: 20.1°N, 67.2°E                                IMD: 20.3°N, 67.2°E                                IMD: 20.6°N, 67.0°E
  VSCS, 85 kt, 962 hPa                              VSCS, 85 kt, 962 hPa                              VSCS, 85 kt, 962 hPa
```

---

## 2. Granule-Level Timing & Cryptographic Audit

### Frame 0 ($t = 0$)
- **Granule Filename**: `3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5`
- **Granule SHA-256**: `a56110e54b4b9a8761976e618e10d1bc3ee9d58ac1d1366dc28a876402bd530a`
- **MOSDAC Granule ID**: `11787480`
- **Acquisition Start Time**: `2023-06-12T17:58:29Z`
- **Acquisition End Time**: `2023-06-12T18:02:47Z` (Duration: 258 seconds)
- **Representative Midpoint**: `2023-06-12T18:00:38Z`
- **IMD Synoptic Fix**: `2023-06-12T18:00:00Z` (`(20.1°N, 67.2°E)`, 85 kt, 962 hPa)
- **Temporal Alignment Offset**: `+38.0 seconds` (+0.63 min from IMD fix)
- **Multi-Channel Crop File**: `BIPARJOY_20230612_1758_MULTICHANNEL.h5` (744,898 bytes, SHA `7ee0ffa047fe4b3ef3e8838aa6f70623848adfb856815d553dc1bdb72b1d67e5`)

### Frame 1 ($t = 1$)
- **Granule Filename**: `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5`
- **Granule SHA-256**: `c6e7102a35296f076fa0090ef6f785618134a07aa4bad35dbb0b5ec74bf099a6`
- **MOSDAC Granule ID**: `11788602`
- **Acquisition Start Time**: `2023-06-12T20:58:31Z`
- **Acquisition End Time**: `2023-06-12T21:02:49Z` (Duration: 258 seconds)
- **Representative Midpoint**: `2023-06-12T21:00:40Z`
- **IMD Synoptic Fix**: `2023-06-12T21:00:00Z` (`(20.3°N, 67.2°E)`, 85 kt, 962 hPa)
- **Temporal Alignment Offset**: `+40.0 seconds` (+0.67 min from IMD fix)
- **Multi-Channel Crop File**: `BIPARJOY_20230612_2058_MULTICHANNEL.h5` (701,398 bytes, SHA `b81e2a6266fc65916f78e479bd8cdb651349d163313ec179d6ddce1dc427782b`)

### Frame 2 ($t = 2$, Forecast Issue Time)
- **Granule Filename**: `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5`
- **Granule SHA-256**: `b2f15cae5139468e2bac1804fd25138bff402b266c7939a7f2cd91a4b5a15220`
- **MOSDAC Granule ID**: `11789302`
- **Acquisition Start Time**: `2023-06-12T23:58:30Z`
- **Acquisition End Time**: `2023-06-13T00:02:47Z` (Duration: 257 seconds)
- **Representative Midpoint**: `2023-06-13T00:00:38Z`
- **IMD Synoptic Fix**: `2023-06-13T00:00:00Z` (`(20.6°N, 67.0°E)`, 85 kt, 962 hPa)
- **Temporal Alignment Offset**: `+38.0 seconds` (+0.63 min from IMD fix)
- **Multi-Channel Crop File**: `BIPARJOY_20230612_2358_MULTICHANNEL.h5` (697,937 bytes, SHA `a4ce1ee39cb21cc016fb7d2cd929d775f31773ef4813d8cfc351f60cac1a835c`)

---

## 3. Spatiotemporal & Sampling Cadence Verification

1. **Sampling Intervals**:
   - $\Delta t_{0 \rightarrow 1} = 21:00:40 - 18:00:38 = 3\text{h } 02\text{s} = 180.03\text{ minutes}$.
   - $\Delta t_{1 \rightarrow 2} = 00:00:38 - 21:00:40 = 2\text{h } 59\text{m } 58\text{s} = 179.97\text{ minutes}$.
   - Cadence is strictly uniform at **180 minutes** (3.0 hours).
2. **Model Cadence Agreement**:
   - The NASA training dataset has a mean sequence sampling cadence of 3.00 hours (median 2.50 hours).
   - Although the `CycloneConvLSTM` architecture has no explicit time-step parameter in its forward pass, the 180-minute cadence aligns closely with the training data's distribution mean.
3. **No Duplicate or Leaked Frames**:
   - All three granules have distinct filenames, sizes, and SHA-256 hashes.
   - All three IMD track fixes are historical synoptic best-track records occurring at or before issue time (2023-06-13 00:00:00Z).
   - No post-issue data was consumed.
