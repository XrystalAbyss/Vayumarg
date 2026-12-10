# VAYUMARG 3.0 — Saturday Demo Acceptance Record

**Demo deadline:** Saturday, 21 November 2026, 11:00 AM IST
**Record generated:** 2026-11-19 (IST)
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
**Branch:** `feat/v3-p13h-unified-prototype`
**Base commit:** `da6548e`

---

## 1. Actual implementation status

| Item | Status | Evidence |
|---|---|---|
| Application launches on Windows | **WORKING** | Launcher reports 7× `[PASS]` then `Application Ready.` |
| Offline operation (no internet, no MOSDAC) | **WORKING** | `Data mode: OFFLINE CACHE`; `database_backend: Offline Demo Cache` |
| Real satellite imagery renders | **WORKING** | 4/4 channels load (`complete && naturalWidth > 0`) |
| Cyclone selection | **WORKING** | Explorer lists 100 systems; granule selector lists 5 storms |
| Basin filter (ARB / BOB) | **FIXED & VERIFIED** | Was 0 systems; now `SHOWING: 21 SYSTEMS` for ARB |
| Granule selector population | **FIXED & VERIFIED** | Was permanently empty; now 5 storms |
| Intensity chips CS/VSCS/ESCS/SuCS | **FIXED & VERIFIED** | `CS` hard-crashed the SPA (blank page); all four now filter without error |
| OCEAN ATLAS (3D) crash | **FIXED & VERIFIED** | Stale dynamic-import chunk blanked the SPA; mounts with a canvas after rebuild |
| Conflicting benchmark numbers | **FIXED** | Scientific Evidence now carries the canonical N=1,216 figures, matching Model Observatory |
| AMPHAN peak shown as 130 kt vs 140 kt | **FIXED** | Both screens now read 130 kt IMD / 145 kt JTWC, matching the backend |
| Intensity inference | **WORKING (recorded)** | 4 recorded zero-shot cross-sensor results |
| Track / forecast visualisation | **WORKING** | Trajectory Studio renders track + forecast |
| Console errors across all 7 screens | **NONE** | `window.__errs == []` on every screen |

### Screens available
1. ATLAS (overview) 2. OCEAN ATLAS (3D) 3. TRAJECTORY STUDIO 4. SATELLITE LABORATORY
5. MODEL OBSERVATORY 6. CYCLONE EXPLORER 7. SCIENTIFIC EVIDENCE

---

## 2. Exact launch command

```powershell
cd C:\Users\astra\Desktop\Project\Vayumarg-p13h
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```

Add `-NoBrowser` to suppress the browser, `-Port 8010` to change port,
`-Detach` to return the console immediately.

Verified launcher output:

```
[PASS] Python environment (3.12.10)
[PASS] FastAPI dependencies
[PASS] Satellite assets (17 authentic INSAT crops verified)
[PASS] Historical dataset (104,374 fixes, 4 demo storms cached)
[PASS] Frontend build
[PASS] Runtime port validation
[PASS] Application readiness
Application Ready.
```

Stop with `powershell -File scripts\stop_vayumarg.ps1`.

### Required dependencies
Present in the worktree `.venv` (Python 3.12.10): `fastapi`, `uvicorn`, `h5py`,
`numpy`, `pandas`, `PIL`. Frontend is pre-built into `frontend/dist`; `npm run build`
regenerates it. No network, no MOSDAC login and no GPU are required.

---

## 3. Verified dataset actually displayed

| Quantity | Value |
|---|---|
| Authenticated crop files on disk | 17 |
| Storms with a registered granule | 5 (AMPHAN, BIPARJOY, REMAL, DANA, FANI) |
| Channels per crop | TIR-1, TIR-2, WV, MIR |
| Archived storms | 1,860 |
| Archived track fixes | 104,374 |
| Satellite provider | ISRO MOSDAC INSAT-3DR / INSAT-3DS L1B Standard |

These are the live `/api/health`, `/api/satellite/crops` and `/api/storms` values,
not remembered numbers.

---

## 4. Recorded model inference (honestly labelled)

Module A (`satellite_cnn`, ResNet-18 IR, SHA-256 verified) was trained on
**NOAA GOES ABI IR**, not on INSAT. The INSAT numbers below are a **zero-shot
cross-sensor transfer evaluation** — experimental, not operationally validated.

| Storm | Acquisition UTC | IMD (kt) | JTWC (kt) | Recorded prediction (kt) | Error (kt) |
|---|---|---|---|---|---|
| AMPHAN | 2020-05-19T23:58Z | 95.0 | 100.0 | 79.7 | −15.3 |
| BIPARJOY | 2023-06-12T23:58Z | 85.0 | 85.0 | 72.4 | −12.6 |
| REMAL | 2024-05-26T18:02Z | 60.0 | 60.0 | 46.9 | −13.1 |
| DANA | 2024-10-25T23:30Z | *no IMD label* | 20.0 | — | **Prediction unavailable** |

Cross-sensor MAE across the eligible storms: **13.7 kt**. The recorded finding
states the model preserves ordinal ranking (AMPHAN > BIPARJOY > REMAL > DANA) but
carries an empirical low bias from sensor LUT clipping and MTF differences, and that
operational use requires direct fine-tuning on calibrated INSAT data.

**DANA is the honest "Prediction unavailable" case** and is used as such in the demo.

---

## 5. Selected demo case studies

| Case | Storm | Why | IMD label |
|---|---|---|---|
| Weak / moderate | DANA (2024) | Depression-stage, no IMD label → shows the unavailable path | 20 kt (JTWC) |
| Severe | REMAL (2024) | Severe Cyclonic Storm, full four-channel crop | 60 kt |
| High-intensity | AMPHAN (2020) | Extremely Severe Cyclonic Storm, peak of the demo set | 95 kt |
| Arabian Sea contrast | BIPARJOY (2023) | Western-basin VSCS, recurving track | 85 kt |

Demonstration exposure is confined to these retrospective cases. Held-out research
storm roles from the P1.5D-A-R partition are **unchanged** and are not used here.

---

## 6. Tests performed (actual execution)

- Clean-state launch after killing all `uvicorn` processes → readiness PASS.
- Restart via `demo/Launch-Vayumarg-Demo.ps1` → PASS.
- All 7 screens visited; `window.__errs` empty on each.
- Cyclone Explorer: basin chip ARB → 21 systems; ALL → 100 systems.
- Satellite Laboratory: granule selector 5 storms; channel tabs WV / TIR-2 / MIR / TIR-1
  each re-rendered and every image reported loaded.
- `/api/health` → `OPERATIONAL`; `/api/ml/registry` → `checksum_verified: true`,
  `inference_available: true`, CUDA on RTX 4050.

### Verified after the second acceptance pass
An independent browser sweep re-tested every screen and every filter chip:
all 7 screens render with `#root` populated and **zero console errors**, and
CS / VSCS / ESCS / SuCS / ARABIAN SEA / BAY OF BENGAL / ALL BASINS / ALL TIERS
each leave the app mounted with no error.

### Known issues / degraded features
- Backend database is the **offline demo cache**, not PostgreSQL (`database_connected: false`).
  Queries fall back to the local archive; this is by design for the demo.
- The research cohort of 166 qualified INSAT observations (P1.5E-0R) is **not** loaded in
  this build; the demo shows the 5 registered storms only.
- Trajectory Studio's Leaflet basemap has no tiles offline; the track and forecast
  geometry still render. Do not present the empty basemap as a model failure.
- The archive browser is a 100-system page; searching for a storm outside that page
  legitimately returns 0 results.
- Live inference is not run during the demo; the recorded zero-shot results are shown and
  labelled as such.
- The P1.5E-1 acquisition was **stopped mid-run** on owner instruction. 32 of 112 authorised
  granules are on disk and hash-verified; the manifest repair, ledger and reports are
  preserved in the research worktree. No further downloads were performed.

---

## 7. 90-second demonstration sequence

1. `powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1` — wait for
   `Application Ready.` (~30 s).
2. **CYCLONE EXPLORER** — "1,860 archived storms, 104,374 fixes." Click the
   **ARABIAN SEA (ARB)** chip → "21 systems". Reset to ALL.
3. **SATELLITE LABORATORY** — granule selector shows 5 storms. Pick **AMPHAN (2020)**.
   Say: "Real ISRO MOSDAC INSAT-3DR L1B telemetry, calibrated brightness temperature."
4. Click channel tabs **TIR-1 → WV → MIR → TIR-2**. "Four independent spectral channels,
   4 km resolution, 800 km coverage."
5. **MODEL OBSERVATORY** — "Recorded zero-shot cross-sensor inference: IMD 95 kt,
   prediction 79.7 kt, error −15.3 kt. Experimental, not operational."
6. **TRAJECTORY STUDIO** — observed track with forecast overlay and forecast error.
7. **SCIENTIFIC EVIDENCE** — "Calibration, provenance and limitations are published here."

## 8. Three-minute technical walkthrough

- **Module A** — ResNet-18 infrared intensity regressor; SHA-256-verified checkpoint;
  NASA GOES ABI training domain; zero-shot transfer to INSAT-3DR TIR-1 with MAE 13.7 kt
  and a documented low bias.
- **Module B** — track displacement model with multi-lead verification over
  51 storms / 1,216 windows; geodesic error in kilometres.
- **Satellite calibration** — direct DN indexing of the L1B brightness-temperature LUT;
  four channels coregistered to a 200×200, 4 km, 800 km grid.
- **Source data** — ISRO MOSDAC L1B Standard granules; 17 authenticated crops; 5 storms
  registered; every crop carries provenance and a verification status.
- **Research validation** — the cross-sensor evaluation, its error distribution and its
  explicit recommendation against operational deployment without INSAT fine-tuning.

## 9. Recovery procedure (live demo fails)

1. **Browser shows "Failed to fetch" / OFFLINE banner** — the backend stopped.
   Run `powershell -File scripts\stop_vayumarg.ps1`, then relaunch
   `demo\Launch-Vayumarg-Demo.ps1`. Do not refresh repeatedly.
2. **Launcher reports `[FAIL] Application readiness`** — read `logs/runtime/launcher.log`
   and `logs/runtime/server_stderr.log`. Most often a stale process holds port 8000;
   stop it and retry, or use `-Port 8010`.
3. **Port occupied by unrelated software** — the launcher refuses to kill it by design.
   Relaunch with `-Port 8010`.
4. **A model inference panel is empty** — switch to the recorded-result view; never
   quote a number that is not on screen.
5. **Disk space warning** — the launcher warns below 5 GiB free; do not proceed.

## 10. Scientific limitations shown in the product

- Cross-sensor intensity transfer is experimental; MAE 13.7 kt with a low bias.
- IMD best-track labels are near-time fixes, not exact satellite-instant measurements.
- Crop-centre agreement with the track does **not** prove independent geolocation accuracy.
- This is a research prototype, not an operational cyclone-warning system.

## DATA MODULE V2 — DATASET LIBRARY, MODEL LINEAGE, SOURCE EDA

Extended in place (existing eight sub-views preserved) with two new sub-views and a
full dataset/model registry:

- **Dataset Library** — six dataset detail views (NASA, TCIR, IBTrACS, INSAT-3DR,
  IMD/RSMC, Track Windows), each with verified counts, sample unit, features, labels,
  usage, limitations and its own source-specific EDA panel.
- **Models & Training** — an 8-row model-to-dataset lineage matrix with explicit
  TRAINED / RESEARCH / EVALUATION-ONLY / PROPOSED statuses, clickable detail panels
  with checkpoint SHA-256, and a dataset comparison table.
- Evaluator Q&A extended from 16 to **34** questions.
- Registry counts: NASA 2,500 images / 25 storms · TCIR 23,118 frames (3,205 NIO / 75) ·
  IBTrACS 62,886 fixes / 1,861 storms · INSAT 284 manifest / 204 acquired / 196 qualified ·
  Module B 1,216 canonical windows / 51 storms.

Verified: all 10 DATA sub-tabs render with zero console errors; all six dataset
detail views and the lineage matrix render; one null-EDA defect found and fixed.

Full evidence: `reports/demo/DATA_MODULE_DATASET_MODEL_EVIDENCE.md`.

## DATA MODULE — EVALUATOR READINESS

### Screens implemented
A dedicated **DATA MODULE** tab with eight sub-views, all driven by one consolidated
index (`data/manifests/vayumarg_dataset_index.json`) built by
`scripts/build_dataset_index.py` from the verified research ledgers:

| Sub-view | Contents |
|---|---|
| Overview | Population cards, population-separation chart, baseline-vs-current, integrity & tests |
| Sources | NASA GOES, TCIR, INSAT-3DR L1C, IMD/RSMC, IBTrACS, Module B tracks — each labelled raw / training / validation / held-out / proposed |
| Explorer | 284 observation rows, 9 columns, 9 working filters, server-side pagination (20/page) |
| Image Gallery | Real source-derived crops for 5 storms, 4 channels, single and compare modes |
| EDA | 7 charts: per-cyclone, by year, basin, IMD category, raw-vs-qualified, daylight, label offset, partition |
| Pipeline | 11 satellite stages, INSAT processing facts, A0–A3 configurations |
| Splits & Readiness | Historical roles, proposed P1.5E-1 preregistration, leakage rationale, governance banner |
| Evaluator Q&A | 16 questions with answers traceable to repository evidence |

### Verified data sources
NASA GOES ABI IR (Module A training domain) · TCIR (research reference) ·
ISRO MOSDAC INSAT-3DR L1C SGP (research cohort) · IMD/RSMC New Delhi best track
(primary intensity reference, 3-minute) · NOAA IBTrACS v04r01 NI (62,886 rows,
1,861 storms) · IBTrACS track windows (Module B).

### Current exact counts (read from the running API, not remembered)
| Population | Value |
|---|---|
| Raw observation records (all eras) | 284 |
| Raw physically on disk | 204 |
| Qualified four-channel | 196 |
| Partial / rejected | 8 |
| Not acquired (proposed P1.5E-1) | 80 |
| Independent cyclones | 18 |
| Years covered | 2017–2024 |
| Usable IMD intensity labels | 204 |
| Best-track records (P1.5D-A labels file) | 112 |
| SHA-256 verified granules | 172 (0 problems, 0 identifier mismatches) |

Historical baseline for comparison: 172 raw / 166 qualified / 6 partial / 11 cyclones.

### Gallery examples
AMPHAN, BIPARJOY, REMAL, DANA, FANI — each with TIR-1, TIR-2, WV and MIR.
Verified in-browser: `complete === true`, `naturalWidth === 201`.

### Working filters
Cyclone, basin, year, IMD category, quality, daylight, partition, on-disk.
A filter combination with no matches returns an empty table and states that no rows
are synthesised.

### Test evidence
- All 8 DATA sub-tabs render with `#root` populated and zero console errors.
- Explorer: 284 matching observations, page 1/15, real rows (e.g. DANA 20/25/30/35 kt
  with Depression → Cyclonic Storm categories and 0-30 / 30-90 / 90-180 min label offsets).
- `/api/datamodule/*` all return 200; filtered query `basin=AS&quality=qualified` → 95 rows.
- Gallery image fetch returns 200 image/png (48,971 bytes) and renders.
- Regression: the pre-existing 7 screens still render with zero console errors.

### Remaining limitations
- The 80 not-acquired P1.5E-1 granules appear as rows marked **not acquired**; they are
  never presented as observations.
- Trajectory Studio's Leaflet basemap has no tiles offline.
- The archive browser is a 100-system page.
- No credentials, tokens or absolute sensitive paths are exposed by the module.
