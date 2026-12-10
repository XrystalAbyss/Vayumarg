# VAYUMARG 4.0 — Phase E2.2 Scientific Integrity & Evaluation Evidence Report

**Generated (UTC):** 2026-11-29  
**Final Verdict:** `E2_2_SCIENTIFIC_INTEGRITY_READY`

---

## Executive Summary

Phase E2.2 repaired all scientific integrity, wind-source provenance, model-selection attribution, and evaluation-evidence gaps identified by the independent audit while preserving all 42 production checkpoints and 17 candidate checkpoints.

1. **Gate 1 — Wind Source Provenance (`SOURCE_PROVENANCE_REPAIR.json`):**
   - `load_storm_from_ibtracs_csv` now reads `NEWDELHI_WIND` (col 78), `SUBBASIN` (col 4), `TRACK_TYPE` (col 13), and `IFLAG` (col 16).
   - `CycloneService.get_storm` preserves `source_agency` and `source_column` from PostgreSQL `TrackObservation` rows.
   - `ReplayService.get_replay_step` no longer overwrites observation provenance with caller `agency`; `ExperimentalWindRunner` strictly requires verified `IMD:NEWDELHI_WIND:3-min` lineage and rejects `USA_WIND`, mixed-agency, or unknown-source inputs with `INCOMPATIBLE_WIND_SOURCE`.

2. **Gate 2 — Forecast Model Selection & Attribution (`MODEL_SELECTION_RUNTIME_AUDIT.json`):**
   - `ReplayStepRequest` now accepts and forwards `wind_model_id` (`w0_persistence`, `imd_lgbm`, `imd_compact_gru`).
   - Eliminated silent fallback on unknown `model_id` (returns `400`/`422`) and fixed the `track_hybrid_residual` → `hybrid_residual` alias mismatch so B3 genuinely executes when selected.
   - Added `requested_model_id`, `resolved_model_id`, `executed_model_id`, `checkpoint_sha256`, `requested_wind_model_id`, and `executed_wind_model_id`.

3. **Gate 3 — Satellite Availability (`SATELLITE_AVAILABILITY_AUDIT.json`):**
   - Preserved `BIPARJOY` `23:58` scan-end rejection at `00:00Z` (`2058` selected) and `REMAL` `18:02Z`/`18:10Z` scan-end behavior.
   - Added `scan_start_time_utc`, `scan_end_time_utc`, `product_creation_time_utc`, and `availability_status` (`RETROSPECTIVE_ARCHIVAL_ANALYSIS` vs `OPERATIONAL_INGEST_VERIFIED`).

4. **Gate 4 — Scientific Claim Corrections (`SCIENTIFIC_CLAIM_CORRECTIONS.md`):**
   - Removed `0.93`/`0.95` scalar 1-min→3-min conversion in `ModuleAInferenceService` (`imd_wind_equivalent_range_knots = None`).
   - Removed hardcoded `±8 kt` confidence intervals in `unified_v1.py` and `replay_service.py` (`confidence_interval_knots = None`).
   - Tagged illustrative track radii in `trajectory_engine.py` as `ILLUSTRATIVE_HEURISTIC_UNVALIDATED`.

5. **Gate 5 & 6 — Reproducible Paired & Matched INSAT Evidence (`M2_PAIRED_MODEL_EVALUATION.json`, `INSAT_MATCHED_TRANSFER_EVALUATION.json`):**
   - **Module A (`427` frames / `11` storms):** `A1 - A3` paired diff = `+0.004 kt`, 95% CI `[-0.998, +0.936] kt` (no superiority).
   - **Module B (`+6h`: `1,194`/`59`, `+12h`: `1,044`/`49`, `+24h`: `918`/`53`):** `CompactGRU` beats `LightGBM` at `+6h` (`2.955` vs `3.144 kt`), `LightGBM` beats `CompactGRU` at `+24h` (`8.863` vs `9.983 kt`); `LightGBM` 3 seeds produce identical predictions (`0.0 kt` diff).
   - **Matched 49-crop INSAT Test (`3` storms, incl. 1-frame storm `2023129N08091`):** Zero-shot `26.587 kt` vs Fine-tuned `13.905 kt`, paired diff `-12.682 kt`, 95% CI `[-16.340, +0.253] kt` (not statistically significant at storm level; remains `EXPERIMENTAL`).
