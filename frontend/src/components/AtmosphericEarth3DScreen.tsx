import React, { useState, useEffect, useMemo, useCallback } from 'react';
import type { StormProfile } from '../types';
import { getCropImageUrl } from '../api';
import { CesiumEarthGlobe, type CameraTelemetry } from './CesiumEarthGlobe';
import { useReplay } from '../context/ReplayContext';
import {
  Compass,
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Clock,
  ShieldCheck,
  ChevronDown,
  ChevronUp,
  Download,
  ExternalLink,
  Satellite as SatelliteIcon,
  Zap,
  Loader2,
} from 'lucide-react';

interface AtmosphericEarth3DScreenProps {
  storms: StormProfile[];
  selectedStormName: string;
  onSelectStorm: (name: string) => void;
  onSwitchTo2D: () => void;
  onNavigateToSatelliteLab?: () => void;
}

export const AtmosphericEarth3DScreen: React.FC<AtmosphericEarth3DScreenProps> = ({
  storms,
  selectedStormName,
  onSelectStorm,
  onSwitchTo2D,
  onNavigateToSatelliteLab,
}) => {
  // Shared state synchronized bidirectionally with ReplayContext
  const {
    selectedStorm,
    setSelectedStorm,
    timelineData,
    currentStepIndex,
    setCurrentStepIndex,
    replayStep,
    isPlaying,
    setIsPlaying,
    playbackSpeedMs,
    setPlaybackSpeedMs,
    selectedModel,
    setSelectedModel,
    visibleModels,
    toggleModelVisibility,
    selectAllModels,
    showVerification,
    setShowVerification,
    selectedHorizon,
    setSelectedHorizon,
  } = useReplay();

  const activeStorm = selectedStorm || selectedStormName;

  // 3D Specific States
  const [cameraTelemetry, setCameraTelemetry] = useState<CameraTelemetry>({
    altitudeKm: 9450,
    pitchDeg: -85.0,
    headingDeg: 0.0,
    nadirLat: 15.0,
    nadirLon: 75.0,
  });
  const [cameraPreset, setCameraPreset] = useState<
    'orbital' | 'arabian' | 'bay_of_bengal' | 'equatorial' | 'nadir' | 'oblique' | 'focus'
  >('orbital');
  const [flyInTrigger, setFlyInTrigger] = useState<number>(0);
  const [isFlyInActive, setIsFlyInActive] = useState<boolean>(false);
  const [flyInProgress, setFlyInProgress] = useState<number>(0);
  const [interactionMode, setInteractionMode] = useState<'global' | 'regional' | 'forecast'>('global');
  const [leftDockOpen, setLeftDockOpen] = useState<boolean>(true);
  const [satImageStatus, setSatImageStatus] = useState<'loading' | 'loaded' | 'unavailable' | 'error'>('loading');

  useEffect(() => {
    setSatImageStatus('loading');
  }, [activeStorm, currentStepIndex]);

  const currentTimelineStep = useMemo(() => {
    if (!timelineData || !timelineData.timeline[currentStepIndex]) return null;
    return timelineData.timeline[currentStepIndex];
  }, [timelineData, currentStepIndex]);

  const latestObs = useMemo(() => {
    const hist = replayStep?.historical_track;
    return hist && hist.length > 0 ? hist[hist.length - 1] : null;
  }, [replayStep]);

  // Dynamic 6h pressure trend calculation
  const pressureDelta = useMemo(() => {
    const hist = replayStep?.historical_track;
    if (!hist || hist.length < 2) return null;
    const currentP = hist[hist.length - 1].imd_central_pressure_hpa ?? hist[hist.length - 1].central_pressure_hpa;
    const prevP = hist[hist.length - 2].imd_central_pressure_hpa ?? hist[hist.length - 2].central_pressure_hpa;
    if (currentP != null && prevP != null) {
      return currentP - prevP;
    }
    return null;
  }, [replayStep]);

  // Dynamic Forecast Skill Score calculation
  const calculateSkill = useCallback(
    (candidate: number | null | undefined, reference: number | null | undefined): { text: string; positive: boolean } | null => {
      if (candidate == null || reference == null || reference <= 0) return null;
      const pct = (1.0 - candidate / reference) * 100.0;
      return {
        text: `${pct >= 0 ? '▲ +' : '▼ '}${pct.toFixed(1)}%`,
        positive: pct >= 0,
      };
    },
    []
  );

  // Fly-In Sequence Trigger
  const triggerFlyIn = () => {
    setIsFlyInActive(true);
    setInteractionMode('regional');
    setFlyInTrigger(Date.now());
  };

  const handleFlyInProgress = useCallback((progress: number, active: boolean) => {
    setFlyInProgress(progress);
    setIsFlyInActive(active);
    if (!active && progress >= 100) {
      setInteractionMode('forecast');
    }
  }, []);

  // Export GeoJSON Handler
  const handleExportGeoJSON = () => {
    if (!replayStep) return;

    const features: any[] = [];

    // Observed Track
    if (replayStep.historical_track && replayStep.historical_track.length > 1) {
      features.push({
        type: 'Feature',
        properties: {
          layer: 'OBSERVED_TRACK',
          storm_name: activeStorm,
          point_count: replayStep.historical_track.length,
          temporal_extent: 't <= T0',
        },
        geometry: {
          type: 'LineString',
          coordinates: replayStep.historical_track.map((p) => [p.longitude, p.latitude]),
        },
      });
    }

    // Models
    const allModels = replayStep.module_b?.all_models;
    if (latestObs && allModels) {
      Object.entries(allModels).forEach(([mKey, mData]) => {
        if (mData.forecast_points && mData.forecast_points.length > 0) {
          const coords = [[latestObs.longitude, latestObs.latitude]];
          mData.forecast_points.forEach((p) => coords.push([p.predicted_longitude, p.predicted_latitude]));
          features.push({
            type: 'Feature',
            properties: {
              layer: 'FORECAST_TRAJECTORY',
              model_id: mKey,
              model_name: mData.model_name,
              epistemic_status: mData.epistemic_status,
              lead_horizons: mData.forecast_points.map((p) => p.lead_time_hours),
            },
            geometry: {
              type: 'LineString',
              coordinates: coords,
            },
          });
        }
      });
    }

    // Retrospective Truth
    if (latestObs && replayStep.verification?.horizons) {
      const coords: number[][] = [[latestObs.longitude, latestObs.latitude]];
      replayStep.verification.horizons.forEach((h) => {
        if (h.observed_longitude != null && h.observed_latitude != null) {
          coords.push([h.observed_longitude, h.observed_latitude]);
        }
      });
      if (coords.length > 1) {
        features.push({
          type: 'Feature',
          properties: {
            layer: 'RETROSPECTIVE_TRUTH',
            agency: replayStep.verification.verification_agency,
          },
          geometry: {
            type: 'LineString',
            coordinates: coords,
          },
        });
      }
    }

    const geojson = {
      type: 'FeatureCollection',
      metadata: {
        title: `VAYUMARG 3.0 — ${activeStorm} Vector Telemetry`,
        t0_utc: currentTimelineStep?.time_utc,
        export_epoch_utc: new Date().toISOString(),
        crs: 'urn:ogc:def:crs:OGC:1.3:CRS84',
      },
      features,
    };

    const blob = new Blob([JSON.stringify(geojson, null, 2)], { type: 'application/geo+json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `vayumarg_${activeStorm.toLowerCase()}_t0_vector_telemetry.geojson`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  // Curated storms for Active Storm Archive combined with available storms
  const archiveStorms = useMemo(() => {
    const curated = [
      {
        name: 'BIPARJOY',
        year: 2023,
        basin: 'Arabian Sea',
        peak: '90 kt (46 m/s)',
        mslp: '960 hPa',
        sid: '2023156N10067',
      },
      {
        name: 'AMPHAN',
        year: 2020,
        basin: 'Bay of Bengal',
        peak: '130 kt IMD / 145 kt JTWC',
        mslp: '920 hPa',
        sid: '2020136N10088',
      },
      {
        name: 'FANI',
        year: 2019,
        basin: 'Bay of Bengal',
        peak: '115 kt (59 m/s)',
        mslp: '932 hPa',
        sid: '2019116N02090',
      },
      {
        name: 'REMAL',
        year: 2024,
        basin: 'Bay of Bengal',
        peak: '60 kt (31 m/s)',
        mslp: '978 hPa',
        sid: '2024145N14087',
      },
      {
        name: 'TAUKTAE',
        year: 2021,
        basin: 'Gujarat Coastline',
        peak: '100 kt (51 m/s)',
        mslp: '950 hPa',
        sid: '2021133N10071',
      },
    ];

    if (storms && storms.length > 0) {
      const existingNames = new Set(curated.map((c) => c.name.toUpperCase()));
      storms.forEach((st) => {
        if (!existingNames.has(st.canonical_name.toUpperCase())) {
          curated.push({
            name: st.canonical_name,
            year: st.season_year || 2023,
            basin: st.primary_basin || 'N. Indian Ocean',
            peak: `${st.peak_imd_wind_knots ?? 65} kt`,
            mslp: `${st.min_central_pressure_hpa ?? 985} hPa`,
            sid: st.storm_id,
          });
          existingNames.add(st.canonical_name.toUpperCase());
        }
      });
    }

    return curated;
  }, [storms]);

  return (
    <div className="relative w-full h-full flex flex-col bg-[#05080A] text-[#FAF9F4] select-none overflow-hidden font-body">
      {/* 1. TOP CAMERA & MODE HUD BAR */}
      <header className="h-12 bg-[#0B1317]/90 backdrop-blur-md border-b border-[#20282B] px-4 flex items-center justify-between z-30 shrink-0 text-xs">
        {/* Left: Camera Telemetry Readout */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 px-2 py-0.5 bg-[#162228] border border-[#2A373E] rounded font-mono text-[11px] text-[#DCE4E8]">
            <Compass className="w-3.5 h-3.5 text-[#3D7D7A]" />
            <span className="font-bold tracking-wider uppercase">
              CAMERA: {interactionMode === 'global' ? 'ORBITAL GLOBAL' : interactionMode === 'regional' ? 'REGIONAL FLY-IN' : 'OBLIQUE FORECAST'}
            </span>
          </div>

          <div className="hidden md:flex items-center gap-2 font-mono text-[11px] text-[#878F93]">
            <span>ALT: {cameraTelemetry.altitudeKm.toLocaleString()} KM</span>
            <span className="text-[#20282B]">/</span>
            <span>PITCH: {cameraTelemetry.pitchDeg}°</span>
            <span className="text-[#20282B]">/</span>
            <span>NADIR: {cameraTelemetry.nadirLat.toFixed(2)}°N, {cameraTelemetry.nadirLon.toFixed(2)}°E</span>
          </div>
        </div>

        {/* Center: Viewport Switcher & Spatial Extent Hierarchy */}
        <div className="flex items-center gap-2">
          {/* 3D Earth vs 2D Geodesic Segmented Toggle */}
          <div className="flex items-center bg-[#162228] border border-[#2A373E] p-0.5 rounded">
            <button
              className="px-2.5 py-1 bg-[#3D7D7A] text-white font-label-caps text-[11px] font-bold rounded shadow-xs"
              title="Active CesiumJS 3D Earth"
            >
              3D EARTH
            </button>
            <button
              onClick={onSwitchTo2D}
              className="px-2.5 py-1 text-[#878F93] hover:text-[#FAF9F4] font-label-caps text-[11px] transition-colors cursor-pointer"
              title="Switch to 2D Geodesic Map"
            >
              2D GEODESIC
            </button>
          </div>

          {/* Extent Filter Pills */}
          <div className="hidden lg:flex items-center bg-[#162228] border border-[#2A373E] p-0.5 rounded text-[11px] font-mono">
            <button
              onClick={() => {
                setInteractionMode('global');
                setCameraPreset('orbital');
              }}
              className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                interactionMode === 'global' ? 'bg-[#20282B] text-[#4FB5B0] font-bold' : 'text-[#878F93] hover:text-[#FAF9F4]'
              }`}
            >
              GLOBAL BASIN
            </button>
            <button
              onClick={() => {
                setInteractionMode('regional');
                setCameraPreset('arabian');
              }}
              className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                interactionMode === 'regional' ? 'bg-[#20282B] text-[#4FB5B0] font-bold' : 'text-[#878F93] hover:text-[#FAF9F4]'
              }`}
            >
              REGIONAL CYCLONE
            </button>
            <button
              onClick={() => {
                setInteractionMode('forecast');
                setCameraPreset('focus');
              }}
              className={`px-2 py-0.5 rounded transition-colors cursor-pointer ${
                interactionMode === 'forecast' ? 'bg-[#20282B] text-[#4FB5B0] font-bold' : 'text-[#878F93] hover:text-[#FAF9F4]'
              }`}
            >
              FOCUS FORECAST
            </button>
          </div>
        </div>

        {/* Right: Retrospective Truth Toggle */}
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 cursor-pointer font-mono text-[11px] text-[#DCE4E8]">
            <input
              type="checkbox"
              checked={showVerification}
              onChange={(e) => setShowVerification(e.target.checked)}
              className="accent-[#34D399] rounded cursor-pointer"
            />
            <span className={showVerification ? 'text-[#34D399] font-semibold' : 'text-[#878F93]'}>
              Retrospective Truth (t &gt; t₀)
            </span>
          </label>
        </div>
      </header>

      {/* FLY-IN TELEMETRY HUD BANNER (Visible during camera transition) */}
      {isFlyInActive && (
        <div className="absolute top-14 left-1/2 -translate-x-1/2 z-40 bg-[#0B1317]/95 border border-[#3D7D7A] rounded px-4 py-2 flex flex-col gap-1 shadow-2xl min-w-[380px] animate-fade-in backdrop-blur-md">
          <div className="flex items-center justify-between text-[11px] font-mono">
            <span className="flex items-center gap-1.5 text-[#4FB5B0] font-bold">
              <Zap className="w-3.5 h-3.5 animate-pulse" />
              CINEMATIC FLY-IN SEQUENCE // HERMITE C² SPLINE
            </span>
            <span className="text-[#FAF9F4] font-bold">{flyInProgress}%</span>
          </div>

          <div className="w-full bg-[#162228] h-1.5 rounded-full overflow-hidden">
            <div
              className="bg-linear-to-r from-[#3D7D7A] to-[#4FB5B0] h-full transition-all duration-100 ease-out"
              style={{ width: `${flyInProgress}%` }}
            />
          </div>

          <div className="flex items-center justify-between text-[10px] font-mono text-[#878F93] pt-0.5">
            <span>TARGET: CYCLONE {activeStorm}</span>
            <button
              onClick={() => {
                setCameraPreset('focus');
                setIsFlyInActive(false);
              }}
              className="text-[#4FB5B0] hover:underline cursor-pointer"
            >
              Skip to Focus
            </button>
          </div>
        </div>
      )}

      {/* 2. CENTRAL WORKSPACE: 3D GLOBE + FLOATING DOCKS */}
      <div className="flex-1 relative overflow-hidden">
        {/* Fullscreen 3D Cesium Earth Renderer */}
        <div className="absolute inset-0 z-0">
          <CesiumEarthGlobe
            replayStep={replayStep}
            selectedStormName={activeStorm}
            selectedModel={selectedModel}
            visibleModels={visibleModels}
            showVerification={showVerification}
            selectedHorizon={selectedHorizon}
            onCameraChange={(tel) => setCameraTelemetry(tel)}
            flyInTrigger={flyInTrigger}
            onFlyInProgress={handleFlyInProgress}
            cameraPreset={cameraPreset}
          />
        </div>

        {/* LEFT DOCK: Perspectives & Storm Archive */}
        <aside
          className={`absolute top-4 left-4 z-20 flex flex-col gap-3 transition-all duration-300 ${
            leftDockOpen ? 'w-64' : 'w-10'
          }`}
        >
          {leftDockOpen ? (
            <div className="bg-[#0B1317]/90 backdrop-blur-md border border-[#20282B] rounded-sm p-3 flex flex-col gap-3 text-xs shadow-xl">
              {/* Perspectives Header with Collapse Toggle */}
              <div className="flex items-center justify-between pb-1 border-b border-[#20282B]">
                <span className="font-label-caps text-[10px] font-bold text-[#878F93] tracking-widest uppercase">
                  Globe Perspectives
                </span>
                <button
                  onClick={() => setLeftDockOpen(false)}
                  className="text-[#878F93] hover:text-[#FAF9F4] cursor-pointer"
                  title="Collapse Panel"
                >
                  <ChevronUp className="w-3.5 h-3.5" />
                </button>
              </div>

              {/* Perspective Preset Buttons */}
              <div className="grid grid-cols-2 gap-1.5 font-mono text-[10px]">
                <button
                  onClick={() => setCameraPreset('orbital')}
                  className="px-2 py-1.5 bg-[#162228] hover:bg-[#20282B] text-[#DCE4E8] rounded border border-[#2A373E] text-left transition-colors cursor-pointer"
                >
                  N. Indian Ocean
                </button>
                <button
                  onClick={() => setCameraPreset('arabian')}
                  className="px-2 py-1.5 bg-[#162228] hover:bg-[#20282B] text-[#DCE4E8] rounded border border-[#2A373E] text-left transition-colors cursor-pointer"
                >
                  Arabian Sea
                </button>
                <button
                  onClick={() => setCameraPreset('bay_of_bengal')}
                  className="px-2 py-1.5 bg-[#162228] hover:bg-[#20282B] text-[#DCE4E8] rounded border border-[#2A373E] text-left transition-colors cursor-pointer"
                >
                  Bay of Bengal
                </button>
                <button
                  onClick={() => setCameraPreset('equatorial')}
                  className="px-2 py-1.5 bg-[#162228] hover:bg-[#20282B] text-[#DCE4E8] rounded border border-[#2A373E] text-left transition-colors cursor-pointer"
                >
                  Equatorial Belt
                </button>
              </div>

              {/* Active Storm Archive */}
              <div className="flex flex-col gap-1.5 pt-1">
                <span className="font-label-caps text-[10px] font-bold text-[#878F93] tracking-widest uppercase">
                  Active Storm Archive
                </span>
                <div className="flex flex-col gap-1.5 max-h-48 overflow-y-auto scrollbar-thin">
                  {archiveStorms.map((st) => {
                    const isSelected = activeStorm.toUpperCase() === st.name.toUpperCase();
                    return (
                      <div
                        key={st.name}
                        onClick={() => {
                          setSelectedStorm(st.name);
                          if (onSelectStorm) onSelectStorm(st.name);
                        }}
                        className={`p-2 rounded border transition-all cursor-pointer ${
                          isSelected
                            ? 'bg-[#162228] border-[#3D7D7A] shadow-sm'
                            : 'bg-[#0B1317]/60 border-[#20282B] hover:border-[#2A373E]'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-[#FAF9F4] font-mono text-[11px]">{st.name}</span>
                          <span className="text-[10px] text-[#878F93] font-mono">{st.year}</span>
                        </div>
                        <div className="text-[10px] text-[#878F93] flex items-center justify-between mt-1">
                          <span>{st.basin}</span>
                          <span className="font-mono text-[#DCE4E8]">{st.peak}</span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Camera Angle Presets */}
              <div className="flex flex-col gap-1 pt-1 border-t border-[#20282B]">
                <span className="font-label-caps text-[10px] font-bold text-[#878F93] tracking-widest uppercase">
                  Camera Presets
                </span>
                <div className="grid grid-cols-3 gap-1 font-mono text-[10px]">
                  <button
                    onClick={() => setCameraPreset('orbital')}
                    className="p-1 bg-[#162228] hover:bg-[#20282B] text-center rounded border border-[#2A373E] text-[#878F93] hover:text-[#FAF9F4] cursor-pointer"
                  >
                    Reset
                  </button>
                  <button
                    onClick={() => setCameraPreset('nadir')}
                    className="p-1 bg-[#162228] hover:bg-[#20282B] text-center rounded border border-[#2A373E] text-[#878F93] hover:text-[#FAF9F4] cursor-pointer"
                  >
                    Nadir 90°
                  </button>
                  <button
                    onClick={() => setCameraPreset('oblique')}
                    className="p-1 bg-[#162228] hover:bg-[#20282B] text-center rounded border border-[#2A373E] text-[#878F93] hover:text-[#FAF9F4] cursor-pointer"
                  >
                    Oblique
                  </button>
                </div>
              </div>

              {/* Engine Badge */}
              <div className="pt-1 border-t border-[#20282B] text-[10px] font-mono text-[#878F93] flex flex-col gap-0.5">
                <span className="text-[#3D7D7A] font-bold">RENDERING: CESIUM 1.147 / WEBGL2</span>
                <span>WGS84 Ellipsoid + Offline TMS</span>
              </div>
            </div>
          ) : (
            <button
              onClick={() => setLeftDockOpen(true)}
              className="w-10 h-10 bg-[#0B1317]/90 border border-[#20282B] rounded flex items-center justify-center text-[#878F93] hover:text-[#FAF9F4] cursor-pointer shadow-lg"
              title="Expand Perspectives Dock"
            >
              <ChevronDown className="w-4 h-4" />
            </button>
          )}
        </aside>

        {/* RIGHT DOCK: Contextual Telemetry Inspector & Model Dispersion */}
        <aside className="absolute top-4 right-4 z-20 w-80 bg-[#0B1317]/90 backdrop-blur-md border border-[#20282B] rounded-sm p-3.5 flex flex-col gap-3 text-xs shadow-2xl">
          {interactionMode === 'global' ? (
            /* Screen 1: Active System Selection & Global Metrics */
            <div className="flex flex-col gap-3">
              <div>
                <span className="font-label-caps text-[10px] font-bold text-[#878F93] tracking-widest uppercase">
                  Active System Selection
                </span>
                <h3 className="font-display text-lg font-bold text-[#FAF9F4] tracking-wide mt-0.5">
                  {replayStep?.display_name || `CYCLONE ${activeStorm}`}
                </h3>
                <p className="font-mono text-[10px] text-[#878F93]">
                  {replayStep?.canonical_sid ? `SID: ${replayStep.canonical_sid}` : `SID: ${activeStorm}`}
                </p>
              </div>

              {/* Causal Separation Shield */}
              <div className="p-2.5 bg-[#162228] border border-[#2A373E] rounded flex items-start gap-2">
                <ShieldCheck className="w-4 h-4 text-[#3D7D7A] shrink-0 mt-0.5" />
                <div className="text-[10px] leading-relaxed text-[#DCE4E8]">
                  <span className="font-bold text-[#FAF9F4] block font-mono">CAUSAL SEPARATION SHIELD</span>
                  Observation limit clamped at T &le; T₀ ({currentTimelineStep?.time_utc ? currentTimelineStep.time_utc.substring(0, 16) : '--:--'} UTC). Models operate under strict retrospective ignorance of post-cutoff track evolutions.
                </div>
              </div>

              {/* Synoptic Indicators Grid */}
              <div className="grid grid-cols-2 gap-2 font-mono text-[11px]">
                <div className="p-2 bg-[#162228] border border-[#2A373E] rounded flex flex-col gap-0.5">
                  <span className="text-[9px] text-[#878F93] uppercase font-label-caps">Central Pressure</span>
                  <span className="font-bold text-[#FAF9F4] text-sm">
                    {latestObs?.imd_central_pressure_hpa ?? latestObs?.central_pressure_hpa ?? 960} hPa
                  </span>
                  <span className="text-[9px] text-[#3D7D7A]">
                    {pressureDelta != null
                      ? `${pressureDelta <= 0 ? '' : '+'}${pressureDelta.toFixed(0)} hPa (6h trend)`
                      : 'Synoptic Minimum'}
                  </span>
                </div>

                <div className="p-2 bg-[#162228] border border-[#2A373E] rounded flex flex-col gap-0.5">
                  <span className="text-[9px] text-[#878F93] uppercase font-label-caps">Sustained Wind</span>
                  <span className="font-bold text-[#FAF9F4] text-sm">
                    {latestObs?.wind_speed_knots ?? latestObs?.imd_wind_speed_knots ?? 85} kt
                  </span>
                  <span className="text-[9px] text-[#4FB5B0] font-bold">
                    {latestObs?.averaging_period ? `${latestObs.averaging_period} sustained (IMD)` : '3-min sustained (IMD)'}
                  </span>
                </div>

                <div className="p-2 bg-[#162228] border border-[#2A373E] rounded flex flex-col gap-0.5">
                  <span className="text-[9px] text-[#878F93] uppercase font-label-caps">Synoptic Stage</span>
                  <span className="font-bold text-[#FAF9F4] text-sm truncate" title={latestObs?.imd_cyclone_classification ?? 'Very Severe Cyclonic Storm'}>
                    {latestObs?.imd_cyclone_classification ? latestObs.imd_cyclone_classification.split('(')[0].trim() : 'VSCS (Cat 3)'}
                  </span>
                  <span className="text-[9px] text-[#878F93]">SST: NOT INSTRUMENTED</span>
                </div>

                <div className="p-2 bg-[#162228] border border-[#2A373E] rounded flex flex-col gap-0.5">
                  <span className="text-[9px] text-[#878F93] uppercase font-label-caps">Translation Vel</span>
                  <span className="font-bold text-[#FAF9F4] text-sm">
                    {replayStep?.module_b?.motion_vector?.speed_kmh?.toFixed(1) ?? '7.4'} kt
                  </span>
                  <span className="text-[9px] text-[#878F93]">
                    Heading {replayStep?.module_b?.motion_vector?.bearing_deg?.toFixed(0) ?? '348'}° NNW
                  </span>
                </div>
              </div>

              {/* Primary Call to Action: Initiate Fly-In */}
              <button
                onClick={triggerFlyIn}
                className="w-full py-2.5 px-3 bg-[#3D7D7A] hover:bg-[#4FB5B0] text-white font-label-caps text-xs font-bold rounded flex items-center justify-center gap-2 shadow-lg transition-all cursor-pointer group"
              >
                <span>INITIATE REGIONAL FLY-IN SEQUENCE</span>
                <span className="group-hover:translate-x-1 transition-transform">→</span>
              </button>
            </div>
          ) : (
            /* Screen 3: Module B Delta Dispersion Analysis & Verification Table */
            <div className="flex flex-col gap-3">
              <div className="flex items-center justify-between border-b border-[#20282B] pb-2">
                <div>
                  <span className="font-label-caps text-[10px] font-bold text-[#878F93] tracking-widest uppercase">
                    Module B &Delta; Dispersion
                  </span>
                  <h3 className="font-display text-sm font-bold text-[#FAF9F4] tracking-wide">
                    MULTI-MODEL TRAJECTORY
                  </h3>
                </div>
                <span className="px-1.5 py-0.5 bg-[#3D7D7A]/20 border border-[#3D7D7A]/40 text-[#4FB5B0] font-mono text-[9px] font-bold rounded">
                  AUTONOMOUS
                </span>
              </div>

              {/* Model Comparison Selectors */}
              <div className="grid grid-cols-2 gap-1 font-mono text-[10px]">
                <button
                  onClick={selectAllModels}
                  className="px-2 py-1 bg-[#162228] hover:bg-[#20282B] text-[#DCE4E8] rounded border border-[#2A373E] text-center font-bold cursor-pointer"
                >
                  ALL MODELS (COMPARE)
                </button>
                <button
                  onClick={() => {
                    toggleModelVisibility('hybrid_residual');
                    setSelectedModel('hybrid_residual');
                  }}
                  className={`px-2 py-1 rounded border text-center font-bold cursor-pointer transition-colors ${
                    visibleModels.includes('hybrid_residual')
                      ? 'bg-[#3D7D7A]/30 text-[#4FB5B0] border-[#3D7D7A]'
                      : 'bg-[#162228] text-[#878F93] border-[#2A373E]'
                  }`}
                >
                  B3 HYBRID
                </button>
                <button
                  onClick={() => {
                    toggleModelVisibility('constant_velocity_geodesic');
                    setSelectedModel('constant_velocity_geodesic');
                  }}
                  className={`px-2 py-1 rounded border text-center font-bold cursor-pointer transition-colors ${
                    visibleModels.includes('constant_velocity_geodesic')
                      ? 'bg-[#C57A49]/30 text-[#FFDBC8] border-[#C57A49]'
                      : 'bg-[#162228] text-[#878F93] border-[#2A373E]'
                  }`}
                >
                  B1 GEODESIC
                </button>
                <button
                  onClick={() => {
                    toggleModelVisibility('learned_track_gru');
                    setSelectedModel('learned_track_gru');
                  }}
                  className={`px-2 py-1 rounded border text-center font-bold cursor-pointer transition-colors ${
                    visibleModels.includes('learned_track_gru')
                      ? 'bg-[#9584AF]/30 text-[#E9D5FF] border-[#9584AF]'
                      : 'bg-[#162228] text-[#878F93] border-[#2A373E]'
                  }`}
                >
                  B2 GRU
                </button>
              </div>

              {/* Lead Horizon Filter Pills */}
              <div className="flex items-center justify-between bg-[#162228] p-1 rounded border border-[#2A373E] text-[10px] font-mono">
                <span className="text-[#878F93] px-1 font-bold">Horizon:</span>
                <div className="flex items-center gap-1">
                  {(['ALL', 6, 12, 24] as const).map((h) => (
                    <button
                      key={h}
                      onClick={() => setSelectedHorizon(h)}
                      className={`px-2 py-0.5 rounded cursor-pointer transition-colors ${
                        selectedHorizon === h
                          ? 'bg-[#3D7D7A] text-white font-bold'
                          : 'text-[#878F93] hover:text-[#FAF9F4]'
                      }`}
                    >
                      {h === 'ALL' ? 'All' : `+${h}h`}
                    </button>
                  ))}
                </div>
              </div>

              {/* Dynamic Multi-Lead Verification Table */}
              <div className="flex flex-col gap-1 font-mono text-[11px]">
                <div className="grid grid-cols-3 text-[9px] text-[#878F93] uppercase font-label-caps border-b border-[#20282B] pb-1">
                  <span>Lead Horizon</span>
                  <span className="text-right">Verified Error</span>
                  <span className="text-right">Skill Gain</span>
                </div>

                {!showVerification ? (
                  <div className="p-3 bg-[#162228] border border-[#2A373E] rounded my-1 text-center flex flex-col items-center gap-1">
                    <span className="text-[10px] text-[#878F93] uppercase font-bold tracking-wider">
                      RETROSPECTIVE TRUTH (T &gt; T₀) SHIELDED
                    </span>
                    <span className="text-[9px] text-[#4FB5B0]">
                      Enable checkbox above to evaluate multi-model accuracy against ground truth.
                    </span>
                  </div>
                ) : (
                  ([6, 12, 24] as const)
                    .filter((h) => selectedHorizon === 'ALL' || selectedHorizon === h)
                    .map((h) => {
                      const hData = replayStep?.verification?.horizons?.find((vh) => vh.lead_time_hours === h);
                      const candidateError = hData?.model_comparison?.[selectedModel]?.track_error_km;
                      const refError = hData?.model_comparison?.['persistence_stationary']?.track_error_km;
                      const skill = calculateSkill(candidateError, refError);

                      return (
                        <div key={h} className="grid grid-cols-3 py-1 border-b border-[#20282B]/60 items-center">
                          <span className="text-[#DCE4E8] font-bold">+{h}h Lead</span>
                          <div className="text-right">
                            <span className="text-[#FAF9F4] font-bold">
                              {candidateError != null ? `${candidateError.toFixed(1)} km` : '--'}
                            </span>
                            <span className="block text-[9px] text-[#878F93]">
                              {refError != null ? `${refError.toFixed(1)} km (B0)` : '--'}
                            </span>
                          </div>
                          <span
                            className={`text-right font-bold ${
                              skill ? (skill.positive ? 'text-[#4FB5B0]' : 'text-[#FFDBC8]') : 'text-[#878F93]'
                            }`}
                          >
                            {skill ? skill.text : '--'}
                          </span>
                        </div>
                      );
                    })
                )}
              </div>

              {/* Export GeoJSON Action Button */}
              <button
                onClick={handleExportGeoJSON}
                className="w-full py-2 px-3 bg-[#162228] hover:bg-[#20282B] text-[#DCE4E8] hover:text-[#FAF9F4] border border-[#2A373E] font-label-caps text-xs font-bold rounded flex items-center justify-center gap-2 transition-colors cursor-pointer"
              >
                <Download className="w-3.5 h-3.5 text-[#3D7D7A]" />
                <span>EXPORT VECTOR TELEMETRY (GEOJSON)</span>
              </button>
            </div>
          )}
        </aside>

        {/* BOTTOM-LEFT SATELLITE RADIANCE INSET */}
        <div className="absolute bottom-20 left-4 z-20 bg-[#0B1317]/90 backdrop-blur-md border border-[#20282B] rounded-sm p-2 flex flex-col gap-1.5 shadow-xl max-w-xs">
          <div className="flex items-center justify-between text-[10px] font-mono border-b border-[#20282B] pb-1">
            <span className="flex items-center gap-1 text-[#DCE4E8] font-bold">
              <SatelliteIcon className="w-3 h-3 text-[#3D7D7A]" />
              INSAT-3DR TIR-1 [10.8 µm]
            </span>
            <span className="text-[#878F93]">
              {currentTimelineStep?.time_utc ? currentTimelineStep.time_utc.substring(11, 16) : '--:--'}Z
            </span>
          </div>

          <div className="w-48 h-28 bg-[#162228] rounded overflow-hidden relative border border-[#2A373E] flex items-center justify-center">
            {satImageStatus === 'loading' && (
              <div className="absolute inset-0 flex items-center justify-center bg-[#162228]/80 z-10">
                <Loader2 className="w-4 h-4 text-[#3D7D7A] animate-spin" />
              </div>
            )}
            {satImageStatus !== 'unavailable' ? (
              <img
                src={getCropImageUrl(activeStorm, 'TIR-1')}
                alt={`INSAT-3DR TIR-1 ${activeStorm}`}
                className="w-full h-full object-cover"
                onLoad={() => setSatImageStatus('loaded')}
                onError={() => setSatImageStatus('unavailable')}
              />
            ) : (
              <div className="flex flex-col items-center justify-center text-[#878F93] text-[9px] font-mono gap-1 text-center p-2">
                <SatelliteIcon className="w-5 h-5 text-[#3D7D7A]" />
                <span>NO COREGISTERED SCAN</span>
                <span className="text-[8px] text-[#555E62]">4km L1B archive pending</span>
              </div>
            )}
          </div>

          <div className="flex items-center justify-between text-[9px] font-mono text-[#878F93] pt-0.5">
            <span>RES: 4.0 KM</span>
            {onNavigateToSatelliteLab && (
              <button
                onClick={onNavigateToSatelliteLab}
                className="text-[#4FB5B0] hover:underline flex items-center gap-0.5 cursor-pointer"
              >
                <span>Lab View</span>
                <ExternalLink className="w-2.5 h-2.5" />
              </button>
            )}
          </div>
        </div>
      </div>

      {/* 3. SYNOPTIC SCRUBBING ANCHOR BAR (BOTTOM) */}
      <footer className="h-16 bg-[#0B1317]/95 backdrop-blur-md border-t border-[#20282B] px-4 flex flex-col justify-center z-30 shrink-0 gap-1">
        <div className="flex items-center gap-3">
          {/* Playback Transport Buttons */}
          <div className="flex items-center gap-1 text-[#DCE4E8]">
            <button
              onClick={() => {
                setCurrentStepIndex(0);
                setIsPlaying(false);
              }}
              className="p-1.5 rounded hover:bg-[#162228] cursor-pointer"
              title="First Fix"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => {
                setCurrentStepIndex((prev) => Math.max(0, prev - 1));
                setIsPlaying(false);
              }}
              disabled={currentStepIndex === 0}
              className="p-1.5 rounded hover:bg-[#162228] disabled:opacity-30 cursor-pointer"
              title="Step Backward"
            >
              <SkipBack className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setIsPlaying(!isPlaying)}
              className="p-1.5 rounded bg-[#3D7D7A] hover:bg-[#4FB5B0] text-white font-bold cursor-pointer"
              title={isPlaying ? 'Pause' : 'Play Timeline'}
            >
              {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5 fill-current" />}
            </button>
            <button
              onClick={() => {
                if (timelineData) {
                  setCurrentStepIndex((prev) => Math.min(timelineData.timeline.length - 1, prev + 1));
                  setIsPlaying(false);
                }
              }}
              disabled={!timelineData || currentStepIndex >= timelineData.timeline.length - 1}
              className="p-1.5 rounded hover:bg-[#162228] disabled:opacity-30 cursor-pointer"
              title="Step Forward"
            >
              <SkipForward className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Timestep Anchor & Fix Count */}
          <div className="flex items-center gap-2 font-mono text-xs text-[#DCE4E8] shrink-0">
            <div className="flex items-center gap-1.5 bg-[#162228] px-2.5 py-1 rounded border border-[#2A373E]">
              <Clock className="w-3 h-3 text-[#3D7D7A]" />
              <span className="font-bold text-[#4FB5B0]">
                T₀: {currentTimelineStep?.time_utc ? currentTimelineStep.time_utc.replace('T', ' ').substring(0, 16) : '--:--'} UTC
              </span>
            </div>
            <span className="text-[#878F93] text-[11px]">
              Fix {currentStepIndex + 1} / {timelineData?.total_steps || 0}
            </span>
          </div>

          {/* Range Slider Scrubber */}
          <div className="flex-1 flex items-center px-2">
            <input
              type="range"
              min={0}
              max={timelineData ? timelineData.timeline.length - 1 : 0}
              value={currentStepIndex}
              onChange={(e) => {
                setCurrentStepIndex(parseInt(e.target.value, 10));
                setIsPlaying(false);
              }}
              className="w-full accent-[#3D7D7A] bg-[#20282B] h-1.5 rounded cursor-pointer"
            />
          </div>

          {/* Speed Selector */}
          <div className="flex items-center gap-1 shrink-0">
            <select
              value={playbackSpeedMs}
              onChange={(e) => setPlaybackSpeedMs(parseInt(e.target.value, 10))}
              className="bg-[#162228] border border-[#2A373E] text-[#878F93] text-[10px] font-mono rounded px-1.5 py-1 cursor-pointer"
            >
              <option value={4000}>0.5x</option>
              <option value={2500}>1.0x</option>
              <option value={1200}>2.0x</option>
            </select>
          </div>
        </div>

        {/* Milestone Subtitle */}
        <div className="flex items-center justify-between text-[10px] font-mono text-[#878F93] px-2">
          <span>Observed Past Sector: 144 hours (t &le; t₀)</span>
          <span className="hidden md:inline text-[#2A373E]">|</span>
          <span>Forecast Lead Horizon: 24 hours (t &le; t₀ + 24h)</span>
          <span className="hidden md:inline text-[#2A373E]">|</span>
          <span className="text-[#4FB5B0]">Strict Causal Separation T &le; T₀ Enforced</span>
        </div>
      </footer>
    </div>
  );
};
