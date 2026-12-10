# VAYUMARG 4.0 — G4 Documentation Consistency & Reconciliation Report

All stale claims describing `XrystalAbyss/Vayumarg-Research-Archive` as strictly private / returning `HTTP 404` were audited and harmonized across public-facing documentation while preserving runtime `DataResolver` status constants (`HF_PRIVATE_ARCHIVED`) and third-party license restrictions.

---

## Updated Documents Summary

| File | Inconsistency / Gap Found | Resolution Applied |
|---|---|---|
| [README.md](../../../README.md) | Dense 6-card showcase; lacked `EVALUATOR_GUIDE.md` & `THIRD_PARTY_NOTICES.md` links and version reconciliation | Streamlined hero + 2×2 showcase; linked both HF repos (`Vayumarg-Evaluation-Dataset` public & `Vayumarg-Research-Archive` temporarily public for review), `EVALUATOR_GUIDE.md`, `THIRD_PARTY_NOTICES.md`, and explained `0.1.0` vs `rc1` vs `v4.0.0-eval.1` |
| [EVALUATOR_GUIDE.md](../../../EVALUATOR_GUIDE.md) | Missing single-page reviewer walkthrough | Created concise 7-part evaluator walkthrough covering scope, modules, fresh-clone capabilities, HF/external tiers, CI reproduction, frozen results, and citation |
| [LICENSE](../../../LICENSE) | Contained appended non-MIT third-party notice preventing GitHub MIT detection (`NOASSERTION`) | Restored canonical unmodified MIT License text only (`Copyright (c) 2026 Ishaan Goyal (XrystalAbyss) and VAYUMARG Contributors`) |
| [THIRD_PARTY_NOTICES.md](../../../THIRD_PARTY_NOTICES.md) | Needed dedicated third-party attribution & restriction register | Created canonical third-party notice file covering ISRO/MOSDAC Sec. 4, NTU TCIR, NASA CC-BY-4.0, NOAA IBTrACS v04r01, IMD RSMC New Delhi, and model weights |
| [DATA_AVAILABILITY.md](../../../DATA_AVAILABILITY.md) | Title/Sec. 1 stated `XrystalAbyss/Vayumarg-Research-Archive` is strictly `private=True` and returns `HTTP 404` | Rewrote Sec. 1 to document public `Vayumarg-Evaluation-Dataset` + temporarily public `Vayumarg-Research-Archive` while clarifying runtime `HF_PRIVATE_ARCHIVED` token in `DataResolver` and linking `THIRD_PARTY_NOTICES.md` |
| [SETUP.md](../../../SETUP.md) | Level C bullet labeled HF archive strictly `"private Hugging Face"` | Updated to reference both HF datasets, temporary academic access, and third-party terms |
| [SECURITY.md](../../../SECURITY.md) | Referenced `"private Hugging Face restoration"` | Updated wording to `"on-demand DataResolver restoration"` with MOSDAC prefix blocks; preserved open historical DB credential disclosure |
| [REPRODUCIBILITY.md](../../../REPRODUCIBILITY.md) | Mentioned `release/v4-github-evaluation` and omitted Python `0.1.0` reconciliation | Added explicit version reconciliation (`0.1.0` package vs `v4.0.0-research-demo-rc1` local freeze vs `v4.0.0-eval.1` GitHub tag) and linked new docs |
| [CITATION.cff](../../../CITATION.cff) | Listed `version: 4.0.0-research-demo-rc1` and `"VAYUMARG Private Research Archive"` only | Aligned `version` with `4.0.0-eval.1`, added `Vayumarg-Evaluation-Dataset`, and updated Research Archive title accurately |
| [SCIENTIFIC_LIMITATIONS.md](../../../SCIENTIFIC_LIMITATIONS.md) | Referenced `"not hosted on private Hugging Face"` | Updated line 12 to `"never hosted on GitHub or Hugging Face"` |
| [docs/README.md](../../../docs/README.md) | Referenced `"Private HF Archive"` and lacked `EVALUATOR_GUIDE.md` / `THIRD_PARTY_NOTICES.md` | Updated Section A/C links to reflect current HF availability and added new governance links |
| [requirements-cpu.txt](../../../requirements-cpu.txt) & [WINDOWS_SETUP.md](../../../docs/engineering/WINDOWS_SETUP.md) | Stale `-e file:///C:/Users/astra/.../Vayumarg_U2_Integration` and local user directory path | Replaced with `-e .` and `cd C:\path\to\Vayumarg` |
| Root `P1_3H_*.md` (6 files) | Stale V3 P1.3H milestone docs in repo root | Archived via `git mv` into `reports/v3/` preserving Git history |

---

## Automated Verification After Edits

- **Public Doc Link & Stale-Term Check (`10` files):** `98` relative links checked -> **`0` broken**; **`0` stale `"strictly private"` / `"HTTP 404"` / `"private hugging face"` phrases**.
- **`scripts/maintenance/docs_index.py verify`:** `316` indexed documents -> **`0` broken links in active docs**.
- **`pytest -q --noconftest -p no:cov tests/unit/test_docs_index.py`:** **`12` passed (`0.89s`)**.
