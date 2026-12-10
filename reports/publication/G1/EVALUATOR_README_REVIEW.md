# VAYUMARG 4.0 — Evaluator Documentation & README Review (Gates 3 & 7)

---

## 1. Documentation Changes Completed

1. **`README.md` Modernized for V4 (`v4.0.0-research-demo-rc1`):**
   - Replaced mixed V3/V4 content, fixed duplicate `## 6.` headings, removed stale `scripts/backup/ Google Drive backup` descriptions, removed unsupported claims ("open Earth observation records" blanket wording for MOSDAC), and added explicit **non-operational research/demo disclaimer**.
   - Added compact system architecture diagram showing decoupled Module A, Module B (`+6h/+12h/+24h`), Data Module (`10` subviews, `6` profiles), FastAPI (`10` routers), PostGIS (`127.0.0.1:5433`), and 3-tier `DataResolver`.
   - Added frozen scientific result tables (M5B 5-storm & 4-storm sensitivity, NASA/TCIR baselines, Module B track `B0–B3`, IMD 3-min wind, JTWC 1-min wind) kept strictly in separate cohorts.
   - Added 6 visually verified non-INSAT screenshots (`Atlas Overview`, `Trajectory Projection Lab`, `Model Observatory`, `Scientific Evidence`, `AI Model Lab SHA-256 Ledger`, `Data Module Overview`).
   - Documented Access Levels A / B / C, tested `uv sync --locked` / CPU `pip` / `npm ci` / `start_vayumarg.ps1` commands (strictly verified flags `-NoBrowser -Detach` and `stop_vayumarg.ps1 -Port 8000`), and repository layout.
2. **`frontend/README.md`:** Replaced Vite template boilerplate with VAYUMARG 4.0 React 19 / Vite 8 / CesiumJS / Oxlint build & screen reference.
3. **Root Evaluator Guides Created:**
   - [`SETUP.md`](../../../SETUP.md)
   - [`REPRODUCIBILITY.md`](../../../REPRODUCIBILITY.md)
   - [`DATA_AVAILABILITY.md`](../../../DATA_AVAILABILITY.md)
   - [`SCIENTIFIC_LIMITATIONS.md`](../../../SCIENTIFIC_LIMITATIONS.md)
   - [`LICENSE`](../../../LICENSE)

---

## 2. Link, Secret, and Accuracy Checks

- **Markdown Link Check:** Checked `173` local relative Markdown links across `README.md`, `SETUP.md`, `REPRODUCIBILITY.md`, `DATA_AVAILABILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `frontend/README.md`, and `final_submission/F1/**/*.md` -> **`0` broken links**, **`0` `file:///` workstation paths**.
- **Repository Docs Index (`scripts/maintenance/docs_index.py verify`):** `Broken Links in Active Docs: 0` (`[PASS]`).
- **Caveat Noted Transparently:** The Data Module Overview screenshot (`reports/demo/final_system_audit/1920-01-overview.png`) reflects the pre-E3E layout of the 6 dataset families; E3E Gate 0 synchronized metrics and live storage badges are documented in text and in [`DATA_MODULE_AUDIT.md`](../../evaluation_sprint/E3E_DATA/DATA_MODULE_AUDIT.md). Satellite Laboratory screenshots with ISRO crop previews are intentionally excluded from GitHub.
