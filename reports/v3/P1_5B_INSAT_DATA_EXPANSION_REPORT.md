# VAYUMARG 3.0 — P1.5B

## Authentic INSAT Multispectral Dataset Expansion & Sensor-Domain Adaptation Readiness

**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg_p13e`
**Branch:** `feat/v3-p15b-insat-expansion`
**Base commit:** `6f79e9508a47683961d7e658f83182b5021c47e3`
**Generated:** 2026-11-16T20:48:28.477716+00:00
**Status:** PRE-REGISTERED. **No bulk download started.**

---

## STATUS

Official MOSDAC catalog discovery is complete for the two L1C sector products and the
comparison L1B full-disk products. A bounded storm shortlist is pre-registered with
machine-readable fields. **No credential was stored, logged or committed.** Download
requires the owner to authenticate through the official MOSDAC service and then approve
the exact pilot scope.

## MOSDAC DATA ACCESS STATUS

- Anonymous catalog search: **WORKING** against `https://mosdac.gov.in/apios/datasets.json`.
- Search requires no login. Download requires a registered MOSDAC account.
- No download attempted. No credential written to any file in this repository.
- Daily download limit stated by MOSDAC: 5,000 files per user per day.
- Failed-login policy: three consecutive failures lock the account for one hour.

## AVAILABLE OFFICIAL PRODUCTS

| Product | Platform | Level | Channels | Available from | Cadence | Access |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `3RIMG_L1C_SGP` | INSAT-3DR | L1C | TIR1, TIR2, WV, VIS, SWIR, MIR | 2016-10-03 | half hourly (catalog); observed multi-sector cadence differs | registered MOSDAC account; research use only, not commercial |
| `3DIMG_L1C_SGP` | INSAT-3D | L1C | TIR1, TIR2, WV, VIS, SWIR, MIR | 2013-10-01 | half hourly | registered MOSDAC account; research use only, not commercial |

Comparison products observed in the catalog and archive:

| Product | Platform | Level | Observed role |
| :--- | :--- | :--- | :--- |
| `3RIMG_L1B_STD` | INSAT-3DR | L1B | full-disk standard product; already the source of the existing ten INSAT crops |
| `3DIMG_L1B_STD` | INSAT-3D | L1B | full-disk standard product; Dana source in the existing archive |

Native imager resolution is **1 km VIS/SWIR, 4 km TIR-1/TIR-2/MIR, 8 km WV**. L1C sector
products are geo-referenced at a uniform 4 km grid. Interpolating WV from 8 km to 4 km
must never be reported as 4 km WV information.

## CONFIRMED DATASET IDs

- `3RIMG_L1C_SGP` — INSAT-3DR L1C sector, DOI `10.19038/SAC/10/3RIMG_L1C_SGP`, from 2016-10-03.
- `3DIMG_L1C_SGP` — INSAT-3D L1C sector, DOI `10.19038/SAC/10/3DIMG_L1C_SGP`, from 2013-10-01.
- `3RIMG_L1B_STD` — INSAT-3DR L1B full disk.
- `3DIMG_L1B_STD` — INSAT-3D L1B full disk.

## AUTHENTICATION REQUIREMENTS

- Search: none.
- Download: registered MOSDAC account, authenticated through MOSDAC's own token endpoint.
- The official `mdapi` client reads `config.json`. **Do not commit that file with credentials.**
- Recommended local mechanism: keep credentials outside the repository and outside Git;
  never hard-code them in scripts or logs.

## TARGET STORM SHORTLIST

Secondary evidence is the archived IBTracs NI extract. IMD/RSMC New Delhi best tracks are
the authoritative label source and were unreachable from this machine during discovery
(connection refused on both HTTP and HTTPS). **No IMD label value below is final.**

| Storm | Year | Window (UTC) | IBTracs SID | IBTracs USA peak | IBTracs ND peak | Role |
| :--- | ---: | :--- | :--- | ---: | ---: | :--- |
| OCKHI | 2017 | 2017-11-29 .. 2017-12-02 | `2017333N06082` | 100.0 kt | 85.0 kt | candidate_test |
| TITLI | 2018 | 2018-10-08 .. 2018-10-11 | `2018281N14088` | 105.0 kt | 80.0 kt | candidate_test |
| TAUKTAE | 2021 | 2021-05-14 .. 2021-05-19 | `2021133N10071` | 120.0 kt | 100.0 kt | candidate_test |
| KYARR | 2019 | 2019-10-24 .. 2019-10-28 | `pending` | pending kt | pending kt | candidate_test |
| GATI | 2020 | 2020-11-21 .. 2020-11-24 | `2020326N11063` | 100.0 kt | 75.0 kt | candidate_test |
| NIVAR | 2020 | 2020-11-23 .. 2020-11-27 | `2020327N08086` | 70.0 kt | 65.0 kt | candidate_val |
| MANDOUS | 2022 | 2022-12-07 .. 2022-12-10 | `2022338N05100` | 55.0 kt | 50.0 kt | candidate_val |
| HAMOON | 2023 | 2023-10-22 .. 2023-10-25 | `2023293N12089` | 90.0 kt | 65.0 kt | candidate_train |
| MIDHILI | 2023 | 2023-11-16 .. 2023-11-18 | `2023317N10094` | 40.0 kt | 50.0 kt | candidate_train |
| DANA | 2024 | 2024-10-23 .. 2024-10-26 | `2024295N15092` | 65.0 kt | 60.0 kt | candidate_test |
| FENGAL | 2024 | 2024-11-28 .. 2024-12-01 | `2024329N04089` | 45.0 kt | 45.0 kt | candidate_train |
| FANI | 2019 | 2019-04-29 .. 2019-05-04 | `2019116N02090` | 150.0 kt | 115.0 kt | development_only |
| AMPHAN | 2020 | 2020-05-16 .. 2020-05-21 | `2020136N10088` | 145.0 kt | 130.0 kt | development_only |
| BIPARJOY | 2023 | 2023-06-11 .. 2023-06-16 | `2023156N10067` | 110.0 kt | 90.0 kt | development_only |
| REMAL | 2024 | 2024-05-24 .. 2024-05-29 | `2024145N14087` | 60.0 kt | 60.0 kt | development_only |

## STORMS WITH CONFIRMED GRANULE AVAILABILITY

Confirmed only as **catalog search hits**, not as downloaded or validated granules.

| Storm | `3RIMG_L1C_SGP` files | Size MB | `3DIMG_L1C_SGP` files | Size MB |
| :--- | ---: | ---: | ---: | ---: |
| OCKHI | 172 | 13439 | 168 | 12661 |
| TITLI | 976 | 32316 | 165 | 12643 |
| TAUKTAE | 1018 | 51082 | 274 | 23509 |
| KYARR | 451 | 22397 | 215 | 16452 |
| GATI | 581 | 25299 | 190 | 14226 |
| NIVAR | 898 | 36746 | 237 | 17831 |
| MANDOUS | 877 | 41495 | 190 | 15850 |
| HAMOON | 733 | 35837 | 167 | 14230 |
| MIDHILI | 142 | 12300 | 144 | 12115 |
| DANA | 153 | 13401 | n/a | n/a |
| FENGAL | 186 | 16014 | n/a | n/a |
| FANI | 1157 | 44835 | 242 | 18912 |
| AMPHAN | 942 | 36960 | 281 | 21684 |
| BIPARJOY | 1447 | 69537 | 274 | 23287 |
| REMAL | 766 | 43422 | 222 | 18699 |

## ACQUISITION MANIFEST

Machine-readable: `data/manifests/p15b_insat_acquisition_manifest.json`.

Pilot scope: **10 independent storms**, catalog estimate **6034 files**, **280.2 GB** before deduplication and
four-channel filtering. That is an archive-match estimate, not an approved download size.

Smallest credible first download: **3 storms** (OCKHI, TITLI, KYARR), catalog estimate **66.55 GB**. The owner approved this three-storm scope for planning.

**Planning update:** the catalog set has now been fully paginated and deduplicated. All 1,599 hits are unique granules with unique acquisition times; zero duplicates were removed. The exact pilot manifest and storage budget are in `data/manifests/p15b_download_manifest.json` and `reports/v3/P1_5B_PILOT_STORAGE_BUDGET.md`.

Search hits are not unique acquisition times in general. In this three-storm set they happened to coincide, but that was verified, not assumed. The exact deduplicated size is computed and recorded.

Existing diagnostics FANI, AMPHAN, BIPARJOY and REMAL are recorded in the manifest as
`development_only`. They are **not** eligible to become pristine untouched tests.

## ESTIMATED DOWNLOAD SIZE

- Approved three-storm pilot: **66.55 GB** provider-reported total for 1,599 deduplicated granules.
- First validation batch: **3.09 GB**, 60 files, exact per-granule sizes recorded.
- Observed per-file catalog size: `3RIMG_L1C_SGP` roughly 8-87 MB across the selected set;
  `3DIMG_L1C_SGP` roughly 75-86 MB; `3RIMG_L1B_STD` roughly 291 MB; `3DIMG_L1B_STD` roughly 416 MB.
- L1C sector products are substantially smaller than L1B full disk and carry the same six channels.
- Full ten-storm archive is **not** approved and must not be downloaded.

## APPROVED / DOWNLOADED GRANULES

- Planning scope approved: **3 storms** (OCKHI, TITLI, KYARR).
- Download approved: **0 granules**. Final download manifest authorization pending.
- Downloaded: **0**.
- Owner gate pending for network transfer.

## UNIQUE AUTHENTIC ACQUISITIONS

- Located and acquired now: **0**.
- Existing archive: 10 eligible maritime observations across four cyclones, plus one
  ineligible post-landfall overland control.

## INDEPENDENT STORM COUNT

- Existing eligible independent cyclones: **4**.
- Pre-registered pilot target: **10** distinct cyclones.
- Desired target: at least 20 independent cyclones, kept separate from what is located now.

## FOUR-CHANNEL COMPLETENESS

Required research channels: A0 TIR-1; A1 TIR-1 + WV; A2 TIR-1 + TIR-2 + WV;
A3 TIR-1 + TIR-2 + WV + MIR. Not yet verified on any new granule, because nothing was
downloaded. Completeness must be assessed per acquisition from the HDF5 channel groups,
not inferred from the product name.

## CALIBRATION AND GEOLOCATION CHECKS

Pending download. Required checks per granule: original product identity, acquisition
time, per-pixel latitude/longitude registration, calibrated brightness temperature,
missing-data flags, channel-specific native resolution, valid-pixel coverage, storm
center and crop extent. WV must stay explicitly 8 km native even on the 4 km grid.

## TIMESTAMP-MATCHED LABEL COVERAGE

Pending IMD best-track extraction. One-minute and three-minute winds must be stored in
separate columns and never merged. No storm peak may be assigned to every image.

## TRAIN / VAL / TEST PROTOCOL

Storm-level partitioning only. Same-cyclone frames must never span partitions.
Proposed roles in the manifest: `candidate_train`, `candidate_val`, `candidate_test`,
with existing diagnostics marked `development_only`. Genuinely independent storms are
reserved for future acceptance.

## PILOT RESULTS, IF AUTHORIZED

Not authorized, therefore no pilot results. Success of this milestone is a credible path
to a larger authentic dataset, not a training score.

## TEST RESULTS

- Regression suite: **70 passed, 0 failed, 0 skipped** (P1.5B pilot manifest and discovery guards,
  P1.5A closure, acceptance, provenance, P1.4F integrity, Module A inference, export contracts).
- Import-origin check: bare interpreter resolves to the protected main checkout; with
  `PYTHONPATH=<worktree>/src` it resolves to this worktree. Tests must use the worktree path.
- P1.5B discovery scripts are search-only and assert no credential handling.

## PROVENANCE

Anonymous search evidence is copied to `reports/v3/p15b_evidence/` with literal JSON
responses. The manifest records the search endpoint, bounding box, product codes, DOIs,
catalog file counts and catalog sizes. No credential material exists in this handoff.

## DISK USAGE

- No new satellite data downloaded.
- Evidence JSON and manifests only, well under 1 MB.
- C: free space unchanged by this milestone.

## BLOCKERS

1. **Final download manifest authorization required** before any network transfer.
2. **Owner must authenticate** through the official MOSDAC service; no password is stored here.
3. **IMD best-track extraction pending**; the RSMC New Delhi host was unreachable during
   discovery. Labels remain unverified.
4. Four-channel completeness is unverified until granules are opened.

## NEXT EXECUTABLE ACTION

1. Owner authorizes the 60-file, 3.09 GB first validation batch specifically, or amends it.
2. Owner authenticates to MOSDAC through the official page, outside this repository.
3. Download only the authorized batch into a Git-ignored staging path, then hash every file.
4. Verify four-channel coverage and geolocation on the batch before any full-pilot decision.
5. Extract IMD best-track labels and match by valid time before any training.

---

**Scientific verdict:** the archive path exists and is searchable. The bottleneck remains
owner-gated acquisition and authoritative labels, not another model trained on ten images.
