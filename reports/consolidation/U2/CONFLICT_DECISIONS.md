# VAYUMARG 3.0 — STAGE U2-C CONFLICT RESOLUTION AND DECISION LOG

## Executive Summary
During the consolidation of five historical worktrees (`Vayumarg`, `Vayumarg_p13e`, `Vayumarg-p13f`, `Vayumarg-p13h`, `Vayumarg-p13i`), all divergence stems from a single common merge-base (`08c1ea8`). Development in each branch was modular and additive. Three specific structural overlap points were forensically identified, analyzed, and cleanly reconciled.

---

## Conflict Decision 1: Model Registry Candidate Discovery vs. Production Checksums
- **Artifact:** `src/vayumarg/ml/registry.py`
- **Source A (`52538b7` / Prototype HEAD):** Defines production `TRUSTED_CHECKSUMS` including `satellite_cnn`, `convlstm`, `track_gru`, and `track_hybrid_residual` (`7f23988c...`).
- **Source B (`d6a4eda` / P1.3E/P1.4/P1.5 HEAD):** Added automated experimental candidate discovery scanning `models/candidates/*.pt` or `models/vayumarg/vision/candidates/*.pt`, but inadvertently omitted `track_hybrid_residual` from `TRUSTED_CHECKSUMS`.
- **Decision:** **Additive Reconciliation.**
  - Retain `track_hybrid_residual` in `TRUSTED_CHECKSUMS` with verified SHA-256 (`7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0`).
  - Retain full candidate dynamic discovery scanning `MODELS_DIR / "candidates"`.
  - Ensure dual-path support for `models/vayumarg/` and `models/checkpoints/`.
- **Verification:** Both production model verification tests and candidate model evaluation suites execute without error.

---

## Conflict Decision 2: Root Unstaged Dirty State Reconciliation
- **Artifacts:** `p13d_scientific_correction_manifest.json`, `test_p13d_scientific_correction.py`, `P1_3D_*` reports.
- **Context:** The root worktree `Vayumarg` held 7 unstaged/modified tracked files and untracked review closure manifests that completed P1.3D review after commit `45406f8`.
- **Decision:** **Apply Latest Verified Forensic State.**
  - Restore `p13d_scientific_correction_manifest.json` from the sealed content-store asset `d99e2cc27f36fc7bf00f12bc1a5a915cd491ec614f5c5beff17e872857f1fb70.json` (6,073 bytes).
  - Apply the updated `test_p13d_scientific_correction.py` (12,006 bytes) which verifies the review closure schema and 1-minute native JTWC deltas.
  - Apply the 4 modified P1.3D audit markdown documents.
- **Verification:** `pytest tests/unit/test_p13d_scientific_correction.py` passes 12/12 functional tests.

---

## Conflict Decision 3: Prototype Demonstration Assets & Design References Placement
- **Artifacts:** 11 presentation PNG screenshots in `Vayumarg` root and 31 Stitch design HTML/preview files in `Vayumarg-p13h`.
- **Context:** Raw screenshots were saved directly in the project root of `Vayumarg`, while HTML UI design reference files were placed in `design_refs/stitch/` in `Vayumarg-p13h`. Leaving them in root creates namespace clutter and violates clean project structure.
- **Decision:** **Relocate to Canonical Documentation Hierarchy.**
  - All presentation screenshots placed under `docs/demo/assets/screenshots/`.
  - All Stitch HTML designs and previews placed under `docs/demo/design_refs/stitch/`.
  - All 1920x1080 layout evidence captures placed under `docs/demo/layout_evidence/`.
- **Verification:** Root directory remains clean, and all design and demo references are cataloged under version control.

---

## Summary Matrix

| Decision ID | Target File / Area | Branches Involved | Resolution Type | Verification Status |
|:---|:---|:---|:---|:---|
| CD-01 | `src/vayumarg/ml/registry.py` | `52538b7`, `d6a4eda` | Additive Union | PASS |
| CD-02 | P1.3D Manifests & Tests | `45406f8`, dirty state | Forensic Promotion | PASS |
| CD-03 | Demo & Design References | `52538b7`, `Vayumarg-p13h` | Structured Relocation | PASS |
