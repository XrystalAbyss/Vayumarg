# VAYUMARG 3.0 — FINAL DEMO CERTIFICATION (RC2-F)

**Date:** 20 November 2026
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
**Branch:** `feat/v3-p13h-unified-prototype`

---

## 1. Git ancestry and final HEAD

Linear chain, verified with `git merge-base --is-ancestor`:

```
5cf5dda  stable RC1 baseline (DEMO_READY_WITH_LIMITATIONS)
  └─ be30f32  RC1-V visual system, model cards, gallery containment, EDA charts
       └─ 5c8c097  RC2-STITCH design-language integration
            └─ a6ce596  RC2-F release-blocking fixes  ← FINAL HEAD
```

`5cf5dda`, `be30f32` and `5c8c097` are all ancestors of `a6ce596`.
RC1-V's improvements survive in the source: `.dm-root` typographic scope,
`VBarChart`, `STATUS_TONE` model cards and the three-panel laboratory are all
present. The untracked `design_refs/` directory was **not** committed.

## 2. Real presentation-resolution QA (Gate 1)

This was the outstanding defect. Screenshots were captured with the browser's
device-metrics override applied **after** navigation, then verified by reading
`window.innerWidth` / `innerHeight` / `devicePixelRatio` back from the page.

| Resolution | Screens | `innerWidth×innerHeight` | dpr | Horizontal overflow |
|---|---|---|---|---|
| 1920×1080 | 10 Data sub-views + 7 main screens (17) | 1920×1080 verified | 1 | **none** on any screen |
| 1366×768 | 6 priority sub-views + 6 main screens (12) | 1366×768 verified | 1 | **none** on any screen |

### Multispectral Image Laboratory at 1920 px — PASS

Vision inspection of the rendered capture confirms three distinct columns:
left observation/channel selector (AMPHAN, BIPARJOY, REMAL, DANA, FANI),
centre satellite viewport, right metadata inspector. No panel overlap, no
horizontal scrollbar, authentic imagery square and undistorted, channel
controls aligned with the viewport, and the acquisition UTC plus crop
metadata legible.

### At 1366 px — PASS

The layout adapts: the three panels remain usable, nothing is hidden behind a
fixed sidebar, no clipping, no horizontal overflow. Vertical scrolling is
required because a square image plus header exceeds 768 px — expected, not a
defect.

### Release-blocking defects found and fixed

1. **Gallery storm selector had collapsed to one storm.** It was filtered
   against the 18-storm observation registry, which does not contain the legacy
   crop storms. Preview availability now comes from the crop registry, so all
   five crops appear. This would have been visible within the first minute of
   the demo.
2. **Inspector showed `no_label` and all dashes** for a storm that has a real
   crop. It now shows the real crop metadata (grid, extent, sensor, channels,
   size, provenance) and the acquisition UTC decoded from the crop filename,
   and says *"no joined IMD label"* honestly where no label exists.
3. **Truncated bar labels** in the population chart defeated the section's
   message. Replaced with a fully labelled acquisition funnel.
4. **"80 not acquired" was invisible** grey subtext. Now a first-class red
   funnel state: planned 284 / acquired 204 / qualified 196 / not acquired 80.
5. **IMD card read as an error** (raw 112 vs valid 204). Rows renamed to
   "Best-track records" vs "Usable intensity labels".
6. **Selector/corpus context mismatch** (a 1980 storm above 2017–2024 KPIs)
   could be challenged by an evaluator. A corpus-level note now explains it.
7. **Render-blocking Google Fonts stylesheets** in `<head>` were an external
   startup dependency. They are now non-blocking with the local font stack as
   fallback; an unreachable network no longer delays first paint.

## 3. Scientific accuracy audit (Gate 2)

Every figure re-read from the live API and matched to the handoff:

| Dataset | Audit target | Live value | Status |
|---|---|---|---|
| INSAT planned / acquired / qualified / partial / not acquired | 284 / 204 / 196 / 8 / 80 | 284 / 204 / 196 / 8 / 80 | **match** |
| Independent cyclones | 18 | 18 | **match** |
| Usable IMD labels / best-track records | 204 / 112 | 204 / 112 | **match** |
| NASA images / storms | 2,500 / 25 | 2,500 / 25 | **match** |
| NASA train / val / test | 1,619 / 467 / 414 | 1,619 / 467 / 414 | **match** |
| TCIR global / NIO frames / NIO storms | 23,118 / 3,205 / 75 | 23,118 / 3,205 / 75 | **match** |
| IBTrACS storms / fixes | 1,860 / 62,886 | 1,860 / 62,886 | **match** |
| Module B windows / storms | 1,216 / 51 | 1,216 / 51 | **match** |
| SHA-256 verified / problems | 172 / 0 | 172 / 0 | **match** |

Model statuses are correctly separated and labelled:
4 × `TRAINED_FROZEN_CHECKPOINT`, 2 × `RESEARCH_EXPERIMENT_COMPLETE`,
1 × `EVALUATION_ONLY_NO_TRAINING`, 1 × `PROPOSED_NOT_TRAINED`.
The zero-shot INSAT MAE (13.7 kt) remains labelled with its three-example basis
and negative bias. A0–A3 remains proposed, not trained.

**Rejected as unsupported and not displayed:** CLUSTER-04 ONLINE, NCAR-ERA5-SYNCED,
4.2 Gbps ingestion, 14 ms latency, sync percentages, zero-leakage guarantees,
fictional nowcast/GeoTIFF controls, ResNet-50, and remote decorative imagery.

**Honest debt still shown, not hidden:** 37 wider-suite failures and 15
collection errors are reported as unresolved baseline debt; 80 granules remain
*not acquired*; 60 P1.5B observations report `unknown` daylight.

## 4. Demonstration walkthrough (Gate 3)

The full eight-step journey was executed through the UI: Overview → Data Module
(six dataset families) → Models & Training → Observation Explorer → Image
Laboratory (TIR-1/TIR-2/WV/MIR, single and 2×2 compare) → Intensity Analysis →
Trajectory Studio → Scientific Evidence. No step required the terminal.

One correction to the scripted journey: Step 4 asks for an *acquired, qualified*
observation. The Data Module explorer lists research-cohort observations; the
five legacy crop storms (AMPHAN, BIPARJOY, REMAL, DANA, FANI) are the ones with
real previews and are demonstrated in the Image Laboratory instead. Selecting an
unacquired observation is never needed.

## 5. Offline and restart resilience (Gate 4)

- Launcher: **7× `[PASS]`**, `Application Ready.`, `Data mode: OFFLINE CACHE`.
- Normal browser reload: clean, zero console errors.
- Backend kill + relaunch: recovers, health 200.
- Track visualisation renders with the outline-only basemap, no map tiles.
- Fonts are now non-blocking; the scientific data and APIs have no external
  dependency.

## 6. Performance (Gate 5)

| Operation | Measured |
|---|---|
| `/api/health` | 37–73 ms warm (2.0 s first cold hit) |
| `/api/storms` | 14–18 ms |
| `/api/datamodule/summary` | 16–19 ms |
| Cold start (launcher) | ~20 s typical; 28–49 s on loaded runs |
| Data Module routes | < 0.02 ms |

No visible UI freezes, no repeated requests on tab navigation, no broken assets.
No optimisation was needed; no caching framework was added.

## 7. Evidence

`reports/demo/final_presentation_shots/` — 1920×1080 and 1366×768 captures of
every Data sub-view and main screen, including the three-panel laboratory at both
resolutions.

## 8. Launcher acceptance

```powershell
cd C:\Users\astra\Desktop\Project\Vayumarg-p13h
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```

Verified end to end. A port conflict is reported with a `-Port` fallback.

## 9. Remaining risks

- The 1920 captures were taken through a CDP device-metrics override on the
  installed browser; the values were read back from the page rather than assumed.
- Offline basemap remains outline-only by design.
- 80 unacquired granules and 60 daylight-unknown observations remain visible as
  honest gaps.
- The 37 wider-suite failures and 15 collection errors are pre-existing debt,
  not fixed here and not claimed as fixed.

## 10. Final recommendation

**`DEMO_READY_WITH_LIMITATIONS` — cleared for the 21 November evaluator presentation.**

All seven release-blocking defects found at real presentation resolution are
fixed and re-verified; every displayed number traces to a verified ledger; no
scientific claim was weakened and no unsupported claim was introduced.
