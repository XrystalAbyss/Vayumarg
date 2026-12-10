# VAYUMARG 3.0 — RC2-STITCH VISUAL ACCEPTANCE

**Baseline commit:** `5cf5dda` (DEMO_READY_WITH_LIMITATIONS)
**Visual pass commit:** see §11
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`

---

## 1. Stitch references inspected

`design_refs/stitch/README_DESIGN_REFERENCES.txt` plus all ten exports, read as **visual
specifications only**: `01_data_overview`, `02_dataset_library`, `03_nasa_dataset_detail`,
`04_models_experiments`, `05_observation_explorer`, `06_multispectral_image_lab`,
`07_eda`, `08_splits_readiness`, `09_processing_pipeline`, `10_evaluator_guide`.

Adopted from them: the navy `#0B1C30` / teal identity, white analytical cards on a light
neutral canvas, Inter + JetBrains Mono typography, card borders and radii, section-header
treatment, compact filter chips, status pills, chart layout, the three-panel
selector / viewport / inspector composition for the image laboratory, and the grouped
evaluator guide.

Nothing was imported: no Tailwind CDN, no remote fonts, no Stitch HTML, no decorative imagery.

## 2. Scientific claims rejected (not copied)

The reference pack's fabricated content was explicitly excluded:

`CLUSTER-04 ONLINE`, `NCAR-ERA5-SYNCED`, `4.2 Gbps` ingestion, `14 ms` latency, 98–100 %
sync percentages, invented ETL/research version labels, "zero temporal leakage" /
"0.00 % leakage" guarantees, 100 % split integrity, unverified SHA statuses, the
L1B/L1C confusion, fictional Run Nowcast / GeoTIFF / radiance-switching controls, and the
remote decorative satellite image URLs.

Stitch's **ResNet-50** claim was rejected — the verified registry records
`ResNet18-IR-SingleChannel`. Its NASA training-storm count was also rejected where it
conflicted with the verified 15-training-storm manifest.

The reference's **1,861 IBTrACS storms** was reconciled to the filtered application
population of **1,860**, matching the CSV count the application already reports.

## 3. Data accuracy (re-verified, unchanged)

NASA 2,500 images / 25 storms; 1,619 train / 467 val / 414 test · TCIR 23,118 frames,
3,205 NIO / 75 NIO cyclones · IBTrACS 1,860 storms / 62,886 fixes · INSAT **284 manifest /
204 acquired / 196 qualified / 8 partial / 80 not acquired** · Module B 1,216 windows /
51 storms · IMD 3-minute convention preserved · zero-shot MAE 13.7 kt still labelled with
its three-example basis and negative bias · A0–A3 still proposed, not trained.

A proposed sample is not an acquired file; an acquired file is not necessarily a qualified
sample. That distinction is displayed, not implied.

## 4. Screens completed

| Screen | Change |
|---|---|
| **Data Overview** | Added a six-card dataset-family grid (raw records / valid samples / independent storms / role) and a model-lineage-at-a-glance strip with explicit status chips |
| **Dataset Library** | Carried the Stitch card language into the existing detail views; splits as tiles, source-specific EDA panels retained |
| **Models & Training** | Model card grid with task/status filters implied by status pills, verified metric per card, short hash; trained / research / evaluation-only / proposed remain visually distinct |
| **Multispectral Image Laboratory** | Rebuilt as a three-panel laboratory — left observation + channel selector, centre contained viewport with authentic 1:1 aspect, right scientific metadata inspector (wind, category, label offset, daylight, quality, crop validity, partition) |
| Typography system | Inter first with existing fallbacks; navy/teal tokens aligned; `.dm-root` scale retained |

## 5. Screens intentionally unchanged

Atlas, Ocean Atlas (3D), Trajectory Studio, Satellite Laboratory, Model Observatory,
Cyclone Explorer, Scientific Evidence — no layout changes. Their data APIs, map geometry,
channel switching, filters and track viewer are untouched. The global navigation
architecture is unchanged.

## 6. Functional regressions

None observed. Every control in the new UI is bound to real state: the gallery selector and
channel buttons drive the existing `/api/satellite/crop/{storm}/image` endpoint, the
inspector reads the real registry, and no button was added without a working action.

## 7. Browser acceptance

All 8 top-level screens and all 10 Data sub-views render with `#root` populated and **zero
console errors**. All six dataset profiles, the model card grid, the explorer filter, the
gallery in single and compare modes across all four channels, the offline track plot,
archive search beyond the first 100 records, and the grouped/searchable Q&A were exercised.

Vision inspection of the rendered gallery confirmed the image is **contained, not
full-bleed**, at its authentic 201×201 aspect ratio, with the channel label and unit
visible. The harness viewport is 762 px, below the 1200 px breakpoint, so the three-column
laboratory collapses to a responsive two-column layout there; the `min-width:1200px` rule
producing `220px / 1fr / 300px` is present in the served stylesheet and applies at the
1920×1080 presentation resolution.

## 8. Performance

Unchanged: `/api/health` 4 ms, `/api/storms` 5 ms, Data Module routes < 0.02 ms, cold
start ~20 s, launcher 7× PASS. The image inspector adds one small cached metadata payload.

## 9. Launcher and offline status

Launcher unchanged and verified: 7× `[PASS]`, `Application Ready.` in ~20 s.
`Data mode: OFFLINE CACHE` — no login, downloads or network required.

## 10. Remaining defects / limitations

- The three-panel laboratory could not be visually confirmed at 1920 px inside the browser
  harness (fixed 762 px viewport); the CSS rule is verified present and deterministic.
- Offline basemap remains outline-only.
- 60 P1.5B observations honestly report `unknown` daylight.
- 80 unacquired P1.5E-1 granules remain listed as *not acquired*; Dana shows
  "Prediction unavailable".

## 11. Final recommendation

**`DEMO_READY_WITH_LIMITATIONS`**

Stitch's visual language is integrated where it strengthens clarity without importing any
of its fabricated science, and every number still traces to the verified registry.
