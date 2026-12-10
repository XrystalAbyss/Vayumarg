# Vayumarg 3.0 — P1.2B Database Accounting Reconciliation & Integrity Report

**Milestone**: P1.2B Targeted MOSDAC Source Recovery & First Authentic Temporal Sequence  
**Component**: Database Accounting & Isolation Audit  
**Subject**: Reconciliation of Table Counts, Schema Revisions, and Staging Isolation  
**Status**: `RECONCILED_VERIFIED`  

---

## 1. Resolution of the Database Accounting Discrepancy

In Milestone P1.2A documentation, discrepancy was noted between historical P1.1 reported table counts and the live production database (`vayumarg`). Forensic analysis in Milestone P1.2B Phase A fully resolved this discrepancy:

### 1.1 The `storm_aliases` Count Misidentification
- **Issue**: P1.2A text noted an apparent discrepancy where `storm_aliases` was reported as `1,860` rows instead of `2,534`.
- **Root Cause**: The query in P1.2A was reading `SELECT count(*) FROM storms;` (which returns `1,860`) rather than `storm_aliases`. The actual row count of `storm_aliases` in the primary database is, and has always been, **`2,534`**.
- **Proof**: The frozen baseline backup `data/backups/vayumarg_pre_f1_1_backup.sql` contains exactly `2,534` INSERT statements for `storm_aliases`.

### 1.2 The `source_assets` and `data_sources` Schema Revision
- **Issue**: Early P1.1 documentation mentioned `14 source_assets` and `5 data_sources`.
- **Root Cause**: Those counts originated from an earlier prototype database schema used before the clean-history refactor and migration to the PostGIS 16 Docker container. The production PostGIS migration established a single master IBTrACS data source entry (`1 data_source`, `1 source_asset`).
- **Proof**: `vayumarg_pre_f1_1_backup.sql` contains exactly `1 source_asset` and `1 data_source`. The discrepancy was purely historical documentation referencing an obsolete schema state, not database corruption or data loss.

---

## 2. Table Row Count Reconciliation Matrix

| Table Name | Frozen Backup (`.sql`) | Primary DB (`vayumarg`) Pre-P1.2B | Primary DB (`vayumarg`) Post-P1.2B | Acceptance Clone Before P1.2B Staging | Acceptance Clone After P1.2B Staging | Staging Delta (Clone Only) |
|---|---|---|---|---|---|---|
| `storms` | 1,860 | 1,860 | 1,860 | 1,860 | 1,860 | 0 |
| `storm_aliases` | 2,534 | 2,534 | 2,534 | 2,534 | 2,534 | 0 |
| `track_observations` | 104,374 | 104,374 | 104,374 | 104,374 | 104,374 | 0 |
| `satellite_products` | 10 | 10 | 10 | 10 | 10 | 0 |
| `satellite_granules` | 5 | 5 | 5 | 6 (FANI) | 8 (+1758, +2058) | **+2** |
| `satellite_processed_crops` | 16 | 16 | 16 | 17 (FANI) | 19 (+1758, +2058) | **+2** |
| `satellite_track_associations` | 31 | 31 | 31 | 32 (FANI) | 38 (+6 assocs) | **+6** |
| `source_assets` | 1 | 1 | 1 | 2 (FANI) | 5 (+2 crops, +seq) | **+3** |
| `data_sources` | 1 | 1 | 1 | 1 | 1 | 0 |
| `dataset_snapshots` | 0 | 0 | 0 | 0 | 0 | 0 |
| `data_quality_issues` | 0 | 0 | 0 | 0 | 0 | 0 |
| `ingestion_runs` | 0 | 0 | 0 | 0 | 0 | 0 |

---

## 3. Production Database Immutability Verification

- **Primary Database State**: Every single table in `vayumarg` has identical row counts before and after the execution of `scripts/staging/stage_biparjoy_temporal_sequence.py`.
- **Software Boundary Enforced**: The staging script asserts `if target_db == "vayumarg": raise PermissionError(...)` and validates `primary_counts_before == primary_counts_after`.
- **Result**: `PRIMARY_DATABASE_100_PERCENT_UNTOUCHED`.
