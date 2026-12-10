# VAYUMARG 3.0 — OWNER PRESENTATION GUIDE

**Presentation: Friday, 20 November 2026, 12:00 PM IST**
**Release commit:** `e9f192e` · Branch `feat/v3-p13h-unified-prototype`

---

## 1. Launch command

```powershell
cd C:\Users\astra\Desktop\Project\Vayumarg-p13h
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```

Wait for `Application Ready.` (about 20–25 s). The console prints seven `[PASS]`
lines. Do not close that window.

**URL:** `http://127.0.0.1:8000/`

If the port is already in use, the launcher says so; relaunch with
`-Port 8010` and use `http://127.0.0.1:8010/`.

---

## 2. Exact demonstration click sequence

1. **ATLAS** — opening view. State the two problems: intensity estimation and
   trajectory forecasting.
2. **DATA MODULE → OVERVIEW** — the corpus: 284 planned, 204 acquired,
   196 qualified, 8 partial, 80 not acquired; 18 cyclones; 2017–2024.
3. **DATA MODULE → DATASET LIBRARY** — click **NASA**, then **TCIR**,
   **IBTrACS**, **INSAT-3DR**, **IMD**, **Module B** in turn.
4. **DATA MODULE → MODELS & TRAINING** — the eight model cards. Point at the
   four status colours: trained, research, evaluation-only, proposed.
5. **DATA MODULE → IMAGE GALLERY** — select **AMPHAN**. Switch **TIR-1 → TIR-2 →
   WV → MIR**, then **COMPARE 2×2**. The right-hand inspector shows the real
   acquisition time, grid, extent and provenance.
6. **MODEL OBSERVATORY → Mod A ResNet Bench** — choose **AMPHAN**, TIR-1, then
   **EXECUTE DUAL-HEAD INFERENCE**. Read the result out loud.
7. **TRAJECTORY STUDIO** — pick a Bay of Bengal cyclone; show the observed
   track on the offline map.
8. **DATA MODULE → EVALUATOR Q&A** — grouped, searchable, pure local text.
   Good safety net if a question stalls the main flow.

---

## 3. Best cyclone for authentic satellite imagery

**AMPHAN (19 May 2020, 23:58 UTC).**

- Real INSAT-3DR crop, 200×200 at 4 km, 800 km extent, ISRO MOSDAC Level 1B.
- All four channels available: TIR-1, TIR-2, WV, MIR.
- Also the best inference case (below), so one selection serves two steps.

Backup: **DANA** — the only gallery crop with a joined IMD label
(45 kt, Cyclonic Storm), useful if asked about labels.

---

## 4. Best verified model-inference example

**AMPHAN, TIR-1, live PyTorch inference:**

- Predicted 1-minute sustained wind: **79.7 kt**
- Regression band: **Very Severe Cyclonic Storm (64–89 kt)**
- Classifier head (separate 6-bin head): Extremely Severe / Super Cyclone
- Latency: ~21–29 ms on the laptop GPU
- Governance: `ZERO_SHOT_TRANSFER`, pretrained on NOAA GOES-16 Band 13 —
  **no INSAT fine-tuning**

Say explicitly: *the two category figures are two different heads of the
dual-head model, and the panel labels them separately.* Do not present the
classifier head as the answer to the regression.

---

## 5. Best verified historical trajectory example

**Storm `2020136N10088`** — 146 IBTrACS fixes, 15–21 May 2020, live GRU
inference verified on the API with the checkpoint SHA-256 in the response.

If a named storm is easier to present, use **AMPHAN** in Trajectory Studio,
which is on the supported list.

---

## 6. Three statistics worth remembering

1. **204 of 204** acquired INSAT granules are SHA-256 verified, with zero
   mismatches and zero missing files — recomputed from the physical files.
2. **1,216** canonical Module B trajectory windows across **51** storms;
   NASA CNN trained on **2,500** images / **25** storms with storm-disjoint
   splits (1,619 / 467 / 414).
3. The NASA CNN's recorded held-out test **MAE is 10.0 kt / RMSE 14.26 kt**,
   while the INSAT zero-shot MAE of **13.7 kt** rests on **N = 3** examples and
   has a **negative bias** — say the qualification, not just the number.

---

## 7. Five likely evaluator questions

**"Why is the INSAT zero-shot error so small with only three examples?"**
It is not a validation result. It is three observations, it has a negative
bias, and the app labels it as such. The honest statement is that INSAT
generalisation is unvalidated.

**"Are the 204 files all verified?"**
Yes — every acquired granule has a recomputed SHA-256 matching its acquisition
ledger. 80 further planned granules were never acquired and are listed as
*not acquired*.

**"Is the CNN trained on INSAT?"**
No. It is a frozen NASA GOES-16/Himawari checkpoint evaluated zero-shot on
INSAT. The INSAT 3–4 channel configuration is proposed and untrained.

**"Why do the two category figures differ?"**
They come from two heads: a regression head (wind value) and an independent
6-bin classifier. Both are real; the panel labels them separately.

**"What is the map?"**
An offline outline basemap of India, the Arabian Sea and the Bay of Bengal. No
tiles are fetched, so the demo works with the network disconnected.

---

## 8. Backup route

- Inference fails → **Satellite Laboratory**: same authentic imagery, no model.
- 3D/map fails → **Scientific Evidence** and **Evaluator Q&A** are text and
  render offline.
- Blank page → one **F5**.
- Port conflict → relaunch with `-Port 8010`.
- Anything persistent → `git checkout 5c8c097`, relaunch.

---

## 9. Restart and recovery

```powershell
# stop the backend
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -like '*uvicorn*vayumarg*' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

# relaunch
powershell -ExecutionPolicy Bypass -File demo\Launch-Vayumarg-Demo.ps1
```

A normal reload after any frontend rebuild works without a cache purge.

---

## 10. Do not demonstrate

- Do not present the classifier head as the regression answer.
- Do not call the 13.7 kt INSAT figure a validated result.
- Do not show a storm with no crop as if imagery existed — the panel says
  "Preview unavailable".
- Do not claim operational forecasting capability.
