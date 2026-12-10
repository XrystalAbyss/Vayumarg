# VAYUMARG 4.0 Frontend (Cyclone Intelligence Studio)

Single-page React + TypeScript application bundled with Vite and served by the VAYUMARG FastAPI backend (`/`).

## Stack

- **React** `19.3.1` + **TypeScript** (`~7.0.2`)
- **Vite** `8.3.5` (`@vitejs/plugin-react` + `@tailwindcss/vite` `4.3.3`)
- **Geospatial / Mapping:** `cesium` (`1.147.0`), `leaflet` (`1.9.4`)
- **Linting & Icons:** `oxlint` (`1.89.0`), `lucide-react` (`1.66.0`)

## Commands

Run from `frontend/`:

```bash
# Deterministic dependency install from package-lock.json
npm ci

# Copy Cesium static assets into public/cesium/ (only when updating Cesium)
npm run copy-cesium

# Lint TypeScript/React source (errors fail the check)
npx oxlint src

# Typecheck + production build into frontend/dist/
npm run build

# Local Vite development server
npm run dev
```

## Implemented Application Screens (`src/pages/`)

- **Atlas Overview** (`OverviewScreen.tsx`, `AtmosphericAtlasScreen.tsx`)
- **Ocean Atlas (3D)** (`AtmosphericEarth3DScreen.tsx`)
- **Trajectory Studio / Historical Replay** (`HistoricalReplayScreen.tsx`, `ForecastLabScreen.tsx`)
- **Satellite Laboratory** (`SatelliteScreen.tsx`)
- **Model Observatory / AI Model Lab** (`AIModelLabScreen.tsx`)
- **Cyclone Explorer** (`DatasetExplorerScreen.tsx`)
- **Data Module (10 Subviews, 6 Dataset Profiles)** (`DataModuleScreen.tsx`)
- **Scientific Evidence / Methodology** (`MethodologyScreen.tsx`)
