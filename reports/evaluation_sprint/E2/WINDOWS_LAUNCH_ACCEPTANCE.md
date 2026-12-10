# VAYUMARG 4.0 — Windows One-Click Launcher Acceptance (Gate 6)

**Launcher Tested:** `demo\Launch-Vayumarg-Demo.ps1 -NoBrowser -ForceRestart -Detach` (delegating to `start_vayumarg.ps1` and `Launch-Vayumarg.bat`)

## Preflight & Startup Checks
- `[PASS]` Python environment (`3.12.10`)
- `[PASS]` FastAPI dependencies (`fastapi`, `uvicorn`, `h5py`, `numpy`, `pandas`, `PIL`)
- `[PASS]` Satellite assets (`17` authentic INSAT HDF5 crops verified)
- `[PASS]` Historical dataset (offline IBTrACS archive, 4 demo storms cached)
- `[PASS]` Frontend build (`frontend/dist/` built via `tsc -b && vite build` in 27.64s)
- `[PASS]` Runtime port validation (`127.0.0.1:8000`)
- `[PASS]` Application readiness (`http://127.0.0.1:8000/` live, `Data mode: POSTGRESQL / OFFLINE CACHE`)

## Clean Restart & Reuse Verification
- Initial detached launch spawned Uvicorn (`server_stderr.log`: `Application startup complete. Uvicorn running on http://127.0.0.1:8000`).
- Subsequent invocation cleanly detected and reused the healthy Vayumarg instance (`Application readiness`, exit code `0`).
