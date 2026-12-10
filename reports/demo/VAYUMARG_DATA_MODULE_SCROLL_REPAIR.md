# VAYUMARG 3.0 — DATA MODULE SCROLL & LAUNCHER REPAIR

**GIT BASELINE:** `98e23c1` (preserved as the known-good release)
**FINAL COMMIT:** `b43ef61`
**Recovery point:** `98e23c1`

---

## ROOT CAUSE

The application shell is `h-screen w-screen overflow-hidden`, and every route
renders inside `<main class="flex-1 flex flex-col overflow-hidden">`. The Data
Module root was:

```
dm-root flex flex-col gap-4
```

— no `flex-1`, no `min-h-0`, no `overflow-y-auto`. A flex child without
`min-h-0` refuses to shrink, so the module's content overflowed the
`overflow-hidden` `<main>` and was **clipped**, not scrollable. Content below
the fold was unreachable by wheel, trackpad, PageDown or End.

**Why earlier automated checks missed it:** they compared
`document.documentElement.scrollWidth` with `innerWidth`, which was equal. That
is true but irrelevant — the clipping happened inside an `overflow-hidden`
ancestor, so the document never reported overflow. The owner's report was
correct.

## SCROLL OWNER

One container: the subview content wrapper, marked `[data-dm-scroll]`:

```
className="flex-1 min-h-0 overflow-y-auto overflow-x-hidden"
```

- `dm-root` gains `flex-1 min-h-0 min-w-0` so the module fills `<main>` and can shrink.
- Only the subview content scrolls. The module header and the Data Module tab
  bar stay pinned.
- Switching subview resets `scrollTop` to 0.

## FILES CHANGED

- `frontend/src/components/DataModuleScreen.tsx` — scroll ownership + tab reset
- `Launch-Vayumarg.bat` — project-root discovery fallback (committed with the scroll fix)

## VERTICAL SCROLL TEST

Measured on the real `[data-dm-scroll]` element, not the document.

| Resolution | Subviews tested | `scrollHeight > clientHeight` | Reaches bottom |
|---|---|---|---|
| 1920×1080 | all 10 | yes (e.g. Overview 1605 vs 890) | **10/10** |
| 1600×900 | 4 long views | yes | 4/4 |
| 1536×864 (≈125% zoom) | 4 long views | yes | 4/4 |
| 1366×768 | all 10 | yes (Overview 1666 vs 554) | **10/10** |
| 1280×720 | all 10 + 4 zoom-equivalent | yes | **10/10** |
| 1024×768 | all 10 | yes | **10/10** |
| 768×1024 | all 10 | yes | **10/10** |

`scrollTop` reaches exactly `scrollHeight - clientHeight` in every case.

**Real input, not just programmatic scrolling:**

- Mouse wheel over the scroller (CDP `Input.dispatchMouseEvent`): `0 → 715`,
  which is the exact maximum on Overview.
- `PageDown` ×2 and `End`: reach the bottom.

**Bottom-of-page screenshot** (`reports/demo/scroll_evidence/qa-bottom-1920.png`):
shows the true end of the page — the final Q&A entry
*"Can VAYUMARG make real-world cyclone warnings?"* — with the module header and
tab bar still pinned at the top. Top screenshot also captured.

## 1920×1080

All 10 subviews scroll to the bottom; `hOverflow = false` everywhere.

## 1366×768

All 10 subviews scroll to the bottom; `hOverflow = false` everywhere.

## 1280×720

All 10 subviews scroll to the bottom; `hOverflow = false` everywhere.

## ALL DATA SUBVIEWS

Verified by their real names: Overview, Dataset Library, Models & Training,
Sources, Explorer, Image Gallery, EDA, Pipeline, Splits & Readiness,
Evaluator Q&A — plus the Explorer table and the Dataset comparison table.

## HORIZONTAL OVERFLOW

- `document.documentElement.scrollWidth == innerWidth` at 1920, 1600, 1536,
  1366, 1280, 1024 and 768 widths.
- Systematic scan for elements extending past the viewport that are **not**
  inside any `overflow-x: auto/scroll` ancestor: **0 clipped elements** at
  1024×768 and 768×1024 across all 10 subviews.
- The only wide content is the Dataset comparison table (1067 px inside a
  992 px wrapper). It sits in its own `overflow-x-auto` container and its last
  column is reachable: `TRAINING USAGE` moves from x=1080 to x=1005 after
  scrolling, inside a 1024 viewport.

## REGRESSION TESTS

- Backend: `test_storm_ordering.py` + five `test_p13h_*` modules — **86 passed**.
- Frontend `tsc` + Vite build: clean.
- Atlas, Ocean Atlas 3D, Satellite Laboratory, Model Observatory, Cyclone
  Explorer, Scientific Evidence, Trajectory Studio: all render, **zero console
  errors**; the Atlas INSAT toggle is intact.
- Cyclone search ordering unchanged (named-first, alphabetical).
- One-click launcher still works (see below).

## LAUNCHER (same commit)

Root cause of the reported `C:\Users\astra\Desktop\demo\...` failure: an
**identical copy** of `Launch-Vayumarg.bat` existed on the Desktop. `%~dp0` is
the directory of the *executing* file, so from the Desktop it resolved to
`Desktop\demo\...`. The canonical file now falls back through its own directory
→ parent → `%USERPROFILE%\Desktop\Project\Vayumarg-p13h` → `%CD%` before
failing, and prints all searched locations.

- Desktop copy replaced by a forwarding wrapper (1406 bytes) that delegates to
  the canonical `.bat` with the project as working directory — no divergent
  startup logic.
- Desktop shortcut `%USERPROFILE%\Desktop\VAYUMARG 3.0.lnk` created; readback:
  `Target=…\Vayumarg-p13h\Launch-Vayumarg.bat`,
  `WorkingDirectory=…\Vayumarg-p13h`, `Description=Launch VAYUMARG 3.0`.
- Cold launch from the project dir: health 200. Different cwd: correct.
  Already running: `VAYUMARG is already running.`, single listener.
  Port occupied by an unrelated process: refused, that process left alive,
  readable error + recovery, window held.
- Python package and FastAPI app resolve to `Vayumarg-p13h\src`, not another
  worktree.

**Honest note:** no GUI double-click was performed; verification is at command
level plus `.lnk` target/working-directory readback, as the brief permits.

## FINAL VERDICT

**`DEMO_READY_WITH_LIMITATIONS`**

The Data Module now scrolls natively from top to bottom in every subview at
every tested size and zoom level, with the header and navigation pinned and no
clipped content. Rollback: `git checkout 98e23c1`.
