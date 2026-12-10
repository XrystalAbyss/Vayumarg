# P1.3I Duplicate and Redundancy Report

**Branch:** `chore/v3-p13i-knowledge-consolidation`  
**Primary worktree analyzed:** `C:\Users\astra\Desktop\Project\Vayumarg` (read-only)  
**Generated:** 2026-11-15  
**Analyst:** Phase B agent (duplicates)

---

## 1. Exact Duplicates (Category 1)

Computed SHA-256 for all `.md` and `.json` files < 1 MB. The following hash groups contain 2+ identical files.

### 1.1 Hackathon ↔ Submission Mirror Duplicates (Intentional staging copies)

These are byte-for-byte identical files split across `hackathon/` and `submission/`. They represent the same submission artifacts maintained in two folders.

| File A (hackathon/) | File B (submission/) | Hash (truncated) | Action |
|---|---|---|---|
| `hackathon/ARCHITECTURE.md` | `submission/ARCHITECTURE.md` | `9C9B3DD4…` | Keep one; alias or symlink |
| `hackathon/DEMO_SCRIPT_3_MIN.md` | `submission/DEMO_SCRIPT_3_MIN.md` | `A9915F7F…` | Keep one |
| `hackathon/DEMO_SCRIPT_5_MIN.md` | `submission/DEMO_SCRIPT_5_MIN.md` | `CAA40A2A…` | Keep one |
| `hackathon/FINAL_SUBMISSION_CHECKLIST.md` | `submission/SUBMISSION_CHECKLIST.md` | `49D0178B…` | Keep one; rename to canonical |
| `hackathon/HYBRID_FORECAST_JUDGE_DEMO.md` | `submission/HYBRID_FORECAST_JUDGE_DEMO.md` | `3A075395…` | Keep one |
| `hackathon/JUDGE_QA.md` | `submission/JUDGE_QA.md` | `0E6DBE44…` | Keep one |
| `hackathon/PITCH_5_SLIDES.md` | `submission/PITCH_5_SLIDES.md` | `3A6CF373…` | Keep one |
| `hackathon/SCIENTIFIC_LIMITATIONS.md` | `submission/SCIENTIFIC_LIMITATIONS.md` | `5FED6E73…` | Keep one |
| `hackathon/SUBMISSION_SUMMARY.md` | `submission/PROJECT_SUMMARY.md` | `625CDA8C…` | Keep one; note name divergence |

### 1.2 ML Report ↔ Submission Mirror

| File A | File B | Hash (truncated) | Action |
|---|---|---|---|
| `reports/ml/V2_2_3_HYBRID_SCIENTIFIC_VALIDATION.md` | `submission/SCIENTIFIC_VALIDATION_REPORT.md` | `039A5DD2…` | Canonical is `reports/ml/`; submission copy redundant |

### 1.3 Evidence JSON Duplicates (docs/ ↔ submission/)

| File A (docs/evidence/) | File B (submission/evidence/) | Hash (truncated) | Action |
|---|---|---|---|
| `docs/evidence/cnn_held_out_evidence.json` | `submission/evidence/cnn_held_out_evidence.json` | `E91CF3BE…` | Keep `docs/`; submission copy redundant |
| `docs/evidence/convlstm_held_out_evidence.json` | `submission/evidence/convlstm_held_out_evidence.json` | `8C172A41…` | Keep `docs/`; submission copy redundant |
| `docs/evidence/hybrid_track_evaluation_summary.json` | `submission/evidence/hybrid_track_evaluation_summary.json` | `4FA5BF0C…` | Keep `docs/`; submission copy redundant |

### 1.4 Code Asset Duplicates (nio_basemap)

| File A | File B | Hash (truncated) | Action |
|---|---|---|---|
| `frontend/src/data/nio_basemap.json` (124 KB) | `src/vayumarg/ui/data/nio_basemap.json` (124 KB) | `1B253C74…` | Intentional; needed by both frontend and Python UI — keep both, or extract to shared location |

### 1.5 Test Fixture ↔ Demo Cache

| File A | File B | Hash (truncated) | Action |
|---|---|---|---|
| `data/demo_cache/storms/BIPARJOY_track.json` (40 KB) | `tests/fixtures/biparjoy_track_fixture.json` (40 KB) | `385E9400…` | Likely intentional test fixture; keep both but document |

### 1.6 F-Series "CORRECTED" vs Original JSON Duplicates

> [!WARNING]
> These "CORRECTED" files are identical to their originals — the correction may not have been saved, or the corrected file was never updated.

| File A (original) | File B (corrected) | Hash (truncated) | Action |
|---|---|---|---|
| `reports/F2_4_GATE_D1_APPROVAL_MANIFEST.json` | `reports/F2_4_GATE_D1_CORRECTED_APPROVAL_MANIFEST.json` | `F0EA01D4…` | Investigate — corrected file should differ; keep both until verified |
| `reports/F2_4_GATE_D1_CANDIDATE_SCORING.json` | `reports/F2_4_GATE_D1_CORRECTED_SCORING.json` | `C0A1D15D…` | Investigate — corrected file should differ; keep both until verified |

### 1.7 Demo Cache UUID ↔ Storm-Name Duplicates

The `data/demo_cache/metrics/` directory contains UUID-keyed and storm-name-keyed copies of identical metric files. These are systematic cache aliases (UUID = session key, storm name = human alias).

| Storm (name-keyed) | UUID-keyed equivalent | Hash | Action |
|---|---|---|---|
| `AMPHAN_MIR.json` | `142da9e9-…_MIR.json` | `CD93DB82…` | Cache design; keep both, document alias map |
| `AMPHAN_TIR-1.json` | `142da9e9-…_TIR-1.json` | `55804D56…` | Same |
| `AMPHAN_TIR-2.json` | `142da9e9-…_TIR-2.json` | `8E4AA7E3…` | Same |
| `AMPHAN_WV.json` | `142da9e9-…_WV.json` | `6390C065…` | Same |
| `DANA_MIR.json` | `869cd46b-…_MIR.json` | `4DE44A68…` | Same |
| `DANA_TIR-1.json` | `869cd46b-…_TIR-1.json` | `7F0B4FDD…` | Same |
| `DANA_TIR-2.json` | `869cd46b-…_TIR-2.json` | `D6D50529…` | Same |
| `DANA_WV.json` | `869cd46b-…_WV.json` | `3F486010…` | Same |
| `BIPARJOY_MIR.json` | `fc074478-…_MIR.json` | `4B3EE13C…` | Same |
| `BIPARJOY_TIR-1.json` | `fc074478-…_TIR-1.json` | `AE687996…` | Same |
| `BIPARJOY_TIR-2.json` | `fc074478-…_TIR-2.json` | `A2260503…` | Same |
| `BIPARJOY_WV.json` | `fc074478-…_WV.json` | `54043610…` | Same |
| `REMAL_MIR.json` | `e93002d6-…_MIR.json` | `FBA56304…` | Same |
| `REMAL_TIR-1.json` | `e93002d6-…_TIR-1.json` | `566F9BCC…` | Same |
| `REMAL_TIR-2.json` | `e93002d6-…_TIR-2.json` | `222ED6DE…` | Same |
| `REMAL_WV.json` | `e93002d6-…_WV.json` | `3BF0B144…` | Same |
| `BIPARJOY_forecast.json` | `2023156N10067_forecast.json` | `D0AA6DFA…` | Same |

**Total exact duplicate pairs: 35 file pairs (70 files); ~590 KB recoverable if aliases consolidated**

---

## 2. Near-Duplicate / Superseded Documents (Category 2)

These files share topic, naming convention, or structural overlap with a newer authoritative version. Content comparison was performed on first 50 lines and overall structure.

### 2.1 F-Series vs v3/P1 Supersession

The F-series (`F0_`, `F1_`, `F2_*`) represents the pre-v3 milestone lineage. The v3/P1.x series are the authoritative successor documents. The F-series are NOT bit-exact duplicates but cover overlapping scientific territory.

| File (F-series) | Superseded By (v3) | Reason | Risk | Action |
|---|---|---|---|---|
| `reports/F0_ACCEPTANCE.md` | `reports/v3/P0_REPOSITORY_REALITY_AUDIT.md` | F0 acceptance gate predates v3 rebaseline; P0 is the v3 audit | Low | Archive as Cat-3 historical |
| `reports/F0_1_HARDENING_ACCEPTANCE.md` | `reports/v3/P1_1_REGRESSION_ACCEPTANCE.md` | Hardening gate subsumed by P1.1 regression suite | Low | Archive Cat-3 |
| `reports/F1_ACCEPTANCE.md` | `reports/v3/P1_1_REGRESSION_ACCEPTANCE.md` | F1 milestone acceptance; v3 P1.1 is authoritative | Low | Archive Cat-3 |
| `reports/F1_1_ACCEPTANCE.md` | `reports/v3/P1_1_FINAL_MERGE_RELEASE.md` | F1.1 freeze gate; P1.1 final merge is v3 successor | Low | Archive Cat-3 |
| `reports/F2_1_BASELINE_AUDIT.md` | `reports/v3/P0_DATASET_PROVENANCE_AND_GAPS.md` | Baseline dataset audit; v3 P0 is the canonical provenance doc | Low | Archive Cat-3 |
| `reports/F2_1_ACCEPTANCE.md` | `reports/v3/P1_2A_SCIENTIFIC_REGRESSION_ACCEPTANCE.md` | F2.1 source acceptance; P1.2A is v3 successor | Low | Archive Cat-3 |
| `reports/F2_2_BASELINE_AUDIT.md` | `reports/v3/P1_2A_RADIOMETRIC_CALIBRATION_AUDIT.md` | Baseline audit for multichannel crops | Low | Archive Cat-3 |
| `reports/F2_2_ACCEPTANCE.md` | `reports/v3/P1_2B_SCIENTIFIC_REGRESSION_ACCEPTANCE.md` | F2.2 gate acceptance; P1.2B is v3 | Low | Archive Cat-3 |
| `reports/F2_3_BASELINE_AUDIT.md` | `reports/v3/P1_2C_BASELINE_DEFINITIONS.md` | F2.3 baseline; P1.2C definitions are authoritative | Low | Archive Cat-3 |
| `reports/F2_3_ACCEPTANCE.md` | `reports/v3/P1_2C_SCIENTIFIC_ACCEPTANCE.md` | F2.3 acceptance; P1.2C is authoritative | Low | Archive Cat-3 |
| `reports/F2_3R_ACCEPTANCE.md` (18 KB) | `reports/v3/P1_2D_OBSERVED_FORECAST_VERIFICATION.md` | F2.3R remediation acceptance is subsumed by P1.2D verification | Medium | Archive Cat-3 (large file, review before archiving) |
| `reports/F2_4_BASELINE.md` | `reports/v3/P1_3D_BASELINE_INTEGRITY.md` | F2.4 baseline; P1.3D baseline integrity is v3 successor | Low | Archive Cat-3 |
| `reports/F2_ACCEPTANCE.md` | `reports/v3/P1_1_REGRESSION_ACCEPTANCE.md` | High-level F2 gate | Low | Archive Cat-3 |

### 2.2 F-Series Baseline / Readiness Pairs (inter-series near-duplication)

| File A | File B | Similarity | Action |
|---|---|---|---|
| `reports/F2_DATA_READINESS.md` (4971 B) | `reports/F2_ACCEPTANCE.md` (4973 B) | Near-identical size, same F2 milestone — likely acceptance is a promotion of readiness doc | Merge content into one or archive older |
| `reports/F2_3_BASELINE_AUDIT.md` | `reports/F2_3R_BASELINE_AUDIT.md` | F2.3 → F2.3R remediation; R-version supersedes | Archive F2.3 version as Cat-3 |
| `reports/F2_4_GATE_C_BASELINE.md` | `reports/F2_4_GATE_C1R_BASELINE.md` | Gate C vs C1R (remediation) — R supersedes | Archive C-version as Cat-3 |
| `reports/F2_4_GATE_D1_BASELINE.md` | `reports/F2_4_GATE_D1_ACCEPTANCE.md` | Same Gate D1 milestone, baseline predates acceptance | Archive baseline as Cat-3 when D1 closed |

### 2.3 Duplicate Approval Manifests with Identical Content

| File | Superseded By | Reason | Risk | Action |
|---|---|---|---|---|
| `reports/F2_4_GATE_D1_APPROVAL_MANIFEST.json` | `reports/F2_4_GATE_D1_CORRECTED_APPROVAL_MANIFEST.json` | Same hash — "corrected" version never actually corrected | **HIGH** | Investigate correction; one is incorrect |
| `reports/F2_4_GATE_D1_CANDIDATE_SCORING.json` | `reports/F2_4_GATE_D1_CORRECTED_SCORING.json` | Same hash — identical | **HIGH** | Same as above |

### 2.4 Checkpoint Cloud Registry Versioning

| File | Superseded By | Reason | Risk | Action |
|---|---|---|---|---|
| `reports/v3/checkpoint_cloud_registry.json` | `reports/v3/checkpoint_cloud_registry_v2.json` | v2 is a newer version | Low | Archive v1 as Cat-3 |
| `reports/v3/checkpoint_cloud_registry_v2.json` | `reports/v3/checkpoint_cloud_registry_v3.json` | v3 is newest | Low | Archive v2 as Cat-3 |

---

## 3. Historical Scientific Evidence (Category 3)

These files are superseded by v3 P1.x reports but contain original experimental records, measurements, and gate decisions that form the scientific audit trail. They must be preserved.

| File | Milestone | Scientific Status | Preserve Reason |
|---|---|---|---|
| `reports/F0_ACCEPTANCE.md` | F0 (Pre-v3) | Superseded | Records original project acceptance gate; audit trail |
| `reports/F0_1_HARDENING_ACCEPTANCE.md` | F0.1 (Pre-v3) | Superseded | Hardening gate decision record |
| `reports/F1_ACCEPTANCE.md` | F1 (Pre-v3) | Superseded | First milestone acceptance — scientific history |
| `reports/F1_DATA_QUALITY.md` | F1 (Pre-v3) | Superseded | Original data quality audit; baseline for v3 |
| `reports/F1_1_ACCEPTANCE.md` | F1.1 (Pre-v3) | Superseded | F1.1 freeze gate decisions |
| `reports/F1_1_SCIENTIFIC_RECONCILIATION.md` | F1.1 (Pre-v3) | Superseded | Reconciliation of scientific evidence at F1.1 |
| `reports/F2_ACCEPTANCE.md` | F2 (Pre-v3) | Superseded | F2 milestone top-level acceptance |
| `reports/F2_DATA_READINESS.md` | F2 (Pre-v3) | Superseded | Pre-v3 data readiness assessment |
| `reports/F2_SOURCE_DISCOVERY.md` | F2 (Pre-v3) | Superseded | Source discovery record (MOSDAC/TCIR/IBTrACS) |
| `reports/F2_MOSDAC_CATALOG_AUDIT.md` | F2 (Pre-v3) | Superseded | First MOSDAC catalog audit; prior to v3 methodology |
| `reports/F2_TCIR_PROFILE.md` | F2 (Pre-v3) | Superseded | TCIR data profiling; provenance evidence |
| `reports/F2_IMAGE_ALIGNMENT_AUDIT.md` | F2 (Pre-v3) | Superseded | First image-label alignment audit |
| `reports/F2_1_BASELINE_AUDIT.md` | F2.1 (Pre-v3) | Superseded | Dataset baseline at F2.1; v3 rebaseline differs |
| `reports/F2_1_MOSDAC_SEARCH_RESULTS.md` | F2.1 (Pre-v3) | Superseded | MOSDAC search result record |
| `reports/F2_1_TCIR_PROVENANCE_AUDIT.md` | F2.1 (Pre-v3) | Superseded | TCIR provenance evidence |
| `reports/F2_1B_BASELINE.md` | F2.1B (Pre-v3) | Superseded | 1B dataset freeze baseline |
| `reports/F2_1B_GRANULE_RECONCILIATION.md` | F2.1B (Pre-v3) | Superseded | Granule-level reconciliation audit |
| `reports/F2_1B_REAL_HDF5_VALIDATION.md` | F2.1B (Pre-v3) | Superseded | First real HDF5 validation record |
| `reports/F2_1B_REAL_ALIGNMENT.md` | F2.1B (Pre-v3) | Superseded | Alignment verification with real INSAT data |
| `reports/F2_1B_AUTH_EXECUTION.md` | F2.1B (Pre-v3) | Superseded | MOSDAC auth execution log |
| `reports/F2_2_BASELINE_AUDIT.md` | F2.2 (Pre-v3) | Superseded | Multichannel baseline at F2.2 |
| `reports/F2_2_DATASET_PROFILE.md` | F2.2 (Pre-v3) | Superseded | Dataset profile; v3 updated |
| `reports/F2_2_ACQUISITION_PLAN.md` | F2.2 (Pre-v3) | Superseded | Acquisition planning record |
| `reports/F2_2_TCIR_ACQUISITION_PLAN.md` | F2.2 (Pre-v3) | Superseded | TCIR-specific acquisition |
| `reports/F2_2_GEOLOCATION_AND_SCAN_TIME.md` | F2.2 (Pre-v3) | Superseded | Scan time alignment evidence |
| `reports/F2_2_MULTICHANNEL_CROPS.md` | F2.2 (Pre-v3) | Superseded | Multichannel crop production record |
| `reports/F2_2_RADIOMETRIC_VALIDATION.md` | F2.2 (Pre-v3) | Superseded | Radiometric validation at F2.2 |
| `reports/F2_2_MODULE_A_READINESS.md` | F2.2 (Pre-v3) | Superseded | Module A readiness evidence |
| `reports/F2_3_DATASET_PROFILE.md` | F2.3 (Pre-v3) | Superseded | Dataset profile at F2.3 |
| `reports/F2_3_ACQUISITION_EXECUTION.md` | F2.3 (Pre-v3) | Superseded | Acquisition execution log |
| `reports/F2_3_IMAGE_LABEL_ALIGNMENT.md` | F2.3 (Pre-v3) | Superseded | Image-label alignment record |
| `reports/F2_3_MULTISENSOR_VALIDATION.md` | F2.3 (Pre-v3) | Superseded | Multisensor validation evidence |
| `reports/F2_3_RADIOMETRIC_QC.md` | F2.3 (Pre-v3) | Superseded | Radiometric QC record |
| `reports/F2_3_SELECTION_AUDIT.md` | F2.3 (Pre-v3) | Superseded | Storm selection audit |
| `reports/F2_3_TCIR_REAL_DATA_DECISION.md` | F2.3 (Pre-v3) | Superseded | TCIR real data go/no-go decision |
| `reports/F2_3_EXPANSION_SCENARIOS.md` | F2.3 (Pre-v3) | Superseded | Expansion scenario planning |
| `reports/F2_3R_MOSDAC_CATALOG_AUDIT.md` | F2.3R (Pre-v3) | Superseded | Remediation-round MOSDAC audit |
| `reports/F2_3R_TCIR_SOURCE_RECONCILIATION.md` | F2.3R (Pre-v3) | Superseded | TCIR source reconciliation (R-round) |
| `reports/F2_3R_DATABASE_RECONCILIATION.md` | F2.3R (Pre-v3) | Superseded | Database reconciliation at F2.3R |
| `reports/F2_3R_GRANULE_RECONCILIATION.md` | F2.3R (Pre-v3) | Superseded | Granule reconciliation at F2.3R |
| `reports/F2_3R_IMAGE_LABEL_RECONCILIATION.md` | F2.3R (Pre-v3) | Superseded | Image-label reconciliation |
| `reports/F2_3R_RADIOMETRIC_AND_MULTISENSOR_QC.md` | F2.3R (Pre-v3) | Superseded | Multisensor QC (R-round) |
| `reports/F2_3R_F2_4_READINESS.md` | F2.3R (Pre-v3) | Superseded | Readiness gate for F2.4 |
| `reports/F2_4_BASELINE.md` | F2.4 (Pre-v3) | Superseded | F2.4 baseline definition |
| `reports/F2_4_DOWNLOAD_RELIABILITY.md` | F2.4 (Pre-v3) | Superseded | Download reliability study |
| `reports/F2_4_RANGE_CAPABILITY_AUDIT.md` | F2.4 (Pre-v3) | Superseded | Range capability audit |
| `reports/F2_4_SCIENTIFIC_INTEGRITY_GATE.md` | F2.4 (Pre-v3) | Superseded | Integrity gate decision |
| `reports/F2_4_GATE_B_RECOVERY_ACCEPTANCE.md` | F2.4 Gate B | Historical | Recovery gate decision (pre-v3 remediation) |
| `reports/F2_4_GATE_C_BASELINE.md` | F2.4 Gate C | Historical | Gate C baseline snapshot |
| `reports/F2_4_GATE_C_ACCEPTANCE.md` | F2.4 Gate C | Historical | Gate C acceptance decision |
| `reports/F2_4_GATE_C_*` (8 files) | F2.4 Gate C | Historical | Full Gate C evidence set |
| `reports/F2_4_GATE_C1R_*` (5 files) | F2.4 Gate C1R | Historical | Gate C1R (remediation) evidence set |
| `reports/F2_4_GATE_D_*` (3 files) | F2.4 Gate D | Historical | Gate D selection and preflight evidence |
| `reports/F2_4_GATE_D1_*` (11 files) | F2.4 Gate D1 | Historical | Gate D1 full evidence set (some with identical hashes — see Cat 1) |
| `reports/F2_3R_ACCEPTANCE.md` (18 KB) | F2.3R | Historical | Large remediation acceptance document |
| `reports/F1_1_BEFORE_AFTER_AUDIT.json` | F1.1 | Historical | JSON evidence of F1.1 before/after state |
| `reports/F1_DATA_QUALITY.json` | F1 | Historical | JSON data quality record |
| `reports/ml/V2_2_1_FINAL_SCIENTIFIC_ACCEPTANCE.md` | V2.2 ML | Historical | Final ML milestone acceptance pre-v3 |
| `reports/ml/V2_2_2_FINAL_JUDGE_EVIDENCE.md` | V2.2 ML | Historical | Judge evidence at V2.2 |
| `reports/ml/HACKATHON_ML_DATA_INVENTORY.md` | V2.2 ML | Historical | ML data inventory for hackathon |
| `reports/ml/FINAL_MODEL_EVIDENCE_RECONCILIATION.md` | V2.2 ML | Historical | Pre-v3 model evidence reconciliation |
| `reports/ml/checkpoint_cloud_registry.json` | V2.2 ML | Historical | Cloud registry at V2.2; v3 has v1/v2/v3 registries |

---

## 4. Disposable Generated Artifacts (Category 4)

These files are auto-generated, temp artifacts, or unreferenced outputs that are safe to remove after approval.

| File | Type | Safe to Remove? | Approval Needed |
|---|---|---|---|
| `reports/v3/test_logs_integration.txt` | Auto-generated test log (untracked) | Yes | Maintainer approval |
| `reports/v3/test_logs_unit.txt` | Auto-generated test log (untracked) | Yes | Maintainer approval |
| `.pytest_cache/README.md` | pytest cache auto-generated readme | Yes | No approval needed (`.pytest_cache` should be gitignored) |
| `reports/v3/scientific_asset_inventory.json` (1.9 MB) | Auto-generated inventory (see below) | Conditional | Review if superseded by P1.3I inventory |
| `reports/v3/test_nodes_inventory.json` (20 KB) | Auto-generated test node inventory | Conditional | Review if still referenced in CI |

> [!NOTE]
> `reports/v3/scientific_asset_inventory.json` at 1.9 MB is the single largest tracked file among docs. It is likely auto-generated by a script. If the P1.3I inventory replaces it, it can be removed. Otherwise keep.

---

## 5. Untracked Files

The following files are present on disk but not tracked by Git (`git status --porcelain ?? entries`):

| File | Category | Classification | Action |
|---|---|---|---|
| `data/manifests/p13d_review_closure_manifest.json` | Data manifest | Category 4 (disposable if P1.3D is closed) | Add to `.gitignore` or `git add` |
| `reports/v3/test_logs_integration.txt` | Auto-generated test log | Category 4 (disposable) | Add to `.gitignore`; delete |
| `reports/v3/test_logs_unit.txt` | Auto-generated test log | Category 4 (disposable) | Add to `.gitignore`; delete |

> [!IMPORTANT]
> `test_logs_integration.txt` and `test_logs_unit.txt` should be added to `.gitignore` under `reports/v3/test_logs*.txt` to prevent accidental commits. `p13d_review_closure_manifest.json` should be intentionally committed if the P1.3D review is finalized.

---

## 6. F-Series vs V3 Report Analysis

### 6.1 Are F-Series Reports Fully Superseded?

**Short answer: Yes, scientifically — but they remain valuable as historical audit trail.**

| F-Series Group | v3 Successor(s) | Coverage Status | Notes |
|---|---|---|---|
| `F0_*` (2 files) | `v3/P0_REPOSITORY_REALITY_AUDIT.md`, `v3/P0_DATASET_PROVENANCE_AND_GAPS.md` | Fully superseded | v3 P0 docs rebaseline everything |
| `F1_*`, `F1_1_*` (5 files) | `v3/P1_1_*` series | Fully superseded | P1.1 is the v3 equivalent of F1 |
| `F2_1_*`, `F2_1B_*` (8 files) | `v3/P1_2A_*`, `v3/P1_2B_*` | Fully superseded | v3 P1.2A/B replace F2.1/F2.1B |
| `F2_2_*` (8 files) | `v3/P1_2A_*`, `v3/P1_2B_*` | Fully superseded | v3 P1.2A/B replace F2.2 multichannel work |
| `F2_3_*` (8 files) | `v3/P1_2C_*`, `v3/P1_2D_*` | Fully superseded | v3 P1.2C/D replace F2.3 acquisition and evaluation |
| `F2_3R_*` (7 files) | `v3/P1_2D_*`, `v3/P1_2E_*` | Fully superseded | v3 P1.2D/E replace remediation round |
| `F2_4_*` (22 files) | `v3/P1_3*` series | Partially superseded | F2.4 Gate D1 is the most recent pre-v3 work; v3 P1.3A–D extends it |
| `F2_ACCEPTANCE.md`, `F2_DATA_READINESS.md` | `v3/P1_1_REGRESSION_ACCEPTANCE.md` | Fully superseded | Top-level F2 gates |

### 6.2 Key Findings

1. **F-series are the pre-v3 scientific record** — they should be archived in a `reports/archive/F-series/` folder or tagged in Git rather than deleted. They are referenced by the broader scientific narrative.

2. **v3 P1.x series is the authoritative current state** — 164 markdown files totaling 865 KB, covering P0 through P1.3D milestones.

3. **The `reports/` root-level F-series files** (77 MD files, 424 KB total) are all historical — none are actively updated.

4. **No F-series file has an exact SHA-256 match to any v3 file** — meaning they were evolved, not copied. This confirms they are distinct historical records, not pure duplicates.

5. **`reports/F2_3R_ACCEPTANCE.md` (18 KB)** is the largest F-series file and the most substantive historical gate record. It should be explicitly preserved.

### 6.3 `reports/` Root vs `reports/v3/` Overlap Topics

| Topic | reports/ root files | reports/v3/ files | Verdict |
|---|---|---|---|
| Baseline definitions | `F2_1_BASELINE_AUDIT.md`, `F2_2_BASELINE_AUDIT.md` | `P1_2C_BASELINE_DEFINITIONS.md`, `P1_3D_BASELINE_INTEGRITY.md` | v3 is authoritative |
| Acceptance gates | 15× `F*_ACCEPTANCE.md` | 20× `P1_*_ACCEPTANCE.md` | Different milestones; v3 is current |
| MOSDAC catalog | `F2_MOSDAC_CATALOG_AUDIT.md`, `F2_3R_MOSDAC_CATALOG_AUDIT.md` | `P1_3A_MOSDAC_CATALOG_FEASIBILITY.md` | v3 P1.3A is current |
| Radiometric QC | `F2_3_RADIOMETRIC_QC.md`, `F2_3R_RADIOMETRIC_AND_MULTISENSOR_QC.md` | `P1_3C_RADIOMETRIC_AND_SPATIAL_DIAGNOSTICS.md` | v3 P1.3C is authoritative |
| Data readiness | `F2_DATA_READINESS.md` | `P1_EXECUTION_READINESS.md` | v3 is current |

---

## 7. Summary

| Metric | Count | Storage |
|---|---|---|
| **Total MD + JSON files analyzed** | 466 | 8.56 MB total |
| **F-series MD files (reports/ root)** | 77 | 424 KB |
| **v3 MD files (reports/v3/)** | 164 | 865 KB |
| **Hackathon MD files** | 20 | 178 KB |
| **Submission MD files** | 11 | 92 KB |
| **Exact duplicate file pairs (Cat 1)** | 35 pairs (70 files) | ~590 KB recoverable |
| — of which: hackathon↔submission mirrors | 9 pairs | ~88 KB |
| — of which: docs↔submission evidence | 3 pairs | ~6.5 KB |
| — of which: demo_cache UUID↔storm-name | 17 pairs | ~32 KB |
| — of which: niobmap code asset | 1 pair | ~249 KB (intentional, keep) |
| — of which: test fixture↔demo cache | 1 pair | ~80 KB (intentional, keep) |
| — of which: F-series "corrected" = original | 2 pairs | **HIGH RISK — investigate** |
| **Near-duplicate / superseded (Cat 2)** | ~18 file pairs | ~120 KB |
| **Historical preserved (Cat 3)** | 60 F-series + 3 ML files = 63 | 505 KB |
| **Disposable artifacts (Cat 4)** | 5 files | ~1.96 MB |
| **Untracked temp files** | 3 files | ~24 KB |
| **Estimated recoverable storage (safe deletions with approval)** | ~350 KB | (excluding intentional code/fixture duplication) |
| **High-risk items requiring investigation** | 2 | F2_4_GATE_D1 "corrected" = original JSON pairs |

### Priority Actions

1. 🔴 **IMMEDIATE**: Investigate `F2_4_GATE_D1_APPROVAL_MANIFEST.json` vs `CORRECTED` variant — identical hashes suggest the correction was never applied.
2. 🔴 **IMMEDIATE**: Investigate `F2_4_GATE_D1_CANDIDATE_SCORING.json` vs `CORRECTED_SCORING.json` — same issue.
3. 🟡 **SOON**: Add `reports/v3/test_logs*.txt` to `.gitignore`; delete the 2 untracked log files.
4. 🟡 **SOON**: Decide on `data/manifests/p13d_review_closure_manifest.json` — commit or discard.
5. 🟢 **BACKLOG**: Consolidate `hackathon/` ↔ `submission/` mirrors — keep one canonical location.
6. 🟢 **BACKLOG**: Archive F-series to `reports/archive/F-series/` to preserve audit trail while reducing clutter.
7. 🟢 **BACKLOG**: Evaluate `reports/v3/scientific_asset_inventory.json` (1.9 MB) for replacement by P1.3I deliverables.
8. 🟢 **BACKLOG**: Document demo_cache UUID ↔ storm-name alias map to formalize the design intent.
