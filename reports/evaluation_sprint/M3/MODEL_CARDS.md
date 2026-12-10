# VAYUMARG 4.0 — Phase M3 Experimental Model Cards

All M3 checkpoints are stored in `models/vayumarg/candidates/m3/` and remain `EXPERIMENTAL_CANDIDATE` (no automatic production promotion; production checkpoints in `models/vayumarg/` untouched).

| Model ID | Architecture / Input | Target Convention | Test MAE (kt) | High-Int (`>=64 kt`) MAE | Pearson $r$ | Seed 42 SHA-256 (prefix) | Status |
|---|---|---|---|---|---|---|---|
| `M3_A1_resnet18_ir1` (3-seed ens) | ResNet-18 IR1 (224x224) | 1-min (TCIR) | `8.250` (`8.927` mean) | `21.747` | `0.7882` | `9c5ab91cd8ee4862` | `EXPERIMENTAL_CANDIDATE` |
| `M3_A2_efficientnet_b0_ir1` (3-seed ens) | EfficientNet-B0 IR1 (224x224) | 1-min (TCIR) | `7.572` (`8.057` mean) | `19.404` | `0.8130` | `31596b950d14cf54` | `EXPERIMENTAL_CANDIDATE` |
| `M3_A3_resnet18_ir1_wv` (3-seed ens) | ResNet-18 IR1+WV (224x224) | 1-min (TCIR) | `7.853` (`8.393` mean) | `20.794` | `0.8168` | `0dcf9d76bdbdbc14` | `EXPERIMENTAL_CANDIDATE` |
| `M3_A4_temporal_resnet18_gru` | ResNet-18 + GRU ($T=3$, $\le 18\text{h}$) | 1-min (TCIR) | `9.976` (vs `7.568` smoothing) | — | — | see `MODEL_A_RESULTS.json` | `EXPERIMENTAL_REJECTED` |
| `M3_A5_insat_partial_layer4_fc` | ResNet-18 IR1+WV (`layer4+fc` FT) | 1-min (INSAT/JTWC) | `15.892` (vs `36.757` ZS) | — | — | `5a9103c9570df075` | `EXPERIMENTAL_CANDIDATE` |
| `M3_LightGBM_v2` (3-seed ens) | LightGBM 29-feat causal tabular | 3-min (IMD) | `+6h: 3.050` / `+12h: 5.584` / `+24h: 9.260` | `5.791` / `10.299` / `19.372` | `0.965` / `0.911` / `0.805` | see `MODEL_B_RESULTS.json` | `EXPERIMENTAL_CANDIDATE` |
| `M3_CompactGRU_v2` (3-seed ens) | Residual GRU (10x9 seq + static) | 3-min (IMD) | `+6h: 3.180` / `+12h: 5.925` / `+24h: 10.048` | `5.993` / `11.151` / `21.958` | `0.967` / `0.903` / `0.763` | see `MODEL_B_RESULTS.json` | `EXPERIMENTAL_CANDIDATE` |
| `M3_Blend_v2` | Val-weighted LGBM+GRU blend | 3-min (IMD) | `+6h: 3.027` / `+12h: 5.535` / `+24h: 9.367` | `5.642` / `10.106` / `20.178` | `0.966` / `0.912` / `0.800` | N/A (ensemble) | `EXPERIMENTAL_CANDIDATE` |
