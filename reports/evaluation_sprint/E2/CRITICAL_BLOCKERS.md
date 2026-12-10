# VAYUMARG 4.0 — E2 Critical Blockers & Resolved Defects

## Resolved During E2 Verification
1. **`unified_v1.py` `BASE_DIR` Path Resolution Bug:** `Path(__file__).resolve().parent.parent.parent.parent` resolved to `src/` instead of repo root, causing `/v1/health` to report `module_a.checkpoint_verified: false` and `ml_models_available: []`. Fixed to `Path(__file__).resolve().parents[4]`.
2. **INSAT `MULTICHANNEL.h5` HDF5 Group Path:** `ExperimentalSatelliteRunner` initially looked only for top-level `TIR1`/`WV`, whereas `data/processed/satellite/crops/*_MULTICHANNEL.h5` stores calibrated Kelvin arrays under `coregistered/TIR-1` and `coregistered/WV`. Fixed to check `coregistered/TIR-1` and `coregistered/WV` first.

## Remaining Non-Blocking Limitations
1. **Cross-Sensor Domain Shift (TCIR -> INSAT):** `A1_resnet18_ir1` and `A3_resnet18_ir1_wv` are trained on TCIR (`JTWC_1min`) and remain `EXPERIMENTAL_CANDIDATE` until formal promotion.
2. **PostgreSQL Fallback Latency:** When PostgreSQL is unreachable or slow to respond, initial `get_db_session()` connection attempts add ~15–20s startup/fallback latency before using the offline IBTrACS demo cache.
