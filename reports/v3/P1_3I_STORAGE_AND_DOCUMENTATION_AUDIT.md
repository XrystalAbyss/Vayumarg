# VAYUMARG 3.0 — P1.3I Storage & Documentation Audit

**Execution Timestamp:** 2026-11-15T11:27:04.047514  
**Target Root Analyzed:** `C:\Users\astra\Desktop\Project\Vayumarg` (read-only)  
**Total Files Indexed:** 3653  
**Total Physical Size:** 4062.59 MB (4,259,930,097 bytes)  

---

## 1. Executive Storage & Asset Summary

The Vayumarg repository storage profile is heavily dominated by large binary artifacts (model checkpoints and high-resolution visual evidence). Text-based scientific reports and source code account for less than 3% of physical storage despite comprising the vast majority of files.

| Category | File Count | Size (MB) | % of Total Size | Primary Content |
|---|---|---|---|---|
| `raw_data` | 34 | 3423.21 MB | 84.26% | HDF5, NetCDF, CSV satellite/track datasets |
| `other` | 268 | 428.77 MB | 10.55% | Miscellaneous files |
| `model_checkpoint` | 4 | 135.16 MB | 3.33% | PyTorch trained weights (.pt) |
| `figure_asset` | 2666 | 53.96 MB | 1.33% | Rendered PNG/SVG figures and diagrams |
| `screenshot_asset` | 57 | 10.8 MB | 0.27% | UI screenshots for demo/audit verification |
| `data_manifest` | 29 | 3.21 MB | 0.08% | Machine-readable JSON provenance ledgers |
| `generated_artifact` | 31 | 2.28 MB | 0.06% | Intermediate JSON metric dumps and logs |
| `scientific_documentation` | 262 | 1.42 MB | 0.04% | Milestone scientific reports and validations |
| `frontend_code` | 30 | 1.36 MB | 0.03% | React/TypeScript frontend application files |
| `runtime_code` | 67 | 1.03 MB | 0.03% | Core Vayumarg Python packages (src/vayumarg/) |
| `repository_infrastructure` | 97 | 0.65 MB | 0.02% | CLI tools, data pipelines, verification scripts |
| `test_suite` | 54 | 0.33 MB | 0.01% | Pytest unit and integration test suites |
| `general_documentation` | 32 | 0.28 MB | 0.01% | General markdown, release notes, README |
| `configuration` | 7 | 0.08 MB | 0.0% | Project configuration and dependency specs |
| `database_migration` | 8 | 0.02 MB | 0.0% | Alembic SQL migration files |
| `engineering_documentation` | 3 | 0.02 MB | 0.0% | System architecture, DB schema, setup guides |
| `lock_placeholder` | 4 | 0.0 MB | 0.0% | .gitkeep and lock marker files |

---

## 2. Milestone Association Breakdown

Distribution of files and storage across project evolutionary epochs:

| Milestone Epoch | File Count | Size (MB) | Status |
|---|---|---|---|
| **CROSS_MILESTONE** | 3352 | 4060.9 MB | Shared infrastructure, runtime code, or tests |
| **P1.2** | 64 | 0.35 MB | V3 pilot studies (INSAT-3DR, ConvLSTM domain) |
| **P1** | 72 | 0.35 MB | V3 phase 1 cloud backup, restore, baseline release |
| **F2.4** | 50 | 0.31 MB | Pre-v3 Gate C/D data acquisition & recovery |
| **P1.3A** | 18 | 0.13 MB | Multi-cyclone study design & manifest verification |
| **F2.3** | 23 | 0.11 MB | Pre-v3 multi-sensor validation & acquisition |
| **P1.3C** | 15 | 0.1 MB | Two-cyclone frozen ConvLSTM validation (Milestone complete) |
| **P1.3D** | 12 | 0.1 MB | Scientific correction & causal benchmark validation (Active/Accepted) |
| **P1.3B** | 13 | 0.08 MB | Amphan authentic satellite acquisition (Milestone complete) |
| **F2.2** | 10 | 0.05 MB | Pre-v3 TCIR & multichannel crop profiles |
| **F2.1** | 10 | 0.04 MB | Pre-v3 baseline audit & MOSDAC search |
| **F0** | 3 | 0.03 MB | Pre-v3 initial discovery & hardening |
| **F1.1** | 4 | 0.03 MB | Pre-v3 scientific reconciliation |
| **F1** | 4 | 0.02 MB | Pre-v3 data quality baseline |
| **VAYUMARG_3.0** | 3 | 0.02 MB | Product requirements, roadmap & risk registers |

---

## 3. Top 25 Largest Files in Repository

These 25 files account for the vast majority of disk footprint:

| # | Relative Path | Size (MB) | Category | Milestone | Git Status |
|---|---|---|---|---|---|
| 1 | `data/raw/satellite/insat_real/3SIMG_29NOV2024_2330_L1B_STD_V01R00.h5.part` | 294.812 MB | `other` | CROSS_MILESTONE | ignored_or_untracked |
| 2 | `data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` | 294.788 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 3 | `data/staging/satellite/mosdac_p13b/3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5` | 293.369 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 4 | `data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5` | 289.833 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 5 | `data/raw/satellite/insat_real/3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` | 288.985 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 6 | `data/raw/satellite/insat_real/3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5` | 288.487 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 7 | `data/raw/satellite/insat_real/3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5` | 287.648 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 8 | `data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` | 283.111 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 9 | `data/staging/satellite/mosdac_p13b/3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5` | 281.712 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 10 | `data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5` | 280.848 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 11 | `data/raw/satellite/insat_real/3RIMG_26MAY2024_1802_L1B_STD_V01R00.h5` | 280.643 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 12 | `data/staging/satellite/mosdac_p13b/3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5` | 277.428 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 13 | `data/raw/satellite/insat_real/3SIMG_25OCT2024_2330_L1B_STD_V01R00.h5` | 262.523 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 14 | `models/vayumarg/vision/satellite_cnn_best.pt` | 129.158 MB | `model_checkpoint` | CROSS_MILESTONE | ignored_or_untracked |
| 15 | `data/backups/vayumarg_pre_f1_1_backup.sql` | 40.123 MB | `other` | CROSS_MILESTONE | ignored_or_untracked |
| 16 | `data/raw/satellite/insat_real/3RIMG_27MAY2024_1915_L1B_STD_V01R00.h5.part` | 30.0 MB | `other` | CROSS_MILESTONE | ignored_or_untracked |
| 17 | `data/raw/ibtracs_ni_v04r01.csv` | 26.604 MB | `other` | CROSS_MILESTONE | ignored_or_untracked |
| 18 | `data/raw/ibtracs_ni_v04r01.csv.part` | 24.312 MB | `other` | CROSS_MILESTONE | ignored_or_untracked |
| 19 | `.playwright-mcp/console-2026-11-02T17-25-14-731Z.log` | 7.715 MB | `other` | CROSS_MILESTONE | ignored_or_untracked |
| 20 | `data/interim/tcir_nio_pilot.h5` | 5.209 MB | `raw_data` | CROSS_MILESTONE | ignored_or_untracked |
| 21 | `models/vayumarg/vision/satellite_convlstm_best.pt` | 4.152 MB | `model_checkpoint` | CROSS_MILESTONE | ignored_or_untracked |
| 22 | `vayumarg_noor2k26_submission.zip` | 2.219 MB | `other` | CROSS_MILESTONE | ignored_or_untracked |
| 23 | `reports/v3/scientific_asset_inventory.json` | 1.836 MB | `generated_artifact` | CROSS_MILESTONE | ignored_or_untracked |
| 24 | `data/processed/satellite/nasa_cyclone/sequences_manifest.json` | 1.67 MB | `data_manifest` | CROSS_MILESTONE | ignored_or_untracked |
| 25 | `models/vayumarg/track_gru_best.pt` | 1.649 MB | `model_checkpoint` | CROSS_MILESTONE | ignored_or_untracked |

---

## 4. Git Tracking & Cleanliness Audit

- **Tracked files:** 612
- **Modified working tree files:** 6
- **Untracked files:** 3
- **Ignored / other files:** 3032

### Untracked & Temporary Files Requiring Attention:
| File Path | Size (KB) | Category | Assessment |
|---|---|---|---|
| `data/manifests/p13d_review_closure_manifest.json` | 6.9 KB | `data_manifest` | Untracked candidate |
| `reports/v3/test_logs_integration.txt` | 3.34 KB | `generated_artifact` | Untracked candidate |
| `reports/v3/test_logs_unit.txt` | 8.41 KB | `generated_artifact` | Untracked candidate |

---

## 5. Worktree Boundary & Multi-Agent Safety

Worktree isolation was verified prior to executing any maintenance:
- Primary worktree: `C:/Users/astra/Desktop/Project/Vayumarg` (Active P1.3D/D.1 uncommitted files detected)
- P1.3F worktree: `C:/Users/astra/Desktop/Project/Vayumarg-p13f` (Track & intensity forecast)
- P1.3H worktree: `C:/Users/astra/Desktop/Project/Vayumarg-p13h` (Unified prototype integration)
- P1.3E worktree: `C:/Users/astra/Desktop/Project/Vayumarg_p13e` (Module A readiness)
- P1.3I worktree: `C:/Users/astra/Desktop/Project/Vayumarg-p13i` (Isolated maintenance branch)

**Invariance Check:** No writes, resets, or stage manipulations are performed against the primary worktree or any sibling agent worktree.

---

## 6. Recommendations for Repository Storage Hygiene

1. **Checkpoint Quarantine:** Model checkpoints (`models/*.pt`, 135 MB for CNN) should never be tracked directly in Git history. Ensure `.gitignore` continues to cover `models/**/*.pt`.
2. **Ephemeral Logs Cleanup:** Test execution outputs (`reports/v3/test_logs_*.txt`) are unreferenced temporary diagnostics. Recommend deletion upon owner approval.
3. **Staging & Hackathon Submission Pruning:** Byte-for-byte duplicate markdown files between `hackathon/` and `submission/` should be unified or archived.
4. **Documentation Indexing:** Instead of deep nesting and moving historical reports, provide a single high-speed deterministic search index (`manifests/docs_index.json`).