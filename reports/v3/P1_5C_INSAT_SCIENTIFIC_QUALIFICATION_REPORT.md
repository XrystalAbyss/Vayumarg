# VAYUMARG 3.0 — P1.5C
## INSAT-3DR L1C Scientific Qualification, Four-Channel Calibration & Cyclone Label Integrity

**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg_p13e`
**Branch:** `feat/v3-p15b-insat-expansion`
**Scope:** scientific data validation of the 60 acquired P1.5B granules. No new downloads, no ML training, no production change.

---

## Gate 0 — Archive preserved and audited

| Check | Result |
|---|---|
| Raw files present | **60 / 60** |
| SHA-256 recomputed and matched to the acquisition ledger | **60 / 60** |
| Granule IDs / acquisition times vs frozen manifest | **60 / 60 conform** |
| Storm composition | 20 OCKHI, 20 TITLI, 20 KYARR |
| Physical immutable | Source HDF5 only ever opened read-only; SHA-256 unchanged after processing |
| Python imports | `vayumarg` resolves to `…\Vayumarg_p13e\src` (worktree) |
| Earlier archives | Main-checkout `insat_real` (6 files) and `tcir` (1 file) intact and untouched. The worktree `data/raw` is a real directory, so those earlier archives are **disconnected** here rather than shadowed. |
| Additional downloads | none |

### Transfer-accounting reconciliation

| Component | Bytes |
|---|---|
| Raw physical total (60 files) | 3,355,415,886 |
| Recovery-run verified transfer | 2,873,975,824 |
| Files already valid before that run (6) | 426,266,698 |
| Individually recovered granules (2) | 55,173,364 |
| **Sum of components** | **3,355,415,886** |
| **Unexplained difference** | **0** |

The previously reported 55,173,364-byte gap is *exactly* the two granules recovered by single-granule re-runs after the batch ledger was written (10,765,195 + 44,408,169). Nothing is unaccounted.
Accounted transfer **3.125 GiB** is within the 3.5 GiB allowance. The earlier pre-fix attempts that downloaded and then destroyed files consumed additional bandwidth that the driver never credited; that historical figure is **not certified**.

---

## Stage 1 — Real HDF5 scientific structure

Each granule is an INSAT-3DR IMAGER **L1C SECTOR** product (`Satellite_Name=INSAT-3DR`, `Sensor_Id=IMG`, `Processing_Level=L1C`, `Product_Type=SECTOR`, WGS84).

- **Digital counts, not temperatures.** `IMG_*` are 10-bit `uint16` counts (`bits_per_pixel=10`), `_FillValue=1023` (IR) / `0` (VIS, SWIR).
- **Physical values are lookup tables.** `IMG_<CH>_RADIANCE` (mW cm⁻² sr⁻¹ µm⁻¹), `IMG_<CH>_TEMP` (K) and `IMG_VIS_ALBEDO` (%) are 1024-entry LUTs indexed by count.
- **Geolocation is a projection, not a lat/lon grid.** `Projection_Information` defines a spherical Mercator (`grid_mapping_name=mercator`, `longitude_of_projection_origin=75`, `standard_parallel=0`, false easting/northing 0) with `X` (3062 columns) and `Y` (3207 rows) in metres.
- **Uniform 4 km product grid.** Measured pixel spacing is 4.00 km in both axes for *all* channels. WV sensor-native is 8 km and VIS/SWIR native 1 km — both are resampled to the 4 km product grid.
- **Per-pixel geometry present:** `Sat_Azimuth`, `Sat_Elevation`, `Sun_Azimuth`, `Sun_Elevation` (0.01° scale, `_FillValue` 32767).
- **Acquisition time** from `Acquisition_Start_Time` / `Acquisition_End_Time` and `time` (minutes since 2000-01-01).

### Calibration convention (evidence-based)

The correct mapping is **direct indexing by the stored DN**: `value = LUT[clip(DN, 0, 1023)]`.

1. `Planck(LUT_RAD[i]) == LUT_TEMP[i]` at the same index — median agreement **0.036–0.041 K** across all 60 granules, so the two LUTs share one index convention.
2. Direct indexing gives physically plausible temperatures (TIR-1 mean ≈ 269 K, cold convective tops near 180 K). Inverted indexing gives 287–340 K — impossible for Earth's atmosphere.
3. Independent night-time check: a 01:45 IST granule has a direct-indexed VIS albedo of **4.7 %** (dark) versus **99.8 %** inverted.

The `online_radiance_*` attributes are *not* in the same convention: they agree with the LUTs only when their count variable is taken as `1023 − DN` (the convention flagged by each IR channel's `invert = true`). They are retained as provenance only and are **not** used for calibration.

---

## Stage 2 — Four-channel physical validation

QA is assessed on the **storm-centred crop**, not the full array, because the L1C SGP product is a sector image and much of the array is legitimately fill.

- **Sector coverage** (full-array valid fraction, TIR-1): OCKHI 100 %; TITLI ≈ 16.7 %; KYARR 6 granules 100 %, 14 granules ≈ 17.4 %.
- **Crop validity** (1000 km extent, 251×251 at 4 km): **58 / 60 granules have ≥ 90 % valid pixels in all four channels.** The two exceptions are early Titli sectors (`3RIMG_08OCT2018_0015` 0.598, `3RIMG_08OCT2018_0319` 0.629).
- **Clamping** at the cold LUT boundary is negligible (≤ 2.8 % of valid pixels).
- **WV resolution is kept explicit:** the delivered product is 4 km for every channel; the 8 km sensor-native WV is a resampled representation and is never labelled as native.

### MIR daytime reflected-solar contamination

Quantified using `Sun_Elevation` against TIR-1:

| Condition | n | MIR mean | TIR-1 mean | Δ(MIR − TIR1) |
|---|---|---|---|---|
| Night (sun ≤ 0°) | 6 | 275.8 K | 276.0 K | **−0.2 K** |
| Day (sun > 0°) | 49 | 286.1 K | 278.5 K | **+7.6 K** |

The day-time offset scales with sun elevation (≈ +13 K at 49°, ≈ +2.5 K near 2°). This is reflected-solar contamination in the 3.9 µm channel and is the dominant day/night inconsistency. **Consequence for learning:** MIR is not directly comparable between day and night; any model using MIR must either restrict to night-time, model the solar term, or treat day/night as a covariate.

---

## Stage 3 — Storm-centre geolocation

- Positions come from the **IMD/RSMC New Delhi best track**, matched by time (never by approximation).
- The crop is centred on the nearest valid pixel to the matched best-track position.
- **Separation between the crop centre and the IMD position: max 2.7 km, mean 1.5 km** — sub-pixel agreement, confirming the Mercator geolocation.
- Crop extent 1000 km (1004 km actual), consistent orientation, shared extent across channels, valid-pixel masks retained.
- Every crop contains the intended storm centre plus surrounding atmosphere.

---

## Stage 4 — Wind-label acquisition and verification

**Primary source (authoritative):** IMD/RSMC New Delhi, *Best Tracks Data (1982–2025)* — official XLSX, per-year sheets, 3-hourly **3-minute sustained** winds.
- OCKHI: 53 records, 20–85 kt
- TITLI: 35 records, 20–80 kt
- KYARR (spelled **KYAAR** in the IMD file): 75 records, 20–130 kt

**Secondary source:** NOAA IBTrACS NI v04r01 (agency fields preserved) — 60/60 granules matched; NEWDELHI 3-min wind 57/60, USA 1-min wind 60/60, WMO wind 53/60.

- **All 60 granules carry a directly observed IMD label** (no interpolation needed): max |Δt| **2.75 h**, mean **1.02 h**.
- Wind is **never** taken from an interpolated record; position interpolation is only used when justified and is flagged.
- Averaging periods are preserved and never converted: IMD 3-minute and JTWC/IBTrACS 1-minute values remain distinct fields.
- Values are the instantaneous best-track intensity at the matched time — **peak intensity is never assigned to every image**.

---

## Stage 5 — Derived scientific dataset

`reports/v3/p15c_derived/`

- `p15c_derived_channels.h5` (118 MB) — brightness-temperature crops (K), 1000 km extent, 4 km grid, for the 58 qualified granules:
  - **A0** = TIR-1 · **A1** = TIR-1 + WV · **A2** = TIR-1 + TIR-2 + WV · **A3** = TIR-1 + TIR-2 + WV + MIR
  - Per-channel datasets are also stored individually.
- `p15c_derived_manifest.jsonl` — one record per observation linking source filename, source SHA-256, product code, timestamp, storm, calibration version, geolocation transform, crop geometry, channel quality and label status.
- `p15c_channel_gallery.png` — weak (OCKHI 25 kt) / moderate (OCKHI 70 kt) / intense (KYARR 130 kt) comparison on a **shared 180–320 K** scale.

No normalised model input is written; physical values are preserved by construction. No raw data is duplicated.

---

## Stage 6 — Independence and limitations

- The 60 granules are **60 acquisition times across 3 independent cyclones**, not 60 independent cases.
- Effective sample sizes: **60 unique acquisition times**, **3 independent cyclones**.
- No storm's images may be split across training and test partitions; the pre-registered `candidate_test` designation is preserved.
- Three storms are insufficient to claim generalisable four-channel relationships.

---

## Stage 7 — Quality acceptance

| Status | Count |
|---|---|
| `VALID_FOUR_CHANNEL_LABELED` | **58** |
| `PARTIAL_CHANNEL` | **2** |
| `VALID_FOUR_CHANNEL_UNLABELED` | 0 |
| `INVALID_GEOLOCATION` / `INVALID_CALIBRATION` / `INSUFFICIENT_CROP_COVERAGE` / `REQUIRES_REVIEW` | 0 |

Flagged files (retained, not discarded):
- `3RIMG_08OCT2018_0015_L1C_SGP_V01R00.h5` — crop valid fraction 0.598
- `3RIMG_08OCT2018_0319_L1C_SGP_V01R00.h5` — crop valid fraction 0.629

Both are early Titli sectors that do not fully cover the 1000 km crop; a smaller crop extent would recover them.

---

## Stage 8 — Tests and reproducibility

**51 tests pass** (`uv run --with pytest`), 1 non-blocking config warning.

- New `tests/unit/test_p15c_insat_l1c_qual.py` (13 tests): direct-LUT calibration, Planck consistency of the LUTs, fill/clamp masks, Mercator geolocation, crop geometry, rejection of non-L1C files, direct vs interpolated label matching, wind-averaging preservation, no cross-agency conversion, source immutability, storm integrity / no cross-storm leakage, native-vs-product resolution.
- Existing P1.5B suites (38 tests) still pass.
- Tests use small synthetic fixtures; the large authentic granules are not loaded.

Two genuine defects were found and fixed by these tests:
1. `open_granule` validated *attributes* with `in h5`, which only sees datasets.
2. `channel_mask` assumed every channel has a brightness-temperature LUT (VIS/SWIR do not).

---

## Stage 9 — Acquisition planning decision

**Recommended direction: B — fewer observations from more independent storms.**

Rationale: the limiting factor is not image count but cyclone diversity. Three storms cannot support a generalisable four-channel model, and 20 near-identical OckHI frames add little independent information. Additional value would come from new, independent cyclones with contrasting intensity ranges and both day and night coverage.

A pre-registered shortlist should target **≥ 6–8 additional independent North Indian Ocean cyclones** spanning weak to very severe, with the same L1C SGP product, 3-hourly sampling, and the same IMD/RSMC + IBTrACS labelling pipeline. Storage/transfer per storm at the observed rate (≈ 20 granules × ~35 MB ≈ 0.7 GiB) is modest. **Nothing was downloaded in this phase.**

---

## Final handoff

| Field | Value |
|---|---|
| **PHYSICAL FILES VERIFIED** | **60 / 60** (SHA-256 + HDF5) |
| **FOUR-CHANNEL SCIENTIFICALLY VALID** | **58 / 60** |
| **INVALID OR FLAGGED OBSERVATIONS** | **2** (`PARTIAL_CHANNEL`, early Titli sectors) |
| **CALIBRATION RESULTS** | Direct DN→LUT; LUT↔Planck median 0.036–0.041 K on all 60; `online_radiance_*` attrs shown to be inverted-convention and excluded |
| **GEOLOCATION RESULTS** | Mercator lon0=75, R=6378137; crop-centre vs IMD separation max 2.7 km, mean 1.5 km |
| **VALID STORM-CENTERED CROPS** | **58** (1000 km, ≥ 90 % valid in all four channels) |
| **IMD LABELS VERIFIED** | **60** direct IMD/RSMC 3-minute labels (max Δt 2.75 h, mean 1.02 h; 25–130 kt) |
| **SECONDARY IBTRACS LABELS** | **60 / 60** matched (NEWDELHI 3-min 57/60, USA 1-min 60/60) |
| **UNLABELED OBSERVATIONS** | **0** |
| **INDEPENDENT CYCLONES** | **3** (60 unique acquisition times) |
| **TEST RESULTS** | **51 passed**, 1 non-blocking warning |
| **TRANSFER ACCOUNTING RECONCILIATION** | Gap **0**; 3,355,415,886 B accounted = 3.125 GiB ≤ 3.5 GiB; pre-fix historical transfers not certified |
| **PRODUCTION CHECKPOINT IMMUTABILITY** | No model/checkpoint/production file touched |
| **GIT STATUS** | Clean after commit |
| **KNOWN LIMITATIONS** | MIR day/night inconsistency (+7.6 K daytime solar contamination); WV/VIS/SWIR resampled to a 4 km grid; sector products leave much of the array as fill; 3 cyclones only; 2 partial-coverage granules |
| **RECOMMENDATION FOR NEXT DATA ACQUISITION** | Direction B — more independent cyclones rather than more images of the same three |

---

## Machine-readable artifacts

- `reports/v3/p15c_granule_quality_ledger.json` — per-granule QA status
- `reports/v3/p15c_calibration_results.json` — calibration evidence
- `reports/v3/p15c_crop_provenance.json` — crop geometry
- `reports/v3/p15c_besttrack_labels.json` — IMD primary + IBTrACS secondary
- `reports/v3/p15c_channel_completeness.json` — masks / missing rates
- `reports/v3/p15c_mir_daynight.json` — MIR solar-contamination evidence
- `reports/v3/p15c_imd_best_track.json` — extracted IMD/RSMC tracks
- `reports/v3/p15c_dataset_summary.json` — acceptance summary
- `reports/v3/p15c_derived/` — derived A0–A3 dataset, manifest and gallery
