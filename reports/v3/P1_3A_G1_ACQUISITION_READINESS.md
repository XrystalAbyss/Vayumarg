# P1.3A-G1 — Acquisition Readiness Decision

**Date:** 2026-11-14  
**Overall verdict:** `P1_3A_G1_CONDITIONAL`; **not** acquisition-ready.  
**Authorization:** `NO_DOWNLOAD_AUTHORIZATION`.  
**Granules downloaded by this task:** **zero**.

## Executive decision

Do not approve the previously proposed 14-granule batch. The P1.3A reported local inventory produces *conditional* counts, but none of the 17 proposed historical addition records across the original and REMAL cohorts has been independently matched here to an exact archive record, verified byte size or platform-specific calibration. Each is labeled `CATALOG_NOT_VERIFIED` in the attached JSON.

## Verified facts (machine-linked)

These facts are anchored to the public protected GitHub release; they have **not** been rehashed on the owner's Windows machine.

| Canonical model | Protected path | SHA-256 | Input tensor shape |
|---|---|---|---|
| `satellite_cnn_best` | `models/vayumarg/vision/satellite_cnn_best.pt` | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` | `[1, 1, 128, 128]` |
| `satellite_convlstm_best` | `models/vayumarg/vision/satellite_convlstm_best.pt` | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | `[1, 3, 1, 64, 64]` |
| `track_gru_best` | `models/vayumarg/track_gru_best.pt` | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | `[1, 8, 10]` |
| `track_hybrid_residual_best` | `models/vayumarg/track_hybrid_residual_best.pt` | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` | `[1, 8, 10]` |

- Calibrated native processing grid: **201 × 201**, 800 km nominal extent, 4 km nominal output pitch.
- Frozen ConvLSTM: **[1,3,1,64,64]**, mean **0.45**, standard deviation **0.22** applied once to the input image domain.
- Primary backend database: PostgreSQL/PostGIS (`127.0.0.1:5433/vayumarg` is the published default; actual local runtime must be checked separately).
- Release head confirmed: `51a0a8888aa30df02e070f3511ed27c0e6878919`.

### Conditional scenario arithmetic, derived from the previous P1.3A reported local counts

| Scenario | Storm cohort | Reusable reported frames | Missing candidate count | Planning-only transfer interval | Verified granule records |
|---|---|---:|---:|---:|---:|
| `A_original_five_with_tauktae` | BIPARJOY, FANI, AMPHAN, TAUKTAE, MICHAUNG | 6 | 14 | 3.92–4.76 GB | 0 verified |
| `B_replace_tauktae_with_remal` | BIPARJOY, FANI, AMPHAN, REMAL, MICHAUNG | 7 | 13 | 3.64–4.42 GB | 0 verified |
| `C_three_storm_feasibility` | BIPARJOY, FANI, AMPHAN | 6 | 6 | 1.68–2.04 GB | 0 verified |

- A_original_five_with_tauktae: 14 new candidate records (conditional; all `CATALOG_NOT_VERIFIED`)
- B_replace_tauktae_with_remal: 13 new candidate records (conditional; all `CATALOG_NOT_VERIFIED`)
- C_three_storm_feasibility: 6 new candidate records (conditional; all `CATALOG_NOT_VERIFIED`)

**Candidate status:** `CATALOG_NOT_VERIFIED` for each of the 17 distinct proposed additions across scenarios. **Permission status:** `NO_DOWNLOAD_AUTHORIZATION`. The figures above are conditional, not a verified acquisition minimum.


## Catalog and permissions evidence

**Verified product family:** MOSDAC lists `3DIMG_L1B_STD` for the INSAT-3D standard imager product at https://mosdac.gov.in/doi/116/.

**Archive search:** The public MOSDAC data-download documentation at https://mosdac.gov.in/node/2033 states that historical product metadata can be searched without account credentials and distinguishes product identifiers from individual granule records. Public metadata access does not certify that the reported candidate filenames exist. This execution did not retrieve authenticated granule IDs for the specific candidate slots.

**Access/redistribution:** MOSDAC policy at https://www.mosdac.gov.in/data-access-policy and https://www.mosdac.gov.in/look/DOCS/mosdac-data-guidelines_english.pdf describes registration, access classes, generally free access under prevailing policy (possible charges for added services), and restrictions on redistribution. Preserve the conservative rule: no public posting of raw satellite arrays or restricted previews; re-check permitted use for each actual product and any derivative before publication.

## Candidate cohort and reuse assumptions

| Cyclone | Reported usable local frames | Conditional missing frames to reach four | Primary caveat |
|---|---:|---:|---|
| BIPARJOY | 4 | 0 | Already observed case; reuse frozen target and prediction |
| FANI | 1 | 3 | Check platform consistency against existing INSAT-3DR source |
| AMPHAN | 1 | 3 | Verify time and product family for local anchor |
| TAUKTAE | 0 | 4 | Existing 23:58 source reportedly has upstream LUT corruption |
| REMAL | 1 | 3 | Contingency replacement changes cyclone cohort |
| MICHAUNG | 0 | 4 | Entire sequence requires external acquisition |

## Scientific study design safeguards

- **Frozen crop geometry:** 201×201, nominal 4 km output pitch over 800 km.
- **Frozen model input:** 3 frames, one TIR-1 channel, 64×64, standardization `(pixel-0.45)/0.22` after the established grayscale mapping.
- **No mixed original detector counts / calibrated Kelvin scoring** without an explicit comparable representation and consistent mask/reference across all methods.
- **Pre-issue advection** requires a genuinely available input-derived motion estimate; retrospective best-track-informed advection remains a distinct exploratory baseline.
- **Five independent storms** are descriptive, not confirmatory. With five nonzero storm-level paired differences, minimum exact two-sided Wilcoxon p is 0.0625. No unsupported fixed GEE Type I error inflation percentage is retained.
- No model tuning, training, new architecture, or new primary-database writes in the approval stage.

## Storage, network and access planning

The 0.28–0.34 GB *per missing granule* interval is illustrative, based only on earlier source sizes; it is **not** catalog-confirmed. The scenario totals are planning envelopes; they exclude multiple intermediate copies, HDF5 cache inflation, backups and retries. Direct access is usually free for authorized users under published policy but costs and account permissions must be reconfirmed.

## Next narrow decision gate

1. Run the supplied validator locally against the unpublished project files and independently hash the four canonical checkpoints.
2. Produce a local 9-granule census using file SHA-256, granule HDF5 metadata and actual calibration health; verify or revise each reported reusable count.
3. Query the authorized MOSDAC catalog **without downloading**: for a single selected storm first, collect each exact granule ID, product/dataset ID, physical filename, UTC observation time, byte count (if available), calibration compatibility and current access rights.
4. Prefer a small first batch of at most **three independently confirmed missing observations** that complete an already-present storm's four-frame sequence (for example FANI or AMPHAN, if the platform matches the local anchor). Do not select solely for model performance.
5. After catalog evidence and local tests pass, present one specific source-verified owner authorization request. Until then: `NO_DOWNLOAD_AUTHORIZATION`.

## Executable verification and honest limits

The included `verify_p13a_g1.py` validates manifest structure, checkpoints as *metadata*, scenario arithmetic, candidate evidence fields and both corrected reports. The optional `--verify-local` additionally hashes binaries and compares the actual local Git registry. Its success is **not** proof of a catalog search, PostGIS transaction, private source-crop quality, or the full 238-test suite. Those gates require execution within the owner's controlled Windows scientific environment.

**Local delivery status:** package assembled and statically testable outside the project; not committed to the owner's repository, not pushed, no satellite download attempted.
