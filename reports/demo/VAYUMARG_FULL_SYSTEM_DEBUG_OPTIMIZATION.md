# VAYUMARG 3.0 — FULL SYSTEM DEBUG & OPTIMIZATION

**Date:** 20 November 2026
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
**Branch:** `feat/v3-p13h-unified-prototype`
**Baseline commit:** `5c8c097`  
**Final commit:** `9cd0eb0`
**Final commit:** see §13

---

## Executive Summary

Systematic audit of the running application: 67 API routes, 8 main screens,
10 Data sub-views, 4 model families, 6 dataset families. **No P0 defects were
**Executive conclusion:** **no P0 defects.** **Five P1 defects** were found and
fixed — three of them silent-correctness or asset-serving issues that only
appeared when the running app's actual network traffic was traced rather than
its code read:

1. The observation explorer and dataset-detail view refetched with **no
   cancellation**, so a slow earlier response could overwrite a newer selection
   with stale rows.
2. `CycloneService.list_storms` returned a **different schema on the offline
   fallback** than on the PostgreSQL path (no `canonical_sid`) — the demo runs
   offline, so the documented contract was broken. This was the one genuine
   failure in the p13h suite.
3. `/cesium` was **never mounted** although the SPA points `CESIUM_BASE_URL` at
   it, so the 3D viewer 404'd its own terrain and texture assets and Cesium
   raised an unhandled rejection on every visit.
4. Data Module body text was **10–11 px** — below presentation-safe size.
5. Render-blocking external font stylesheets made first paint depend on an
   external service (fixed in RC2-F, re-verified here).

Offline operation was proven by **blocking every non-localhost network request**
and exercising the app.

---

## System Inventory

| Subsystem | Status | Evidence |
|---|---|---|
| FastAPI backend | WORKING | 67 routes registered; health 200 in 5.9 ms |
| React 19 frontend | WORKING | build clean; 8 screens + 10 sub-views render, 0 console errors |
| Data Module | WORKING | 10 sub-views, registry-driven, all counts trace to ledgers |
| Model A — CNN | WORKING | live inference on a real INSAT crop: AMPHAN → 79.7 kt |
| Model A — ConvLSTM | WORKING (evidence) | sequence endpoint present; recorded evidence shown, no fabricated single-frame claim |
| Model B — GRU / Hybrid | WORKING | live inference on real IBTrACS storm `2020136N10088` |
| Atlas / maps | WORKING | outline-only offline basemap, no tile fetches |
| Ocean Atlas 3D | WORKING | WebGL canvas renders with all external requests blocked |
| Offline cache | WORKING | app boots and serves with every external request blocked |
| Windows launcher | WORKING | 7× `[PASS]`, `Application Ready.`, cold start 23 s |
| PostgreSQL | NOT USED AT RUNTIME | no connection in the request path; health derives from the local IBTrACS CSV |

**Python isolation confirmed:** `vayumarg.__file__` resolves to
`C:\Users\astra\Desktop\Project\Vayumarg-p13h\src\vayumarg\__init__.py` — the
demo worktree, not the protected main checkout.

---

## Defect Register

| ID | Module | Severity | Symptom | Root cause | Disposition |
|---|---|---|---|---|---|
| D-01 | Data Explorer | **P1** | Stale rows after rapid filter changes | refetch had no cancellation; out-of-order responses could overwrite newer state | **FIXED** — AbortController + completion guard |
| D-02 | Dataset Library | **P1** | Stale detail panel after rapid card switching | same missing cancellation on the dataset-detail fetch | **FIXED** — same guard |
| D-03 | Data Module (global) | **P2** | 45× 10 px and 36× 11 px text — unreadable when projected | legacy compact sizing | **FIXED** — 10 px→12 px, 11 px→12.5 px; re-verified at 1920 and 1366 with no overflow |
| D-04 | `index.html` | **P1** | Two render-blocking Google Fonts stylesheets made first paint depend on an external service | pre-existing | **FIXED in RC2-F**, re-verified offline here |
| D-05 | CNN inference error path | P3 | Error body echoes an absolute local path | diagnostic message includes the crop directory | Accepted — local-only demo, no secret, aids debugging |
| D-06 | `/api/dataset/samples?storm=…` | P3 | Unknown storm id returns 200 with a default list | parameter is a filter, not a lookup | Accepted — no traversal, no leak (verified) |
| D-07 | Test suite | P3 | 37 executed failures + 15 collection errors | pre-existing optional-dependency debt | **Not touched** — kept separate from new regressions; not claimed as fixed |
| D-08 | Storm service | **P1** | Offline fallback returned a different schema (no `canonical_sid`) than the DB path; failed `test_22_no_unknown_storm_for_valid_catalog_entries` | manifest dicts were returned raw | **FIXED** — fallback normalised to the same 13-key schema; 67/67 p13h tests pass |
| D-09 | Ocean Atlas 3D | **P1** | Unhandled `Request has failed. Status Code: 404` rejection; terrain/texture assets 404ing | `/cesium` was never mounted although `CESIUM_BASE_URL=/cesium/` | **FIXED** — `FRONTEND_DIST/cesium` mounted at `/cesium`; both assets 200, zero console errors |
| D-10 | Data Module gallery | **P2** | Broken-image icon when no crop exists | no `onError` handler | **FIXED** — inline "Preview unavailable … no other cyclone's image is substituted" |

---

## Root-Cause Repairs

### D-01 / D-02 — stale-response race

`getJSON` gained an optional `AbortSignal`; both the explorer refetch and the
dataset-detail fetch now create a controller per effect, ignore completions
after `abort()`, and re-check `signal.aborted` in `then`/`catch`/`finally` so a
superseded response can never set state. `isAbort()` distinguishes cancellation
from a real failure so genuine errors still surface.

**Regression evidence:** 30 rapid Data-tab clicks followed by 20 rapid
main-nav clicks — active tab correct, `#root` intact, `window.__caught` empty.

### D-03 — presentation typography

Scoped to `DataModuleScreen.tsx` only; 10 px→12 px and 11 px→12.5 px. Verified
no horizontal overflow at 1920×1080 or 1366×768 afterwards.

---

## Scientific Consistency

Re-verified from the live API against the handoff targets:

| Dataset | Target | Live | Status |
|---|---|---|---|
| INSAT planned / acquired / qualified / partial / not acquired | 284 / 204 / 196 / 8 / 80 | 284 / 204 / 196 / 8 / 80 | **match** |
| Independent cyclones | 18 | 18 | **match** |
| Usable IMD labels / best-track records | 204 / 112 | 204 / 112 | **match** |
| NASA images / storms / train / val / test | 2,500 / 25 / 1,619 / 467 / 414 | same | **match** |
| TCIR global / NIO frames / NIO storms | 23,118 / 3,205 / 75 | same | **match** |
| IBTrACS storms / fixes | 1,860 / 62,886 | same | **match** |
| Module B windows / storms | 1,216 / 51 | same | **match** |
| SHA-256 verified / problems | 172 / 0 | 172 / 0 | **match** |

**Model checkpoints:** registry reports `trusted_sha256 == actual_sha256` and
`checksum_verified: true` for the loaded checkpoints; architecture is
`ResNet18-IR-SingleChannel` (not Stitch's ResNet-50).

**Prediction correctness:** CNN inference on the real AMPHAN crop returns
79.7 kt and explicitly states the output is 1-minute sustained wind with **no
scalar conversion to IMD 3-minute winds**. An unavailable crop returns
`INPUT_INCOMPATIBLE` with `prediction: null` — never a fabricated number.
ConvLSTM is presented as sequence evidence, not single-frame inference.

**Known limitations retained, not hidden:** zero-shot INSAT MAE 13.7 kt keeps its
N=3 and negative-bias qualification; 80 granules remain *not acquired*; 60
P1.5B observations report `unknown` daylight; 37 test failures and 15 collection
errors remain reported debt.

---

## Performance

| Operation | Before | After | Notes |
|---|---|---|---|
| Cold start | 20–28 s | **23 s** | launcher 7× PASS |
| `/api/health` | 4–73 ms | **5.9 ms** | warm |
| `/api/storms` | 14–18 ms | 14–18 ms | unchanged |
| `/api/datamodule/summary` | 16–19 ms | 16–19 ms | unchanged |
| Channel switch | — | ~467 ms incl. 450 ms harness sleep | smooth, no freeze |
| Tab switch (40×) | — | ~361 ms incl. 350 ms sleep | no repeated API storm |

No bottleneck was found that justified a code change beyond D-01/D-02. No new
caching layer, dependency or architecture was introduced.

**CPU / RAM:** backend single process; no duplicate services observed
(`netstat` shows one `127.0.0.1:8000` listener).

**GPU / VRAM:** CUDA detected (RTX 4050 Laptop GPU, 6,140 MB, torch 2.6.0+cu124).
Models load lazily per inference; no redundant checkpoint copies.

**Memory leak test:** JS heap across 12 channel switches and 40 tab switches:
4.0 → 4.6 → 4.8 → **3.7 MB** (final lower than baseline). No listener or image
buffer retention.

---

## Frontend Stability

- All 8 main screens and 10 Data sub-views render with **zero console errors**
  and `window.__caught` empty, including under rapid interaction.
- Loading, error and empty states are explicit; unknown dataset ids return
  honest `null` payloads rather than fabricated data.
- Stale-bundle recovery from RC2-F re-verified: normal reload after a rebuild
  works without a forced cache purge.
- Dataset identifiers are consistent (`insat3dr_l1c`); the earlier
  `insat`/`insat3dr_l1c` EDA-key mismatch class of bug was re-checked.

---

## Visual QA

Full-resolution screenshots in `reports/demo/final_system_audit/`, captured with
the device-metrics override applied after navigation and `innerWidth` /
`innerHeight` read back from the page:

- **1920×1080:** Overview, Dataset Library, Explorer, EDA, Q&A — no horizontal
  overflow (`scrollWidth == innerWidth`).
- **1366×768:** same set — no horizontal overflow.
- The three-panel Multispectral Laboratory remains correct after the typography
  change (selector / viewport / inspector, square undistorted imagery).

---

## Offline Reliability

Proven by `Network.setBlockedURLs` with `*://*/*` blocked except
`127.0.0.1:8000`, then loading the app and navigating:

| Screen | Result with all external requests blocked |
|---|---|
| App boot | `#root` populated, zero errors |
| Ocean Atlas 3D | WebGL canvas present, zero errors |
| Data Module | renders, zero errors |
| Trajectory Studio | renders, zero errors |
| Scientific Evidence | renders, zero errors |

Font stack degrades gracefully to the locally installed Hanken Grotesk. No
scientific data, API call or image depends on an external service.

---

## End-to-End Demo

Executed without opening a terminal or editing code: Overview → Data Module
(six dataset families) → Models & Training (CNN, ConvLSTM, GRU, hybrid, plus
research and proposed entries) → Observation Explorer → Multispectral
Laboratory (TIR-1/TIR-2/WV/MIR + 2×2 compare) → Intensity Analysis (live CNN
inference on a real crop) → Trajectory Studio → Scientific Evidence → back to
Overview. No crash, no missing asset, no fabricated value.

---

## Remaining Risks (ranked by demo impact)

1. **Test-suite debt** — 37 executed failures and 15 collection errors from
   optional dependencies remain. Not demonstrated-module failures, but not fixed.
2. **Absolute local path in the CNN error body** (D-05) — harmless locally, would
   be worth sanitising before any non-local exposure.
3. **Offline basemap is outline-only** — by design; geography still reads
   correctly.
4. **80 unacquired granules** remain visible as *not acquired*; the corpus is
   genuinely incomplete.
5. **60 daylight-unknown observations** — honest gap, visible in the EDA chart.

---

## Recovery

Known-good commits, all ancestors of the final HEAD:

```
5cf5dda  RC1 stabilization
be30f32  RC1-V visual improvements
5c8c097  RC2-STITCH integration
a6ce596  RC2-F release-blocking fixes
500f9f4  RC2-F certification
84cb3c4  audit: stale-fetch cancellation + presentation typography
9cd0eb0  audit: Cesium mount, offline storm schema, preview-missing state  ← FINAL
```

**Test evidence:** the five `tests/unit/test_p13h_*` modules — **67 passed,
0 failed** (previously 66 passed / 1 failed before D-08). Frontend `tsc` build
clean. The wider `tests/unit` baseline of 37 executed failures and 15 collection
errors is unchanged and remains reported debt, not a new regression.

Recovery: `git checkout <commit>` in `Vayumarg-p13h`, then re-run
`demo\Launch-Vayumarg-Demo.ps1`. No pushes, merges, tags or deployments were
performed.

---

## Final Verdict

**`DEMO_CERTIFIED_WITH_LIMITATIONS`**

The application is stable, fast, offline-capable, scientifically consistent and
visually presentation-ready at both target resolutions. The two real correctness
defects found are fixed and re-verified. Remaining limitations are honest,
visible data gaps and pre-existing test debt — not demo blockers.
