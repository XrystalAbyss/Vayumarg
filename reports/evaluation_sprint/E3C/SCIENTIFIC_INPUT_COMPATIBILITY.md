# E3C Scientific Input Compatibility Audit (Gate 1)

**Date:** 2026-11-30  
**Scope:** Comparison of E3B demonstration HDF5 crops (`data/processed/satellite/crops/*.h5`) against the frozen M4B/M5B INSAT L1C preprocessing contract (`data/processed/satellite/insat_l1c_crops_m5a.h5`).

---

## 1. Audited Demonstration Files

| Crop Filename | Source Granule | Center (Lat, Lon) | Channels | Grid & Extent |
|---|---|---|---|---|
| `BIPARJOY_20230612_2058_MULTICHANNEL.h5` | `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` | 20.3°N, 67.2°E | TIR-1, TIR-2, WV, MIR | 201×201 px (800×800 km, 4 km/px) |
| `BIPARJOY_20230612_2358_MULTICHANNEL.h5` | `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` | 20.6°N, 67.0°E | TIR-1, TIR-2, WV, MIR | 201×201 px (800×800 km, 4 km/px) |
| `REMAL_20240526_1802_MULTICHANNEL.h5` | `3RIMG_26MAY2024_1802_L1B_STD_V01R00.h5` | 21.7°N, 89.2°E | TIR-1, TIR-2, WV, MIR | 201×201 px (800×800 km, 4 km/px) |

---

## 2. Comparison with Frozen M4B/M5B L1C Contract

- **Calibration & Physical Units:** Both `L1B_STD` demo crops and M4B/M5B `L1C_SGP` crops use ISRO MOSDAC INSAT-3DR Imager LUT calibration to physical Kelvin (`K`):
  - `coregistered/TIR-1`: 4.0 km native resolution (`179.86–296.84 K`, `0` missing pixels).
  - `coregistered/WV`: 8.0 km native resolution (`101×101`) bilinearly resampled onto the `201×201` 4 km grid.
- **Normalization & Resizing:** Both paths apply identical clipping/normalization (`TIR1: (clip(170,320)-245)/35`, `WV: (clip(180,270)-235)/18`) and bilinear resize to `224×224`.
- **Detected Border-Fill Defect in `REMAL_20240526_1802_MULTICHANNEL.h5` (Fixed in E3C):**
  - `coregistered/WV` in `REMAL_20240526_1802_MULTICHANNEL.h5` contained **401 zero-value (`0.0 K`) border pixels** (`0.99%` of the 40,401-pixel grid) from bilinear resampling of `native/WV/brightness_temperature_k` (`179.69–256.25 K`), whereas `experimental_e2.py` previously only checked `TIR1` for `[100, 360] K` and silently clipped `0.0 K` WV pixels to `180.0 K`.
  - **Hardening Fix:** `experimental_e2.py` now validates **both** `TIR1` and `WV` against `[100, 360] K`; crops with `>25%` invalid pixels are rejected with `IncompatibleSatelliteInputError` (`422 INCOMPATIBLE_INPUT`), and `<=25%` border/fill pixels are masked to `NaN` (`235.0 K` neutral fill) rather than clipped to `180.0 K`.
- **Product-Level Domain Caveat (`L1B_STD` vs `L1C_SGP`):**
  - Demo crops originate from **ISRO MOSDAC `L1B_STD`** granules, whereas M4B/M5B `ExpC` was trained and evaluated on **Mercator-projected `L1C_SGP`** granules. While physical Kelvin LUTs, channel identities, FOV (`800×800 km`), and normalization match, `L1B_STD` vs `L1C_SGP` reprojection geometry differs. Therefore, **M5B's `16.18 kt` held-out MAE on `L1C_SGP` must not be claimed as directly validated on `L1B_STD` demo crops** without noting this product-level distinction.
