# VAYUMARG 4.0 — F1-HF Dataset Card Source Verification

**Status:** `F1_HF_DATASET_CARD_PUBLISHED`  
**Repository:** `https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive`  
**Pinned Data Revision:** `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`  
**Published Card Commit:** `a857cf0d5265fe77abb6dc50661322e8a2a3a752`

---

## 1. Source Verification Matrix

| Card Section / Claim | Verified Value | Canonical Source |
|---|---|---|
| Repository identity & privacy | `XrystalAbyss/Vayumarg-Research-Archive`, `repo_type="dataset"`, `private=True` | `HfApi.dataset_info` |
| Archived research file count & size | `2,563` files, `21,369,358,031` bytes, `2,554` LFS entries | `HfApi.dataset_info(files_metadata=True)` & [STORAGE_FINAL_ACCEPTANCE.json](../../../reports/evaluation_sprint/E3E_FINAL/STORAGE_FINAL_ACCEPTANCE.json) |
| Restricted raw MOSDAC exclusion | `350` files, `26,909,034,061` bytes on `D:\VAYUMARG_ARCHIVE\mosdac_raw\` only | [E3E_FINAL_HANDOFF.md](../../../reports/evaluation_sprint/E3E_FINAL/E3E_FINAL_HANDOFF.md) |
| Directory & format breakdown | `2,500` `.jpg`, `37` `.pt`, `6` `.pkl`, `9` `.csv`, `6` `.h5`, `4` `.npy`, `1` `.gz` | Remote HF `siblings` inventory |
| Cohorts & non-additive splits | TCIR (`3,204` / `75`), INSAT D0 (`203` / `17`), M4A (`55` / `8`), M4B (`180` / `19`), M5A/M5B (`69` / `7`; `50` / `5`) | [TRAINING_CORPUS_SUMMARY.json](../../../reports/evaluation_sprint/D0/TRAINING_CORPUS_SUMMARY.json), [M4A_FINAL_REPORT.md](../../../reports/evaluation_sprint/M4A/M4A_FINAL_REPORT.md), [M4B_FINAL_REPORT.md](../../../reports/evaluation_sprint/M4B/M4B_FINAL_REPORT.md), [M5B_FINAL_REPORT.md](../../../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md) |
| Frozen M5B metrics | `M3_A3`: `20.7280 kt`, `ExpB`: `18.1254 kt`, `ExpC`: `16.1828 kt`, `ExpC >=64 kt`: `23.2822 kt` | [M5B_FINAL_REPORT.md](../../../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md) |
| Frozen application tag & regression | `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967`); `752` collected, `731` passed, `0` failed, `21` skipped | [FINAL_FULL_REGRESSION.json](../../../reports/evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json) |
| `DataResolver` priority & MOSDAC block | Local `C:` -> External `D:\VAYUMARG_ARCHIVE` -> Private HF (`d53be691...`) | [resolver.py](../../../src/vayumarg/data/resolver.py) |

---

## 2. Licensing & Rights Review
- No blanket MIT, Apache-2.0, or CC license is claimed.
- Source-specific provenance (TCIR/NTU, NASA Competition, ISRO/MOSDAC INSAT-3DR derivatives, IBTrACS/JTWC/IMD) is documented, and derived INSAT assets remain restricted to private archival recovery and internal research.
