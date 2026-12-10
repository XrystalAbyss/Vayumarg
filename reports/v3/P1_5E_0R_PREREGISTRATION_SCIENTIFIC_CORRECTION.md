# P1.5E-0R — Preregistration Scientific Correction

Supersedes the P1.5E-0 preregistration. The original 112-record proposal is preserved as historical evidence; this document corrects the extraction and selection logic and issues a versioned replacement manifest.

## STATUS

- **The next 112-file download is NOT authorized.** No model training is authorized.
- Branch `feat/v3-p15e-0r-preregistration-repair` at `1fe4d4d`.
- The P1.5E-0 report was generated at `ca410e3` (its branch point); the P1.5E-0 milestone itself was committed as `1fe4d4d`. Both are reconciled here.
- Four scientific blockers found and corrected: the all-night classification, the truncated TEJ/MOCHA tracks, the KYARR basin, and the storage-vs-transfer budget conflation.

## GATE 1 — DAY / NIGHT / TWILIGHT / UNKNOWN

**Defect.** `p15e_0_select.py` never computed solar geometry. The report read `p.get('daytime')`, which was absent for all 112 records, and counted a *missing* value as night — producing the impossible 0 day / 112 night split.

**Fix.** A NOAA-compatible solar-position module now derives the elevation at the storm-centre position for every acquisition, and missing geometry is classified `unknown`, never `night`.

| class | threshold (solar elevation) |
|---|---|
| day | h >= +6 deg |
| twilight | -6 <= h < +6 deg |
| night | h < -6 deg |
| unknown | acquisition time or position unavailable |

Validated against reference geometry: equinox local noon on the equator 89.6 deg, June solstice on the tropic 89.9 deg, local solar midnight -89.6 deg.

Corrected classification across the 112 selected granules: **{'day': 33, 'night': 61, 'twilight': 16, 'unknown': 2}**.

| storm | day | twilight | night |
|---|---|---|---|
| MEKUNU | 8 | 2 | 6 |
| MAHA | 4 | 0 | 12 |
| TEJ | 7 | 1 | 7 |
| MOCHA | 4 | 6 | 6 |
| VAYU | 1 | 0 | 14 |
| HIKKA | 7 | 1 | 8 |
| BULBUL | 2 | 6 | 8 |

## GATE 2 — IMD BEST-TRACK COMPLETENESS

**Defect.** The 2023 workbook sheet dates a storm group only every few rows; the extractor dropped every undated row, leaving TEJ with 4 fixes and MOCHA with 7.

| storm | fixes before | fixes now | peak before | authoritative peak |
|---|---|---|---|---|
| TEJ | 4 | **34** | 90 kt | **95 kt** |
| MOCHA | 7 | **41** | 115 kt | **115 kt** |

The official 2023 RSMC report records TEJ at 95 kt; the corrected extraction now agrees. No fixes were manufactured — every record is an original workbook row.

## GATE 3 — BASIN IDENTITY

**Defect.** The P1.5D-A audit recorded KYARR/KYAAR as a Bay of Bengal cyclone. The official IMD archive places it in the Arabian Sea; the track cross-check confirms (mean longitude 63.89 deg E).

- Held-out raw basins: **{'AS': 68, 'BOB': 34}** (was AS 48 / BOB 54)
- Held-out qualified basins: **{'AS': 67, 'BOB': 32}**
- Whole existing population: raw {'AS': 68, 'BOB': 104}, qualified {'AS': 67, 'BOB': 99}
- Identity discrepancies across all 18 storms: **0**

## GATE 4 — REVISED CANDIDATE MANIFEST

- Selected storms: 7
- Granules selected: **112**

| storm | basin | role | granules | wind range (kt) | daylight | lifecycle |
|---|---|---|---|---|---|---|
| MEKUNU | AS | proposed train | 16 | 25-95 | {'day': 8, 'night': 6, 'twilight': 2} | {'early': 4, 'intensifying': 5, 'peak': 4, 'weakening': 3} |
| MAHA | AS | proposed train | 16 | 30-100 | {'day': 4, 'night': 12} | {'early': 4, 'intensifying': 5, 'peak': 4, 'weakening': 3} |
| TEJ | AS | proposed train | 16 | 25-95 | {'day': 7, 'night': 7, 'twilight': 1, 'unknown': 1} | {'early': 4, 'intensifying': 5, 'peak': 5, 'weakening': 2} |
| MOCHA | BOB | proposed val | 16 | 25-115 | {'twilight': 6, 'night': 6, 'day': 4} | {'early': 4, 'intensifying': 6, 'peak': 4, 'weakening': 2} |
| VAYU | AS | proposed val | 16 | 25-80 | {'night': 14, 'day': 1, 'unknown': 1} | {'early': 4, 'intensifying': 5, 'peak': 4, 'weakening': 3} |
| HIKKA | AS | unassigned | 16 | 25-75 | {'day': 7, 'night': 8, 'twilight': 1} | {'early': 4, 'intensifying': 4, 'peak': 5, 'weakening': 3} |
| BULBUL | BOB | unassigned | 16 | 20-75 | {'twilight': 6, 'night': 8, 'day': 2} | {'early': 3, 'intensifying': 4, 'peak': 6, 'weakening': 3} |

Each record carries provider gId, exact filename, acquisition UTC, product/satellite, canonical storm identity, basin, source best-track fix, nearest original IMD intensity, time offset, position source, solar elevation, daylight class, lifecycle phase, expected intensity tier, selection reason and a labelled size estimate.

## GATE 5 — RESOLVING THE 32 UNASSIGNED OBSERVATIONS

HIKKA (16) and BULBUL (16) were selected but never assigned. The alternative proposal is evaluated below; **no reassignment is implemented**.

| criterion | 6-storm training (MAHA/MEKUNU/TEJ) | 8-storm training (+HIKKA/BULBUL) |
|---|---|---|
| independent training storms | 6 | 8 |
| Arabian Sea storms | 3 | 4 |
| Bay of Bengal storms | 3 | 4 |
| 90+ kt storms | 3 | 3 |
| weak/moderate representation | HAMOON 65, MIDHILI 50, FENGAL 45 | + HIKKA 75, BULBUL 75 |

The 8-storm variant gives a balanced 4 AS / 4 BOB training cohort and more independent cases for grouped validation, at the cost of two additional storms to acquire and qualify. Both remain proposals; the existing held-out set is unchanged.

## GATE 6 — SOURCE-SCENE OVERLAP

- Unique files across proposed + existing: 282
- Cross-partition duplicate files: **2**
- Cross-partition shared acquisition instants: 0
- TEJ/HAMOON shared identifiers: 0; shared instants: 0

A shared instant is not automatically leakage: the two storms are different cyclones imaged by the same full-sector scene. It becomes leakage only if a crop derived from one is reused across partitions, which the per-granule crop derivation prevents.

**Shared source granules.** MAHA and BULBUL coexisted in early November 2019, so two full-sector granules image both storms:

| shared granule | occurrences |
|---|---|
| 3RIMG_05NOV2019_2358_L1C_SGP_V01R00.h5 | proposed_training/MAHA, proposed_unassigned/BULBUL |
| 3RIMG_06NOV2019_2358_L1C_SGP_V01R00.h5 | proposed_training/MAHA, proposed_unassigned/BULBUL |

**Resolution:** both storms are proposed for *training*, so these granules do not cross a train/evaluation boundary under the 8-storm proposal. If BULBUL were instead assigned to validation, the shared granules must be dropped from one side to keep source scenes storm-disjoint. Flagged for the owner decision; not silently resolved.

### Manifest diff (P1.5E-0 -> P1.5E-0R)

- Totals: 112 -> 112 granules
- Added 25, removed 25

| storm | retained | added | removed |
|---|---|---|---|
| BULBUL | 14 | 2 | 2 |
| HIKKA | 15 | 1 | 1 |
| MAHA | 16 | 0 | 0 |
| MEKUNU | 16 | 0 | 0 |
| MOCHA | 7 | 9 | 9 |
| TEJ | 3 | 13 | 13 |
| VAYU | 16 | 0 | 0 |

Reasons: IMD track repair (TEJ 4->34 fixes, MOCHA 7->41) changed the nearest-fix matching; solar geometry added, so daylight-balanced top-up replaced pure intensity top-up; basin corrected (KYARR AS) and full provenance fields added per record.

## GATE 7 — STORAGE AND TRANSFER BUDGET

| quantity | value |
|---|---|
| P1.5B raw physical | 3.125 GiB |
| P1.5D-A raw physical | 7.3994 GiB |
| Current raw total (measured) | **10.5244 GiB** |
| Derived crops | 115.1 MiB |
| P1.5D-A accounted *network* transfer | 7.3994 GiB |
| Proposed new raw (estimate) | 5.58 GiB |
| Retry headroom (20%) | 1.116 GiB |
| Planning transfer | 6.696 GiB |
| Projected raw total after acquisition | 16.1044 GiB |
| Free space now / after | 138.1 / 132.6 GiB |

The P1.5E-0 report used 7.3994 GiB as the *archive size*; that number is the P1.5D-A accounted network transfer. The two are now reported separately.

## GATE 8 — TESTS

- `test_p15e_0r_corrections.py` — solar geometry, thresholds, unknown handling, TEJ/MOCHA completeness, aliases, basins, manifest provenance, identifier uniqueness, daylight variety, overlap audit.
- Existing milestone suites re-run unchanged.
- Wider-suite baseline debt (37 executed failures, 15 collection errors) reported separately.

