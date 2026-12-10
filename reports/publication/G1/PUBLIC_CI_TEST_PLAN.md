# VAYUMARG 4.0 — Public CI Test Plan (Gate 6)

**Workflow File:** [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml)  
**Permissions:** `contents: read` (least-privilege read-only)  
**Triggers:** `push` (`main`, `release/**`), `pull_request` (`main`)

---

## 1. Separated Public CI Jobs

| Job ID | Purpose | Dependencies / Fixtures | Verified Count (Clean Snapshot / Local PostGIS) | Skipped / Deselected & Why |
|---|---|---|---|---|
| `public-unit-tests` | Isolated unit suites (`test_config`, `test_contracts`, `test_export_contracts`, `test_hashing`, `test_ibtracs_parser`, `test_imd_categories`, `test_module_b_forecast`, `test_mosdac_*`, `test_multichannel_crop_engine`, `test_quality_validation`, `test_reconciliation`, `test_satellite_alignment`, `test_storm_ordering`) | Python `3.12`, CPU `torch`, `.[dev,test]`; zero DB, zero checkpoints, zero `D:`/HF | `109` (`17` suites, `0` failed) | Excludes tests requiring local IBTrACS CSV, checkpoints, or INSAT crops |
| `scientific-contracts` | Causal & contract checks (`test_p13d_scientific_correction`, `test_p13f_forecast_causality`, `test_v4_scientific_leakage`, `test_wind_conversion_regression`, `test_storage_resolver_and_migration`), `openapi_semantic_diff.py`, `verify_scientific_numerical_parity.py`, frozen M5B/Track JSON assertions | Legal fixture `tests/fixtures/biparjoy_track_fixture.json` & tracked manifests | `32` tests (`11+6+2+1+12`) + `E1`/`E2` + JSON checks (`0` failed) | Deselects `test_checkpoints_unmutated`, `test_primary_database_untouched`, neural GRU/Hybrid/CNN-API checkpoint tests, `test_offline_demo_assets_resolve_locally`; parity Layers `E3`/`E4` report `SKIPPED (NOT_EXECUTED_PRIVATE_DATA)` |
| `frontend-build-lint` | `npm ci`, `npx oxlint src`, `npm run build` (`tsc -b && vite build`) | Node `20`, `frontend/package-lock.json` | `0` lint errors (`27` warnings), `3682` Vite modules built in `4.14s` | Runs on `src/` so vendored `public/cesium/` minified chunks are not linted |
| `postgis-synthetic-integration` | Ephemeral `postgis/postgis:16-3.4` (`127.0.0.1:5433`), `alembic upgrade head`, `test_database_integrity`, `test_database_safety`, `test_satellite_database`, `test_satellite_provenance`, `test_snapshot_and_quality`, `test_storm_identity_and_revisions`, `test_multichannel_export_contract` | Synthetic fixtures only; container password scoped strictly to ephemeral CI job | `23` passed in `12.24s` against healthy Docker PostGIS | `test_forecast_engine_db.py` & `test_ibtracs_ingestion.py` stay local Level C (require pre-populated 1,860-storm DB) |
| `docs-and-publication-hygiene` | `docs_index.py verify`, `test_docs_index.py` (`12` tests), `git diff --check`, tracked extension & token scan | Python + `pytest` only | `12` passed (`docs_index.py`: `0` broken links in active docs; `0` disallowed tracked assets/tokens) | Replaces noisy `secret_scan.py` exit on negative-test password fixtures |

---

## 2. Distinction Between Public CI & Full Local Verification
- **Public GitHub Actions CI (Level B):** Exercises **`153` isolated unit/contract/docs tests + `23` synthetic PostGIS integration tests + OpenAPI/E1/E2 parity + frontend lint/build**, requiring **zero** restricted datasets, **zero** `D:\VAYUMARG_ARCHIVE\` access, and **zero** private Hugging Face credentials.
- **Independent Local Acceptance (`E3E-R` at `v4.0.0-research-demo-rc1`, Level C):** **`752` collected, `731` passed, `0` failed, `21` skipped** ([FINAL_FULL_REGRESSION.json](../../evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json)) with `vayumarg-postgis`, `49` checkpoints, `18` demo crops, and `D:\VAYUMARG_ARCHIVE\`. **All 731 local tests will NOT run on a fresh public clone.**
