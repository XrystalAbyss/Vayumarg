# VAYUMARG 3.0 — SOURCE HISTORY POLICY
## Content-Level Integration & Branch Lineage Invariants

**Milestone:** Phase U2-R Integration Closure  
**Branch:** `integration/v3-single-root`  
**Base Commit:** `52538b7` (P1.3H Saturday Prototype Freeze)  
**Status:** ACCEPTED CONTENT-LEVEL INTEGRATION  

---

### 1. Executive Summary & Policy Statement

Development across Vayumarg Phases P1.2 through P1.5 occurred across five independent Git worktrees:
- `Vayumarg` (root): Initial foundation & P1.3D scientific corrections (`45406f8`)
- `Vayumarg_p13e`: Module A multispectral models, TCIR training & INSAT expansion (`d6a4eda`)
- `Vayumarg-p13f`: Module B track & intensity causal forecasting (`ddcfa30`)
- `Vayumarg-p13h`: Saturday demo UI, Stitch design references & unified prototype (`52538b7`)
- `Vayumarg-p13i`: Documentation reorganization & inventory audit (`8f2ebfa`)

Rather than performing artificial, multi-parent Git merges—which would corrupt commit bisectability, introduce conflicting prototype artifacts, and produce tangled DAG history—Phase U2 adopted an **Explicit Content-Level Integration Policy**.

All original branches and commit tips remain 100% physically preserved in the Git object database and sealed in the U1-B recovery bundle (`vayumarg-current-history.bundle`). Their verified code, scientific corrections, tests, and diagnostics were integrated in clean, deterministic, atomic commits onto `integration/v3-single-root`.

---

### 2. Forensic Tracking of Non-Ancestor Source Tips

| Source Tip Commit | Original Worktree & Branch | Integration Commit | Scope of Integrated Content | Verification & Disposition |
|:---|:---|:---|:---|:---|
| `45406f8` | `Vayumarg`<br>`feat/v3-p13d-scientific-correction-validation` | `b6059ba`<br>(Batch 1) | Rejection of 0.88 wind conversion factor; causal anti-leakage invariants; 128x128 transform assertions; numerical precision tests; P1.3D reports; restored `p13d_scientific_correction_manifest.json` (`AST_000436`). | **INTEGRATED & VERIFIED**<br>All 20/20 P1.3D tests pass. Historical branch preserved at `refs/heads/feat/v3-p13d-scientific-correction-validation`. |
| `ddcfa30` | `Vayumarg-p13f`<br>`feat/v3-p13f-track-intensity-forecast` | `eb1d2c0`<br>(Batch 2) | Module B forecasting pipeline: `src/vayumarg/models/forecast_adapter.py`, `tests/unit/test_p13f_forecast_causality.py`, historical evaluation runners, Amphan/Biparjoy replay manifests. | **INTEGRATED & VERIFIED**<br>All 20/20 P1.3F unit tests pass. Historical branch preserved at `refs/heads/feat/v3-p13f-track-intensity-forecast`. |
| `d6a4eda` | `Vayumarg_p13e`<br>`feat/v3-p14-core-ml-recovery` | `69750cd`<br>(Batch 3) &<br>`62dc95b`<br>(Diagnostics) | Module A multispectral loaders, `insat_l1c.py`, `imd_categories.py`, solar geometry, candidate model discovery in `registry.py`, 42 model checkpoints, and all 116 lowercase experimental ledgers in `reports/v3/p*`. | **INTEGRATED & VERIFIED**<br>All P1.4 and P1.5 acceptance tests pass. Historical branch preserved at `refs/heads/feat/v3-p14-core-ml-recovery`. |
| `8f2ebfa` | `Vayumarg-p13i`<br>`feat/v3-p13i-docs-consolidation` | `61f9640`<br>(Batch 4) | Master documentation tree (`docs/active/`, `docs/agent_context/`, `docs/decisions/`, `docs/models/`), change manifests, and documentation indexer (`docs_index.py`). | **INTEGRATED & VERIFIED**<br>All 12/12 `test_docs_index.py` pass. Historical branch preserved at `refs/heads/feat/v3-p13i-docs-consolidation`. |

---

### 3. Scientific Invariants & Conflict Resolution Principles

1. **Primacy of Scientific Integrity**:
   Where conflicting implementations existed (e.g., wind conversion factor 0.88 vs 1.0), the scientifically validated implementation (1.0 factor, direct 3-minute sustained wind) was preserved. Conflicting legacy code was formally documented in `CONFLICT_DECISIONS.md`.
2. **Recoverability Over Mutability**:
   No historical commit was rewritten, rebased, or discarded. The Git bundle contains all 35 original heads. Any superseded implementation can be inspected or checked out instantaneously.
3. **Reproducibility Guarantee**:
   All 42 active and candidate model checkpoints on disk have verified cryptographic SHA-256 matches against both the content store and `MODEL_REGISTRY.json`.
4. **No Artificial Git Merges**:
   `integration/v3-single-root` maintains a clean, linear, verifiable commit progression rooted at `52538b7`, ensuring full compatibility with automated CI/CD and deployment tooling.
