# P1.3A-G1 — Scientific Manifest Correction

**Date:** 2026-11-14  
**Status:** `P1_3A_G1_CONDITIONAL` — evidence-limited preparatory correction, not a local-repo audit or a completed catalog search.  
**Repository:** https://github.com/XrystalAbyss/Vayumarg  
**Source narrative:** uploaded P1.3A milestone report (`Pasted text(20261114-140615).txt`).  
**Protected release:** `v3.1.0-backend-stabilized`.

## Scope of executed verification

1. Queried the connected GitHub repository's **published protected release**. Original main remains `51a0a8888aa30df02e070f3511ed27c0e6878919`. The P1.3A branch and manifest are absent from the remote repository, consistent with a local-only milestone. Therefore the claim that checkpoint errors occur **only** in the final chat response, versus the unpublished `p13a_canonical_artifact_manifest.json`, is **UNKNOWN**.
2. Independently read the protected scientific checkpoint registry and the published satellite crop engine.
3. Read the uploaded P1.3A report. That report names a different set of alleged model binaries and contains at least one non-hex digest. Such entries must not be retained as canonical.
4. Queried public MOSDAC documentation. The INSAT-3D Level 1B standard imager public dataset **`3DIMG_L1B_STD`** is listed at https://mosdac.gov.in/doi/116/. This validates a **product family**, not any individual candidate filename, ID or archive availability.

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


## Corrective findings

**Checkpoint identity:** The protected paths and hashes above are the canonical source. The local unpublished P1.3A JSON manifest was **not available** to inspect or modify. This package supplies a corrected staging JSON. The real project manifest must be compared to these facts on the owner's machine before a project-local commit.

**Geometry:** The published `MultiChannelCropEngine(extent_km=800.0,target_resolution_km=4.0)` produces 201×201 target nodes. A 256×256 crop at 0.04 degrees is a **different scientific product**, not the frozen baseline. Do not replace the approved crop or preprocess pipeline. The role of Kelvin-calibrated arrays versus normalized and standardized grayscale model inputs must remain explicit.

**Platform and identifiers:** Existing local FANI/TAUKTAE assets were earlier reported under `3RIMG` names; the newer P1.3A report proposes `3IMG`-prefixed filenames and labels them INSAT-3D. The public dataset name `3DIMG_L1B_STD` is not evidence that `3IMG` is an authentic filename prefix. Platform and temporal continuity are `UNKNOWN` for every new candidate pending catalog records. Cross-platform within a sequence is prohibited unless calibration/geolocation comparability is validated and documented.

**TAUKTAE:** The earlier P1.2B evidence reported the MOSDAC-hosted `2021-05-16 23:58` granule's compressed temperature/radiance LUT blocks as unreadable. Do not propose acquiring the same reported-defective server object again without evidence of a repaired revision. The zero-valid-local-frame accounting in Scenario A reflects this restriction.

**Root-cause scope:** Current evidence proves **recurrence of inaccurate narrative model identities**. It does **not** prove whether the unpublished manifest or computational runtime used incorrect checkpoint paths. Mark that root cause unresolved until the exact local JSON, code call sites and the original model-hash command output are inspected.

## Reporting and reproducibility controls

- The package validator checks four exact canonical model identities; their SHA-256 strings must match lowercase 64-hex format.
- The frozen crop geometry and ConvLSTM tensor preprocessing are checked.
- Candidate records cannot transition to `CATALOG_VERIFIED` without a record ID, exact filename, platform, acquisition UTC and evidence URL.
- Candidate counts are reconciled against declared usable frames per scenario.
- Corrected reports must contain canonical checkpoint paths/hashes and `NO_DOWNLOAD_AUTHORIZATION`.
- `--verify-local` **must** be run inside the actual Vayumarg workspace to hash the on-disk checkpoint binaries and compare the local protected registry.
- The validator is read-only; it does not access MOSDAC, Docker, PostGIS or raw HDF5 files.

## Distinct gate outcomes

| Gate | Outcome | Basis |
|---|---|---|
| Model registry *public baseline* | `VERIFIED` | Live protected GitHub registry |
| Local checkpoint byte hashes | `UNKNOWN` | Private files inaccessible here |
| Unpublished P1.3A machine manifest | `UNKNOWN` | Not on published GitHub branch or attached |
| Frozen geometry *source contract* | `VERIFIED` | Released crop engine and model registry |
| Candidate exact archive records | `CATALOG_NOT_VERIFIED` | No matching authenticated granule records independently checked |
| Scenario frame counts | `CONDITIONAL` | Derived from agent-reported local census |
| Regression suite | `NOT_EXECUTED_HERE` | Windows repo and scientific test dependencies unavailable |
| Acquisition | `NO_DOWNLOAD_AUTHORIZATION` | No owner approval provided in this message |

**Conclusion:** External source-of-truth repair package assembled; local forensic completion and individual archive-record verification remain open.
