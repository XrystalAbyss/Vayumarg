# VAYUMARG 3.0 — P1.3H Windows Launch & Demo Guide
**Milestone:** Gate G1 Operational Demonstration & Evaluation Procedure  
**Author:** Antigravity Release Integration Owner (Session P1.3H)  
**Date:** November 15, 2026  
**Environment:** Windows 10 / 11, PowerShell 5.1+, Python 3.12 (Virtual Environment)  

---

## 1. Quick Start

Open PowerShell, navigate to the worktree, and launch Vayumarg:

```powershell
Set-Location C:\Users\astra\Desktop\Project\Vayumarg-p13h
.\start_vayumarg.ps1 -OpenReplay
```

The script will automatically:
1. Verify Python 3.12 virtual environment at `.venv\Scripts\python.exe`.
2. Verify required scientific dependencies (`fastapi`, `uvicorn`, `h5py`, `numpy`, `pandas`, `PIL`, `torch`).
3. Check authentic INSAT-3DR/3DS HDF5 telemetry crops in `data\processed\satellite\crops`.
4. Validate offline demonstration cache fallback in `data\demo_cache`.
5. Launch the FastAPI server on `http://127.0.0.1:8000`.
6. Open your default browser directly to the **Historical Cyclone Replay** workspace.

To stop the server cleanly, press `Ctrl+C` in the PowerShell window, or run:
```powershell
powershell -File scripts\stop_vayumarg.ps1
```

---

## 2. Command-Line Options

`start_vayumarg.ps1` supports the following execution flags:

| Parameter | Type | Default | Description |
| :--- | :---: | :---: | :--- |
| `-Port` | Integer | `8000` | Custom port to bind the FastAPI service. |
| `-HostAddress` | String | `127.0.0.1` | Host address to bind (`127.0.0.1` for local-only security). |
| `-OpenReplay` | Switch | `False` | Opens browser directly to `#replay` (Historical Replay). |
| `-OpenDataset` | Switch | `False` | Opens browser directly to `#dataset` (Satellite Dataset Explorer). |
| `-NoBrowser` | Switch | `False` | Launches headless service without spawning a browser window. |
| `-ForceRestart` | Switch | `False` | Kills any existing process occupying the target port before starting. |
| `-Detach` | Switch | `False` | Spawns server in background and immediately exits PowerShell. |

---

## 3. Evaluation Walkthrough: 10-Step Interactive Script

Follow this script during the academic or internal evaluation session to demonstrate the complete Gate G1 vertical slice:

### Step 1: Confirm System Readiness & Epistemic Taxonomy
* Open `http://127.0.0.1:8000/#replay`.
* Observe the top bar: Notice the green `Temporal Leakage Shield: CAUSAL` badge.
* Click the **Conventions** button to review the scientific governance rules (IMD 3-min vs JTWC 1-min averaging, cross-sensor shift notes, ConvLSTM nowcasting diagnostic scope).

### Step 2: Select Cyclone Biparjoy (2023)
* Verify that **BIPARJOY (2023) — FULL VERTICAL SLICE** is selected in the Cyclone dropdown.
* Notice the metadata header: Arabian Sea basin, canonical SID `2023156N10067`, and initial status.

### Step 3: Inspect Initial Genesis State
* Click the transport button `⟲` (First Fix).
* The timeline slider sets to `Fix 1 / 113` (June 6, 2023, 06:00 UTC).
* Observe the TrackMap: Only the genesis marker is shown on the central Arabian Sea.
* Satellite viewer displays the expected placeholder: *"No Synchronized Satellite Overpass at this Timestep"*.

### Step 4: Jump to Rapid Intensification
* Click the milestone button: **"Open-Ocean Intensification"** (June 11, 2023, 06:00 UTC).
* The track line renders dynamically up to Fix 41. Observed wind speed reaches 90 kt (Extremely Severe Cyclonic Storm).
* Observe that future track points are strictly withheld.

### Step 5: Jump to Authentic Satellite Scan (Overpass 1)
* Click the milestone button: **"Overpass 1 (17:58 UTC)"** (June 12, 2023).
* An `INSAT SCAN` badge appears on the timeline.
* The authentic ISRO MOSDAC Level-1B crop renders in the satellite pane (`BIPARJOY_20230612_1758_MULTICHANNEL.h5`).
* Switch spectral channels by clicking `TIR-1`, `TIR-2`, `WV`, and `MIR`. Notice the distinctive cloud-top temperature brightness gradients in calibrated Kelvin.

### Step 6: Trigger Module A Intensity Estimation
* In the right column, observe the **Module A: Current Intensity Inference** card.
* Model `satellite_cnn` outputs predicted wind speed ($74.3$ kt native 1-min sustained) and predicted IMD category (`VSCS`).
* Review the **Cross-Sensor Domain Shift Warning banner**: Explain to evaluators that Vayumarg honestly labels the $-10.3$ kt bias arising from training on NASA GOES/Himawari sensors versus evaluating on ISRO INSAT telemetry.

### Step 7: Advance to Gate G1 Primary Benchmark (Overpass 3)
* Click the milestone button: **"Overpass 3 (23:58 UTC — G1 Benchmark)"** (June 12/13, 2023).
* This is the exact primary validation fix.
* Satellite image updates to `BIPARJOY_20230612_2358_MULTICHANNEL.h5`, displaying an intense cyclonic core prior to northeastward recurvature toward Gujarat.

### Step 8: Generate Causal Module B Forecast
* In the **Module B** card, observe the $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$ forecast projections generated via Geodesic Constant-Velocity Extrapolation (Model B1).
* On the TrackMap, observe the amber dashed forecast line and circular uncertainty envelopes extending forward along the great circle arc.

### Step 9: Reveal Retrospective Verification & Errors
* Ensure the **"Show Retrospective Verification"** toggle is checked.
* On the map, pale gray ground-truth dots appear along with dashed error vectors connecting predictions to verified outcomes.
* In the **Retrospective Verification** card, inspect the verified error table:
  * $+6\text{h}$: $35.3$ km track error
  * $+12\text{h}$: $78.4$ km track error
  * $+24\text{h}$: $182.1$ km track error (reflecting the physical recurvature of the cyclone)
* Confirm that intensity error is evaluated against IMD 3-minute sustained wind ground truth.

### Step 10: Switch to Super Cyclone Amphan (2020)
* Change the cyclone dropdown to **AMPHAN (2020) — FULL VERTICAL SLICE**.
* Click milestone **"Overpass 3 (23:58 UTC — G1 Benchmark)"** (May 19/20, 2020).
* Verify that Amphan renders authentic INSAT-3DR imagery in the Bay of Bengal, causal geodesic track projections toward the Sundarbans coastline, and verified $+6\text{h}$ ($28.7$ km) and $+24\text{h}$ ($134.6$ km) track errors.

---

## 4. Troubleshooting Windows Execution

### Issue A: PowerShell Script Execution Policy
If PowerShell displays `File ... cannot be loaded because running scripts is disabled`:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\start_vayumarg.ps1
```

### Issue B: Port 8000 Already in Use
If another process is occupying port 8000:
```powershell
.\start_vayumarg.ps1 -ForceRestart
```
Alternatively, specify a different port:
```powershell
.\start_vayumarg.ps1 -Port 8080
```

### Issue C: PostgreSQL Database Inactive
If the local PostgreSQL database on port 5433 is not running, Vayumarg automatically falls back to the curated offline `data/demo_cache` JSON store without crashing or displaying database connection errors to the user.
