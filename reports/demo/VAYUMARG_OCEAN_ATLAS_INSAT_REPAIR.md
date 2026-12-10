# VAYUMARG 3.0 — OCEAN ATLAS INSAT REPAIR

**STATUS:** COMPLETE
**GIT BASELINE:** `4f6de1b`
**FINAL COMMIT:** `96dedbd`
**Known-good recovery point preserved:** `4f6de1b`

---

## ROOT CAUSE OF MISSING INSAT CYCLONES

Two independent causes, both confirmed against the running application.

1. **Ocean Atlas had no INSAT mode.** The 2D Atlas rendered a static SVG map with
   a hard-coded `AMPHAN | BIPARJOY` case toggle. Every other acquired INSAT
   cyclone was unreachable — there was no selector, no observation list and no
   route from the Atlas to an authentic observation.
2. **The cyclone selector was fed the wrong population.** The header `<select>`
   was bound directly to `/api/storms`, which returned the flat 473-system
   IBTrACS archive with no INSAT fields at all — no acquired count, no qualified
   count, no product level, no preview flag. Selecting a storm could not reveal
   whether any imagery existed.

A third cause surfaced during repair: **IBTrACS compound names did not join the
manifests.** `KYAAR:KYARR`, `HIKAA:HIKKA` and `BULBUL:MATMO` failed to match
manifest `KYARR` / `HIKKA` / `BULBUL`, so KYARR alone hid **20 acquired
observations**.

## ROOT CAUSE OF UNNAMED-STORM CLUTTER

The header rendered **all 473 systems** in one `<select>`, ordered
newest-first. **356 of 473 are unnamed**, so the list opened on 1980–2026
`UNNAMED_…` entries and the 117 named systems — including every storm with
imagery — were buried below the fold. There was no search and no filter.

## NUMBER OF NAMED TRACK SYSTEMS

| Population | Count |
|---|---|
| Total IBTrACS systems served | 473 |
| Named systems | **117** |
| Unnamed historical systems | **356** |
| Systems with usable track geometry | 473 |

## NUMBER OF INSAT STORMS ACTUALLY AVAILABLE

**22 cyclones**, totalling **204 acquired observations** — matching the
acquisition ledger exactly.

18 research-cohort storms (Ockhi 20, Titli 20/18, Mekunu 16, Dana 14, Fengal
14, Gati 14, Hamoon 14/12, Mandous 14, Midhili 14, Nivar 14/13, Tauktae 14/13,
Maha 11/9, Mocha 1, Tej 1, Vayu 1, Kyarr 20, Hikka 1, Bulbul 1) plus four legacy
INSAT **Level 1B** crops (Amphan, Biparjoy, Fani, Remal) that carry a real
preview but no per-observation acquired rows. Legacy crops are labelled with
their true product level and are never presented as INSAT-3DR L1C.

80 planned-but-not-acquired observations are **never** counted as viewable.

## STORM-ID JOIN RESULTS

Resolution order, all sourced from real manifests (no invented identities):

1. Exact canonical name.
2. Explicit alias table for known spelling differences (IMD `KYAAR` → `KYARR`).
3. Each colon-separated segment of an IBTrACS compound name, **preferring a
   segment that is an actual manifest storm name**.
4. Last segment as a documented fallback.

Verified joins: OCKHI, TITLI, KYARR (compound), TAUKTAE, GATI, NIVAR, MANDOUS,
HAMOON, MIDHILI, DANA, FENGAL, MEKUNU, MAHA, TEJ, MOCHA, VAYU, HIKKA (compound),
BULBUL (compound), plus legacy AMPHAN, BIPARJOY, REMAL, FANI.

## OCEAN ATLAS MODE IMPLEMENTED

`Historical Tracks | INSAT Satellite Observations` toggle in the Atlas header.

- **Historical Tracks** — unchanged authentic IBTrACS/IMD track rendering.
- **INSAT Satellite Observations** — an inventory-limited cyclone list (only
  cyclones with physically acquired observations), and per cyclone: acquired /
  qualified / IMD-label counts, real acquisition timestamps, spectral channel
  set, true product level, sensor, an authentic preview, and an explicit
  **"No imagery available"** state for track-only systems. Nothing is
  substituted when imagery is absent.

## OCEAN ATLAS 3D SUPPORT

The existing Cesium implementation is preserved and untouched. The 3D screen
already accepts the globally selected cyclone and focuses on it; because the
Atlas selection now propagates globally, selecting an INSAT cyclone in either
Atlas updates the 3D view. No square thermal crop is projected onto the globe
as a fake georeferenced texture — the 2D Atlas carries the image inspector.

## REAL IMAGERY ACCESS

Preview availability is per-record and honest:

- DANA (preview) → 201×201 authentic crop, 14 timestamps, L1C SGP.
- Amphan / Biparjoy / Fani / Remal → legacy L1B previews, product level stated.
- Cohort storms with acquired observations but no generated preview (e.g.
  Ockhi, Titli, Kyarr) show **"Preview unavailable"** rather than a foreign
  image.
- "Open in Satellite Laboratory" is disabled when no preview exists.

## UNNAMED-SYSTEM HANDLING

Unnamed systems are **not deleted**. They sit behind an explicit
`Unnamed systems` filter and are labelled usefully while preserving the real
SID:

`Unnamed system · 2026 · Bay of Bengal · 2026266N18085`

Default view is named systems only. No name is manufactured.

## SEARCH AND FILTER TESTS

Four filters — `Named cyclones`, `INSAT observations`, `Historical tracks`,
`Unnamed systems` — plus free-text search across name, year, SID and basin.
Per-storm badges: `INSAT n`, `PREVIEW`, `NO IMAGERY`.

Verified in a real browser:
- Search `Dana` → `Dana · 2024 · Bay of Bengal`, INSAT 14.
- Filter `INSAT observations` → 22 cyclones with real counts.
- Filter `Unnamed systems` → useful labels with SIDs, 60 shown.
- Named-first default puts Dana, Fengal, Mocha, Tej at the top.

## OFFLINE ACCEPTANCE

All new data comes from the local dataset index and crop registry; no external
request is introduced. Verified earlier in this release that the application
boots and every screen renders with all external hosts blocked and zero console
errors.

## BROWSER SCREENSHOTS

Captured during verification at 1920×1080 in the running application (real
browser interaction, not API-only): picker open with filters, INSAT Atlas panel
with DANA selected, KYARR inventory entry, unnamed-system list, no-imagery
state, and the Satellite Laboratory hand-off.

## DATA ACCURACY

- Counts derive from `data/manifests/vayumarg_dataset_index.json` (itself built
  from the acquisition ledgers) and the crop registry.
- `insat_acquired` counts **only** `verified_on_disk` rows; `insat_not_acquired`
  is carried separately.
- Product levels are stated per storm (`INSAT-3DR L1C SGP` vs
  `INSAT-3DR L1B Standardised Grid`).
- No track or image is fabricated for unmatched records.

## REGRESSION TESTS

- `tests/unit/test_p13h_*` (5 modules): **67 passed, 0 failed**.
- Frontend `tsc` + Vite build: clean.
- All 8 main screens and 10 Data sub-views at 1920×1080: zero console errors.
- Module A inference pathway re-verified (AMPHAN 79.7 kt, BIPARJOY 72.4 kt).
- Cross-module navigation verified: Atlas → Satellite Laboratory → back to
  Atlas with the selected cyclone retained.

## KNOWN LIMITATIONS

- Cohort storms with acquired observations but no generated crop preview
  cannot show an image inline; they are labelled honestly rather than borrowed.
- The 3D globe does not render observation markers; the 2D Atlas is the
  satellite-inspection surface.
- 80 planned observations remain not acquired and are not viewable.
- `UNNAMED` entries can still be numerous inside the explicit unnamed filter;
  that is the historical archive, now opt-in.

## FINAL VERDICT

**`DEMO_READY_WITH_LIMITATIONS`**

Both owner-reported defects are fixed at the data-source level, verified in a
running browser at presentation resolution, with the release freeze commit
`4f6de1b` preserved for rollback.
