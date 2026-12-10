# AGENTS.md — Vayumarg 3.0 Unified Agent Guidance & Repository Invariants

**System:** VAYUMARG 3.0 (AI/ML Decision Support System for Tropical Cyclone Analysis & Forecasting)  
**Target Basin:** North Indian Ocean (Bay of Bengal `BOB` & Arabian Sea `ARB`)  
**Core Authority:** [docs/SCIENTIFIC_CONTRACTS.md](docs/SCIENTIFIC_CONTRACTS.md) | [docs/CURRENT_STATE.md](docs/CURRENT_STATE.md)  

---

## 1. Golden Rules & Invariants (NEVER VIOLATE)

1. **Zero Checkpoint Mutation:** Checkpoint files in `models/vayumarg/` (`.pt` files) are immutable and cryptographically verified via SHA-256 in `reports/consolidation/U2/MODEL_REGISTRY.json`.
2. **Canonical Single-Root Discipline:** All development occurs strictly within the canonical unified repository root. No external worktree dependencies.
3. **Module Decoupling:** Module B (Track & Intensity Forecasting) must **never** depend on Module A (Satellite Nowcasting) outputs.
4. **Meteorological Conventions & Agency Provenance:**
   - Model intensity outputs are native 1-minute sustained wind (knots).
   - In Module B track feeds, preserve agency source tags: IMD observations are 3-minute sustained wind; JTWC/IBTrACS are 1-minute. Do not impose a blanket 1-minute convention across all Module B inputs.
   - **Never apply 0.88 factor** (it is a 1-to-10 min factor). Cross-comparison is officially `NOT_DIRECTLY_COMPARABLE`.
5. **Causal Evaluation:** Only evaluate spatial nowcasts under **Suite B** (Earth-fixed coordinates at $T_0$). **Suite A is rejected** as an acausal target oracle.
6. **Supported Horizons:** Module B supports **+6h, +12h, and +24h** only (+48h/+72h are unsupported). Module A ConvLSTM is nominal **+3h** nowcasting.

---

## 2. Fast Agent Navigation & Context Packs

Before loading entire directories into context, read your specific domain context pack:

| Task Domain | Context Pack to Read | Primary Implementation Directory |
|---|---|---|
| **Satellite Vision / Multispectral CNN** | [docs/agent_context/MODULE_A.md](docs/agent_context/MODULE_A.md) | `src/vayumarg/satellite/`, `src/vayumarg/module_a/`, `src/vayumarg/ml/vision/` |
| **Track & Synoptic Forecasting** | [docs/agent_context/MODULE_B.md](docs/agent_context/MODULE_B.md) | `src/vayumarg/module_b/`, `src/vayumarg/ml/track/` |
| **Scientific Review & Audits** | [docs/agent_context/SCIENTIFIC_AUDIT.md](docs/agent_context/SCIENTIFIC_AUDIT.md) | `reports/v3/`, `docs/SCIENTIFIC_CONTRACTS.md`, `data/manifests/` |
| **Full-Stack & API Integration** | [docs/agent_context/INTEGRATION.md](docs/agent_context/INTEGRATION.md) | `src/vayumarg/api/`, `frontend/src/` |

---

## 3. Essential Commands & Verification

```bash
# Activate virtual environment
.venv\Scripts\activate

# Run unit tests
pytest tests/unit/test_p13d_scientific_correction.py -v
pytest tests/unit/test_module_b_forecast.py -v
pytest tests/unit/test_docs_index.py -v

# Search repository documentation index
python scripts/maintenance/docs_index.py search "wind convention"

# Verify all documentation links
python scripts/maintenance/docs_index.py verify
```

---

## 4. Key Manifests & Evidence Registers

- P1.3D Scientific Benchmark Audit: `data/manifests/p13d_numerical_audit.json`
- P1.3D Review Closure Manifest: `data/manifests/p13d_scientific_correction_manifest.json`
- P1.3E Module A Benchmark Manifest: `data/manifests/p13e_module_a_benchmark_manifest.json`
- P1.3F Module B Forecast Evaluation: `data/manifests/p13f_forecast_evaluation_manifest.json`
- Model Registry & Checksums: `reports/consolidation/U2/MODEL_REGISTRY.json`
