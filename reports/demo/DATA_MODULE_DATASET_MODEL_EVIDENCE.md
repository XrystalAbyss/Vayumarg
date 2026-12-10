# VAYUMARG 3.0 — DATA MODULE: DATASET & MODEL EVIDENCE

**Record date:** 2026-11-19 (IST)
**Demo worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
**Research worktree:** `C:\Users\astra\Desktop\Project\Vayumarg_p13e`

All counts below are read from repository ledgers, manifests or verified reports at
build time by `scripts/build_dataset_index.py`. Values that cannot be established are
shown as `Not verified` — none are invented.

---

## 1. Six datasets audited

| # | Dataset | Provider | Sample unit | Independent storms |
|---|---|---|---|---|
| A | NASA Tropical Cyclone Wind Estimation | NASA IMPACT / NOAA | image frame | 25 |
| B | TCIR | National Taiwan University | image frame | 424 global / 75 NIO |
| C | IBTrACS v04r01 (NI) | NOAA / NCEI | best-track fix | 1,861 |
| D | INSAT-3DR L1C SGP | ISRO / MOSDAC | granule / observation | 18 |
| E | IMD / RSMC New Delhi best track | India Meteorological Department | best-track record | 18 |
| F | Module B track windows | IBTrACS-derived | temporal window | 51 |

**Sample units differ and are never summed.** A satellite granule, an image crop, an
IBTrACS fix, a storm and a temporal window are distinct populations.

---

## 2. Counts and sample units

### A. NASA — raw / train / val / test
- Raw images: **2,500** (25 storms), all with unique SHA-256.
- Train **1,619** frames / 15 storms · Validation **467** / 5 · Held-out **414** / 5.
- Storm-disjoint: train ∩ val = ∅, train ∩ test = ∅, val ∩ test = ∅.
- Labels: 1-minute sustained wind (kt), NOAA/JTWC convention.
- Known defect: 111 images (storm `gic`) are 1093×1093 identical-channel RGB containers;
  the manifest hardcodes 366×366 for all records.
- Evidence: `data/processed/satellite/nasa_cyclone/dataset_manifest.json`,
  `reports/v3/P0_DATASET_PROVENANCE_AND_GAPS.md`.

### B. TCIR — raw / NIO / storms / model usage
- Global frames **23,118** across **424** cyclones; North Indian Ocean **3,205** frames / **75** cyclones.
- Central Pacific 1,479 / 19; southern hemisphere 18,434 / 330 (excluded from the NIO baseline).
- Grid 0.07°; channels IR1 (10.8 µm), WV (6.7 µm), VIS (0.65 µm), PMW (85–91 GHz).
- NIO storm-disjoint split (seed 42): train **2,334** frames / 52 storms,
  val **427** / 11, test **444** / 12.
- Model usage: research candidates `t0_ir1` (IR1) and `t1_ir_wv` (IR1+WV), both ResNet-18.
- Evidence: `reports/v3/p14b_tcir_acquisition_readiness.json`,
  `reports/v3/p14c_tcir_evaluation_manifest.json`.

### C. IBTrACS — storms / track fixes / module usage
- Local CSV `data/raw/ibtracs_ni_v04r01.csv`: **62,886** fix rows, **1,861** storms.
- Basin rows: NI 57,874 · WP 4,529 · NA 482.
- Module usage: Module B track training (1982–2024, 3-hourly sliding windows,
  6h/12h/24h horizons); track visualisation; secondary intensity cross-check.
- Excluded from primary INSAT label construction — IMD/RSMC is primary.
- Agency averaging periods differ and are never silently converted.

### D. INSAT — manifest / acquired / qualified
- Manifest entries **284** · physically on disk **204** · qualified four-channel **196** ·
  partial **8** · not acquired **80**.
- 18 independent cyclones, 2017–2024.
- 204 granules SHA-256 verified from bytes, 0 problems, 0 identifier mismatches.
- Evidence: `reports/v3/p15c_granule_quality_ledger.json`,
  `p15d_a_granule_quality_ledger.json`, `p15e_1_quality_ledger.json`.

### E. IMD — track records / label usage
- Label records referenced by the audit: **112** (P1.5D-A label file); **204** INSAT
  observations carry a usable IMD wind.
- 3-minute sustained wind with official RSMC category thresholds; original values preserved.
- Labels are nearest original fixes; temporal offset recorded per observation and binned
  (0–30 / 30–90 / 90–180 min). No exact-time label is claimed.
- Original IMD workbooks are **not** held locally — verified extracts are used; the UI says so.

### F. Module B — raw fixes / windows / training storms
- Raw fixes: **62,886** (IBTrACS NI, shared with dataset C).
- Canonical evaluation windows **1,216** across **51** storms; horizons 6/12/24 h.
- Window-level records are not materialised locally; counts come from the canonical
  experiment report and are labelled as such.

---

## 3. Models verified

Eight model entries are exposed, each with an explicit status:

| Model | Architecture | Status |
|---|---|---|
| `satellite_cnn_best` | ResNet18-IR-SingleChannel | TRAINED_FROZEN_CHECKPOINT |
| `satellite_convlstm_best` | CycloneConvLSTM-32-64 | TRAINED_FROZEN_CHECKPOINT |
| `track_gru_best` | VayumargTrackGRU (2-layer GRU, 96 hidden, self-attention pooling) | TRAINED_FROZEN_CHECKPOINT |
| `track_hybrid_residual_best` | GRU + geodesic kinematic baseline + bounded MLP residual | TRAINED_FROZEN_CHECKPOINT |
| `t0_ir1` | ResNet-18 (IR1) | RESEARCH_EXPERIMENT_COMPLETE |
| `t1_ir_wv` | ResNet-18 (IR1+WV) | RESEARCH_EXPERIMENT_COMPLETE |
| `insat_zero_shot` | frozen NASA CNN, unchanged | EVALUATION_ONLY_NO_TRAINING |
| `a0_a3` | 1–4 channel input configurations | PROPOSED_NOT_TRAINED |

### Model checkpoints verified
Four frozen checkpoints from `reports/v3/checkpoint_cloud_registry_v3.json`
(registry verdict `VERIFIED_BYTE_FOR_BYTE`):

| Model | Bytes | SHA-256 (first 16) |
|---|---|---|
| `satellite_cnn_best` | 135,432,053 | `2613a63cac762151` |
| `satellite_convlstm_best` | 4,353,804 | `007aa5233373dbcc` |
| `track_gru_best` | 1,729,622 | `24d4788f8ebe2b02` |
| `track_hybrid_residual_best` | 210,882 | `7f23988c92e86b3c` |

TCIR candidate checkpoints (`d3944c30…`, `81e958de…`) are recorded in
`reports/v3/p14c_tcir_evaluation_manifest.json`.

### Model training evidence
- **NASA CNN:** trained on the NASA benchmark (2,500 images, 25 storms, 1-minute wind).
  Original-domain benchmark evidence only; the UI does not present INSAT numbers as
  training results.
- **TCIR candidates:** completed experiments. T0 IR1 test MAE **30.19 kt**,
  RMSE **32.04 kt**, mean bias **−30.19 kt**; T1 IR1+WV test MAE **30.74 kt**,
  RMSE **32.67 kt**. Recorded finding: **no significant improvement** from adding WV
  (Δ MAE = −0.55 kt in favour of IR1 alone).
- **INSAT:** zero-shot cross-sensor evaluation only; recorded MAE **13.7 kt** across
  eligible storms, with an explicit low bias from sensor LUT clipping and MTF differences.
- **No INSAT training has occurred.** `MODEL_TRAINING_NOT_AUTHORIZED` remains displayed.
- **No learning curves or training logs are held locally** for any model; the UI states
  this rather than rendering synthetic curves.

---

## 4. Source-specific EDA

| Dataset | EDA available | Local raw data |
|---|---|---|
| NASA | images per storm, split distribution, basin distribution, dimension distribution, wind summary | yes (manifest) |
| TCIR | census, splits, recorded experiment metrics | archive present in main checkout |
| IBTrACS | total fixes, storms, basin counts, fixes by year | yes (CSV) |
| INSAT | raw/qualified/partial, per-cyclone, basin, IMD category, daylight, label offset, partition | yes (granules) |
| IMD | usable labels, label-offset histogram | no — verified extracts only |
| Module B | canonical windows, storms, horizons | no — report counts only |

Every chart declares its population, denominator and units. Raw and qualified
populations are never mixed without an explicit label.

---

## 5. Real images and tracks available

- **INSAT:** 17 authenticated crops on disk across AMPHAN, BIPARJOY, REMAL, DANA, FANI,
  four channels each; gallery verified in-browser (`complete === true`, `naturalWidth === 201`).
- **IBTrACS:** full NI CSV available for the storm/fix explorer and track plots.
- **NASA:** 2,500 source images present locally (manifest verified).
- **TCIR:** archive present in the protected main checkout (14.95 GB extracted).
- **Module B:** window records are not materialised; no synthetic windows are drawn.

---

## 6. Dataset–model lineage matrix

| Model | Data used | Input | Task | Training status | Evaluation |
|---|---|---|---|---|---|
| `satellite_cnn_best` | NASA 2,500 images | single-channel IR | Intensity | Trained (frozen) | Original-domain benchmark |
| `t0_ir1` / `t1_ir_wv` | TCIR NIO subset | IR1 / IR1+WV | Intensity | Research experiments complete | Storm-disjoint NIO test |
| `insat_zero_shot` | Authentic INSAT cases | compatible IR | Intensity | **No INSAT training** | Recorded cross-sensor inference |
| `track_gru_best` | IBTrACS track windows | trajectory history | Forecast | Trained (frozen) | Horizon-wise geodesic error |
| `track_hybrid_residual_best` | IBTrACS + geodesic residual | trajectory/residual | Forecast | Trained (frozen) | Horizon-wise comparison |
| `a0_a3` | INSAT qualified observations | 1–4 channels | Proposed research | **Not trained** | No results exist |

The matrix distinguishes *trained on*, *evaluated on* and *proposed*.

---

## 7. Scientific limitations

- Cross-sensor intensity transfer carries a recorded low bias (MAE 13.7 kt) and is not
  operationally validated.
- IMD labels are nearest-fix, not exact satellite-instant measurements.
- The historical INSAT training cohort tops out at 65 kt; the held-out set reaches 130 kt,
  so evaluation is intensity extrapolation and no Extremely Severe example exists in training.
- TCIR's added WV channel showed no significant improvement — reported as such, not as a win.
- Crop-centre agreement does not establish independent geolocation accuracy.
- No model training curves or logs survive locally; none are fabricated.
- VAYUMARG is a non-operational research prototype and cannot issue cyclone warnings.

---

## 8. Browser validation

Verified from the running application on `http://127.0.0.1:8000/`:

- DATA MODULE opens; all **10** sub-tabs render with `#root` populated and **zero console errors**.
- Dataset Library: all six dataset detail views open with EDA panels and limitations.
- Models & Training: 8-row lineage matrix, clickable detail panels, comparison table.
- Explorer: 284 rows, page 1/15; filtered `basin=AS&quality=qualified` → 95 rows.
- Gallery: real calibrated imagery loads.
- Regression: the pre-existing 7 top-level screens remain functional.
- One defect was found and fixed during this pass: the INSAT dataset id did not map to
  its EDA key, so the detail view dereferenced null and blanked the SPA. Mapping fixed and
  a null guard added.

Screenshots: `reports/demo/shots/v2-01-library-nasa.png`, `v2-02-library-insat.png`,
`v2-03-models.png`, `v2-04-eda.png` (plus the earlier `data-*.png` set).

---

## 9. Offline acceptance

The launcher reports `Data mode: OFFLINE CACHE`; the DATA module reads only the local
consolidated index and local preview images. No MOSDAC login, download or network access
is required for any dataset, EDA, lineage or Q&A view.
