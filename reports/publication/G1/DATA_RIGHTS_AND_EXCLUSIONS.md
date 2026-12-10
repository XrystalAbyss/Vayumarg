# VAYUMARG 4.0 — Data Rights, Licensing & Exclusions (Gates 2, 3, 7)

---

## 1. Software vs. Third-Party Asset Licensing Separation

- **Codebase License ([LICENSE](../../../LICENSE)):** MIT License granted for VAYUMARG source code, scripts, configuration templates, and project-authored documentation (`Copyright (c) 2026 Ishaan Goyal (XrystalAbyss) and VAYUMARG Contributors`).
- **Explicit Third-Party Data Exclusion:** The MIT License does **not** grant redistribution, commercial, or derivative rights over:
  1. ISRO / MOSDAC INSAT-3DR / INSAT-3DS Level-1B (`3RIMG_L1B_STD`) and Level-1C (`3RIMG_L1C_SGP`) granules and derived multichannel crops (`D:\VAYUMARG_ARCHIVE\mosdac_raw\`: `350` files, `26,909,034,061` bytes).
  2. TCIR (NTU) HDF5 archives and metadata (`TCIR-CPAC_IO_SH.h5`, `tcir_io_clean.h5`).
  3. NASA Tropical Cyclone Wind Estimation Competition datasets.
  4. NOAA / NCEI IBTrACS v04r01 (U.S. Public Domain), JTWC `USA_WIND` (`1-min`), and IMD RSMC New Delhi `NEWDELHI_WIND` (`3-min`) best-track observations.
  5. Trained/adapted model checkpoints (`.pt` / `.pkl` — `49` local checkpoints + archived candidates).

---

## 2. Public GitHub Exclusions Implemented on `release/v4-github-evaluation`

- **Binary & Data Files (never tracked on `HEAD`):** `0` `.h5`, `.hdf5`, `.nc`, `.pt`, `.pth`, `.pkl`, `.ckpt`, `.sql`, `.sqlite`, `.env`, or `.part` files.
- **Untracked & `.gitignore`-protected INSAT Imagery Previews (`34` files removed from Git index in `eeb662b`, preserved locally):**
  - `reports/v3/p15c_derived/p15c_channel_gallery.png` (`2.39 MB`)
  - `reports/scientific/v4_3b/insat_multichannel_contact_sheet.png` (`1.24 MB`)
  - `32` INSAT Satellite Laboratory / Gallery / Trajectory UI screenshots displaying rendered ISRO/MOSDAC INSAT-3DR crop thumbnails (`docs/demo/assets/screenshots/g24a_08..10*`, `docs/demo/layout_evidence/laboratory-*`, `reports/demo/final_presentation_shots/*-image-laboratory.png`, `*-main-satlab.png`, `*-main-traj.png`, `reports/demo/rc*/*gallery*`, `rc1_shots/02-03*`, `reports/demo/shots/03,05,v2-02*`, `reports/evaluation_sprint/E2/screenshots/03,04*`, `E2_1/*`, `E3A/*`, `E3B/*`).
- **Permitted Visual Previews Retained:**
  - Non-INSAT UI screenshots (`docs/demo/assets/screenshots/01_atlas_landing_screen.png`, `docs/screenshots/forecast_lab_1920x1080.png`, `reports/demo/final_presentation_shots/1920-main-modelobs.png`, `1920-main-evidence.png`, `docs/screenshots/ai_model_lab_release_ledger.png`, `reports/demo/final_system_audit/1920-01-overview.png`) — visually inspected and verified free of ISRO MOSDAC imagery and personal paths.
  - NASA Competition contact sheet `docs/evidence/nasa_training_dataset_contact_sheet.png` (DrivenData / NASA IMPACT, non-MOSDAC).
- **Private Storage Tiers Preserved:**
  - Private Hugging Face dataset `XrystalAbyss/Vayumarg-Research-Archive` remains strictly `private=True` (pinned revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`, README card `a857cf0d5265fe77abb6dc50661322e8a2a3a752`).
  - Raw MOSDAC stays exclusively on `D:\VAYUMARG_ARCHIVE\mosdac_raw\`.
