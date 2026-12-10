# VAYUMARG 3.0 — FINAL RELEASE EVIDENCE

**Presentation date: Friday, 20 November 2026, 12:00 PM IST** (corrected from the
21 November date used in earlier RC2 documentation; no newer owner instruction
supersedes this).
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
**Branch:** `feat/v3-p13h-unified-prototype`
**Final commit:** `e9f192e`
**Known-good recovery commit:** `5c8c097`

---

## 204-Observation Integrity Reconciliation

The application previously reported **172 SHA-256 verified** against 204 granules
on disk. Reconciled from the actual acquisition ledgers, then independently
recomputed from the physical files:

| Era | Ledger | Records | Hash match | Mismatch | Missing file |
|---|---|---|---|---|---|
| P1.5B | `p15b_verification.json` | 60 | **60** | 0 | 0 |
| P1.5D-A | `p15d_a_acquisition_ledger.json` | 112 | **112** | 0 | 0 |
| P1.5E-1 | `p15e_1_acquisition_ledger.json` | 32 | **32** | 0 | 0 |
| **Total** | | **204** | **204** | **0** | **0** |

**Conclusion: 204 of 204 on-disk granules are verified. Zero unverified, zero
missing, zero otherwise-unaccounted records.**

Root cause of the 172 figure: the index read only
`p15d_a_r_audit_evidence.json`, which is scoped to that milestone's 172 granules.
It was never wrong about its own scope — it was being read as if it were current.

**Fix:** the index now reports ledger-authoritative coverage (204, with a per-era
breakdown) and keeps the 172 figure explicitly labelled as
`historical_audit_scope`. No source data was modified and no checksum was
invented — every digest was recomputed from the file on disk.

Populations remain: **284 planned / 204 acquired / 196 qualified / 8 partial /
80 not acquired**, 18 independent cyclones, 204 usable IMD labels, 112 best-track
records.

---

## Gallery Crop Verification

Five crops, all physically present, all hash-verified:

| Storm | Crop file | SHA-256 (prefix) | Grid | Extent |
|---|---|---|---|---|
| AMPHAN | `AMPHAN_20200519_2358_MULTICHANNEL.h5` | `9c0404ad5dc22811` | 200×200 · 4 km | 800 km |
| BIPARJOY | `BIPARJOY_20230612_2358_MULTICHANNEL.h5` | `a4ce1ee39cb21cc0` | 200×200 · 4 km | 800 km |
| REMAL | `REMAL_20240526_1802_MULTICHANNEL.h5` | `7649f8f0711dd88a` | 200×200 · 4 km | 800 km |
| DANA | `DANA_20241025_2330_MULTICHANNEL.h5` | `71915613322d0694` | 200×200 · 4 km | 800 km |
| FANI | `FANI_20190502_2358_MULTICHANNEL.h5` | `f3221a5147b9c87f` | 200×200 · 4 km | 800 km |

Provenance for all five: **ISRO MOSDAC Level 1B Standardised Grid**. Acquisition
UTC is decoded from each filename and shown in the inspector.

A separate verified AMPHAN sequence manifest (`p13b_amphan_crop_manifest.json`)
carries five time-staged crops (T1−6h → T4+3h) with real centre coordinates
(18.4°N 87.2°E → 19.8°N 87.7°E), all hash-matched and on disk.

### IMD label joins

| Crop | Joined IMD label |
|---|---|
| **DANA** | **45 kt — Cyclonic Storm — offset 30–90 min** |
| AMPHAN | No joined IMD label |
| BIPARJOY | No joined IMD label |
| REMAL | No joined IMD label |
| FANI | No joined IMD label |

Only DANA sits in the 18-storm research cohort, so only DANA has a joined label.
The inspector states this honestly rather than showing a blank.

---

## Inference Provenance

Predictions are **genuine live PyTorch inference**, not inferred or recorded
values. Verified by running the model through the UI:

| Storm | Predicted 1-min wind | Regression band | Classifier head | Latency |
|---|---|---|---|---|
| AMPHAN (TIR-1) | **79.7 kt** | Very Severe Cyclonic Storm (64–89 kt) | Extremely Severe / Super Cyclone (≥90 kt) | 20.9–29.1 ms |
| BIPARJOY (TIR-1) | **72.4 kt** | Very Severe Cyclonic Storm (64–89 kt) | (separate head) | — |

The two category figures come from **two different heads** of the dual-head
model. Earlier the panel presented them side by side with no explanation,
which read as a contradiction. It now labels the regression-derived band and
the separate classifier head distinctly. Both are real outputs.

Governance text alongside the result states `ZERO_SHOT_TRANSFER` and
"Pretraining Lineage: NOAA GOES-16 Band 13 Clean IR (10.3 µm) … no INSAT
fine-tuning was performed."

Unavailable input returns `status: INPUT_INCOMPATIBLE`, `prediction: null`,
and the panel renders **"Prediction unavailable"** — never a fabricated number.

---

## Trained vs Untrained Distinction

Eight model records, four statuses, kept visually and textually distinct:

- **TRAINED_FROZEN_CHECKPOINT (4):** `satellite_cnn_best`,
  `satellite_convlstm_best`, `track_gru_best`, `track_hybrid_residual_best` —
  `trusted_sha256 == actual_sha256`, `checksum_verified: true`.
- **RESEARCH_EXPERIMENT_COMPLETE (2):** `t0_ir1`, `t1_ir1_wv` (TCIR NIO).
- **EVALUATION_ONLY_NO_TRAINING (1):** `insat_zero_shot` — frozen NASA
  checkpoint, unchanged, no INSAT training.
- **PROPOSED_NOT_TRAINED (1):** `a0_a3` — the INSAT 3–4 channel multispectral
  input configuration, **not trained**.

The INSAT dataset card states "No INSAT training (zero-shot evaluation only)".

---

## Offline Walkthrough

External hosts blocked at the network layer (`fonts.googleapis.com`,
`fonts.gstatic.com`, `*.cesium.com`, `*.ion.cesium.com`, tile and CDN hosts),
localhost retained. Every step driven through the UI:

| Step | Result |
|---|---|
| Application boot | renders, zero console errors |
| Data Overview | INSAT corpus figures present |
| Dataset Library | NASA, TCIR, IBTrACS, INSAT, IMD, Module B all present and distinct |
| Models & Training | TRAINED / RESEARCH / EVALUATION / PROPOSED all visible, ResNet18 named |
| Image Gallery | real 201×201 image; TIR-1 → TIR-2 → WV → MIR switched; 2×2 compare showed 4 panels |
| Module A inference | AMPHAN 79.7 kt live |
| Trajectory Studio | rendered offline |
| Evaluator Q&A | rendered with grouped topics |

**Total console errors: 0.** No external request is required for any
demonstrated capability.

---

## 1920×1080 Acceptance

Device-metrics override applied after navigation, with `window.innerWidth` /
`innerHeight` read back from the page (1920×1080, dpr=1). All eight main screens
and ten Data sub-views render with **no horizontal overflow** (`scrollWidth ==
innerWidth`) and zero console errors. The three-panel Multispectral Laboratory
shows selector / viewport / inspector with square, undistorted imagery.

1366×768 also verified: layout adapts, nothing clipped, no overflow.

---

## Launcher

```powershell
cd C:\Users\astra\Desktop\Project\Vayumarg-p13h
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```

Verified: **7× `[PASS]`**, `Application Ready.`, `Data mode: OFFLINE CACHE`,
cold start ~23 s, `/api/health` 200 in 5.9 ms. A port conflict is reported with
a `-Port` fallback.

---

## Backup Plan

- **Inference fails:** switch to the Satellite Laboratory, which shows the same
  authentic calibrated imagery with no model dependency.
- **Map/3D fails:** the Atlas and Trajectory Studio use an offline outline
  basemap; the Scientific Evidence screen carries the recorded metrics as text.
- **Blank page:** one normal F5. HTML is served `no-cache` and the SPA
  self-heals a failed dynamic import — no forced cache purge is needed.
- **Port occupied:** relaunch with `-Port 8010`.
- **Worst case:** `git checkout 5c8c097` and relaunch.

---

## Final Verdict

**`DEMO_CERTIFIED_WITH_LIMITATIONS`**

All Gate 1–4 conditions met. The two scientific-evidence defects found during
this pass (under-reported checksum coverage, contradictory dual-head category
labels) are corrected with real ledger and model outputs. Remaining limitations
are honest, visible data gaps — 80 unacquired granules, 60 daylight-unknown
observations, four crops without joined IMD labels — not demo blockers.
