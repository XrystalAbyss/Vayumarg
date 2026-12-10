# VAYUMARG 4.0 — Verified Frozen Results Table

**Status:** `F1_EVIDENCE_PACKAGE_READY`  
**Provenance Note:** All metrics below are extracted verbatim from their original frozen evaluation reports. **M5B was NOT rerun** during E3E-R or F1. Different evaluation cohorts are kept strictly separate.

---

## 1. Module A — Frozen M5B INSAT-3DR L1C Evaluation (`5` Unseen Storms, `50` Crops, JTWC `1-min` Wind)

Source: [M5B_FINAL_REPORT.md](../../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md), [M5B_ENSEMBLE_RESULTS.json](../../reports/evaluation_sprint/M5B/M5B_ENSEMBLE_RESULTS.json), [M5B_INTENSITY_ANALYSIS.json](../../reports/evaluation_sprint/M5B/M5B_INTENSITY_ANALYSIS.json).

### A. Primary 5-Storm Cohort (`ARNAB` provisional, `NISARGA`, `GAJA`, `MORA`, `SAGAR` — `50` crops, `21` $\ge 64\text{ kt}$)

| Model | Storm-Equal MAE (kt) | Sample MAE (kt) | RMSE (kt) | Bias (kt) | Pearson $r$ | $\ge 64\text{ kt}$ Sample MAE (`n=21`) | $\ge 64\text{ kt}$ Bias (kt) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`M3_A3_resnet18_ir1_wv_seed42` (Zero-Shot)** | `20.7280` | `20.7280` | `25.6898` | `-18.5957` | `0.5686` | `31.8569` | `-31.8569` |
| **`ExpB_ResNet18_IR_WV_PartialFT_Bal` (3-seed ens)** | `18.1254` | `18.1254` | `22.3728` | `-10.0117` | `0.5937` | `24.8612` | `-16.1650` |
| **`ExpC_ResNet18_IR_WV_BoundedFullFT` (3-seed ens)** | **`16.1828`** | **`16.1828`** | **`21.2052`** | `-12.7984` | **`0.6639`** | **`23.2822`** | `-19.5037` |

### B. Sensitivity: Final-Track-Only 4 Storms (`40` crops, excluding provisional `ARNAB`, `16` $\ge 64\text{ kt}$)

| Model | Storm-Equal MAE (kt) | RMSE (kt) | Bias (kt) | Pearson $r$ | $\ge 64\text{ kt}$ Sample MAE (`n=16`) |
|---|---:|---:|---:|---:|---:|
| **`M3_A3_resnet18_ir1_wv_seed42` (Zero-Shot)** | `18.9961` | `23.5206` | `-16.5573` | `0.4707` | `30.5004` |
| **`ExpB_ResNet18_IR_WV_PartialFT_Bal` (3-seed ens)** | `18.8607` | `23.0638` | `-10.7676` | `0.4150` | `28.2755` |
| **`ExpC_ResNet18_IR_WV_BoundedFullFT` (3-seed ens)** | **`16.0983`** | **`20.5977`** | `-12.0664` | **`0.5522`** | **`25.2026`** |

- **Strengths & Underprediction:** Bounded full fine-tuning (`ExpC`) reduced overall MAE by `4.5452 kt` vs. zero-shot on the 5-storm cohort (95% storm-cluster bootstrap CI `[-7.8983, -1.4432]`) and retained a `-2.8978 kt` advantage on the 4 final-track storms (`[-5.1128, -0.6828]`). In contrast, `ExpB` improved mainly on provisional `ARNAB` and was nearly flat on the 4 final-track storms (`-0.1354 kt`). Both adapted models exhibit systematic negative bias (`-10.01` to `-12.80 kt` overall; `-16.17` to `-19.50 kt` at $\ge 64\text{ kt}$), so operational promotion was **rejected**.

---

## 2. Module A — NASA Benchmark & TCIR Baselines (Distinct Cohorts)

| Cohort | Model | Metric | Value | Source |
|---|---|---|---|---|
| **NASA Test (`414` frames, `5` storms, 1-min)** | `satellite_cnn` (ResNet-18 IR) | MAE / RMSE / $r$ | `10.00 kt` / `14.26 kt` / `0.8642` | [MODEL_REGISTRY.json](../../reports/consolidation/U2/MODEL_REGISTRY.json) |
| **NASA Seq Test (`399` seqs, `5` storms, 1-min)** | `convlstm` (`64×64`, $T=3$) | Wind MAE / Pixel MSE Skill | `17.20 kt` / `+18.35%` vs persistence (`0.01084` vs `0.01328`) | [MODEL_REGISTRY.json](../../reports/consolidation/U2/MODEL_REGISTRY.json) |
| **TCIR Test (`427` frames, `11` storms, 1-min)** | `M3_A1_resnet18_ir1` (3-seed ens) | MAE / RMSE / $\ge 64\text{ kt}$ MAE | `8.250 kt` / `12.433 kt` / `21.747 kt` | [MODEL_A_RESULTS.json](../../reports/evaluation_sprint/M3/MODEL_A_RESULTS.json) |
| **TCIR Test (`427` frames, `11` storms, 1-min)** | `M3_A2_efficientnet_b0_ir1` (3-seed ens) | MAE / RMSE / $\ge 64\text{ kt}$ MAE | `7.572 kt` / `11.712 kt` / `19.404 kt` | [MODEL_A_RESULTS.json](../../reports/evaluation_sprint/M3/MODEL_A_RESULTS.json), [MODEL_CARDS.md](../../reports/evaluation_sprint/M3/MODEL_CARDS.md) |
| **TCIR Test (`427` frames, `11` storms, 1-min)** | `M3_A3_resnet18_ir1_wv` (3-seed ens) | MAE / RMSE / $\ge 64\text{ kt}$ MAE | `7.853 kt` / `11.600 kt` / `20.794 kt` | [MODEL_A_RESULTS.json](../../reports/evaluation_sprint/M3/MODEL_A_RESULTS.json) |

---

## 3. Module B — Track Forecasting (`1,216` Test Windows, `72` Partition / `51` Active Storms)

Source: [MODULE_B_BASELINE_RESULTS.json](../../reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json).

| Model | +6h Mean / RMSE (km) | +12h Mean / RMSE (km) | +24h Mean / RMSE (km) | +24h Skill vs `B0` | +24h Skill vs `B1` |
|---|---:|---:|---:|---:|---:|
| **`B0_Persistence`** | `97.51` / `108.68` | `193.84` / `213.73` | `388.47` / `425.58` | — | — |
| **`B1_Constant_Motion`** | `35.32` / `48.24` | `78.27` / `98.70` | `180.49` / `218.19` | `53.54%` | — |
| **`B2_Learned_GRU` (`track_gru`)** | `42.19` / `50.77` | `89.77` / `105.49` | `239.35` / `276.14` | `38.39%` | `-32.61%` |
| **`B3_Hybrid_Residual` (Champion)** | **`33.31`** / **`44.19`** | **`70.62`** / **`87.45`** | **`158.06`** / **`189.35`** | **`59.31%`** | **`12.43%`** |

---

## 4. Module B — Wind Intensity Results (Two Separate Agency Cohorts)

### A. IMD 3-Minute Sustained Wind (`DATASET_B_IMD` Test: `59` Storms, `1,227` Total / `1,194` at `+6h`, `1,044` at `+12h`, `918` at `+24h`)
Source: [MODEL_B_RESULTS.json](../../reports/evaluation_sprint/M3/MODEL_B_RESULTS.json), [MODEL_CARDS.md](../../reports/evaluation_sprint/M3/MODEL_CARDS.md).

| Model (3-Seed Ensemble) | +6h MAE / $\ge 64\text{ kt}$ / RI | +12h MAE / $\ge 64\text{ kt}$ / RI | +24h MAE / $\ge 64\text{ kt}$ / RI |
|---|---|---|---|
| **`M3_LightGBM_v2`** | `3.050` / `5.791` / `10.025 kt` | `5.584` / `10.299` / `19.916 kt` | `9.260` / `19.372` / `31.956 kt` |
| **`M3_CompactGRU_v2`** | `3.180` / `5.993` / `10.099 kt` | `5.925` / `11.151` / `20.901 kt` | `10.048` / `21.958` / `33.171 kt` |
| **`M3_Blend_v2`** | `3.027` / `5.642` / — | `5.535` / `10.106` / — | `9.367` / `20.178` / — |

### B. JTWC 1-Minute Sustained Wind (`V4.2B` Test: `39` Storms, `1,304` Windows)
Source: [WIND_BASELINE_COMPARISON.json](../../reports/scientific/v4_2b/WIND_BASELINE_COMPARISON.json), [WIND_CANDIDATE_TRAINING.json](../../reports/scientific/v4_2b/WIND_CANDIDATE_TRAINING.json).

| Model | +6h MAE (kt) | +12h MAE (kt) | +24h MAE (kt) |
|---|---:|---:|---:|
| **`W0_Persistence`** | `3.33` | `6.55` | `12.16` |
| **`W1_Bounded_Tendency`** | `2.74` | `5.96` | `12.74` |
| **`W2_CLIPER_Ridge`** | `2.74` | `5.25` | **`9.72`** |
| **`EXP-W1` (Seed 100 Champion)** | **`2.49`** | **`5.10`** | `9.91` |
