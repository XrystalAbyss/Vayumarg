# VAYUMARG 4.0 — Reproducibility Guide

---

## 1. Baseline & Candidate Lineage

- **Scientific Baseline Source Tag / Commit (Local Research Freeze):** `v4.0.0-research-demo-rc1` at `b843ed0c934433ab7e1f7d92715dec6d06d5c967` (`research/v4-scientific-baselines`, unpublished locally).
- **Public GitHub Evaluation Release / Tag:** `v4.0.0-eval.1` on sanitized `main` (documentation, dependency hygiene, CI portability, secret/imagery sanitization, and canonical MIT licensing separation without altering frozen model weights or metrics).
- **Python Package Distribution Version (`pyproject.toml`):** `0.1.0` (setuptools/hatchling package version retained intentionally so editable installs and existing verification scripts remain backward-compatible; does not imply a different scientific release).
- **Local Full-Suite Acceptance (`E3E-R`, with `vayumarg-postgis` `127.0.0.1:5433` + `D:\VAYUMARG_ARCHIVE\`):** `752` collected, `731` passed, `0` failed, `21` skipped in `293.38s` ([FINAL_FULL_REGRESSION.json](../reports/evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json)).

---

## 2. Reproducing Level B Checks on a Public Clone (No Private Data Required)

```bash
# 1. Public unit & scientific invariant suites
pytest -q -p no:cov tests/unit/test_config.py \
  tests/unit/test_contracts.py \
  tests/unit/test_docs_index.py \
  tests/unit/test_export_contracts.py \
  tests/unit/test_hashing.py \
  tests/unit/test_ibtracs_parser.py \
  tests/unit/test_imd_categories.py \
  tests/unit/test_module_b_forecast.py \
  tests/unit/test_mosdac_date_utils.py \
  tests/unit/test_mosdac_recovery.py \
  tests/unit/test_mosdac_security.py \
  tests/unit/test_mosdac_specs.py \
  tests/unit/test_multichannel_crop_engine.py \
  tests/unit/test_quality_validation.py \
  tests/unit/test_reconciliation.py \
  tests/unit/test_satellite_alignment.py \
  tests/unit/test_storm_ordering.py \
  tests/unit/test_v4_scientific_leakage.py
pytest -q -p no:cov tests/unit/test_p13d_scientific_correction.py -k "not test_checkpoints_unmutated and not test_primary_database_untouched"
pytest -q -p no:cov tests/unit/test_p13f_forecast_causality.py -k "not test_adapter_b2_learned_gru and not test_adapter_hybrid_residual and not test_adapter_unsupported_horizon_rejection"
pytest -q -p no:cov tests/unit/test_wind_conversion_regression.py -k "test_cnn_transform_resolution_is_128"
pytest -q -p no:cov tests/unit/test_storage_resolver_and_migration.py -k "not test_offline_demo_assets_resolve_locally"

# 2. Public math (Layer E1) & architecture shape smoke (Layer E2)
python scripts/backup/verify_scientific_numerical_parity.py

# 3. Documentation & hygiene checks
python scripts/maintenance/docs_index.py verify

# 4. Frontend lint & production build
cd frontend && npm ci && npx oxlint src && npm run build
```

---

## 3. Reproducing Frozen M5B Metrics Without Retraining

Frozen M5B metrics (`Zero-shot: 20.7280 kt`, `ExpB: 18.1254 kt`, `ExpC: 16.1828 kt`, `ExpC >=64 kt: 23.2822 kt`) are independently reproducible from stored sample predictions (`M5B_PER_SAMPLE_PREDICTIONS.csv`) via:

```bash
python reports/evaluation_sprint/M5B/REPRODUCE_M5B_METRICS.py
```

See [EVALUATOR_GUIDE.md](START_HERE.md), [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md), [final_submission/F1/FINAL_TEST_AND_REPRODUCIBILITY.md](../final_submission/F1/FINAL_TEST_AND_REPRODUCIBILITY.md), and [final_submission/F1/VERIFIED_RESULTS_TABLE.md](../final_submission/F1/VERIFIED_RESULTS_TABLE.md) for complete frozen tables and checkpoint SHA-256 hashes.
