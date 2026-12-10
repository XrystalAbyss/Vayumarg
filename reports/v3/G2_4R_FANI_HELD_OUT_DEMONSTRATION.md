# VAYUMARG 3.0 — G2.4R1 CYCLONE FANI (2019) HELD-OUT DEMONSTRATION

**Storm:** Cyclone FANI (2019, Bay of Bengal)  
**IBTrACS SID:** `2019116N02090`  
**Dataset Split:** **TEST (Strictly Held-Out)** — Zero training or validation exposure  
**Forecast Issue Time (T0):** `2019-05-01 03:00:00 UTC`  
**Origin Coordinates:** 14.10°N, 84.00°E  
**Input History Window:** 8 consecutive 3-hourly fixes from `2019-04-30 06:00 UTC` to `2019-05-01 03:00 UTC` (strictly $\le T_0$)  

## 1. Trajectory Benchmark Across Horizons

| Horizon | Verifying UTC | Ground Truth Fix | B0: Stationary Persistence | B1: Constant Geodesic | B2: Learned Track GRU | B3: Physics-Guided Hybrid | Hybrid Skill vs Geodesic | Learned Residual (dx, dy) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **+6h** | 2019-05-01 09:00:00 UTC | (14.5°N, 84.1°E) | 45.76 km | 32.31 km | 47.9 km | **28.32 km** | **+12.4%** | (+5.5, +9.1) km |
| **+12h** | 2019-05-01 15:00:00 UTC | (15.0°N, 84.2°E) | 102.36 km | 65.45 km | 77.56 km | **53.08 km** | **+18.9%** | (+11.8, +17.0) km |
| **+24h** | 2019-05-02 03:00:00 UTC | (16.2°N, 84.7°E) | 245.3 km | 169.8 km | 157.34 km | **135.08 km** | **+20.4%** | (+27.2, +34.1) km |

## 2. Partition Separation & Scientific Integrity

- **Cyclone FANI (2019):** Partition: **TEST**. Independent validation baseline.
- **Cyclone BIPARJOY (2023):** Partition: **VAL**. Hyperparameter tuning and checkpoint selection.
- **Cyclone AMPHAN (2020):** Partition: **TRAIN**. Historical training sequence.

This three-cyclone comparative framework cleanly separates training exposure from independent validation.
