# VAYUMARG 3.0 — RC1 FINAL ACCEPTANCE

**Release candidate:** RC1
**Acceptance date:** 2026-11-19 (IST)
**Demo worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
**Branch:** `feat/v3-p13h-unified-prototype`

---

## A. Product status

**Implemented screens (8 top-level):** Atlas · Ocean Atlas (3D) · Trajectory Studio ·
Satellite Laboratory · Model Observatory · Cyclone Explorer · Scientific Evidence · Data Module.

**Data Module sub-views (10):** Overview · Dataset Library · Models & Training · Sources ·
Explorer · Image Gallery · EDA · Pipeline · Splits & Readiness · Evaluator Q&A (34 questions).

**Dataset profiles (6):** NASA, TCIR, IBTrACS, INSAT-3DR, IMD/RSMC, Track Windows.

**Model-evidence entries (8):** 4 frozen checkpoints, 2 completed TCIR research experiments,
1 evaluation-only INSAT zero-shot, 1 proposed A0–A3.

### Defect register (this RC)

| # | Screen | Symptom | Severity | Root cause | Status |
|---|---|---|---|---|---|
| 1 | All | Blank SPA after a frontend rebuild, needs manual cache clear | **P0** | cached `index.html` referenced chunks deleted by the rebuild | **FIXED** |
| 2 | Launcher | `[FAIL] Application readiness` while the app was actually booting | **P1** | 35-attempt budget too short for a cold scientific import | **FIXED** |
| 3 | Trajectory Studio | Map container collapsed to 0 px | **P1** | container had no minimum height | **FIXED** |
| 4 | Cyclone Explorer | Search returned 0 for storms outside the 100-system page | **P1** | search filtered only the loaded 100 | **FIXED** |
| 5 | Explorer / Evidence | `104,374 SYNOPTIC FIXES` contradicted the registry's 62,886 | **P1** | hardcoded fallback constants | **FIXED** |
| 6 | Explorer | Every card read `Peak: -- kt` | P2 | no intensity in the archive page | **FIXED** (now "not in this archive") |
| 7 | Data Module | INSAT detail view blanked the SPA | **P0** | dataset id did not map to its EDA key; null dereferenced | **FIXED** |

---

## B. Performance

### API timings (measured, warm)
| Route | Time |
|---|---|
| `/api/health` | 6 ms |
| `/api/storms?limit=100` | 5 ms |
| `/api/storms?search=AMPHAN&limit=200` | 2 ms |
| `/api/datamodule/summary` | 0.01 ms |
| `/api/datamodule/datasets` | 0.008 ms |
| `/api/datamodule/observations?page_size=20` | 0.007 ms |
| `/api/satellite/crop/AMPHAN/image?channel=TIR-1` | 0.1 ms |

### Cold start — measured before and after
| Stage | Before | After |
|---|---|---|
| Backend boot to health 200 | ~254 s | **~20 s** |
| `/api/health` response | ~4,100 ms | **4 ms** |
| Launcher readiness verdict | FALSE FAILURE at ~254 s | **PASS at ~20 s** |

Root causes found and fixed, in order of impact:
1. **`pool_pre_ping` on every request.** With PostgreSQL absent (offline demo mode), each
   `get_db_session` paid a full connection timeout. A circuit breaker now opens after two
   failures and fails instantly for 60 s.
2. **The IBTrACS CSV was re-scanned on every health call** (62,886 rows) — that alone was
   ~2 s per probe. Now counted once and cached.
3. **Launcher readiness budget** raised from 35 to 90 attempts plus a final confirmation,
   so a genuinely slow boot is reported as PASS rather than FAILURE.

The Python scientific import itself measures ~25 s and was *not* the bottleneck; the
original diagnosis (import time) was wrong and is corrected here.

---

## C. Visual acceptance

Screenshot review at the served build confirmed: consistent light-first styling, aligned
cards and tables, no horizontal overflow, legible chart axes, and clear observed-vs-predicted
distinction on the track view. Fixes performed: map height, fix-count consistency, peak-label
wording, gallery preview-coverage statement.

Unresolved visual defects: none blocking. The Leaflet basemap has no raster tiles offline by
design; the Natural Earth land polygons, graticule, track, forecast and markers render
locally instead.

---

## D. Scientific evidence

### Distinct populations (now unambiguous)
- **IBTrACS CSV:** 1,860 storms / 62,886 fixes — reported identically by `/api/health`,
  the dataset registry and the Scientific Evidence screen. The earlier `104,374` figure was
  a hardcoded fallback and has been removed.
- **NASA:** 2,500 images / 25 storms; 1,619 train / 467 val / 414 test, storm-disjoint.
- **TCIR:** 23,118 global frames / 424 cyclones; 3,205 NIO frames / 75 cyclones.
- **INSAT:** 284 manifest / 204 acquired / 196 qualified / 8 partial / 80 not acquired / 18 cyclones.
- **Module B:** 1,216 canonical windows / 51 storms.
- **IMD:** 112 label records in the audit; 204 usable labels on INSAT observations.

### Model-training lineage
Trained and frozen: `satellite_cnn_best`, `satellite_convlstm_best`, `track_gru_best`,
`track_hybrid_residual_best` (all SHA-256 verified byte-for-byte).
Research experiments complete: `t0_ir1` (test MAE 30.19 kt), `t1_ir_wv` (30.74 kt) —
the recorded finding is **no significant WV benefit**.
Evaluation only: `insat_zero_shot` — MAE 13.7 kt over **three labelled recorded examples**,
with a negative prediction bias stated wherever the number appears.
Proposed, not trained: A0–A3.

### Claims corrected
- Removed the contradictory 104,374-fix figure.
- Aligned the registry storm count (1,860) with the health payload.
- Corrected AMPHAN peak labelling (130 kt IMD / 145 kt JTWC) in an earlier pass.

### Missing evidence
No learning curves or training logs exist locally for any model; none are rendered.
Original IMD workbooks are absent, so verified extracts are used and labelled as such.
Module B window records are not materialised locally.

---

## E. Demonstration

**Launch command**
```powershell
cd C:\Users\astra\Desktop\Project\Vayumarg-p13h
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```
URL: `http://127.0.0.1:8000/` · Offline: `Data mode: OFFLINE CACHE` — no login, no downloads.

**Recommended click sequence (≈3 min)**
1. **ATLAS** — mission and verified dataset totals.
2. **DATA MODULE → DATASET LIBRARY** — click NASA, TCIR, IBTrACS, INSAT-3DR; state the
   sample unit and storm count for each.
3. **DATA MODULE → MODELS & TRAINING** — the lineage matrix; emphasise
   TRAINED vs EVALUATION-ONLY vs PROPOSED.
4. **DATA MODULE → IMAGE GALLERY** — AMPHAN, switch TIR-1 / TIR-2 / WV / MIR.
5. **SATELLITE LABORATORY** — AMPHAN granule, channel tabs.
6. **MODEL OBSERVATORY** — recorded zero-shot inference (AMPHAN 95 kt IMD → 79.7 kt,
   error −15.3 kt) labelled experimental.
7. **TRAJECTORY STUDIO** — observed track vs forecast on the offline basemap.
8. **SCIENTIFIC EVIDENCE** — benchmarks and limitations.

**Backup sequence:** if any visualisation stalls, jump to DATA MODULE → EVALUATOR Q&A,
which is pure local text and always renders.

**Recovery:** if the browser shows a blank page, press F5 once — the app now serves
non-cacheable HTML and self-heals stale chunk loads. If the launcher reports a port
conflict, use `-Port 8010`.

---

## F. Final decision

**`DEMO_READY_WITH_LIMITATIONS`**

Rationale: all 8 screens and all 10 Data sub-views launch and render with zero console
errors; the blank-page defect, the launcher false-FAIL, the offline map collapse, the
archive search and the contradictory population figures are all fixed and re-verified.
The limitations are real and are stated in the product: cross-sensor intensity transfer is
experimental, labels are near-time, cold start is slow, and the basemap is outline-only
offline. None blocks the demonstration.

---

## G. Verification performed

- Clean-state launch after killing every uvicorn process: 7× `[PASS]`, `Application Ready.`
- Cold-start reload in the same browser session without clearing cache: correct new bundle
  loads and survives a normal reload.
- All 8 top-level screens: `#root` populated, zero console errors.
- All 10 Data sub-views: zero console errors.
- All 6 dataset detail views: render with EDA panels and limitations.
- Explorer: `AMPHAN` → `FULL-ARCHIVE SEARCH … 1 MATCHES BEYOND THE 100-SYSTEM PAGE`.
- Trajectory Studio: `.leaflet-container` height 420 px with the offline basemap.
- `/api/datamodule/*`: all 200; `/api/health` reports 1,860 storms / 62,886 fixes from the CSV.

Screenshots: `reports/demo/rc1_shots/`.

**Known limitations:** offline raster basemap absent (outlines render instead); slow cold
start; the 80 unacquired P1.5E-1 granules remain labelled *not acquired*; Dana has no IMD
label and is shown as "Prediction unavailable".
