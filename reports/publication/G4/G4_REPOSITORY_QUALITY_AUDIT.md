# VAYUMARG 4.0 — G4 Repository Quality Audit

- **Base `main` SHA:** `b1c1425d63ac61af941ed612647be533aa3bff2a`
- **Audit Branch:** `polish/v4-github-g4`
- **Scope:** Documentation consistency, GitHub identity/metadata, canonical `MIT` license separation, README visual polish, evaluator onboarding, root hygiene, and lightweight governance controls (zero retraining, zero dataset downloads/uploads, zero frozen-science edits).

---

## 1. Repository & Root Hygiene (`Section 6`)

- **Archived Stale Root Reports:** Moved `6` historical `P1_3H_*.md` root sprint reports (`P1_3H_FINAL_RELEASE_READINESS.md`, `P1_3H_HISTORICAL_REPLAY_SPEC.md`, `P1_3H_INITIAL_PRODUCT_AUDIT.md`, `P1_3H_INTEGRATION_AND_API_VALIDATION.md`, `P1_3H_VISUAL_ACCEPTANCE.md`, `P1_3H_WINDOWS_LAUNCH_AND_DEMO.md`) into [reports/v3/](../../v3/) via `git mv`, preserving full Git history alongside sibling `P1_3H_*` reports while decluttering root.
- **Portable CPU Requirements Fix:** Fixed stale worktree path `-e file:///C:/Users/astra/Desktop/Project/Vayumarg_U2_Integration` on line 61 of [requirements-cpu.txt](../../../requirements-cpu.txt) to `-e .`.
- **Setup Path Sanitization:** Replaced personal Windows user path in [WINDOWS_SETUP.md](../../../docs/engineering/WINDOWS_SETUP.md) line 22 (`cd C:\Users\astra\Desktop\Project\Vayumarg` -> `cd C:\path\to\Vayumarg`).
- **Dependency Consistency:** AST import scan of `src/vayumarg/**/*.py` confirmed all core runtime third-party imports (`alembic`, `fastapi`, `geoalchemy2`, `h5py`, `huggingface_hub`, `numpy`, `pandas`, `pillow`, `psycopg`, `pydantic`, `pydantic_settings`, `requests`, `rich`, `shapely`, `sqlalchemy`, `torch`, `torchvision`, `typer`, `uvicorn`) are declared in [pyproject.toml](../../../pyproject.toml) (plus `lightgbm` and `scikit-learn` under `[project.optional-dependencies] wind`).
- **Frontend & Python Static Lint Record:**
  - `cd frontend && npx oxlint src`: **`27` warnings and `0` errors** (`191ms`, `21` files, `116` rules; existing React compiler/effect hints such as `react(set-state-in-effect)`, `react(only-export-components)`, `react(static-components)` left untouched to preserve frozen runtime stability).
  - `.venv\Scripts\ruff.exe check src tests --quiet`: reports legacy import-order (`I001`) and unused-import (`F401`) lint notices across historical code; left unchanged per G4 zero-churn constraint.

---

## 2. Canonical License & Version Identity (`Section 3`)

- **Canonical Unmodified `LICENSE`:** Stripped custom non-MIT appendix text from [LICENSE](../../../LICENSE) so GitHub Licensee detects standard **`MIT`** (`spdx_id: MIT`), and relocated all third-party dataset, MOSDAC, TCIR, NASA IMPACT, IBTrACS, IMD, and checkpoint exclusions into [THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md).
- **Version Identity Reconciliation:**
  - Python package distribution version (`pyproject.toml`): `0.1.0` (kept backward-compatible for editable installs).
  - Frozen local scientific release baseline: annotated local tag `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967`, unpublished locally).
  - Public sanitized GitHub evaluation release tag: `v4.0.0-eval.1` created cleanly on sanitized `main` after PR checks pass (documented in [CITATION.cff](../../../CITATION.cff), [REPRODUCIBILITY.md](../../../REPRODUCIBILITY.md), and [README.md](../../../README.md)).

---

## 3. Recommended Lightweight `main` Branch Ruleset (`Section 7`)

Currently `main` has **no** active branch protection (`HTTP 404`) or repository rulesets (`[]`). Recommended lightweight GitHub Ruleset on `refs/heads/main` (without blocking the sole repository owner via `bypass_actors` or Admin bypass):

- **Require a pull request before merging** (`required_approving_review_count: 0` or `1` with maintainer Admin/Role bypass enabled so solo reviewed merges remain unblocked).
- **Require status checks to pass** (`strict_required_status_checks_policy: true`):
  1. `Public Isolated Unit Tests`
  2. `Scientific Contracts, Causality & Frozen Evidence`
  3. `Frontend Lint & Vite Production Build`
  4. `PostGIS Synthetic Integration Tests`
  5. `Documentation Links & Security Hygiene Checks`
- **Block force pushes & branch deletion** on `main` (`non_fast_forward`, `deletion`).

---

## 4. Security & Data-Governance Standing Disclosure

- **Historical Credential Risk Remains Open:** Per maintainer policy, rotation of the historical local PostgreSQL development credential remains **deferred** and is **not** marked remediated ([SECURITY.md](../../../SECURITY.md)). `vayumarg-postgis` stays loopback-bound (`127.0.0.1:5433`), and zero historical V4 sensitive commits or secret literals appear on `main`.
- **Third-Party Data Rights Unchanged:** Temporary public visibility of `XrystalAbyss/Vayumarg-Research-Archive` for academic evaluation does **not** grant redistribution rights over NTU TCIR HDF5 archives, MOSDAC-derived INSAT `.h5`/`.npy` files, or model checkpoints. Raw MOSDAC (`350` files, `26.909 GB`) stays strictly external `D:\VAYUMARG_ARCHIVE\mosdac_raw\`.
