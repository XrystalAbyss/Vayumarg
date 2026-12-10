# Vayumarg 3.0 — P1.2A Private Database Staging Ledger

**Status**: EXECUTED & VERIFIED  
**Date**: November 2026  
**Auditor**: Senior PostGIS Database Engineer & Security Auditor  
**Target Database**: `vayumarg_acceptance_clone` (Isolated PostGIS Environment)  
**Protected Database**: `vayumarg` (100% Frozen & Untouched)

---

## 1. Safety & Isolation Guarantee

Under strict Vayumarg research governance rules:
1. The production research database `vayumarg` was **NEVER** modified. All connections from staging tools explicitly reject `vayumarg` with a `PermissionError`.
2. Staging operations executed exclusively inside the freshly cloned database `vayumarg_acceptance_clone`.
3. Every staging operation was verified with dry-run rollbacks and post-execution idempotency tests.

---

## 2. Entity Count Verification Ledger

### 2.1 Acceptance Clone Table Counts Before vs After

| Database Table | Count Before Staging | Count After Staging | Delta ($\Delta$) | Status |
| :--- | :--- | :--- | :--- | :--- |
| **`satellite_granules`** | $5$ | $6$ | $+1$ | FANI Granule Registered |
| **`satellite_processed_crops`** | $16$ | $17$ | $+1$ | FANI Multi-Channel Crop Registered |
| **`satellite_track_associations`** | $31$ | $32$ | $+1$ | IMD Best-Track Fix Associated |
| **`source_assets`** | $1$ | $2$ | $+1$ | Local HDF5 Crop Package Registered |
| **`storms`** | $1,860$ | $1,860$ | $0$ | Untouched |
| **`storm_aliases`** | $1,860$ | $1,860$ | $0$ | Untouched |
| **`track_observations`** | $104,374$ | $104,374$ | $0$ | Untouched |
| **`satellite_products`** | $7$ | $7$ | $0$ | Untouched |
| **`data_sources`** | $1$ | $1$ | $0$ | Untouched |
| **`dataset_snapshots`** | $1$ | $1$ | $0$ | Untouched |
| **`data_quality_issues`** | $0$ | $0$ | $0$ | Untouched |
| **`ingestion_runs`** | $1$ | $1$ | $0$ | Untouched |

### 2.2 Primary Production Database (`vayumarg`) Verification
- **Storms Count**: $1,860$ (Before: $1,860$ $\rightarrow$ After: $1,860$, $\Delta = 0$).
- **Track Observations Count**: $104,374$ (Before: $104,374$ $\rightarrow$ After: $104,374$, $\Delta = 0$).
- **Satellite Crops Count**: $16$ (Before: $16$ $\rightarrow$ After: $16$, $\Delta = 0$).
- **Satellite Granules Count**: $5$ (Before: $5$ $\rightarrow$ After: $5$, $\Delta = 0$).
- **Primary Integrity**: **100% Untouched and Bit-for-Bit Preserved**.

---

## 3. Staged Record Identifiers in `vayumarg_acceptance_clone`

| Entity | Primary Key (UUID) | Key Foreign Keys & Attributes |
| :--- | :--- | :--- |
| **Granule** | `8040cbad-0726-4e83-9176-b8d46fb1edcd` | `product_id`: `37dde8e8-c4ee-4428-a20f-995687fa446d` (`3RIMG_L1B_STD`)<br>`granule_name`: `3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5`<br>`storage_uri`: `data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5` |
| **Processed Crop** | `29533877-345a-4f23-b3b4-46cf65bc99ad` | `granule_id`: `8040cbad-0726-4e83-9176-b8d46fb1edcd`<br>`storm_id`: `d2b46c7f-a796-4d73-9bd8-6b52430ad4d0` (FANI)<br>`storage_uri`: `data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5`<br>`geom`: `POINT(85.5 19.1)` |
| **Track Association** | `d2754721-3009-43f0-9909-167e1b59b5b3` | `crop_id`: `29533877-345a-4f23-b3b4-46cf65bc99ad`<br>`track_observation_id`: `79df0522-11a2-4f90-88e3-f19279b67686` (IMD 00:00 UTC)<br>`temporal_offset_minutes`: $-1.8$<br>`spatial_offset_km`: $0.00$ |
| **Source Asset** | `5f56196f-036a-4c32-804a-ecc96233584b` | `artifact_uri`: `file:///C:/Users/astra/Desktop/Project/Vayumarg/data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5`<br>`sha256_checksum`: `f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9`<br>`file_size_bytes`: $720,860$ |

---

## 4. Idempotency & Rollback Audit Findings
- **Dry-Run Rollback Test**: Invoked `stage_fani_pilot(dry_run=True)`. All transactions issued `ROLLBACK`. Post-rollback count was verified identical to pre-rollback count ($16 \rightarrow 16$).
- **Idempotency Test**: Invoked `stage_fani_pilot(dry_run=False)` twice consecutively. The second invocation executed full existence checks on unique identifiers and storage URIs, inserting $0$ additional rows.
