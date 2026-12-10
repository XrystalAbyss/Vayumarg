# VAYUMARG 3.0 — RC1-V VISUAL & PRESENTATION ACCEPTANCE

**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
**Branch:** `feat/v3-p13h-unified-prototype`
**Baseline for this pass:** `5cf5dda` (DEMO_READY_WITH_LIMITATIONS)
**Review method:** real rendered screenshots at the served build, inspected with a vision model — not just DOM mounts.

---

## 1. Original visual defects (owner-supplied) and what was done

| # | Defect | Action |
|---|---|---|
| 1 | Body text and technical details far too small | Introduced a scoped `.dm-root` typographic scale: 10px→12px, 11px→13px, body 14px, labels 12.5px, metrics 30px |
| 2 | Weak hierarchy between title/section/label/number | Page 28px, section 19px, metric 30px teal, uppercase 12.5px labels; panels are white cards on a cool `#F7F9FC` canvas |
| 3 | Overuse of monochrome grey panels | Surfaces now white with `#DFE6EE` borders, 14px radius and a soft shadow; inner groups use the off-white canvas |
| 4 | Repetitive horizontal bars | Added a real vertical bar chart (`VBarChart`) with value labels, wrapping category labels and a unit/denominator caption, used for IMD category and acquisition-year |
| 5 | Dataset Library looked like a raw database dump | Metadata regrouped into labelled groups; splits shown as three compact tiles; source-specific EDA panels |
| 6 | Models & Training a dense spreadsheet | Replaced the 5-column table with a two-column card grid — name, status pill, architecture, dataset, verified metric, short hash |
| 7 | Satellite imagery stretched almost full viewport | Gallery now uses a contained `dm-viewport` (max 880px) with authentic aspect ratio; controls sit in the same container so edges align |
| 8 | Evaluator Q&A an endless single-column list | Grouped into five topics with counts, added a working search box and clean expand/collapse rows |
| 9 | Pipeline a plain numbered list | Rebuilt as a staged flow with numbered stage chips and boxed stage names |
| 10 | Limitations and population distinctions hard to notice | Population-separation panel, preview-coverage notice and governance banner retained and made more prominent |

**Intentionally unchanged:** the global navigation architecture, the map geometry, the data APIs, the
scientific content, and every non-Data-Module screen's layout.

---

## 2. Before / after

Screenshots for this pass are in `reports/demo/rc1v_shots/`:
`01-overview`, `02-library`, `03-models`, `04-gallery`, `05-eda`, `05b-eda-charts`, `05c-vbar`,
`06-pipeline`, `07-qa`. The prior baseline set remains in `reports/demo/rc1_shots/`.

Vision review of the Models & Training screen confirmed: strong hierarchy, legible title,
clean card separation, clear colour-coded status pills.

Vision review of the Image Gallery confirmed the image is **contained, not full-bleed**, and
flagged one real defect — the control bar spanned full width while the viewer was inset, so
their edges did not align. **Fixed** by moving the controls inside the same viewport container.
The same review noted the compare button was low-contrast; its label and padding were strengthened.

Vision review of the EDA view flagged two real defects in the first version of the vertical
chart: tall bars ran into the top edge and their value labels were lost, and long category
names truncated with ellipses. **Fixed** — labels now sit in their own row above a fixed-height
plot area, and category names wrap.

---

## 3. Scientific consistency (re-verified, unchanged)

- NASA 2,500 images / 25 storms; 1,619 train / 467 val / 414 test.
- TCIR 23,118 frames / 424 cyclones; 3,205 NIO frames / 75 NIO cyclones.
- IBTrACS 1,860 storms / 62,886 fixes.
- INSAT **284 planned / 204 acquired / 196 qualified / 8 partial / 80 not acquired**.
- Module B 1,216 canonical windows / 51 storms.
- IMD 3-minute wind convention preserved; INSAT zero-shot MAE 13.7 kt still labelled with its
  three-example basis and negative bias; A0–A3 still marked proposed, not trained.

No data value was altered by this visual pass.

---

## 4. Browser tests

- All 8 top-level screens and all 10 Data sub-views render with `#root` populated and **zero
  console errors**.
- All 6 dataset profiles, the model card grid (one expanded), the explorer filter, the gallery
  (single + compare, all four channels), the offline track plot, archive search beyond the first
  100 records, and the Q&A search/expand were exercised.
- Reload and restart reproduce the same result.
- Vision inspection of the rendered screenshots at the served build.

---

## 5. Performance

Unchanged from RC1 and re-measured: `/api/health` 4 ms, `/api/storms` 5 ms, Data Module routes
< 0.02 ms, cold start ~20 s. The visual pass added no measurable cost.

---

## 6. Launch and presentation

```powershell
cd C:\Users\astra\Desktop\Project\Vayumarg-p13h
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```

**Click sequence:** Atlas → Data Module → Overview → Dataset Library (NASA → TCIR → IBTrACS →
INSAT-3DR) → Models & Training (expand one card) → Image Gallery (AMPHAN, TIR-1/TIR-2/WV/MIR,
then Compare) → Satellite Laboratory → Model Observatory → Trajectory Studio → Scientific Evidence.

**Backup:** Data Module → Evaluator Q&A (grouped, searchable, pure local text).

**Recovery:** a blank page needs one F5 (non-cacheable HTML plus chunk-load recovery). A port
conflict is handled with `-Port 8010`.

---

## 7. Known limitations

- The offline basemap is outline-only (no raster tiles by design).
- The 60 P1.5B observations carry no solar geometry and are reported as `unknown` daylight —
  an honest data gap, visible in the daylight chart.
- The 80 unacquired P1.5E-1 granules are listed as *not acquired*.
- Dana has no IMD label and shows "Prediction unavailable".
- Cold start is ~20 s; the launcher reports readiness PASS.

---

## 8. Final verdict

**`DEMO_READY_WITH_LIMITATIONS`**

The Data Module now reads as a coherent scientific analytics surface rather than an engineering
dump, the strongest visual asset (real calibrated satellite imagery) is presented at an
appropriate, undistorted size, and every change was verified against rendered screenshots.
No core workflow regressed.
