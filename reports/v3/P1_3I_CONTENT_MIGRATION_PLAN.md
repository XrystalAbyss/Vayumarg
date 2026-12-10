# VAYUMARG 3.0 — P1.3I Content Migration Plan & Information Architecture

**Milestone:** P1.3I Repository Knowledge Consolidation  
**Target Branch:** `chore/v3-p13i-knowledge-consolidation`  
**Date:** 2026-11-15  
**Status:** PROPOSED & PARTIALLY STAGED (Non-destructive changes applied; destructive/move operations pending owner approval)  

---

## 1. Information Architecture: Proposed vs. Existing Directory Topology

The Vayumarg repository currently houses 262 scientific reports and 31 machine-readable manifests spread primarily across `reports/` (root legacy F-series) and `reports/v3/` (V3 milestone series). 

### Target Information Architecture
```
docs/
├── active/              # [NEW/STAGED] Authoritative living facts (SCIENTIFIC_STATUS, CURRENT_STATE, ARCHITECTURE)
├── architecture/        # [EXISTING] System designs and C4 / component diagrams
├── data/                # [EXTENDED] Data catalogs, DB schema, provenance registers
├── models/              # [NEW/STAGED] Model cards, checkpoint hashes, evaluation contracts
├── decisions/           # [NEW/STAGED] Architectural & Scientific Decision Records (ADRs)
├── agent_context/       # [NEW/STAGED] Sub-domain onboarding context packs for coding agents
├── engineering/         # [EXISTING] Local setup guides, environment requirements
├── evidence/            # [EXISTING] Held-out test evidence, sample prediction figures
└── archive/             # [PROPOSED] Historical pre-v3 F-series reports preserved for auditability
reports/
├── v3/                  # [EXISTING/PRESERVED] Canonical milestone reports (P1.1 through P1.3D)
└── archive/             # [PROPOSED] Archived exploratory scripts and legacy logs
manifests/               # [NEW/STAGED] Deterministic documentation index & change ledgers
scripts/
└── maintenance/         # [NEW/STAGED] docs_index.py search, verify, and inventory tools
```

---

## 2. File Migration & Disposition Mapping

In adherence to the **Strict Move Policy**, no file currently referenced by active workstreams (P1.3D, P1.3E, P1.3F, P1.3H) has been relocated or renamed. Indexing is performed in-place.

| Original Path | Proposed Target Path | Rationale | Risk Level | Approval Status | Applied Action |
|---|---|---|---|---|---|
| `reports/F0_*.md` (3 files) | `docs/archive/F0/` | Pre-v3 discovery epoch; superseded by v3 rebaseline | LOW | NEEDS_OWNER_APPROVAL | Indexed in-place; archive move deferred |
| `reports/F1_*.md` (8 files) | `docs/archive/F1/` | Pre-v3 data quality baseline; superseded by P1.1 | LOW | NEEDS_OWNER_APPROVAL | Indexed in-place; archive move deferred |
| `reports/F2_*.md` (50+ files) | `docs/archive/F2/` | Pre-v3 MOSDAC/TCIR acquisition; superseded by P1.2/P1.3 | LOW | NEEDS_OWNER_APPROVAL | Indexed in-place; archive move deferred |
| `submission/*.md` (11 files) | `hackathon/submission/` | Byte-for-byte exact duplicate mirror of `hackathon/` | LOW | NEEDS_OWNER_APPROVAL | Documented in redundancy report |
| `reports/v3/test_logs_*.txt` | *[Deletion Candidate]* | Untracked temporary execution outputs (24 KB) | LOW | NEEDS_OWNER_APPROVAL | Retained untracked; candidate for rm |
| `reports/v3/P1_3D_*.md` | `reports/v3/P1_3D_*.md` | **ACTIVE WORKSTREAM (P1.3D/D.1)** | **CRITICAL** | **DO_NOT_MOVE** | Preserved untouched in primary worktree |
| `models/vayumarg/**/*.pt` | `models/vayumarg/**/*.pt` | **FROZEN MODEL CHECKPOINTS** | **CRITICAL** | **DO_NOT_TOUCH** | Checksums verified immutable |
| *[New]* `docs/active/*.md` | `docs/active/*.md` | Single-source-of-truth current status | ZERO | APPROVED_SAFE | Staged in `Vayumarg-p13i` |
| *[New]* `docs/models/*.md` | `docs/models/*.md` | Standardized model cards & SHA-256 | ZERO | APPROVED_SAFE | Staged in `Vayumarg-p13i` |
| *[New]* `docs/agent_context/*.md` | `docs/agent_context/*.md` | Sub-80 line token-optimized onboarding | ZERO | APPROVED_SAFE | Staged in `Vayumarg-p13i` |
| *[New]* `scripts/maintenance/*` | `scripts/maintenance/*` | Deterministic CLI search & verification | ZERO | APPROVED_SAFE | Staged in `Vayumarg-p13i` |

---

## 3. Standardized File Naming Conventions

For all future milestones, documents and manifests must adhere to the following taxonomy:

1. **Milestone Research Reports:**  
   `reports/v3/P{phase}_{milestone}_{DESCRIPTOR}.md`  
   *Examples:* `P1_3C_TWO_STORM_COMPARATIVE_RESULTS.md`, `P1_3D_SCIENTIFIC_CLAIM_AUDIT.md`.
2. **Authoritative Living Documentation:**  
   `docs/{domain}/{DESCRIPTOR}.md` (All uppercase, semantic noun phrases).  
   *Examples:* `SCIENTIFIC_STATUS.md`, `SYSTEM_ARCHITECTURE.md`, `MODEL_REGISTRY.md`.
3. **Machine-Readable Manifests:**  
   `data/manifests/p{milestone}_{descriptor}_manifest.json`  
   *Examples:* `p13d_scientific_correction_manifest.json`.
4. **Prohibited Patterns:**  
   - No `final_final_v2.md` or `temp_draft.md`.
   - No ambiguous dates in filenames (use Git commit metadata and ISO headers).

---

## 4. Deletion Candidates Awaiting Explicit Owner Approval

The following files have been identified as truly disposable or redundant copies. **None will be deleted without explicit user confirmation:**

| Candidate File Path | Size | Reason for Deletion Recommendation | Safety Assessment |
|---|---|---|---|
| `reports/v3/test_logs_integration.txt` | 13.9 KB | Untracked test log; fully reproducible via `pytest` | 100% Safe to delete |
| `reports/v3/test_logs_unit.txt` | 10.3 KB | Untracked test log; fully reproducible via `pytest` | 100% Safe to delete |
| `submission/ARCHITECTURE.md` | 11.2 KB | Exact duplicate of `hackathon/ARCHITECTURE.md` | Safe; redundant staging mirror |
| `submission/DEMO_SCRIPT_3_MIN.md` | 3.5 KB | Exact duplicate of `hackathon/DEMO_SCRIPT_3_MIN.md` | Safe; redundant staging mirror |
| `submission/DEMO_SCRIPT_5_MIN.md` | 4.8 KB | Exact duplicate of `hackathon/DEMO_SCRIPT_5_MIN.md` | Safe; redundant staging mirror |
| `submission/HYBRID_FORECAST_JUDGE_DEMO.md` | 4.5 KB | Exact duplicate of `hackathon/HYBRID_FORECAST_JUDGE_DEMO.md` | Safe; redundant staging mirror |
| `submission/JUDGE_QA.md` | 4.1 KB | Exact duplicate of `hackathon/JUDGE_QA.md` | Safe; redundant staging mirror |
| `submission/PITCH_5_SLIDES.md` | 3.7 KB | Exact duplicate of `hackathon/PITCH_5_SLIDES.md` | Safe; redundant staging mirror |
| `submission/SCIENTIFIC_LIMITATIONS.md` | 4.2 KB | Exact duplicate of `hackathon/SCIENTIFIC_LIMITATIONS.md` | Safe; redundant staging mirror |

---

## 5. Safe Immediate Changes Applied in P1.3I

1. **Deterministic Indexing:** Generated `manifests/docs_index.json` indexing 312 markdown and JSON documents without moving any existing files.
2. **Authoritative Living Documentation Created:**
   - `docs/active/SCIENTIFIC_STATUS.md`
   - `docs/active/CURRENT_STATE.md`
   - `docs/active/SYSTEM_ARCHITECTURE.md`
   - `docs/models/MODEL_REGISTRY.md`
   - `docs/data/DATA_CATALOG.md`
   - `docs/decisions/RESEARCH_DECISIONS.md`
3. **Agent Context Optimization:**
   - Root `AGENTS.md` (compact 55-line invariant guide).
   - Domain-specific context packs (`docs/agent_context/MODULE_A.md`, `MODULE_B.md`, `SCIENTIFIC_AUDIT.md`, `INTEGRATION.md`).
4. **Maintenance Utilities:**
   - `scripts/maintenance/docs_index.py` (CLI search, build, link verification).
   - `scripts/maintenance/inventory_builder.py` (Full repository auditor).

---

## 6. Reversibility & Rollback Guarantees

All changes are strictly non-destructive and isolated to branch `chore/v3-p13i-knowledge-consolidation`.
- If merged into an integration branch, rollback cleanly and preserve git history via `git revert -m 1 <merge-commit>`. Do **not** use `git reset --hard`.
- If discarding the worktree prior to integration:
```bash
# Return to primary repo
cd C:\Users\astra\Desktop\Project\Vayumarg

# Remove the isolated worktree cleanly
git worktree remove C:\Users\astra\Desktop\Project\Vayumarg-p13i

# Delete the isolated branch if desired
git branch -D chore/v3-p13i-knowledge-consolidation
```
No primary database rows, model files, or source datasets were touched.
