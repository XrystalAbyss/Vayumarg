# VAYUMARG 4.0 — Research & Verification Evidence Index

This directory preserves VAYUMARG's full immutable scientific audit trail (`920+` sprint records, manifests, and browser captures) in place so automated tests, provenance scripts, and citation maps remain intact. Evaluators should start with the **Canonical** and **Current Reproducibility** tiers below.

---

## 1. Canonical Scientific Evidence (Frozen Benchmarks)

| Domain | Authoritative Report / Artifact | Key Verified Result |
|---|---|---|
| **Module A — Frozen M5B INSAT-3DR Transfer** | [evaluation_sprint/M5B/M5B_FINAL_REPORT.md](evaluation_sprint/M5B/M5B_FINAL_REPORT.md) · [REPRODUCE_M5B_METRICS.py](evaluation_sprint/M5B/REPRODUCE_M5B_METRICS.py) | `ExpC` `16.1828 kt` MAE (`>=64 kt`: `23.2822 kt`); `ExpB` `18.1254 kt`; zero-shot `M3_A3` `20.7280 kt` (`5` unseen storms, `50` crops) |
| **Module A — M5A Cohort & M4B Adaptation** | [evaluation_sprint/M5A/M5A_FINAL_REPORT.md](evaluation_sprint/M5A/M5A_FINAL_REPORT.md) · [evaluation_sprint/M4B/M4B_FINAL_REPORT.md](evaluation_sprint/M4B/M4B_FINAL_REPORT.md) | Storm-disjoint `D0`+`M4A`+`M5A` qualification & 3-seed finalist selection |
| **Module B — Causal Track (`B0–B3`)** | [scientific/v4/MODULE_B_BASELINE_RESULTS.json](scientific/v4/MODULE_B_BASELINE_RESULTS.json) | `B3_Hybrid_Residual` `+24h` `158.06 km` (`51` active test storms, `1,216` windows) |
| **Module B — IMD `3-min` & `V4.2B` `1-min` Wind** | [evaluation_sprint/M3/MODEL_B_RESULTS.json](evaluation_sprint/M3/MODEL_B_RESULTS.json) · [scientific/v4_2b/WIND_BASELINE_COMPARISON.json](scientific/v4_2b/WIND_BASELINE_COMPARISON.json) | `M3_LightGBM_v2` `+24h` `9.260 kt` (`IMD_3min`); `W2_CLIPER_Ridge` `+24h` `9.72 kt` (`V4.2B` `1-min`) |
| **Cross-Phase Evidence Synthesis** | [../final_submission/F1/VERIFIED_RESULTS_TABLE.md](../final_submission/F1/VERIFIED_RESULTS_TABLE.md) | Complete cohort-separated evidence tables and claim-to-report map |

---

## 2. Current Reproducibility & Publication Evidence

| Scope | Authoritative File | Verified Outcome |
|---|---|---|
| **Full Local Release Freeze (`E3E-R`)** | [evaluation_sprint/E3E_FINAL/E3E_FINAL_HANDOFF.md](evaluation_sprint/E3E_FINAL/E3E_FINAL_HANDOFF.md) · [FINAL_FULL_REGRESSION.json](evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json) | `752` collected, `731` passed, `0` failed, `21` skipped (`v4.0.0-research-demo-rc1` at `b843ed0`) |
| **Data Module Synchronization** | [evaluation_sprint/E3E_DATA/DATA_MODULE_AUDIT.md](evaluation_sprint/E3E_DATA/DATA_MODULE_AUDIT.md) | `10` UI subviews and `6` non-summed dataset profiles synchronized |
| **External Storage & Cleanup (`S1-E`)** | [storage_migration/S1_E/S1_E_FINAL_REPORT.md](storage_migration/S1_E/S1_E_FINAL_REPORT.md) | `2,913` files (`48.278 GB`) migrated/verified to `D:\VAYUMARG_ARCHIVE\` |
| **Public GitHub Release Audit (`G4`)** | [publication/G4/G4_REPOSITORY_QUALITY_AUDIT.md](publication/G4/G4_REPOSITORY_QUALITY_AUDIT.md) | Canonical MIT `LICENSE`, `About` metadata, and `5/5` GitHub Actions CI pass |

---

## 3. Historical Sprint & Internal Records

Preserved in place for traceability (not required for external evaluation):

- `reports/v3/` — V3 architecture, P1.1–P1.5 scientific audits, and archived `P1_3H_*` milestone reports.
- `reports/evaluation_sprint/{D0,E2,E2_1,E2_2,E2_2R,E3A,E3B,E3C,M1,M2,M3,M4A}/` — Intermediate sprint checkpoints and acceptance runs.
- `reports/demo/` — Curated UI screenshots (with restricted INSAT thermal crops untracked from Git).
- `reports/consolidation/`, `reports/storage_migration/{S1,S1_D}/`, `reports/publication/{G1,G2}/` — Prior consolidation, storage staging, and pre-merge audit records.
