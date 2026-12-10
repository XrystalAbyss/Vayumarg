# VAYUMARG 3.0 — Quick Start

## Start the application

**Double-click `Launch-Vayumarg.bat`** in the project folder.

That is all. The launcher:

1. finds the project from its own location (no hardcoded paths),
2. reuses VAYUMARG if it is already running (no duplicate servers),
3. starts the backend and waits until `/api/health` reports `OPERATIONAL`,
4. opens your default browser at `http://127.0.0.1:8000/`,
5. keeps the backend running after the window closes.

First start takes about 20–25 seconds. No administrator rights are needed.

### If the browser does not open

Visit `http://127.0.0.1:8000/` manually.

### If port 8000 is in use

The launcher reports which process holds it and will **not** kill unrelated
software. Either free the port, or edit the `PORT` line near the top of
`Launch-Vayumarg.bat` and use the matching URL.

### Stop the application

```powershell
powershell -ExecutionPolicy Bypass -File scripts\stop_vayumarg.ps1
```

### Alternative launch (existing workflow)

```powershell
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```

---

## Choosing a cyclone

The header picker is the single selector for the whole application.

- **Search** by name, year, IBTrACS SID or basin.
- **Filters:** `Named cyclones` (default) · `INSAT observations` ·
  `Historical tracks` · `Unnamed systems`.
- **Badges:** `INSAT n` (acquired observations), `PREVIEW`, `NO IMAGERY`.
- Officially named cyclones are always listed first, alphabetically; unnamed
  historical systems are only shown when you ask for them, and always keep
  their real SID.

## Ocean Atlas

Use the `Historical Tracks | INSAT Satellite Observations` toggle. In INSAT mode
the list contains only cyclones with physically acquired observations, and each
shows real acquisition timestamps, channel set, product level and an authentic
preview. **Open in Satellite Laboratory** jumps straight to the imagery.
