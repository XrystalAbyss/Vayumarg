# VAYUMARG 4.0 — Setup & Environment Guide

**Reference Baseline:** Frozen research/demo release candidate `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967`).

---

## 1. Prerequisites

- **Python:** `3.12.x` (`>=3.12,<3.13`), managed via `uv` or `python -m venv`
- **Node.js & npm:** Node `20+` / `npm ci` (to lint and build `frontend/`)
- **Docker Desktop (optional, required for PostGIS mode):** Provides `postgis/postgis:16-3.4` bound to `127.0.0.1:5433`

---

## 2. Three Evaluation & Access Levels

1. **Level A — Public Source-Code & Documentation Inspection:** Works directly from `git clone` with no external data or credentials.
2. **Level B — Publicly Reproducible Tests & Frontend Build:** Runs isolated unit suites (using synthetic/legal fixtures such as `tests/fixtures/biparjoy_track_fixture.json`), scientific contract/invariant checks, `frontend` lint/build, and isolated synthetic PostGIS schema tests. **All 731 local tests will NOT run on a fresh public clone** because full-suite data integration tests require Level C assets.
3. **Level C — Full Research Environment Reproduction:** Requires local/authorized access to the 49 verified checkpoints (`models/vayumarg/`), the 18 local demo INSAT crops, `D:\VAYUMARG_ARCHIVE\` (`2,563` HF research + `350` restricted raw MOSDAC files), the Hugging Face repositories (`XrystalAbyss/Vayumarg-Evaluation-Dataset` public; `XrystalAbyss/Vayumarg-Research-Archive` at revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`, temporarily public for academic review under [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md)), and the populated local PostgreSQL/PostGIS database (`127.0.0.1:5433`).

---

## 3. Python Installation (Reproducible Modes)

### Option 1: Using `uv` with Pinned `uv.lock` (Local CUDA 12.4 / Windows)
```powershell
uv sync --locked --extra dev --extra wind
.venv\Scripts\Activate.ps1
```

### Option 2: Clean Isolated Virtual Environment (`pip`, CPU or CUDA)
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows:     .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
# CPU-only evaluation:
pip install -e ".[dev,test]" --extra-index-url https://download.pytorch.org/whl/cpu
# Or CUDA 12.4:
# pip install -e ".[dev,test,wind]" --extra-index-url https://download.pytorch.org/whl/cu124
```

---

## 4. Frontend Installation & Build

```bash
cd frontend
npm ci
npx oxlint src
npm run build
cd ..
```

---

## 5. Docker PostGIS Setup (Port `5433`)

VAYUMARG uses a dedicated Docker PostGIS container on **`127.0.0.1:5433`** (never substitute a host PostgreSQL service on port `5432`):

```powershell
Copy-Item .env.example .env
# Edit .env and set a strong POSTGRES_PASSWORD matching DATABASE_URL / TEST_DATABASE_URL
docker compose up -d vayumarg-db
alembic upgrade head
```

---

## 6. Windows Application Launcher (`start_vayumarg.ps1`)

Verified launcher parameters declared in [start_vayumarg.ps1](../start_vayumarg.ps1):
- `-Port` (default `8000`)
- `-HostAddress` (default `127.0.0.1`)
- `-NoBrowser`
- `-OpenDataset`
- `-OpenReplay`
- `-Detach`
- `-ForceRestart`

```powershell
# Start local FastAPI + SPA server (works offline with local demo assets)
.\start_vayumarg.ps1 -NoBrowser

# Clean shutdown of verified VAYUMARG process
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\stop_vayumarg.ps1 -Port 8000
```

When required model checkpoints or satellite archives are absent on a fresh public clone, API/replay endpoints fail closed with explicit missing-asset errors (`DataResolver` offline/unavailable errors) rather than fabricating predictions.
