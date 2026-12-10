# VAYUMARG 4.0 — References & Evidence Map

**Status:** `F1_EVIDENCE_PACKAGE_READY`  
**Frozen Tag / Commit:** `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967`)

---

## 1. Authoritative Evidence Map

| Topic / Section | Canonical Source File / Report |
|---|---|
| **Golden Rules, Conventions & Decoupling** | [AGENTS.md](../../AGENTS.md), [SCIENTIFIC_CONTRACTS.md](../../docs/SCIENTIFIC_CONTRACTS.md), [CURRENT_STATE.md](../../docs/CURRENT_STATE.md) |
| **TCIR, INSAT D0 & IMD Sequence Corpora** | [TRAINING_CORPUS_SUMMARY.json](../../reports/evaluation_sprint/D0/TRAINING_CORPUS_SUMMARY.json), [DATASET_SPLITS.json](../../reports/evaluation_sprint/D0/DATASET_SPLITS.json), [INSAT_DATA_READINESS.json](../../reports/evaluation_sprint/D0/INSAT_DATA_READINESS.json), [IMD_WIND_DATASET_SUMMARY.json](../../reports/scientific/v4_3b/IMD_WIND_DATASET_SUMMARY.json) |
| **M4A Acquisition & Splits** | [M4A_FINAL_REPORT.md](../../reports/evaluation_sprint/M4A/M4A_FINAL_REPORT.md), [NEW_CORPUS_READINESS.json](../../reports/evaluation_sprint/M4A/NEW_CORPUS_READINESS.json) |
| **M4B Adaptation & Hyperparameters** | [M4B_FINAL_REPORT.md](../../reports/evaluation_sprint/M4B/M4B_FINAL_REPORT.md), [SELECTED_CANDIDATES.json](../../reports/evaluation_sprint/M4B/SELECTED_CANDIDATES.json), [MODEL_COMPARISON.json](../../reports/evaluation_sprint/M4B/MODEL_COMPARISON.json), [HPO_TRIALS.csv](../../reports/evaluation_sprint/M4B/HPO_TRIALS.csv) |
| **M5A Label Qualification & M5B Frozen Evaluation** | [M5A_FINAL_REPORT.md](../../reports/evaluation_sprint/M5A/M5A_FINAL_REPORT.md), [NEW_SATELLITE_CORPUS.json](../../reports/evaluation_sprint/M5A/NEW_SATELLITE_CORPUS.json), [M5B_FINAL_REPORT.md](../../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md), [M5B_ENSEMBLE_RESULTS.json](../../reports/evaluation_sprint/M5B/M5B_ENSEMBLE_RESULTS.json), [M5B_INTENSITY_ANALYSIS.json](../../reports/evaluation_sprint/M5B/M5B_INTENSITY_ANALYSIS.json) |
| **M3 Baselines & Model Cards** | [MODEL_A_RESULTS.json](../../reports/evaluation_sprint/M3/MODEL_A_RESULTS.json), [MODEL_B_RESULTS.json](../../reports/evaluation_sprint/M3/MODEL_B_RESULTS.json), [MODEL_CARDS.md](../../reports/evaluation_sprint/M3/MODEL_CARDS.md) |
| **Module B Track & Homogeneous Wind (`V4.2B`)** | [MODULE_B_BASELINE_RESULTS.json](../../reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json), [WIND_DATASET_READINESS.json](../../reports/scientific/v4_2b/WIND_DATASET_READINESS.json), [WIND_BASELINE_COMPARISON.json](../../reports/scientific/v4_2b/WIND_BASELINE_COMPARISON.json), [WIND_CANDIDATE_TRAINING.json](../../reports/scientific/v4_2b/WIND_CANDIDATE_TRAINING.json) |
| **Production Model Registry & Checksums** | [MODEL_REGISTRY.json](../../reports/consolidation/U2/MODEL_REGISTRY.json), [MODEL_INFERENCE_CONTRACTS.json](../../reports/evaluation_sprint/E2/MODEL_INFERENCE_CONTRACTS.json) |
| **API, Frontend & DataResolver** | [server.py](../../src/vayumarg/api/server.py), [routes_ml.py](../../src/vayumarg/api/routes_ml.py), [routes_dataset.py](../../src/vayumarg/api/routes_dataset.py), [routes_satellite.py](../../src/vayumarg/api/routes_satellite.py), [resolver.py](../../src/vayumarg/data/resolver.py), [DATA_MODULE_AUDIT.md](../../reports/evaluation_sprint/E3E_DATA/DATA_MODULE_AUDIT.md) |
| **Final E3E-R Freeze, PostGIS & Regression** | [POSTGRESQL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/POSTGRESQL_ACCEPTANCE.json), [FINAL_FULL_REGRESSION.json](../../reports/evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json), [FINAL_BROWSER_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/FINAL_BROWSER_ACCEPTANCE.json), [DATA_MODULE_FINAL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/DATA_MODULE_FINAL_ACCEPTANCE.json), [STORAGE_FINAL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/STORAGE_FINAL_ACCEPTANCE.json), [MODEL_AND_EVIDENCE_INTEGRITY.json](../../reports/evaluation_sprint/E3E_FINAL/MODEL_AND_EVIDENCE_INTEGRITY.json), [RELEASE_CANDIDATE_MANIFEST.json](../../reports/evaluation_sprint/E3E_FINAL/RELEASE_CANDIDATE_MANIFEST.json), [RECOVERY_BUNDLE_VERIFICATION.json](../../reports/evaluation_sprint/E3E_FINAL/RECOVERY_BUNDLE_VERIFICATION.json), [E3E_FINAL_HANDOFF.md](../../reports/evaluation_sprint/E3E_FINAL/E3E_FINAL_HANDOFF.md) |

---

## 2. Unsupported Claims / Items Explicitly Marked as Missing or Unverified

- **Operational Real-Time Performance & NWP Integration:** Explicitly unverified / not implemented.
- **Human Acceptance:** Explicitly `HUMAN_ACCEPTANCE_DEFERRED`.
