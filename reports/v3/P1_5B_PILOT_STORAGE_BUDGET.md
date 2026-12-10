# VAYUMARG 3.0 — P1.5B Pilot Acquisition Manifest & Storage Budget

**Approved scope:** Ockhi (2017), Titli (2018), Kyarr (2019), official MOSDAC `3RIMG_L1C_SGP`.
**Status:** planning and metadata preparation only. **Network download is not authorized yet.**

---

## AUTHORIZATION BOUNDARY

The three-storm scope is approved for planning. The first validation batch and the full pilot
are pre-registered below. Downloading starts only after the owner separately authorizes the
final deduplicated manifest and transfer size. No credential is stored in this repository.

## DEDUPLICATION RESULT

| Storm | Window | Catalog hits | Unique granules | Unique acquisition UTC | Duplicates removed |
| :--- | :--- | ---: | ---: | ---: | ---: |
| OCKHI | 2017-11-29 .. 2017-12-02 | 172 | 172 | 172 | 0 |
| TITLI | 2018-10-08 .. 2018-10-11 | 976 | 976 | 976 | 0 |
| KYARR | 2019-10-24 .. 2019-10-28 | 451 | 451 | 451 | 0 |
| **Total** | | **1599** | **1599** | **1599** | **0** |

Deduplication keys: satellite/platform, product code, acquisition UTC, granule identity
(identifier + provider id) and footprint. Every catalog entry carries the same full-coverage
bounding box, so acquisition UTC plus granule identity is the effective key. No sector or
footprint collisions were found. Search hits equalled unique granules exactly.

## FIRST VALIDATION BATCH

**60 files, 3167 MB (3.09 GB).** Target was 2-5 GB. Per storm: OCKHI 20, TITLI 20, KYARR 20.

Selection is spread across each storm lifecycle and prefers fixes at least 50 km from land.
The nearest IBTracs peak time is explicitly represented. IBTracs is secondary evidence only.

| Storm | Files | Time range | Secondary USA wind range | Per-granule size range |
| :--- | ---: | :--- | :--- | :--- |
| OCKHI | 20 | 2017-11-29T00:14:00Z .. 2017-12-02T23:45:00Z | 30-100 kt | 69-86 MB |
| TITLI | 20 | 2018-10-08T00:15:00Z .. 2018-10-10T17:06:00Z | 20-105 kt | 8-42 MB |
| KYARR | 20 | 2019-10-24T00:15:00Z .. 2019-10-28T22:19:00Z | 25-135 kt | 32-87 MB |

Exact identifiers, provider granule ids, per-granule sizes and acquisition times are in
`data/manifests/p15b_download_manifest.json` under `first_validation_batch.records`.

## FULL THREE-STORM PILOT

**1599 files, 68152.0 MB (66.55 GB).**
This is the provider-reported total for the deduplicated catalog set. It is not an approved
download size. The full record list is in the same manifest under `full_three_storm_pilot.records`.

## STORAGE BUDGET

Owner-reported free space: **150.0 GB**. Required reserve: **40.0 GB**.

| Stage | Transfer | Processing buffer | Projected free after | Reserve headroom |
| :--- | ---: | ---: | ---: | ---: |
| First validation batch | 3.09 GB | 5.0 GB | 141.91 GB | 101.91 GB |
| Full three-storm pilot | 66.55 GB | 10.0 GB | 73.45 GB | 33.45 GB |

The processing buffer covers extraction, crops, previews and temporary working files while
retaining the raw granules. Acquisition must stop if free space would fall below
40.0 GB.

## NOT VERIFIED YET

- Four-channel completeness per granule (TIR-1, TIR-2, WV, MIR) requires opening the HDF5 files.
- IMD best-track valid-time labels. The RSMC host was unreachable; all intensity values are
  IBTracs secondary evidence and are not final labels.
- Native-resolution radiometric calibration and geolocation registration.

## NEXT EXECUTABLE ACTION

1. Owner authorizes the 60-file, 3.09 GB first validation batch specifically, or amends it.
2. Owner authenticates to MOSDAC through the official service, outside this repository.
3. Download the authorized batch into a Git-ignored staging path, then hash every file.
4. Verify four-channel coverage and geolocation on the batch before any full-pilot decision.
5. Extract IMD best-track labels by valid time. No training in this milestone.

**The ten-storm archive is not part of this scope and must not be downloaded.**
