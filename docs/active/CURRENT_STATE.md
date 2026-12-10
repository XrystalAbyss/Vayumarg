# VAYUMARG 3.0 — Current State & Operational Overview

**Document ID:** `DOC-ACT-002`  
**Classification:** Operational Snapshot (Living State)  
**Milestone:** P1.3I-R Authoritative Reconciliation & Safe Handoff  
**Current Date:** 2026-11-15  
**Governing Branch:** `chore/v3-p13i-knowledge-consolidation` (base: `45406f8`)  

---

## 1. Executive Summary & Release Timeline

VAYUMARG 3.0 has completed scientific benchmark corrections (P1.3D/P1.3D.1), Module A present-state readiness (P1.3E, `513ddc4`), and Module B causal track/intensity evaluation (P1.3F, `ddcfa30`). Active work is now focused on integration handoff for the November 18 vertical slice gate.

### Release Gate Deadlines
- **November 18, 2026:** First integrated vertical slice (P1.3H prototype + reconciled knowledge baseline).
- **November 24, 2026:** Ideal Release Candidate freeze (clean build, verified contracts, passing regression suites).
- **November 27, 2026:** Hard internal-evaluation and demo deadline.

---

## 2. Multi-Worktree Topology & Stream Ownership

| Workstream | Branch Name | Head Commit | Worktree Relative Path | Scope & Verified Deliverable |
|---|---|---|---|---|
| **P1.3D / P1.3D.1** | `feat/v3-p13d-scientific-correction-validation` | `45406f8` + edits | `../Vayumarg` | Causal Suite B audit & wind standard reconciliation |
| **P1.3E** | `feat/v3-p13e-module-a-readiness` | `513ddc4` | `../Vayumarg_p13e` | Present-state CNN (`satellite_cnn_best.pt`), 6-bin classifier & service |
| **P1.3F** | `feat/v3-p13f-module-b-forecast` | `ddcfa30` | `../Vayumarg-p13f` | Causal track forecasting (`forecast_adapter.py`, 6h/12h/24h) |
| **P1.3H** | `feat/v3-p13h-unified-prototype` | `08c1ea8` | `../Vayumarg-p13h` | Full-stack UI, API orchestration & vertical integration |
| **P1.3I-R** | `chore/v3-p13i-knowledge-consolidation` | `04aeb53` + edits | `.` (current worktree) | Authoritative knowledge reconciliation & integration handoff |

> [!NOTE]
> **Cross-Branch Dependency & Target Integration Status:**
> - Source file `src/vayumarg/module_a/service.py` is authored on `feat/v3-p13e-module-a-readiness` (`513ddc4`).
> - Source file `src/vayumarg/module_b/forecast_adapter.py` is authored on `feat/v3-p13f-module-b-forecast` (`ddcfa30`).
> - The proposed integration target branch `feat/v3-p13h-unified-prototype` (anchored at `08c1ea8`) **does not yet contain these source files**. These references are recorded as cross-branch dependencies and will resolve once P1.3E and P1.3F branches are merged into P1.3H.
> - **Integration Procedure:** P1.3I-R depends directly on P1.3I base commit `04aeb53`. Do **not** cherry-pick `e179d73` alone. Apply the cumulative diff spanning `45406f8..HEAD`. Rollback must be performed via `git revert` or branch preservation rather than destructive `git reset --hard`.

---

## 3. Verified Functionality vs Known Limitations

### 3.1 Module A: Present-State Satellite Intensity & Nowcasting
- **ConvLSTM Spatiotemporal Nowcaster (`satellite_convlstm_best.pt`, 361K params):**
  - Generates a **3-hour forward nowcast** of the $64 \times 64$ brightness temperature field ($T_b$) from a **6-hour historical input sequence** ($T_{-6\text{h}}, T_{-3\text{h}}, T_0$). Total evaluated 4-frame sequence duration is **9.0 hours** (17:58 UTC to 02:58 UTC next day).
  - Produces stable $T_b$ predictions in $[0, 1]$ bounds on CPU (51–206 ms).
  - *Limitation:* L2 oversmoothing dampens deep convective cold area ($T_b < 210\text{ K}$) by 8%–13%. In Suite B, beaten by Advective Persistence.
- **ResNet-18 IR Classifier (`satellite_cnn_best.pt`, 11.2M params):**
  - Trained on NASA IMPACT / NOAA GOES Clean IR subset (2,500 samples).
  - Predicts continuous native 1-minute wind and discrete categories across **6 experimental native bins** (Bin 0 to Bin 5), **not** 7 IMD categories.
  - *Limitation:* Zero-shot transfer to INSAT-3DR ($N=10$) shows severe saturation on severe cyclones (MAE $23.97\text{ kt}$, $r=0.1504$). Dual-head discrepancy on Category 4/5 storms.

### 3.2 Module B: Track & Intensity Forecasting (`forecast_adapter.py`)
- **Supported Forecast Horizons:** **+6h, +12h, and +24h** only (+48h and +72h are unsupported).
- **Baselines & Models:**
  - *B0 (Persistence):* Stationary position.
  - *B1 (Geodesic Constant Motion):* Forward great-circle extrapolation from historical fixes. Strong physical baseline.
  - *B2 (Learned GRU, `track_gru_best.pt`):* Exhibits drift; has negative skill vs Constant Motion (-14% to -32%).
  - *Hybrid Residual (`track_hybrid_residual_best.pt`):* Geodesic constant motion + bounded neural residual. Outperforms Constant Motion with +5.7% (+6h), +9.8% (+12h), +12.4% (+24h) skill (statistically significant).
  - *Intensity:* Hybrid model wind head is **untrained**; simple persistence is the recommended intensity forecast. No central pressure or category distributions are generated.

---

## 4. Key Evidence Links

- Consolidated Scientific Status: [SCIENTIFIC_STATUS.md](SCIENTIFIC_STATUS.md)
- System Architecture: [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)
- Model Registry: [../models/MODEL_REGISTRY.md](../models/MODEL_REGISTRY.md)
- Data Catalog: [../data/DATA_CATALOG.md](../data/DATA_CATALOG.md)
- Research Decisions Register: [../decisions/RESEARCH_DECISIONS.md](../decisions/RESEARCH_DECISIONS.md)
