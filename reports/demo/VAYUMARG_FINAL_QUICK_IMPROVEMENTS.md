# VAYUMARG 3.0 — FINAL QUICK IMPROVEMENTS REPORT

**GIT BASELINE:** `306b3d8` (the reported `4f6de1b` is an ancestor; the Ocean
Atlas INSAT repair landed between them and is preserved)
**FINAL COMMIT:** see below
**Recovery point preserved:** `4f6de1b`

---

## NAMED-FIRST SORTING

New shared module `src/vayumarg/services/storm_ordering.py`, used by the API and
mirrored in the picker so every selector orders identically:

1. Officially named cyclones first, alphabetically A–Z.
2. Duplicate names by year (newest first), then stable storm ID.
3. Unnamed historical systems afterwards, by year (newest first), then SID.

Unnamed detection covers `UNNAMED`, `NOT_NAMED`, `NOT NAMED`, `UNKNOWN`,
`NAMELESS`, empty/missing names and generated `UNNAMED_*` identifiers. Real
names such as `KYAAR:KYARR` and `HERBERT` are **not** classified unnamed.

Search ranking: exact name/SID → name-prefix → other partial, with named storms
first inside each band. Ranking runs over the **whole archive before
pagination**, so a match on page 5 is never hidden.

Applied to the header picker (shared by Atlas, Ocean Atlas 3D, Cyclone Explorer,
Satellite Laboratory, Trajectory Studio and Data Module) and to `/api/storms`.

**Bug found and fixed during verification:** the archive contains duplicate
name+year records — two genuine HERBERT systems in 1983. The picker's React key
was `name_year`, so the duplicate key left a stale option node that leaked a
named storm into the unnamed filter. Keys now include the SID.

## SEARCH TEST RESULTS

Backend (`/api/storms?kind=all`) and browser, full 473-system archive:

| Check | Result |
|---|---|
| Default view | `Aila · 2009`, `Akash · 2007`, `Amphan · 2020`, `Amy · 1994`, `Arnab · 2026` — A–Z, named only |
| Search `AMPHAN` | AMPHAN 2020 first |
| Search `KYARR` | selects Kyarr · 2019 · Arabian Sea |
| Unnamed filter | 60 shown, **zero named leaking** |
| Named filter | 60 shown, **zero unnamed leaking** |
| Unnamed by SID `1980284N09092` | `Unnamed system · 1980 · Bay of Bengal · 1980284N09092` |
| Atlas / Ocean Atlas 3D | functional, zero console errors |

New tests: `tests/unit/test_storm_ordering.py` — **19 passed** (classification,
alphabetical order, duplicate tie-breaks, three-tier search relevance, SID
lookup, global ranking before pagination).

## LAUNCHER PATH

`C:\Users\astra\Desktop\Project\Vayumarg-p13h\Launch-Vayumarg.bat` (project root)

## DOUBLE-CLICK TEST

Verified by invoking the `.bat` from a **different working directory** (Windows
resolves `%~dp0`, so the folder can be moved). CRLF line endings confirmed.
No `C:\Users\astra` or other personal path appears in the file.

## ALREADY-RUNNING BEHAVIOR

With VAYUMARG healthy on port 8000 the `.bat` prints
`VAYUMARG is already running.` and opens the existing dashboard. **No second
server process was created** (single listener on 8000 confirmed).

## STARTUP FAILURE HANDLING

Port 8000 deliberately occupied by an unrelated `python -m http.server`:

```
[FAIL] Runtime port validation: Port 8000 is occupied by unrelated process 'python' (PID: 5144).
       Refusing to terminate unrelated software. Please free port 8000 or specify -Port <alt_port>.
[ERROR] VAYUMARG failed to start (exit code 1).
```

The unrelated process was **left alive** (re-checked afterwards), the window
stayed open on `Press any key to continue`, and the launcher log path plus three
recovery steps were printed.

## BROWSER OPENING

The `.bat` delegates to `demo\Launch-Vayumarg-Demo.ps1` → `start_vayumarg.ps1`,
which polls `/api/health` until `status == OPERATIONAL` and only then calls
`Start-Process` on the URL. Launcher log for the verified cold start:

```
[06.56.48] Launching Uvicorn server on http://127.0.0.1:8000...
[06.57.03] Application readiness probe succeeded.
[06.57.03] Opened browser to: http://127.0.0.1:8000/
```

The backend is spawned detached, so it **keeps running after the launcher
window closes** (health re-checked at 200 after the `.bat` returned).

## OFFLINE ACCEPTANCE

All new data comes from the local dataset index and crop registry; the launcher
performs no downloads, training, package updates or Git operations, and needs no
administrator privileges. Earlier verification in this release confirmed the
application boots and every screen renders with all external hosts blocked.

## REGRESSION TESTS

- `test_storm_ordering.py` + five `test_p13h_*` modules: **86 passed, 0 failed**.
- Frontend `tsc` + Vite build: clean.
- All 8 main screens and 10 Data sub-views at 1920×1080: **zero console errors**.
- End-to-end browser smoke test after the final cold start: all screens render,
  picker shows named-first ordering.

## REMAINING LIMITATIONS

- The picker caps its rendered list at 60 rows for responsiveness; searching or
  filtering narrows to the relevant subset, and ranking is global.
- The Ocean Atlas 3D globe still carries no observation markers; the 2D Atlas
  is the satellite-inspection surface.
- 80 planned observations remain not acquired and are not viewable.
- The optional desktop shortcut was not created (the `.bat` is the deliverable).

## FINAL VERDICT

**`DEMO_READY_WITH_LIMITATIONS`**

Both requested improvements are implemented, verified on Windows, and the
presentation release is preserved with `4f6de1b` available for rollback.
