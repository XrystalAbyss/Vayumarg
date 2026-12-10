# VAYUMARG 4.0 — Documentation Index

Navigate directly by evaluator role without digging through historical sprint artifacts:

---

## A. For Academic Evaluators (Significance, Evidence & Results)
- **[Evaluator Guide](../EVALUATOR_GUIDE.md) & [Project Technical Facts](../final_submission/F1/PROJECT_TECHNICAL_FACTS.md):** Quick evaluator walkthrough, scope, implemented vs. deferred capabilities, and scientific invariants.
- **[Verified Frozen Results Table](../final_submission/F1/VERIFIED_RESULTS_TABLE.md):** Cohort-separated metrics for M5B (`ExpC`, `ExpB`, zero-shot `M3_A3`), NASA/TCIR, Module B track (`B0–B3`), IMD 3-min wind (`M3_LightGBM_v2`, `M3_CompactGRU_v2`), and `V4.2B` 1-min wind.
- **[Scientific Limitations](../SCIENTIFIC_LIMITATIONS.md):** Full technical constraints and non-operational disclaimer.
- **[M5B Final Evaluation Report](../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md):** Frozen five-storm unseen INSAT-3DR L1C evaluation and why operational promotion was rejected.

---

## B. For Technical Reviewers (Architecture, Setup, CI & Security)
- **[System Architecture Summary](../final_submission/F1/SYSTEM_ARCHITECTURE.md) & [System Architecture](architecture/SYSTEM_ARCHITECTURE.md):** FastAPI (`10` routers), React 19 / Vite 8 / CesiumJS SPA, PostgreSQL 16 + PostGIS (`127.0.0.1:5433`), and `DataResolver`.
- **[Setup & Environment Guide](../SETUP.md):** Access Levels A/B/C, `uv` locked & CPU `pip` install modes, frontend build, Docker PostGIS, and Windows launcher parameters.
- **[Reproducibility Guide](../REPRODUCIBILITY.md) & [Public CI Workflow](../.github/workflows/ci.yml):** Isolated `153`-test public unit/contract suite, `23`-test synthetic PostGIS suite, and offline M5B metric reproduction.
- **[Final Test & Reproducibility Evidence](../final_submission/F1/FINAL_TEST_AND_REPRODUCIBILITY.md):** Complete local `E3E-R` run (`752` collected, `731` passed, `21` skipped, `0` failed) and recovery bundle details.
- **[Security Policy](../SECURITY.md) & [Contributing Guide](../CONTRIBUTING.md):** Loopback boundaries, unresolved credential rotation disclosure, and PR verification rules.

---

## C. For Researchers (Datasets, Models, Provenance & Citations)
- **[Data Availability & Hugging Face Repositories](../DATA_AVAILABILITY.md):** `C:` -> `D:\VAYUMARG_ARCHIVE\` -> Hugging Face (`Vayumarg-Evaluation-Dataset` public & `Vayumarg-Research-Archive` temporarily public at revision `d53be691...`) and restricted MOSDAC boundaries.
- **[Third-Party Data Notices](../THIRD_PARTY_NOTICES.md):** Upstream licenses and redistribution restrictions for MOSDAC, TCIR, NASA IMPACT, IBTrACS, IMD, and checkpoints.
- **[Dataset & Splits Evidence Table](../final_submission/F1/DATASET_AND_SPLITS_TABLE.md):** Exact non-summed inventories across NASA, TCIR, INSAT D0, M4A, M4B, M5A/M5B, `DATASET_B_IMD`, Track, and `V4.2B` cohorts.
- **[Model Architecture Summary](../final_submission/F1/MODEL_ARCHITECTURE_SUMMARY.md) & [Production Registry](models/MODEL_REGISTRY.md):** Architectures, recorded hyperparameters, loss functions, and SHA-256 digests across all `49` checkpoints.
- **[Scientific Contracts](SCIENTIFIC_CONTRACTS.md):** `1-min` vs `3-min` wind convention lock, `0.88` prohibition, Suite B vs Suite A causality, and `+6h/+12h/+24h` horizon cap.
- **[References & Evidence Map](../final_submission/F1/REFERENCES_AND_EVIDENCE_MAP.md) & [CITATION.cff](../CITATION.cff):** Claim-to-source provenance register and citation metadata.
