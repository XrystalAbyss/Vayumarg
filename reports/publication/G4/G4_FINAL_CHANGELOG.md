# VAYUMARG 4.0 — G4 Final Changelog

**Branch:** `polish/v4-github-g4` (from `main` at `b1c1425d63ac61af941ed612647be533aa3bff2a`)

## Summary of Changes

1. **Licensing & Governance Clarity**
   - Restored canonical unmodified MIT text in `LICENSE` for GitHub license auto-detection.
   - Created `THIRD_PARTY_NOTICES.md` consolidating ISRO/MOSDAC Guidelines Sec. 4, NTU TCIR (`BoyoChen/TCIR`), NASA IMPACT (`CC-BY-4.0`), NOAA NCEI IBTrACS v04r01, IMD RSMC New Delhi, and model-weight boundaries.
2. **Evaluator Experience & README Polish**
   - Created concise `EVALUATOR_GUIDE.md` walkthrough.
   - Refined `README.md` hero, badges, 2×2 screenshot showcase, decoupled 3-module architecture, frozen metric tables, version identity reconciliation (`0.1.0` vs `v4.0.0-research-demo-rc1` vs `v4.0.0-eval.1`), and dataset restrictions.
3. **Documentation & HF Access Alignment**
   - Updated `DATA_AVAILABILITY.md`, `SETUP.md`, `SECURITY.md`, `REPRODUCIBILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `CITATION.cff`, and `docs/README.md` to reflect `Vayumarg-Evaluation-Dataset` (public) and `Vayumarg-Research-Archive` (temporarily public for academic review) without altering `DataResolver` code.
4. **Repository Hygiene**
   - Archived 6 redundant root `P1_3H_*.md` reports to `reports/v3/` via `git mv`.
   - Replaced stale local editable path in `requirements-cpu.txt` with `-e .` and sanitized local path example in `docs/engineering/WINDOWS_SETUP.md`.
5. **G4 Publication Audit Deliverables**
   - Added `reports/publication/G4/` (`G4_REPOSITORY_QUALITY_AUDIT.md`, `G4_README_VISUAL_REVIEW.md`, `G4_DOCUMENTATION_CONSISTENCY.md`, `G4_GITHUB_METADATA_CHECK.json`, `G4_FINAL_CHANGELOG.md`).
