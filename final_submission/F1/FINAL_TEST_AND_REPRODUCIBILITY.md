# VAYUMARG 4.0 — Final Test & Reproducibility Evidence

**Status:** `F1_EVIDENCE_PACKAGE_READY`  
**Frozen Commit:** `b843ed0c934433ab7e1f7d92715dec6d06d5c967`  
**Frozen Tag:** `v4.0.0-research-demo-rc1` (`aba90f3bc3baab9e923e678e80c3a140e7bcb721`)

---

## 1. Final Full Regression Suite (`FINAL_FULL_REGRESSION.json`)

- **Command:** `.venv\Scripts\pytest.exe tests/ -q`
- **Environment:** `vayumarg-postgis` healthy on `127.0.0.1:5433` + `D:\VAYUMARG_ARCHIVE\` connected.
- **Result:** **`752 collected, 731 passed, 0 failed, 21 skipped, 0 xfailed`** in **`293.38s` (`0:04:53`)** ([FINAL_FULL_REGRESSION.json](../../reports/evaluation_sprint/E3E_FINAL/FINAL_FULL_REGRESSION.json)).

### Breakdown of the 21 Skipped Tests (Exact Observed Causes)
All 21 skips are environment/fixture guards for legacy local `C:` pilot paths that were intentionally offloaded or never staged locally after S1-E:

| Test File | Skipped | Recorded Reason in Test Guards |
|---|---:|---|
| [test_real_hdf5_multichannel.py](../../tests/integration/test_real_hdf5_multichannel.py) | `4` | `@pytest.mark.skipif` guards on local HDF5 crop/granule paths |
| [test_f2_4_gate_c_readiness.py](../../tests/unit/test_f2_4_gate_c_readiness.py) | `1` | `skipif` (`DANA HDF5 file not present on disk` / `pytest.skip`) |
| [test_p12a_insat_pilot.py](../../tests/unit/test_p12a_insat_pilot.py) | `3` | `skipif` (`FANI`/`TAUKTAE` raw granule / crop / `insat_real` dir not on `C:`) |
| [test_p12b_biparjoy_temporal.py](../../tests/unit/test_p12b_biparjoy_temporal.py) | `4` | `skipif` (`TAUKTAE` / `BIPARJOY` raw granules / crops not on `C:`) |
| [test_p13b_amphan_acquisition.py](../../tests/unit/test_p13b_amphan_acquisition.py) | `5` | `pytest.skip` (local `C:` ledger/granule/crop/derived paths absent) |
| [test_tcir_adapter.py](../../tests/unit/test_tcir_adapter.py) | `4` | `pytest.skip` (`Pilot file missing`) |

---

## 2. Live Application, Browser & Integrity Verification

- **Live API & Launcher (`verify_e3e_live.py` & [FINAL_BROWSER_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/FINAL_BROWSER_ACCEPTANCE.json)):**
  - `start_vayumarg.ps1` start & `-ForceRestart` passed; clean shutdown verified.
  - Satellite Laboratory: `BIPARJOY` `satellite_cnn` (`70.1 kt`), `BIPARJOY ExpC` (`422 INCOMPATIBLE_INPUT` on L1B), `ASANI ExpC` L1C (`37.9 kt`).
  - Historical Replay: `BIPARJOY`, `REMAL`, and `TAUKTAE` verified across `w0_persistence`, `imd_lgbm`, and `imd_compact_gru`.
  - Data Module ([DATA_MODULE_FINAL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/DATA_MODULE_FINAL_ACCEPTANCE.json)): `6` dataset profiles, `9` model entries, `ExpC` `16.1828 kt`, `0` console errors/warnings in Playwright browser acceptance.
- **49 Checkpoint SHA-256 Integrity ([MODEL_AND_EVIDENCE_INTEGRITY.json](../../reports/evaluation_sprint/E3E_FINAL/MODEL_AND_EVIDENCE_INTEGRITY.json)):**
  - `42` production/registry checkpoints + `6` M4B finalists + `1` M3 reference verified intact (`0` mutations).
- **Scientific Causality & Product Compatibility:**
  - Suite B Earth-fixed evaluation, `+6h/+12h/+24h` horizon cap, `1-min` vs `3-min` separation (`0.88` factor banned), and L1C-vs-L1B gating enforced by unit and integration tests.

---

## 3. Archival & Recovery Reproducibility

- **Private Hugging Face Archive:** `XrystalAbyss/Vayumarg-Research-Archive` (`private=True`), pinned at `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` (`2,563` research files).
- **External Drive Archive (`D:\VAYUMARG_ARCHIVE\`):** `2,563` `hf_research` files + `350` restricted `mosdac_raw` files (`WDC WD50 00LPLX-75ZNTT0`, NTFS).
- **Source Recovery Bundle ([RECOVERY_BUNDLE_VERIFICATION.json](../../reports/evaluation_sprint/E3E_FINAL/RECOVERY_BUNDLE_VERIFICATION.json)):**
  - Path: `D:\VAYUMARG_ARCHIVE\recovery\vayumarg_v4.0.0-research-demo-rc1.bundle` (`41,121,984` bytes).
  - Verified with `git bundle verify` (`is okay`, 3 refs: `HEAD`, `refs/heads/research/v4-scientific-baselines`, `refs/tags/v4.0.0-research-demo-rc1`, complete history, excludes secrets and offloaded datasets).
