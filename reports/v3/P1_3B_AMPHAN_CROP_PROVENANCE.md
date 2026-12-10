# VAYUMARG 3.0 — P1.3B AMPHAN CROP PROVENANCE

## 1. Executive Summary & Geometry Standard

To preserve strict scientific parity with the evaluation protocol established in Milestone P1.2D, multi-channel satellite crops for Cyclone AMPHAN (2020) were generated strictly via the canonical `MultiChannelCropEngine` using the standardized geometry contract:
- **Spatial Extent**: $800.0\text{ km} \times 800.0\text{ km}$ ($201 \times 201$ nodes).
- **Target Spatial Resolution**: $4.0\text{ km}$.
- **Channels Extracted & Coregistered**:
  - `TIR-1` ($10.8\ \mu\text{m}$, thermal infrared, native $4.0\text{ km}$)
  - `TIR-2` ($12.0\ \mu\text{m}$, split-window thermal infrared, native $4.0\text{ km}$)
  - `WV` ($6.9\ \mu\text{m}$, water vapor, native $8.0\text{ km} \to$ bilinear resampled to $4.0\text{ km}$)
  - `MIR` ($3.9\ \mu\text{m}$, mid-infrared, native $4.0\text{ km}$)

All five crops were verified to be 100% on disk (`is_fully_on_disk = True`), with valid calibration masks across all pixels.

---

## 2. Crop Inventory & Center Coordinate Provenance

The storm center coordinates for crop extraction were retrieved from the authoritative IMD / IBTrACS best-track fixes for Super Cyclone AMPHAN:

| Crop Identifier | Sequence Role | Nominal Time (UTC) | Source Granule | Center Latitude | Center Longitude | File Size (Bytes) | SHA-256 Digest |
|---|---|---|---|---|---|---|---|
| `AMPHAN_20200519_1758_MULTICHANNEL.h5` | Input $T_1$ ($T - 6\text{h}$) | 2020-05-19 17:58 | `3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5` | $18.40^\circ\text{N}$ | $87.20^\circ\text{E}$ | `542,081` | `2c4ea64785b7d5c8351deb32d8188ce1507993483b1d3a348367db728372eea3` |
| `AMPHAN_20200519_2058_MULTICHANNEL.h5` | Input $T_2$ ($T - 3\text{h}$) | 2020-05-19 20:58 | `3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5` | $18.70^\circ\text{N}$ | $87.20^\circ\text{E}$ | `593,218` | `9c477c2c7e74950c978e0d2d852ba5018baa7536e3e1a661ba9e967ea30ac49b` |
| `AMPHAN_20200519_2358_MULTICHANNEL.h5` | Input $T_3$ ($T_0$ Anchor) | 2020-05-19 23:58 | `3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5` | $19.10^\circ\text{N}$ | $87.50^\circ\text{E}$ | `604,505` | `9c0404ad5dc228116f7cb3ea53e9f795954c153181a18c2d209446cb50f7d5a7` |
| `AMPHAN_20200520_0258_MULTICHANNEL.h5` | Target $T_4$ (Oracle-Centered) | 2020-05-20 02:58 | `3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5` | $19.80^\circ\text{N}$ | $87.70^\circ\text{E}$ | `667,821` | `521e5e992863970a837bf8b7013db5981b3ed15e1b9e08d359f585bc1cf183c1` |
| `AMPHAN_20200520_0258_EARTH_FIXED_MULTICHANNEL.h5` | Target $T_4$ (Earth-Fixed Grid) | 2020-05-20 02:58 | `3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5` | $19.10^\circ\text{N}$ | $87.50^\circ\text{E}$ | `665,385` | `92a715e72adf23a5cea6ca60b03988f7545b7b1135e232ae940de705f4bd53e3` |

---

## 3. Radiometric Statistics of Coregistered Crops

Summary of physical brightness temperatures ($T_b$ in Kelvin) across the extracted crops:

| Crop | TIR-1 Min / Max / Mean | WV Min / Max / Mean | Center Pixel TIR-1 $T_b$ | Physical Characterization |
|---|---|---|---|---|
| **$T_1$ (1758 UTC)** | $179.86\text{K} / 277.11\text{K} / 199.61\text{K}$ | $179.69\text{K} / 238.14\text{K} / 205.36\text{K}$ | $179.86\text{K}$ (Clamped cold cloud canopy) | Intense eyewall deep convection |
| **$T_2$ (2058 UTC)** | $179.86\text{K} / 283.46\text{K} / 208.08\text{K}$ | $180.84\text{K} / 241.43\text{K} / 211.08\text{K}$ | $179.86\text{K}$ (Clamped cold cloud canopy) | Robust cold cloud shield |
| **$T_3$ (2358 UTC)** | $179.86\text{K} / 288.33\text{K} / 207.52\text{K}$ | $181.64\text{K} / 242.94\text{K} / 211.48\text{K}$ | $179.86\text{K}$ (Clamped cold cloud canopy) | Core convective eyewall at $T_0$ |
| **$T_4$ Oracle (0258 UTC)** | $179.86\text{K} / 287.30\text{K} / 211.43\text{K}$ | $187.95\text{K} / 245.91\text{K} / 215.26\text{K}$ | $179.86\text{K}$ (Clamped cold cloud canopy) | Storm-centered evaluation ground truth |
| **$T_4$ Earth-Fixed (0258 UTC)** | $179.86\text{K} / 289.37\text{K} / 211.22\text{K}$ | $187.95\text{K} / 245.65\text{K} / 214.81\text{K}$ | $179.86\text{K}$ (Clamped cold cloud canopy) | Stationary grid evaluation ground truth |

All crops conform to the canonical $201 \times 201$ node format and are stored in `data/processed/satellite/crops/`.
