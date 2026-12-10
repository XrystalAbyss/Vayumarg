# Third-Party Data Notices & Attribution Boundaries

The VAYUMARG [MIT License](LICENSE) applies **solely** to original VAYUMARG source code, scripts, configuration templates, and project-authored documentation. It does **not** grant redistribution, sublicensing, or commercial rights over any third-party datasets, satellite products, best-track catalogs, derived crops, or trained model weights referenced or resolved by VAYUMARG.

Temporary public availability of Hugging Face dataset repositories for academic review does **not** supersede upstream provider terms or confer open redistribution licenses onto restricted files.

---

## 1. ISRO / MOSDAC Satellite Data (`INSAT-3DR` & `INSAT-3DS`)

- **Products:** Level-1B Standard (`3RIMG_L1B_STD`) and Level-1C Sector Geo-Referenced (`3RIMG_L1C_SGP`) Imager granules (`350` raw files, `26,909,034,061` bytes stored external-only at `D:\VAYUMARG_ARCHIVE\mosdac_raw\`), plus calibrated INSAT crop HDF5 archives (`insat_l1c_crops_*.h5`) and derived L1B NumPy tensors.
- **Dissemination Policy:** Governed by **MOSDAC Data Dissemination Guidelines (Section 4)** (`https://mosdac.gov.in`). Users are prohibited from reselling or redistributing raw satellite data products acquired from MOSDAC absent an explicit formal agreement with SAC/ISRO.
- **Public Exclusion:** Raw MOSDAC granules are permanently excluded from both GitHub and Hugging Face. INSAT-3DR crop thumbnails (`34` files) remain withheld from this public GitHub repository.
- **Mandatory Attribution:** *Data Source: MOSDAC/SAC/ISRO, https://mosdac.gov.in*

## 2. NTU TCIR Benchmark (`BoyoChen/TCIR`)

- **Source:** Chen, B., Chen, B.-F., & Lin, H.-T. (2018), *Rotation-blended CNNs on a new open dataset for tropical cyclone image-to-intensity regression* (ACM SIGKDD, DOI: `10.1145/3219819.3219926`); Chen et al. (2019), *Weather and Forecasting* (DOI: `10.1175/WAF-D-18-0136.1`), built on NOAA GridSat and CMORPH observations.
- **Permission Boundary:** The upstream `BoyoChen/TCIR` repository's MIT license applies to benchmark software code; packaged HDF5 archives (`TCIR-CPAC_IO_SH.h5`, `tcir_io_clean.h5`) carry unverified downstream bulk-redistribution terms (`PERMISSION_UNVERIFIED`) outside academic benchmarking.

## 3. NASA IMPACT Tropical Cyclone Wind Estimation Competition Dataset

- **Source:** Maskey, M., Ramachandran, R., Gurung, I., Freitag, B., Ramasubramanian, M., & Miller, J., *Tropical Cyclone Wind Estimation Competition Dataset*, Version 1.0, Radiant MLHub (DOI: `10.34911/rdnt.xs53up`).
- **License:** Creative Commons Attribution 4.0 International (**CC-BY-4.0**). Attribution to NASA IMPACT / Radiant MLHub is required when reusing derived frames or contact sheets.

## 4. NOAA / NCEI IBTrACS Version 4.01 & IMD RSMC New Delhi

- **IBTrACS Source:** Gahtan, J., Knapp, K. R., Schreck, C. J., Diamond, H. J., Kossin, J. P., & Kruk, M. C. (2024), *International Best Track Archive for Climate Stewardship (IBTrACS) Project, Version 4.01*, NOAA NCEI (DOI: `10.25921/82ty-9e16`), and Knapp et al. (2010), *BAMS* (DOI: `10.1175/2009BAMS2755.1`). **Status:** U.S. Government Public Domain with required academic citation.
- **IMD Attribution:** `NEWDELHI_WIND` (`3-minute` sustained wind) and North Indian Ocean cyclonic classifications originate from the **India Meteorological Department (IMD) — Regional Specialised Meteorological Centre (RSMC), New Delhi** (`https://rsmcnewdelhi.imd.gov.in/`). JTWC (`1-min`) and IMD (`3-min`) observations are preserved as strictly separate non-comparable conventions.

## 5. Model Checkpoints (`.pt` / `.pkl`)

- All `49` local production/research checkpoints (`models/vayumarg/`) and `43` candidate checkpoints combine pretraining and adaptation across mixed datasets without an overarching downstream weight redistribution license. Binaries are excluded from this public GitHub repository.
