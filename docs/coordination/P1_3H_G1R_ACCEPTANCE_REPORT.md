# VAYUMARG 3.0 — GATE G1R ACCEPTANCE REPORT
## Scientific Regression Closure, Live Runtime Verification & Unified Prototype Acceptance

**Document ID:** `VAYUMARG-REL-3.0-G1R-REPORT`  
**Date:** November 15, 2026  
**Evaluation Lead:** Senior Release Engineer & Independent Scientific Verifier  
**Branch:** `feat/v3-p13h-unified-prototype`  
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`  
**Base Commit:** `08c1ea8`  
**G1 Benchmark Commit:** `36ed006`  
**Acceptance Status:** **PASS (GATE G1 ACCEPTED)**  

---

## 1. Executive Summary & Acceptance Decision

Gate G1 milestone for VAYUMARG 3.0 has undergone independent scientific integration verification and runtime stress testing. Critical scientific regressions identified in earlier reviews have been closed with mathematical rigor:

1. **Wind Conversion Regression Closure:** All universal scalar multipliers (`0.88`, `0.94`, `0.93`, `0.95`) have been completely removed from runtime inference engines, service logic, API endpoints, and user interfaces. The WMO/Harper 0.93 turbulence factor is properly contextualized as a boundary-layer marine spectral ratio between 1-minute and 10-minute winds, which cannot serve as an operational scalar conversion between 1-minute and 3-minute averaging periods.
2. **Model Attribution Correction:** Erroneous attribution of $-10.31$ kt (Biparjoy) and $-23.45$ kt (Amphan) errors to the satellite CNN has been corrected. Those numbers originated from ConvLSTM auxiliary intensity experiments. The authentic P1.3E CNN T3 benchmark outputs are now displayed with complete provenance:
   - **Biparjoy T3 (2023-06-12 23:58 UTC):** Native 1-min predicted wind 80.3 kt vs JTWC 1-min ground truth 85.0 kt (Native Error: **$-4.7$ kt**). IMD 3-min reference is 85.0 kt with explicit notice `DIRECTLY_COMPARABLE_JTWC_ONLY`.
   - **Amphan T3 (2020-05-19 23:58 UTC):** Native 1-min predicted wind 76.1 kt vs JTWC 1-min ground truth 98.0 kt (Native Error: **$-21.9$ kt**). IMD 3-min reference is 95.0 kt.
3. **Dual-Head Discrepancy Transparency:** The interface now detects and surfaces discrepancies between the CNN continuous regression head (e.g. 80.3 kt) and its 6-class softmax head (predicting $\ge 90$ kt), accompanied by an explicit cross-sensor domain transfer reality warning.
4. **Strict Temporal Causality:** Forecast inputs strictly satisfy $T \le T_0$. Ground-truth observations past $T_0$ are completely shielded from inference engines and revealed exclusively during retrospective evaluation.
5. **Robust Windows Startup:** `.\start_vayumarg.ps1 -Port 8000 -OpenReplay` reliably boots the application in detached mode with PID tracking, port conflict resolution, automatic `--app-dir src` path resolution, and full offline operation.

**Formal Milestone Status:** **PASS — GATE G1 OFFICIALLY ACCEPTED.**

---

## 2. Scientific Regression Verification Matrix

| Verification Aspect | Prior Flawed State | G1R Accepted State | Evidence & Verification Path |
| :--- | :--- | :--- | :--- |
| **Wind Standards & Conversions** | Code multiplied CNN 1-min output by $0.94$ to derive "IMD Equivalent" and mapped into official IMD categories. | Universal scalars strictly deleted. Continuous CNN output remains native 1-min sustained wind ($80.3$ kt, $76.1$ kt). Raw IMD 3-min is preserved as reference with `NOT DIRECTLY COMPARABLE` notice. | `tests/unit/test_p13h_replay_and_v1_api.py::test_wind_standard_regression_no_scalar_conversion`<br>`tests/unit/test_wind_conversion_regression.py::test_no_wmo_088_conversion_in_cnn_api` |
| **Biparjoy Intensity Attribution** | Attributed $-10.31$ kt error to CNN. | Disclosed that $-10.31$ kt came from ConvLSTM nowcasting. CNN native error is $-4.7$ kt (80.3 kt vs JTWC 85.0 kt). | `test_p13h_replay_and_v1_api.py::test_model_result_attribution_cnn_vs_convlstm`<br>`data/manifests/p13e_module_a_benchmark_manifest.json` |
| **Amphan Intensity Attribution** | Attributed $-23.45$ kt error to CNN. | Disclosed that $-23.45$ kt came from ConvLSTM nowcasting. CNN native error is $-21.9$ kt (76.1 kt vs JTWC 98.0 kt). | `test_p13h_replay_and_v1_api.py::test_model_result_attribution_cnn_vs_convlstm`<br>`data/manifests/p13e_module_a_benchmark_manifest.json` |
| **Dual-Head Consistency** | Silent mismatch between regression (80.3 kt) and 6-class bin ($\ge 90$ kt). | Explicit dual-head discrepancy banner in UI explaining that the 6-class head outputs category 5 while regression head outputs 80.3 kt. | `HistoricalReplayScreen.tsx`<br>`ReplayService.get_replay_step()` |
| **Temporal Leakage Shield** | Unverified filtering during timeline scrubbing. | Strict temporal shield: all fixes with $T > T_0$ are hidden from inference inputs. Verified origin fix and timeline consistency. | `test_p13h_replay_and_v1_api.py::test_temporal_leakage_causal_shield` |
| **Module B Baselines** | Hybrid model had severe intensity error (MAE 40.39 kt). | B1 Constant-Velocity Geodesic locked as primary track baseline ($35.32$ km mean error at +6h). B0 persistence for wind ($3.98$ kt MAE). | `test_module_b_forecast.py`<br>`data/manifests/p13f_forecast_evaluation_manifest.json` |

---

## 3. Real Integration State & Architecture

```
                                  VAYUMARG 3.0 RUNTIME ARCHITECTURE
                                  
     [ Client Browser: React 19 SPA / Vite 8 ]
                        │
                        ▼ (HTTP / REST)
     [ FastAPI Backend: port 8000 / lifespan ]
            ├── /v1/health             -> System Status, Sensor Readiness
            ├── /v1/storms/{id}        -> Authoritative Historical Tracks (Causal filter)
            ├── /v1/analysis           -> Module A Satellite Inference (Native 1-min)
            ├── /v1/forecast           -> Module B Geodesic / Learned Trajectories
            ├── /api/replay/step       -> Deterministic Replay Packet at T_0
            ├── /api/replay/timeline   -> Full Chronological Scrubber & Milestones
            └── /api/satellite/crop    -> Multichannel Kelvin Radiance PNG Renderer
                        │
         ┌──────────────┴──────────────┐
         ▼                             ▼
  [ Module A Engine ]           [ Module B Engine ]
  • ResNet-18 Dual-Head         • B1 Geodesic Extrapolation
  • 128x128 TIR-1 Imager        • B0 Stationary Persistence
  • SHA-256: 2613a63c...        • B2 Learned GRU Track
  • Zero-Shot INSAT-3DR         • WGS-84 Great-Circle Math
```

### Registered Model Adapters & Provenance

1. **Module A — Satellite CNN (`satellite_cnn`):**
   - **Architecture:** PyTorch ResNet-18 Dual-Head (Continuous Regression + 6-class Softmax).
   - **Resolution:** $128 \times 128$ pixels, single-channel IR.
   - **Checkpoint:** `models/satellite_cnn_best.pt` (Verified SHA-256: `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`).
   - **Status:** `VERIFIED_EXPERIMENTAL`.
   - **Operational Reality:** Trained on NOAA GOES Clean IR Band 13 (10.3 µm) under NOAA/JTWC 1-min wind labels; evaluated on ISRO INSAT-3DR TIR-1 (10.8 µm). Displays cross-sensor transfer notice.

2. **Module B — Track Forecaster (`constant_velocity_geodesic`):**
   - **Architecture:** Great-circle Vincenty/Karney forward geodesic propagation based on historical $T_{-6\text{h}} \to T_0$ velocity vector.
   - **Benchmarks:**
     - $+6\text{h}$: $35.32$ km mean track error.
     - $+12\text{h}$: $91.50$ km mean track error.
     - $+24\text{h}$: $182.10$ km mean track error.
   - **Status:** `PRIMARY_OPERATIONAL_BASELINE` (Outperforms learned GRU $42.19$ km at $+6\text{h}$).

---

## 4. Test Verification Suite

All tests executed using the worktree Python virtual environment (`.venv\Scripts\pytest.exe`):

```powershell
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\astra\Desktop\Project\Vayumarg-p13h
configfile: pyproject.toml

collected 36 items

tests/unit/test_p13h_replay_and_v1_api.py::test_v1_health_contract PASSED          [  2%]
tests/unit/test_p13h_replay_and_v1_api.py::test_v1_storms_with_leakage_filter PASSED [  5%]
tests/unit/test_p13h_replay_and_v1_api.py::test_v1_analysis_module_a PASSED        [  8%]
tests/unit/test_p13h_replay_and_v1_api.py::test_v1_forecast_module_b PASSED        [ 11%]
tests/unit/test_p13h_replay_and_v1_api.py::test_replay_scenarios_and_timeline PASSED [ 13%]
tests/unit/test_p13h_replay_and_v1_api.py::test_replay_step_deterministic_synchronization PASSED [ 16%]
tests/unit/test_p13h_replay_and_v1_api.py::test_replay_step_amphan PASSED         [ 19%]
tests/unit/test_p13h_replay_and_v1_api.py::test_satellite_image_rendering_by_filename PASSED [ 22%]
tests/unit/test_p13h_replay_and_v1_api.py::test_frontend_index_serving PASSED      [ 25%]
tests/unit/test_p13h_replay_and_v1_api.py::test_wind_standard_regression_no_scalar_conversion PASSED [ 27%]
tests/unit/test_p13h_replay_and_v1_api.py::test_model_result_attribution_cnn_vs_convlstm PASSED [ 30%]
tests/unit/test_p13h_replay_and_v1_api.py::test_temporal_leakage_causal_shield PASSED [ 33%]
tests/unit/test_wind_conversion_regression.py::test_no_wmo_088_conversion_in_cnn_api PASSED [ 36%]
tests/unit/test_wind_conversion_regression.py::test_cnn_transform_resolution_is_128 PASSED [ 38%]
tests/unit/test_wind_conversion_regression.py::test_convlstm_returns_dynamic_elapsed_time PASSED [ 41%]
tests/unit/test_wind_conversion_regression.py::test_model_registry_metadata_and_checksum_integrity PASSED [ 44%]
tests/unit/test_contracts.py::test_valid_data_source_contract PASSED              [ 47%]
tests/unit/test_contracts.py::test_source_asset_invalid_sha256 PASSED             [ 50%]
tests/unit/test_contracts.py::test_track_observation_contract_coordinate_validation PASSED [ 52%]
tests/unit/test_contracts.py::test_track_observation_utc_coercion PASSED          [ 55%]
tests/unit/test_modular_server_api.py::test_server_health_and_summary PASSED       [ 58%]
tests/unit/test_modular_server_api.py::test_server_storms_catalog_and_alias PASSED [ 61%]
tests/unit/test_modular_server_api.py::test_server_storm_detail_and_track PASSED  [ 63%]
tests/unit/test_modular_server_api.py::test_server_forecast_generation_with_dual_sids PASSED [ 66%]
tests/unit/test_modular_server_api.py::test_server_satellite_crops_and_metrics PASSED [ 69%]
tests/unit/test_module_b_forecast.py::test_classify_imd_category PASSED           [ 72%]
tests/unit/test_module_b_forecast.py::test_great_circle_distance_and_bearing_equator PASSED [ 75%]
tests/unit/test_module_b_forecast.py::test_longitude_wrap_distance_and_bearing PASSED [ 77%]
tests/unit/test_module_b_forecast.py::test_zero_displacement_stationary_storm PASSED [ 80%]
tests/unit/test_module_b_forecast.py::test_irregular_observation_intervals PASSED [ 83%]
tests/unit/test_module_b_forecast.py::test_missing_and_nonfinite_coordinates_filtered PASSED [ 86%]
tests/unit/test_module_b_forecast.py::test_insufficient_history_returns_unavailable PASSED [ 88%]
tests/unit/test_module_b_forecast.py::test_distant_fix_recency_rejection PASSED   [ 91%]
tests/unit/test_module_b_forecast.py::test_wind_averaging_period_and_intensity_baselines PASSED [ 94%]
tests/unit/test_module_b_forecast.py::test_hindsight_verification_geodesic_error PASSED [ 97%]
tests/unit/test_module_b_forecast.py::test_geojson_coordinate_ordering_rfc7946 PASSED [100%]

============================= 36 passed in 41.25s =============================
```

**Total Tests:** 36 | **Passed:** 36 | **Failed:** 0 | **Skipped:** 0.

---

## 5. Visual Evidence & Application Screenshots

Screenshots captured directly from the live operational application running on `http://127.0.0.1:8000`:

1. **`reports/v3/screenshots/01_biparjoy_full_replay_dashboard.png`**  
   *Full-view horizontal vertical slice of Cyclone BIPARJOY at G1 Benchmark fix (2023-06-13 00:00 UTC / 2023-06-12 23:58 UTC overpass). Shows interactive timeline scrubber, causal badge, offline geospatial track, 4-channel satellite radiance viewer, Module A intensity, Module B $+6/12/24$h forecast points, and retrospective verification table.*

2. **`reports/v3/screenshots/02_authentic_satellite_channel_viewer.png`**  
   *Close-up of the 4-channel spectral viewer rendering authentic ISRO INSAT-3DR multichannel crop (`BIPARJOY_20230612_2358_MULTICHANNEL.h5`). Displays channel tabs (TIR-1, TIR-2, WV, MIR), acquisition timestamp, grid extent ($201 \times 201$ px, $804 \times 804$ km), and sensor provenance.*

3. **`reports/v3/screenshots/03_module_a_intensity_estimation.png`**  
   *Module A intensity card demonstrating scientific accuracy: predicted native 1-min wind ($80.3$ kt), predicted 1-min class ($\ge 90$ kt), JTWC 1-min ground truth ($85.0$ kt) with native error ($-4.7$ kt), observed IMD 3-min reference with direct comparison warning, dual-head discrepancy banner, and cross-sensor transfer reality notice.*

4. **`reports/v3/screenshots/04_module_b_multihour_forecast.png`**  
   *Module B forward forecasting card displaying $+6$h ($21.20^\circ$N, $66.60^\circ$E), $+12$h ($21.80^\circ$N, $66.19^\circ$E), and $+24$h ($22.99^\circ$N, $65.37^\circ$E) track extrapolations with uncertainty radii and official IMD wind categories.*

5. **`reports/v3/screenshots/05_retrospective_verification_table.png`**  
   *Hindsight evaluation table reporting verified Great-Circle Haversine track errors ($35.32$ km at $+6$h, $91.50$ km at $+12$h, $182.10$ km at $+24$h) against retrospective ground-truth fixes.*

6. **`reports/v3/screenshots/06_scientific_conventions_modal.png`**  
   *Scientific conventions dialog in the UI detailing the physical reasons why universal scalar conversions are invalid across turbulent marine boundary layers, explaining the dual-head CNN architecture, and clarifying the provenance of ConvLSTM vs CNN error statistics.*

7. **`reports/v3/screenshots/07_amphan_super_cyclone_replay.png`**  
   *Complete replay state for Super Cyclone AMPHAN at benchmark overpass (2020-05-19 23:58 UTC). Displays native 1-min prediction ($76.1$ kt) vs JTWC ($98.0$ kt) with authentic error ($-21.9$ kt) and B1 geodesic track propagation toward West Bengal coastline.*

---

## 6. Windows Execution Instructions

To run the application cleanly on any Windows machine:

```powershell
# In PowerShell (Run as Administrator or standard user with script execution rights)
cd C:\Users\astra\Desktop\Project\Vayumarg-p13h

# Launch application and open Replay workspace directly
powershell.exe -ExecutionPolicy Bypass -File .\start_vayumarg.ps1 -Port 8000 -OpenReplay

# To shut down cleanly when demonstration is complete
powershell.exe -ExecutionPolicy Bypass -File .\scripts\stop_vayumarg.ps1
```

### Preflight Verification Highlights:
- **Zero Pre-existing Process Required:** `start_vayumarg.ps1` detects port collisions, terminates orphaned instances if `-ForceRestart` is supplied, and validates PID ownership.
- **Offline Reliability:** If PostgreSQL is offline, system automatically operates against the bundled `data/demo_cache` JSON archive (104,374 fixes) with full fidelity.
- **Offline Map:** Uses self-contained keyless SVG WGS-84 vector tiles with zero third-party network tile dependencies.

---

## 7. Blockers & Next Steps for Gate G2 (Nov 24)

### Current Blockers
- **None.** Gate G1 requirements and scientific regression closure are 100% satisfied.

### Top 3 Highest-Value Priorities for Gate G2
1. **Module A Final Model Freeze & Decision (Nov 21):** Evaluate whether P1.3E provides an improved fine-tuned checkpoint on INSAT-3DR or whether the ResNet-18 IR zero-shot model remains frozen as `VERIFIED_EXPERIMENTAL`.
2. **Module B Forward Model Selection (Nov 21):** Formalize B1 Constant-Velocity Geodesic as the default operational model while retaining B2 GRU as an experimental research comparison; ensure hybrid residual intensity is permanently disabled.
3. **Internal University Release Freezing (Nov 24):** Complete end-to-end user manual, packaging verification, performance profiling under demonstration load, and tag release candidate `v3.0.0-rc2`.
