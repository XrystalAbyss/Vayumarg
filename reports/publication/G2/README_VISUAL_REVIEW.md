# VAYUMARG 4.0 — README Visual, Link & Rights Review (Gates 2 & 9)

**Target:** [README.md](../../../README.md) on `publish/v4-github-evaluation`

---

## 1. Visual & Layout Audit

- **Hero & Badges:** Clean centered hierarchy (`VAYUMARG 4.0 — North Indian Ocean Cyclone Intelligence`), 7 factual badges (`Python 3.12`, `PyTorch 2.6`, `FastAPI`, `React 19`, `PostGIS 3.4`, `Scope: Scientific Research Demo`, `Code License: MIT`). Zero fake CI badges and zero unverified claims.
- **2-Column UI Showcase (`6` Visually Audited Screenshots):**
  1. `docs/demo/assets/screenshots/01_atlas_landing_screen.png` — Atlas Overview (`BIPARJOY`, `+24h B3` track)
  2. `docs/screenshots/forecast_lab_1920x1080.png` — Trajectory Projection Lab (`T <= T0`, `+6/+12/+24h`)
  3. `reports/demo/final_presentation_shots/1920-main-modelobs.png` — Model Observatory (`B0–B3`, `51` active unseen storms)
  4. `reports/demo/final_system_audit/1920-01-overview.png` — Data Module Overview (`6` dataset families; caption explicitly notes pre-E3E layout and E3E Gate 0 updates)
  5. `docs/screenshots/ai_model_lab_release_ledger.png` — AI Model Lab (`SHA-256` release ledger)
  6. `reports/demo/final_presentation_shots/1920-main-evidence.png` — Scientific Evidence (`T <= T0` protocol)
- **Rights & Privacy Verification of Screenshots:** Visually inspected all `6` screenshots (`read_file`); confirmed `0` raw/cropped ISRO MOSDAC INSAT brightness-temperature images, `0` credentials, `0` `C:\Users\astra` paths, and `0` excessive file weights (lightweight web-ready PNGs).
- **Mermaid Architecture & Tables:** Uses standard fenced `mermaid` (`flowchart TB`) without HTML escaping hazards or raw backslashes in node labels (`External Archive (D:)`), plus clean horizontal tables readable on desktop and mobile/narrow viewports.

---

## 2. Link & Portability Verification

- Automated check across `README.md`, root G2 docs (`SETUP.md`, `REPRODUCIBILITY.md`, `DATA_AVAILABILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `CONTRIBUTING.md`, `SECURITY.md`), `docs/README.md`, `frontend/README.md`, and `final_submission/F1/**/*.md`:
  - **`225` Markdown & `<img>` links verified inside `g2_isolated_clone/` -> `0` broken links.**
  - **`0` `file:///` workstation paths remain.**
- `python scripts/maintenance/docs_index.py verify` -> `Broken Links in Active Docs: 0` (`[PASS]`).
- `pytest tests/unit/test_docs_index.py` -> `12 passed` inside isolated clone.
