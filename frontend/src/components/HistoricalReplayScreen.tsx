import React, { useEffect, useState } from 'react';
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Clock,
  Compass,
  AlertTriangle,
  ShieldCheck,
  Satellite,
  Target,
  BarChart2,
  HelpCircle,
  Flame,
  Loader2,
  AlertOctagon,
  Check,
} from 'lucide-react';
import type {
  ReplayScenario,
  ReplayTimelineStep,
  ForecastPoint,
  HindsightVerificationPoint,
} from '../types';
import { fetchReplayScenarios } from '../api';
import { useReplay } from '../context/ReplayContext';
import { TrackMap } from './TrackMap';

interface HistoricalReplayScreenProps {
  selectedStormName?: string;
  onSelectStorm?: (storm: string) => void;
  onSwitchTo3D?: () => void;
}

export const HistoricalReplayScreen: React.FC<HistoricalReplayScreenProps> = ({
  selectedStormName,
  onSelectStorm,
  onSwitchTo3D,
}) => {
  // Shared state synchronized bidirectionally with ReplayContext
  const {
    selectedStorm,
    setSelectedStorm,
    timelineData,
    currentStepIndex,
    setCurrentStepIndex,
    replayStep,
    loadingStep,
    errorStep,
    isPlaying,
    setIsPlaying,
    playbackSpeedMs,
    setPlaybackSpeedMs,
    selectedModel,
    setSelectedModel,
    visibleModels,
    toggleModelVisibility,
    showVerification,
    setShowVerification,
    selectedHorizon,
    setSelectedHorizon,
  } = useReplay();

  // Scenarios and local UI display parameters
  const [scenarios, setScenarios] = useState<ReplayScenario[]>([]);
  const [viewMode, setViewMode] = useState<'focus' | 'overview'>('focus');
  const [selectedChannel, setSelectedChannel] = useState<string>('TIR-1');
  const [showScientificModal, setShowScientificModal] = useState<boolean>(false);

  // Sync with external selectedStormName prop if provided
  useEffect(() => {
    if (selectedStormName && selectedStormName !== selectedStorm) {
      setSelectedStorm(selectedStormName);
    }
  }, [selectedStormName, selectedStorm, setSelectedStorm]);

  // Keyboard shortcut listener to close scientific modal with Escape
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && showScientificModal) {
        setShowScientificModal(false);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [showScientificModal]);

  const handleSelectStorm = (storm: string) => {
    if (storm === selectedStorm) return;
    setSelectedStorm(storm);
    if (onSelectStorm) {
      onSelectStorm(storm);
    }
  };

  // Fetch available replay scenarios on mount
  useEffect(() => {
    fetchReplayScenarios()
      .then((data) => {
        setScenarios(data);
        if (data.length > 0 && !selectedStorm) {
          setSelectedStorm(data[0].storm_name);
        }
      })
      .catch((err) => {
        console.error('Failed to load replay scenarios:', err);
      });
  }, []);

  const currentTimelineStep: ReplayTimelineStep | undefined =
    timelineData?.timeline[currentStepIndex];

  // Map forecast and verification points for TrackMap
  const mapForecastPoints: ForecastPoint[] =
    replayStep?.module_b?.forecast_points?.map((f) => ({
      lead_time_hours: f.lead_time_hours,
      valid_time_utc: f.valid_time_utc,
      predicted_latitude: f.predicted_latitude,
      predicted_longitude: f.predicted_longitude,
      predicted_wind_speed_knots: f.predicted_wind_knots,
      predicted_imd_category: f.predicted_imd_category,
      uncertainty_radius_km: f.uncertainty_radius_km || f.lead_time_hours * 5 + 15,
    })) || [];

  const mapVerificationPoints: HindsightVerificationPoint[] =
    showVerification && replayStep?.verification?.horizons
      ? replayStep.verification.horizons
          .filter((h) => h.observed_status !== 'MISSING' && h.observed_latitude != null && h.track_error_km != null)
          .map((h) => {
            const f = replayStep.module_b?.forecast_points?.find(
              (pt) => pt.lead_time_hours === h.lead_time_hours
            );
            return {
              lead_time_hours: h.lead_time_hours,
              valid_time_utc: h.valid_time_utc,
              predicted_latitude: f?.predicted_latitude ?? h.observed_latitude ?? 0,
              predicted_longitude: f?.predicted_longitude ?? h.observed_longitude ?? 0,
              predicted_wind_kt: f?.predicted_wind_knots ?? (h.observed_wind_knots || 0),
              actual_latitude: h.observed_latitude ?? 0,
              actual_longitude: h.observed_longitude ?? 0,
              actual_wind_kt: h.observed_wind_knots,
              track_error_km: h.track_error_km ?? 0,
              wind_error_kt: h.wind_error_knots,
              actual_category: h.observed_category,
            };
          })
      : [];

  const activeCrop = replayStep?.active_satellite_frame;
  const cropImageUrl = activeCrop
    ? `/api/satellite/crop/${encodeURIComponent(activeCrop.crop_filename)}/image?channel=${selectedChannel}`
    : null;

  const landfall = replayStep?.module_b?.landfall_candidate;

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden bg-[#0B111B] text-[#EDF3F9]">
      {/* 1. TOP CONTROL BAR */}
      <header className="bg-[#111B28] border-b border-[#1E2E42] px-4 py-2.5 flex flex-wrap items-center justify-between gap-3 shrink-0 shadow-md">
        {/* Left: Cyclone Selector & Replay Status */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="text-[10px] uppercase font-bold text-[#96A8BB] tracking-wider">
              Cyclone Replay:
            </span>
            <select
              value={selectedStorm}
              onChange={(e) => handleSelectStorm(e.target.value)}
              className="bg-[#172333] border border-[#1E2E42] text-[#EDF3F9] text-xs font-semibold rounded px-2.5 py-1 focus:outline-none focus:border-[#61BACB] cursor-pointer"
            >
              {scenarios.map((sc) => (
                <option key={sc.storm_name} value={sc.storm_name}>
                  {sc.storm_name} ({sc.season_year}) — {sc.completeness}
                </option>
              ))}
              {selectedStorm && !scenarios.some((s) => s.storm_name.toUpperCase() === selectedStorm.toUpperCase() || s.canonical_sid === selectedStorm) && (
                <option value={selectedStorm}>
                  {replayStep?.display_name || selectedStorm} — HISTORICAL REPLAY (IBTrACS)
                </option>
              )}
            </select>
          </div>

          <div className="h-4 w-px bg-[#1E2E42] hidden sm:block" />

          {/* Temporal Leakage Shield Badge */}
          <div className="flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-semibold bg-[#10B981]/15 text-[#10B981] border border-[#10B981]/30">
            <ShieldCheck className="w-3.5 h-3.5" />
            <span>Temporal Leakage Shield: CAUSAL (T ≤ T₀)</span>
          </div>

          <div className="h-4 w-px bg-[#1E2E42] hidden md:block" />

          {/* Primary Model Selector */}
          <div className="flex items-center gap-2">
            <span className="text-[10px] text-[#96A8BB] uppercase font-bold">Primary Model:</span>
            <select
              value={selectedModel}
              onChange={(e) => setSelectedModel(e.target.value)}
              className="bg-[#172333] border border-[#1E2E42] text-[#EDF3F9] text-xs rounded px-2 py-1 focus:outline-none focus:border-[#61BACB] cursor-pointer"
            >
              <option value="constant_velocity_geodesic">
                B1: Geodesic Baseline (Constant Velocity)
              </option>
              <option value="learned_track_gru">
                B2: Learned Track GRU (Displacement Neural Net)
              </option>
              <option value="hybrid_residual">
                B3: Geodesic + Hybrid Residual Model
              </option>
              <option value="persistence_stationary">
                B0: Stationary Persistence Baseline
              </option>
            </select>
          </div>
        </div>

        {/* Right: Verification Toggle & Scientific Notes */}
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 cursor-pointer text-xs font-medium text-[#EDF3F9]">
            <input
              type="checkbox"
              checked={showVerification}
              onChange={(e) => setShowVerification(e.target.checked)}
              className="rounded bg-[#172333] border-[#1E2E42] text-[#61BACB] focus:ring-0 cursor-pointer"
            />
            <span>Show Retrospective Verification</span>
          </label>

          <button
            onClick={() => setShowScientificModal(true)}
            className="flex items-center gap-1 px-2.5 py-1 bg-[#172333] hover:bg-[#1D2B3D] border border-[#1E2E42] rounded text-xs text-[#96A8BB] hover:text-[#EDF3F9] cursor-pointer transition-colors"
            title="Scientific conventions and limitations"
          >
            <HelpCircle className="w-3.5 h-3.5 text-[#61BACB]" />
            <span>Conventions</span>
          </button>
        </div>
      </header>

      {/* 2. TIMELINE SCRUBBER & MILESTONES BAR */}
      <section className="bg-[#14202E] border-b border-[#1E2E42] px-4 py-2 flex flex-col gap-2 shrink-0">
        {/* Milestone Quick Jump Chips */}
        {timelineData?.scenario_metadata?.milestones && (
          <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs scrollbar-thin">
            <span className="text-[10px] uppercase font-bold text-[#96A8BB] shrink-0">
              Curated Milestones:
            </span>
            {timelineData.scenario_metadata.milestones.map((m, idx) => {
              const matchedIdx = timelineData.timeline.findIndex(
                (t) => t.time_utc.substring(0, 19) === m.time_utc.substring(0, 19)
              );
              const isSelected = matchedIdx === currentStepIndex;
              return (
                <button
                  key={idx}
                  onClick={() => {
                    if (matchedIdx !== -1) {
                      setCurrentStepIndex(matchedIdx);
                      setIsPlaying(false);
                    }
                  }}
                  className={`px-2 py-0.5 rounded text-[11px] font-medium whitespace-nowrap cursor-pointer transition-colors border ${
                    isSelected
                      ? 'bg-[#61BACB] text-[#0B111B] border-[#61BACB] font-bold shadow-sm'
                      : 'bg-[#172333] hover:bg-[#1D2B3D] text-[#96A8BB] hover:text-[#EDF3F9] border-[#1E2E42]'
                  }`}
                  title={`${m.time_utc} — ${m.description}`}
                >
                  {m.label}
                </button>
              );
            })}
          </div>
        )}

        {/* Playback Controls & Scrubber Slider */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1">
            <button
              onClick={() => {
                setCurrentStepIndex(0);
                setIsPlaying(false);
              }}
              className="p-1.5 rounded hover:bg-[#1D2B3D] text-[#96A8BB] hover:text-[#EDF3F9] cursor-pointer"
              title="First Fix (Genesis)"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => {
                setCurrentStepIndex((prev) => Math.max(0, prev - 1));
                setIsPlaying(false);
              }}
              disabled={currentStepIndex === 0}
              className="p-1.5 rounded hover:bg-[#1D2B3D] text-[#96A8BB] hover:text-[#EDF3F9] disabled:opacity-30 cursor-pointer"
              title="Step Backward"
            >
              <SkipBack className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setIsPlaying(!isPlaying)}
              className="p-1.5 rounded bg-[#61BACB] hover:bg-[#4EA8B9] text-[#0B111B] font-bold cursor-pointer"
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
              className="p-1.5 rounded hover:bg-[#1D2B3D] text-[#96A8BB] hover:text-[#EDF3F9] disabled:opacity-30 cursor-pointer"
              title="Step Forward"
            >
              <SkipForward className="w-3.5 h-3.5" />
            </button>
            <select
              value={playbackSpeedMs}
              onChange={(e) => setPlaybackSpeedMs(parseInt(e.target.value, 10))}
              className="bg-[#172333] border border-[#1E2E42] text-[#96A8BB] text-[10px] rounded px-1.5 py-1 cursor-pointer ml-1"
              title="Playback Speed"
            >
              <option value={5000}>0.5x</option>
              <option value={3000}>1x</option>
              <option value={1500}>2x</option>
            </select>
          </div>

          {/* Time Scrubber Slider */}
          <div className="flex-1 flex items-center gap-2">
            <input
              type="range"
              min={0}
              max={timelineData ? timelineData.timeline.length - 1 : 0}
              value={currentStepIndex}
              onChange={(e) => {
                setCurrentStepIndex(parseInt(e.target.value, 10));
                setIsPlaying(false);
              }}
              className="w-full accent-[#61BACB] bg-[#1E2E42] h-1.5 rounded cursor-pointer"
            />
          </div>

          {/* Current Step Counter & Timestep Info */}
          <div className="flex items-center gap-2 font-mono text-xs text-[#EDF3F9] shrink-0">
            {loadingStep && (
              <span className="flex items-center gap-1 text-[10px] text-[#61BACB] animate-pulse">
                <Loader2 className="w-3 h-3 animate-spin" />
                <span>Syncing...</span>
              </span>
            )}
            <div className="flex items-center gap-1 bg-[#172333] px-2 py-1 rounded border border-[#1E2E42]">
              <Clock className="w-3 h-3 text-[#61BACB]" />
              <span className="font-bold text-[#61BACB]">
                T₀: {currentTimelineStep?.time_utc ? currentTimelineStep.time_utc.replace('T', ' ').substring(0, 16) : '--:--'} UTC
              </span>
            </div>
            <span className="text-[#96A8BB] text-[11px]">
              Fix {currentStepIndex + 1} / {timelineData?.total_steps || 0}
            </span>
            {currentTimelineStep?.has_satellite && (
              <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-[#38BDF8]/20 text-[#38BDF8] border border-[#38BDF8]/30 flex items-center gap-1">
                <Satellite className="w-3 h-3" />
                <span>INSAT SCAN</span>
              </span>
            )}
          </div>
        </div>

        {errorStep && (
          <div className="bg-[#D86F6F]/15 border border-[#D86F6F]/30 text-[#D86F6F] px-3 py-1 rounded text-xs flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5" />
            <span>{errorStep}</span>
          </div>
        )}
      </section>

      {/* 3. MAIN WORKSPACE GRID */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 overflow-hidden gap-0">
        {/* LEFT / CENTER COLUMN: MAP & SATELLITE (7 cols on lg) */}
        <div className="lg:col-span-7 flex flex-col border-r border-[#1E2E42] overflow-hidden bg-[#0E1724]">
          {/* Geospatial Map Area (Top 58%) */}
          <div className="h-[58%] relative flex flex-col border-b border-[#1E2E42]">
            {/* Top Toolbar: 3D/2D Mode Toggle, Model Comparison & Horizon Filter Overlay */}
            <div className="absolute top-2 left-2 z-10 flex flex-wrap items-center gap-2 max-w-[85%]">
              {/* 3D Earth vs 2D Geodesic Toggle */}
              {onSwitchTo3D && (
                <div className="flex items-center bg-[#111B28]/95 backdrop-blur border border-[#1E2E42] rounded p-0.5 text-[10px] shadow-md mr-1">
                  <button
                    onClick={onSwitchTo3D}
                    className="px-2 py-0.5 rounded text-[#878F93] hover:text-[#FAF9F4] font-label-caps transition-colors cursor-pointer"
                    title="Switch to Cesium 3D Atmospheric Earth"
                  >
                    3D EARTH
                  </button>
                  <button
                    className="px-2 py-0.5 rounded bg-[#3D7D7A] text-white font-bold font-label-caps"
                    title="Active 2D Geodesic View"
                  >
                    2D GEODESIC
                  </button>
                </div>
              )}

              <div className="flex items-center gap-1.5 bg-[#111B28]/95 backdrop-blur border border-[#1E2E42] rounded px-2 py-1 text-xs shadow-md">
                <Compass className="w-3.5 h-3.5 text-[#61BACB]" />
                <span className="font-semibold text-[#EDF3F9] text-[11px]">Projections</span>
              </div>

              {/* Model Comparison Checkboxes */}
              <div className="flex items-center gap-1 bg-[#111B28]/95 backdrop-blur border border-[#1E2E42] rounded px-2 py-1 text-[10px] shadow-md">
                <span className="text-[#96A8BB] font-bold mr-1">Compare:</span>
                <button
                  onClick={() => toggleModelVisibility('constant_velocity_geodesic')}
                  className={`px-1.5 py-0.5 rounded flex items-center gap-1 border transition-colors ${
                    visibleModels.includes('constant_velocity_geodesic')
                      ? 'bg-[#E6AB65]/20 text-[#E6AB65] border-[#E6AB65]/40 font-bold'
                      : 'text-[#96A8BB] border-transparent opacity-60'
                  }`}
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#E6AB65]"></span>
                  <span>B1 Geo</span>
                </button>

                <button
                  onClick={() => toggleModelVisibility('learned_track_gru')}
                  className={`px-1.5 py-0.5 rounded flex items-center gap-1 border transition-colors ${
                    visibleModels.includes('learned_track_gru')
                      ? 'bg-[#A78BFA]/20 text-[#A78BFA] border-[#A78BFA]/40 font-bold'
                      : 'text-[#96A8BB] border-transparent opacity-60'
                  }`}
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#A78BFA]"></span>
                  <span>B2 GRU</span>
                </button>

                <button
                  onClick={() => toggleModelVisibility('hybrid_residual')}
                  className={`px-1.5 py-0.5 rounded flex items-center gap-1 border transition-colors ${
                    visibleModels.includes('hybrid_residual')
                      ? 'bg-[#2DD4BF]/20 text-[#2DD4BF] border-[#2DD4BF]/40 font-bold'
                      : 'text-[#96A8BB] border-transparent opacity-60'
                  }`}
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#2DD4BF]"></span>
                  <span>B3 Hyb</span>
                </button>

                <button
                  onClick={() => toggleModelVisibility('persistence_stationary')}
                  className={`px-1.5 py-0.5 rounded flex items-center gap-1 border transition-colors ${
                    visibleModels.includes('persistence_stationary')
                      ? 'bg-[#94A3B8]/20 text-[#94A3B8] border-[#94A3B8]/40 font-bold'
                      : 'text-[#96A8BB] border-transparent opacity-60'
                  }`}
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-[#94A3B8]"></span>
                  <span>B0 Stat</span>
                </button>
              </div>

              {/* Horizon Filter Pills */}
              <div className="flex items-center bg-[#111B28]/95 backdrop-blur border border-[#1E2E42] rounded p-0.5 text-[10px] shadow-md">
                {(['ALL', 6, 12, 24] as const).map((h) => (
                  <button
                    key={h}
                    onClick={() => setSelectedHorizon(h)}
                    className={`px-2 py-0.5 rounded font-mono transition-colors ${
                      selectedHorizon === h
                        ? 'bg-[#61BACB] text-[#0B111B] font-bold'
                        : 'text-[#96A8BB] hover:text-[#EDF3F9]'
                    }`}
                  >
                    {h === 'ALL' ? 'All' : `+${h}h`}
                  </button>
                ))}
              </div>
            </div>

            {/* TrackMap Component */}
            <div className="flex-1 w-full h-full">
              <TrackMap
                observations={replayStep?.historical_track || []}
                selectedObservation={
                  replayStep?.historical_track && replayStep.historical_track.length > 0
                    ? replayStep.historical_track[replayStep.historical_track.length - 1]
                    : null
                }
                forecastPoints={mapForecastPoints}
                verificationPoints={mapVerificationPoints}
                showVerification={showVerification}
                modelTrajectories={replayStep?.module_b?.all_models}
                activeModelId={selectedModel}
                visibleModelIds={visibleModels}
                landfallCandidate={landfall}
                horizonFilter={selectedHorizon}
                viewMode={viewMode}
                onToggleViewMode={() => setViewMode((prev) => (prev === 'focus' ? 'overview' : 'focus'))}
                className="w-full h-full"
              />
            </div>
          </div>

          {/* Satellite Viewer Area (Bottom 42%) */}
          <div className="h-[42%] flex flex-col bg-[#0B111B] p-3 overflow-y-auto">
            <div className="flex items-center justify-between pb-2 border-b border-[#1E2E42] mb-2">
              <div className="flex items-center gap-2">
                <Satellite className="w-4 h-4 text-[#38BDF8]" />
                <span className="text-xs font-bold text-[#EDF3F9]">Authentic Satellite Radiance</span>
                {activeCrop && (
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-[#1E2E42] text-[#96A8BB]">
                    {activeCrop.satellite_sensor}
                  </span>
                )}
              </div>

              {/* Spectral Channel Selector */}
              {activeCrop && (
                <div className="flex items-center gap-1">
                  {['TIR-1', 'TIR-2', 'WV', 'MIR'].map((ch) => (
                    <button
                      key={ch}
                      onClick={() => setSelectedChannel(ch)}
                      className={`px-2 py-0.5 rounded text-[10px] font-bold cursor-pointer transition-colors ${
                        selectedChannel === ch
                          ? 'bg-[#38BDF8] text-[#0B111B]'
                          : 'bg-[#172333] hover:bg-[#1D2B3D] text-[#96A8BB] border border-[#1E2E42]'
                      }`}
                    >
                      {ch}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {activeCrop && cropImageUrl ? (
              <div className="flex-1 flex flex-col sm:flex-row gap-3 items-center justify-center">
                <div className="relative aspect-square h-full max-h-[160px] bg-[#070D14] border border-[#1E2E42] rounded overflow-hidden flex items-center justify-center">
                  <img
                    src={cropImageUrl}
                    alt={`${selectedStorm} ${selectedChannel}`}
                    className="w-full h-full object-contain filter contrast-105"
                  />
                  <div className="absolute top-1 left-1 bg-[#0B111B]/80 px-1.5 py-0.5 rounded text-[9px] font-mono text-[#38BDF8]">
                    {selectedChannel} (Physical Kelvin)
                  </div>
                </div>

                <div className="flex-1 flex flex-col justify-center space-y-1 text-xs text-[#96A8BB]">
                  <div className="font-mono text-[11px] text-[#EDF3F9] font-semibold break-all">
                    {activeCrop.crop_filename}
                  </div>
                  <div>
                    Acquisition Time:{' '}
                    <span className="font-mono text-[#EDF3F9]">
                      {(activeCrop.timestamp_utc || (activeCrop as any).acquisition_time_utc || '').replace('T', ' ').replace('Z', ' UTC')}
                    </span>
                  </div>
                  <div>
                    Grid & Extent:{' '}
                    <span className="text-[#EDF3F9]">
                      201 × 201 px ({activeCrop.physical_extent_km} × {activeCrop.physical_extent_km} km)
                    </span>
                  </div>
                  <div>
                    Resolution:{' '}
                    <span className="text-[#EDF3F9]">{activeCrop.grid_resolution_km} km / pixel</span>
                  </div>
                  <div className="text-[10px] text-[#61BACB] pt-1">
                    Provenance: {activeCrop.provenance}
                  </div>
                </div>
              </div>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center text-center p-4 border border-dashed border-[#1E2E42] rounded">
                <Satellite className="w-8 h-8 text-[#96A8BB]/40 mb-2" />
                <div className="text-xs font-semibold text-[#96A8BB]">
                  No Synchronized Satellite Overpass at this Timestep
                </div>
                <p className="text-[11px] text-[#96A8BB]/70 max-w-sm mt-1">
                  Authentic INSAT-3DR/3DS Level-1B imagery is acquired at ~3-hour rapid scan intervals.
                  Click one of the curated "Overpass" milestones above to inspect authentic multispectral crops.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* RIGHT COLUMN: MODULE A, MODULE B, LANDFALL & SCORECARD (5 cols on lg) */}
        <div className="lg:col-span-5 flex flex-col overflow-y-auto p-4 space-y-4 bg-[#111B28]">
          {/* Cyclone Header Card */}
          <div className="bg-[#172333] border border-[#1E2E42] rounded-lg p-3 space-y-2">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-bold text-[#EDF3F9]">
                    Cyclone {selectedStorm}
                  </h2>
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-[#61BACB]/20 text-[#61BACB] border border-[#61BACB]/40">
                    {timelineData?.season_year}
                  </span>
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-[#1E2E42] text-[#96A8BB]">
                    {timelineData?.ocean_basin}
                  </span>
                </div>
                <div className="text-[11px] text-[#96A8BB] font-mono mt-0.5">
                  SID: {timelineData?.canonical_sid || 'N/A'} • Fix #{currentStepIndex + 1}
                </div>
              </div>

              {/* Category Badge */}
              <div className="text-right">
                <span className="inline-block px-2 py-0.5 rounded text-xs font-bold bg-[#D86F6F]/20 text-[#D86F6F] border border-[#D86F6F]/40">
                  {replayStep?.origin_fix?.category || (replayStep?.origin_fix as any)?.imd_category || (timelineData ? 'Unknown / Insufficient observation data' : '--')}
                </span>
                <div className="text-[10px] text-[#96A8BB] font-mono mt-0.5">
                  Official IMD Scale
                </div>
              </div>
            </div>

            {/* Current Ground-Truth State at T_0 */}
            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-[#1E2E42]/80 text-center">
              <div className="bg-[#111B28] p-2 rounded border border-[#1E2E42]">
                <div className="text-[10px] text-[#96A8BB] uppercase font-bold">Obs. Wind (IMD)</div>
                <div className="text-sm font-bold font-mono text-[#EDF3F9]">
                  {replayStep?.origin_fix?.wind_knots != null || (replayStep?.origin_fix as any)?.wind_speed_knots != null
                    ? `${replayStep?.origin_fix?.wind_knots ?? (replayStep?.origin_fix as any)?.wind_speed_knots} kt`
                    : 'Unavailable'}
                </div>
                <div className="text-[9px] text-[#96A8BB]">3-min sustained</div>
              </div>

              <div className="bg-[#111B28] p-2 rounded border border-[#1E2E42]">
                <div className="text-[10px] text-[#96A8BB] uppercase font-bold">Center Coordinates</div>
                <div className="text-xs font-bold font-mono text-[#EDF3F9] pt-0.5">
                  {replayStep?.origin_fix
                    ? `${replayStep.origin_fix.latitude.toFixed(2)}°N`
                    : '--'}
                  <br />
                  {replayStep?.origin_fix
                    ? `${replayStep.origin_fix.longitude.toFixed(2)}°E`
                    : '--'}
                </div>
              </div>

              <div className="bg-[#111B28] p-2 rounded border border-[#1E2E42]">
                <div className="text-[10px] text-[#96A8BB] uppercase font-bold">Epistemic Status</div>
                <div className="text-xs font-bold text-[#10B981] pt-1">
                  OBSERVED
                </div>
                <div className="text-[9px] text-[#96A8BB]">IBTrACS Ground Truth</div>
              </div>
            </div>
          </div>

          {/* COASTLINE CROSSING & LANDFALL INTELLIGENCE CARD */}
          <div className="bg-[#172333] border border-[#1E2E42] rounded-lg p-3 space-y-2">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertOctagon className={`w-4 h-4 ${landfall?.has_crossing ? 'text-[#F43F5E]' : 'text-[#10B981]'}`} />
                <span className="text-xs font-bold text-[#EDF3F9]">
                  Coastline Crossing & Landfall Detector
                </span>
              </div>
              <span
                className={`px-1.5 py-0.5 rounded text-[9px] font-bold border ${
                  landfall?.has_crossing
                    ? 'bg-[#F43F5E]/20 text-[#F43F5E] border-[#F43F5E]/40'
                    : 'bg-[#10B981]/20 text-[#10B981] border-[#10B981]/40'
                }`}
              >
                {landfall?.has_crossing ? 'CROSSING PROJECTED' : 'OPEN OCEAN'}
              </span>
            </div>

            {landfall?.has_crossing ? (
              <div className="bg-[#F43F5E]/10 border border-[#F43F5E]/30 rounded p-2.5 space-y-1.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-[#96A8BB] text-[10px] font-bold uppercase">Intercepted Coast:</span>
                  <span className="text-[#EDF3F9] font-bold text-sm">
                    {landfall.intercepted_territory || 'Coastal Sector'}
                  </span>
                </div>
                <div className="flex items-center justify-between font-mono text-[11px]">
                  <span className="text-[#96A8BB]">Est. Crossing UTC:</span>
                  <span className="text-[#F43F5E] font-bold">
                    {(landfall.estimated_crossing_time_utc || '').replace('T', ' ').substring(0, 16)} UTC (+{landfall.lead_time_hours}h)
                  </span>
                </div>
                <div className="flex items-center justify-between font-mono text-[11px]">
                  <span className="text-[#96A8BB]">Intersection Point:</span>
                  <span className="text-[#EDF3F9]">
                    {landfall.crossing_latitude?.toFixed(2)}°N, {landfall.crossing_longitude?.toFixed(2)}°E
                  </span>
                </div>
                <div className="text-[9px] text-[#D86F6F] italic pt-1 border-t border-[#F43F5E]/20 leading-tight">
                  {landfall.disclaimer}
                </div>
              </div>
            ) : (
              <div className="bg-[#111B28] rounded p-2.5 border border-[#1E2E42] space-y-1.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-[#96A8BB] text-[10px]">Landfall Status:</span>
                  <span className="text-[#10B981] font-semibold text-[11px]">
                    No Landfall Projected Within 24h Horizon
                  </span>
                </div>
                {landfall?.distance_to_coast_km && (
                  <div className="grid grid-cols-3 gap-1.5 pt-1 text-center font-mono text-[10px]">
                    <div className="bg-[#172333] p-1.5 rounded">
                      <span className="text-[#96A8BB] block">+6h Coast Dist</span>
                      <span className="text-[#EDF3F9] font-bold">{landfall.distance_to_coast_km['6h'] ?? '-'} km</span>
                    </div>
                    <div className="bg-[#172333] p-1.5 rounded">
                      <span className="text-[#96A8BB] block">+12h Coast Dist</span>
                      <span className="text-[#EDF3F9] font-bold">{landfall.distance_to_coast_km['12h'] ?? '-'} km</span>
                    </div>
                    <div className="bg-[#172333] p-1.5 rounded">
                      <span className="text-[#96A8BB] block">+24h Coast Dist</span>
                      <span className="text-[#EDF3F9] font-bold">{landfall.distance_to_coast_km['24h'] ?? '-'} km</span>
                    </div>
                  </div>
                )}
                <div className="text-[9px] text-[#96A8BB] italic pt-0.5">
                  Nearest coastal sector: <strong className="text-[#CCD7E2]">{landfall?.nearest_territory || 'Mainland'}</strong>.
                </div>
              </div>
            )}
          </div>

          {/* MODULE B PANEL: MULTI-MODEL TRAJECTORY INTELLIGENCE */}
          <div className="bg-[#172333] border border-[#1E2E42] rounded-lg p-3 space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Target className="w-4 h-4 text-[#61BACB]" />
                <div>
                  <div className="text-xs font-bold text-[#EDF3F9]">
                    Module B: Multi-Model Forward Projections
                  </div>
                  <div className="text-[9px] text-[#96A8BB]">
                    Deterministic multi-model comparison (not a calibrated probabilistic ensemble)
                  </div>
                </div>
              </div>
              <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#61BACB]/20 text-[#61BACB] border border-[#61BACB]/30">
                {replayStep?.module_b?.epistemic_status || 'BASELINE'}
              </span>
            </div>

            {replayStep?.module_b?.forecast_points && replayStep.module_b.forecast_points.length > 0 ? (
              <div className="space-y-2">
                {/* Active Model Horizon Points */}
                <div className="grid grid-cols-3 gap-2">
                  {replayStep.module_b.forecast_points.map((pt) => (
                    <div
                      key={pt.lead_time_hours}
                      className="bg-[#111B28] p-2 rounded border border-[#1E2E42] space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-bold text-[#E6AB65]">
                          +{pt.lead_time_hours}h Lead
                        </span>
                        <span className="text-[9px] font-mono text-[#96A8BB]">
                          {pt.valid_time_utc.substring(11, 16)}Z
                        </span>
                      </div>
                      <div className="text-xs font-mono font-bold text-[#EDF3F9]">
                        {pt.predicted_latitude.toFixed(2)}°N, {pt.predicted_longitude.toFixed(2)}°E
                      </div>
                      <div className="text-[11px] font-semibold text-[#61BACB]">
                        {pt.predicted_wind_knots} kt
                        <span className="text-[9px] font-normal text-[#96A8BB]">
                          {' '}({pt.wind_averaging_period || (pt.predicted_imd_category === 'NOT_COMPARABLE' ? 'Unverified' : '3-min')})
                        </span>
                      </div>
                      <div className="text-[9px] text-[#96A8BB] truncate">
                        {pt.predicted_imd_category === 'NOT_COMPARABLE' || pt.predicted_imd_category === 'UNVERIFIED_WIND_CONVENTION' ? (
                          <span className="px-1.5 py-0.5 rounded text-[8px] font-semibold bg-[#261D1D] text-[#E06C75] border border-[#E06C75]/40" title="Intensity category derived only when wind convention strictly matches IMD 3-min classification standard">
                            NOT_COMPARABLE
                          </span>
                        ) : (
                          pt.predicted_imd_category
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Model Metadata Summary */}
                <div className="text-[10px] text-[#96A8BB] flex flex-col gap-1 pt-1 border-t border-[#1E2E42]">
                  <div className="flex items-center justify-between">
                    <span>Track: <code className="text-[#61BACB] font-semibold">{replayStep.module_b.model_composition?.track_model_name || replayStep.module_b.model_name || selectedModel}</code></span>
                    <span>Horizon: +24h Max (Causal)</span>
                  </div>
                  {replayStep.module_b.model_composition && (
                    <div className="flex items-center justify-between text-[9px] text-[#96A8BB]/80">
                      <span>Wind: <code className="text-[#E6AB65]">{replayStep.module_b.model_composition.wind_model_name}</code></span>
                      <span className="px-1.5 py-0.2 rounded bg-[#172333] border border-[#1E2E42] text-[#96A8BB]">
                        {replayStep.module_b.model_composition.is_decoupled ? 'Decoupled' : 'Coupled'}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="p-2.5 bg-[#111B28] rounded border border-[#1E2E42] text-[11px] text-[#96A8BB]">
                Insufficient historical fixes (&lt; 2 observations) to generate forward velocity vector.
              </div>
            )}
          </div>

          {/* RETROSPECTIVE VERIFICATION & MULTI-MODEL SCORECARD */}
          {showVerification && (
            <div className="bg-[#172333] border border-[#1E2E42] rounded-lg p-3 space-y-2.5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <BarChart2 className="w-4 h-4 text-[#CCD7E2]" />
                  <span className="text-xs font-bold text-[#EDF3F9]">
                    Retrospective Verification Scorecard
                  </span>
                </div>
                <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#CCD7E2]/20 text-[#CCD7E2] border border-[#CCD7E2]/30">
                  RETROSPECTIVE_VERIFICATION
                </span>
              </div>

              {replayStep?.verification?.horizons && replayStep.verification.horizons.length > 0 ? (
                <div className="space-y-2.5">
                  {/* Multi-Model Error Comparison Table */}
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="border-b border-[#1E2E42] text-[10px] text-[#96A8BB]">
                          <th className="pb-1 font-semibold">Lead</th>
                          <th className="pb-1 font-semibold">Observed Fix</th>
                          <th className="pb-1 font-semibold text-right">B1 Geo</th>
                          <th className="pb-1 font-semibold text-right">B2 GRU</th>
                          <th className="pb-1 font-semibold text-right">B3 Hyb</th>
                          <th className="pb-1 font-semibold text-right">B0 Stat</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#1E2E42]/60 font-mono text-[11px]">
                        {replayStep.verification.horizons.map((h) => {
                          const comp = h.model_comparison || {};
                          const isMissing = h.observed_status === 'MISSING' || h.observed_latitude == null;
                          return (
                            <tr key={h.lead_time_hours} className="hover:bg-[#1D2B3D]/50">
                              <td className="py-1 text-[#E6AB65] font-bold">+{h.lead_time_hours}h</td>
                              <td className="py-1 text-[#EDF3F9]">
                                {!isMissing && h.observed_latitude != null && h.observed_longitude != null ? (
                                  <>
                                    {h.observed_latitude.toFixed(2)}°N, {h.observed_longitude.toFixed(2)}°E
                                    <span className="block text-[9px] text-[#96A8BB] font-sans">
                                      {h.observed_category || 'Best Track'} ({h.observed_wind_knots ?? '-'} kt)
                                    </span>
                                  </>
                                ) : (
                                  <span className="text-[#96A8BB] text-[10px] italic">
                                    Fix Missing / Dissipated (Zero Synthesis)
                                  </span>
                                )}
                              </td>
                              <td className={`py-1 text-right font-bold ${h.best_model === 'constant_velocity_geodesic' ? 'text-[#10B981]' : 'text-[#EDF3F9]'}`}>
                                {comp.constant_velocity_geodesic?.track_error_km != null
                                  ? `${comp.constant_velocity_geodesic.track_error_km.toFixed(1)} km`
                                  : (h.track_error_km != null ? `${h.track_error_km.toFixed(1)} km` : '--')}
                              </td>
                              <td className={`py-1 text-right font-bold ${h.best_model === 'learned_track_gru' ? 'text-[#10B981]' : 'text-[#A78BFA]'}`}>
                                {comp.learned_track_gru?.track_error_km != null ? `${comp.learned_track_gru.track_error_km.toFixed(1)} km` : '--'}
                              </td>
                              <td className={`py-1 text-right font-bold ${h.best_model === 'hybrid_residual' ? 'text-[#10B981]' : 'text-[#2DD4BF]'}`}>
                                {comp.hybrid_residual?.track_error_km != null ? `${comp.hybrid_residual.track_error_km.toFixed(1)} km` : '--'}
                              </td>
                              <td className={`py-1 text-right text-[#94A3B8]`}>
                                {comp.persistence_stationary?.track_error_km != null ? `${comp.persistence_stationary.track_error_km.toFixed(1)} km` : '--'}
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>

                  {/* Best Overall Model Banner */}
                  {replayStep.verification.best_overall_model && (
                    <div className="p-2 bg-[#10B981]/10 border border-[#10B981]/30 rounded text-xs flex items-center justify-between">
                      <span className="text-[#10B981] font-bold text-[11px] flex items-center gap-1.5">
                        <Check className="w-3.5 h-3.5" />
                        <span>Best Retrospectively Verified Model for this Case (not a predictive guarantee):</span>
                      </span>
                      <span className="font-bold text-[#EDF3F9] font-mono text-[11px]">
                        {replayStep.verification.model_summary?.[replayStep.verification.best_overall_model]?.model_name || replayStep.verification.best_overall_model}
                        {' '}
                        ({replayStep.verification.model_summary?.[replayStep.verification.best_overall_model]?.mean_track_error_km} km mean)
                      </span>
                    </div>
                  )}

                  {/* Informative Scientific Note */}
                  <div className="p-2 bg-[#111B28] rounded border border-[#1E2E42] text-[10px] text-[#96A8BB] leading-relaxed">
                    <strong className="text-[#61BACB]">Scientific Note:</strong> Constant-velocity geodesic extrapolation (B1) serves as the primary operational baseline. Neural displacements (B2 / B3) correct along-track acceleration but require continuous historical conditioning. Hybrid residual (B3) bounds neural drift to within ±45 km (+6h) and ±200 km (+24h).
                  </div>
                </div>
              ) : (
                <div className="p-2.5 bg-[#111B28] rounded border border-[#1E2E42] text-[11px] text-[#96A8BB]">
                  No retrospective ground-truth fixes available within the forecast horizon (storm termination or lack of IBTrACS best-track fixes).
                </div>
              )}
            </div>
          )}

          {/* MODULE A PANEL: SATELLITE CLASSIFICATION & INTENSITY */}
          <div className="bg-[#172333] border border-[#1E2E42] rounded-lg p-3 space-y-2.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Flame className="w-4 h-4 text-[#E6AB65]" />
                <span className="text-xs font-bold text-[#EDF3F9]">
                  Module A: Current Intensity Inference
                </span>
              </div>
              <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-[#E6AB65]/20 text-[#E6AB65] border border-[#E6AB65]/30">
                {replayStep?.module_a?.epistemic_status || 'MODEL_PREDICTION'}
              </span>
            </div>

            {replayStep?.module_a && replayStep.module_a.status === 'SUCCESS' ? (
              <div className="space-y-2">
                <div className="grid grid-cols-2 gap-2">
                  <div className="bg-[#111B28] p-2 rounded border border-[#1E2E42]">
                    <div className="text-[10px] text-[#96A8BB]">Predicted Wind (Native 1-min)</div>
                    <div className="text-base font-bold font-mono text-[#E6AB65]">
                      {replayStep.module_a.intensity?.predicted_wind_knots != null
                        ? `${replayStep.module_a.intensity.predicted_wind_knots.toFixed(1)} kt`
                        : '--'}
                    </div>
                    <div className="text-[9px] text-[#96A8BB]">satellite_cnn (ResNet-18)</div>
                  </div>

                  <div className="bg-[#111B28] p-2 rounded border border-[#1E2E42]">
                    <div className="text-[10px] text-[#96A8BB]">Predicted Class (1-min Head)</div>
                    <div className="text-xs font-bold text-[#EDF3F9] pt-1">
                      {replayStep.module_a.intensity?.predicted_category_name || 'N/A'}
                    </div>
                    <div className="text-[9px] text-[#96A8BB]">6-Class Softmax Head</div>
                  </div>
                </div>

                {replayStep.module_a.limitations && (
                  <div className="p-2 bg-[#111B28] rounded border border-[#E6AB65]/30 text-[9px] text-[#96A8BB] leading-relaxed">
                    <strong className="text-[#E6AB65]">Cross-Domain Advisory:</strong> {replayStep.module_a.limitations}
                  </div>
                )}

                {/* Ground Truth & Error Attribution Card */}
                {replayStep.module_a.ground_truth_reference && (
                  <div className="p-2 bg-[#111B28] rounded border border-[#1E2E42] space-y-1 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-semibold text-[#96A8BB]">
                        JTWC 1-min Ground Truth:
                      </span>
                      <span className="font-mono font-bold text-[#EDF3F9]">
                        {replayStep.module_a.ground_truth_reference.jtwc_1min_wind_knots != null
                          ? `${replayStep.module_a.ground_truth_reference.jtwc_1min_wind_knots} kt`
                          : 'N/A'}
                      </span>
                    </div>

                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-semibold text-[#96A8BB]">
                        Native Error (vs JTWC 1-min):
                      </span>
                      <span className="font-mono font-bold text-[#E6AB65]">
                        {replayStep.module_a.ground_truth_reference.native_error_knots != null
                          ? `${replayStep.module_a.ground_truth_reference.native_error_knots > 0 ? '+' : ''}${replayStep.module_a.ground_truth_reference.native_error_knots.toFixed(1)} kt`
                          : 'N/A'}
                      </span>
                    </div>

                    <div className="flex items-center justify-between pt-1 border-t border-[#1E2E42]/60">
                      <span className="text-[10px] text-[#96A8BB]">
                        Observed IMD Ground Truth (3-min):
                      </span>
                      <span className="font-mono text-[#EDF3F9]">
                        {replayStep.module_a.ground_truth_reference.imd_3min_wind_knots != null
                          ? `${replayStep.module_a.ground_truth_reference.imd_3min_wind_knots} kt`
                          : 'N/A'}
                      </span>
                    </div>

                    <div className="text-[9px] text-[#96A8BB] italic pt-0.5">
                      {replayStep.module_a.ground_truth_reference.scientific_note}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="p-2.5 bg-[#111B28] rounded border border-[#1E2E42] text-[11px] text-[#96A8BB] flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-[#96A8BB]/60 shrink-0" />
                <span>
                  Module A inference requires a synchronized satellite overpass. Advance to an overpass fix to trigger deep inference.
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* 4. SCIENTIFIC CONVENTIONS & METHODOLOGY MODAL */}
      {showScientificModal && (
        <div
          onClick={() => setShowScientificModal(false)}
          className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="bg-[#111B28] border border-[#1E2E42] rounded-lg max-w-2xl w-full p-5 space-y-4 max-h-[85vh] overflow-y-auto shadow-2xl"
          >
            <div className="flex items-center justify-between border-b border-[#1E2E42] pb-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-[#61BACB]" />
                <h3 className="text-sm font-bold text-[#EDF3F9]">
                  VAYUMARG P1.3H-G2.2 Scientific Governance & Trajectory Conventions
                </h3>
              </div>
              <button
                onClick={() => setShowScientificModal(false)}
                className="text-[#96A8BB] hover:text-[#EDF3F9] text-xs font-bold px-2 py-1 bg-[#172333] rounded cursor-pointer"
              >
                ✕ Close
              </button>
            </div>

            <div className="space-y-3 text-xs text-[#96A8BB] leading-relaxed">
              <div>
                <h4 className="font-bold text-[#EDF3F9] mb-1">1. Continuous Projected Trajectory & Geodesic Interpolation</h4>
                <p>
                  Trajectories connecting issue time T₀ to +6h, +12h, and +24h are interpolated along great-circle arcs at 1-hour intervals. Official model forecast coordinates are preserved exactly as <code>MODEL_FORECAST_ENDPOINT</code>. Intermediate points are identified as <code>VISUALIZATION_INTERPOLATION</code> to prevent misrepresentation as independent numerical model runs.
                </p>
              </div>

              <div>
                <h4 className="font-bold text-[#EDF3F9] mb-1">2. Experimental Coastline Crossing vs Official Landfall Warnings</h4>
                <p>
                  The coastline intersection tool tests geometric intersection between the projected centreline and authentic Natural Earth coastal boundary polygons. It is designated <code>EXPERIMENTAL_CENTRELINE_CROSSING</code> for scientific research. It does <strong>not</strong> constitute an official IMD landfall warning, meteorological strike probability, or cone of uncertainty.
                </p>
              </div>

              <div>
                <h4 className="font-bold text-[#EDF3F9] mb-1">3. Deterministic Multi-Model Trajectory Comparison (B0, B1, B2, B3)</h4>
                <p>
                  VAYUMARG evaluates deterministic trajectory models side-by-side. It does <strong>not</strong> present a calibrated probabilistic ensemble or strike-probability cone. Retrospective model rankings reflect historical verification on specific validation cases and do not constitute a forward predictive guarantee.
                  <br /><br />
                  <strong>B0 (Stationary Persistence):</strong> Fixed origin coordinate and intensity.<br />
                  <strong>B1 (Constant-Velocity Geodesic):</strong> Great-circle extrapolation based on historical translational velocity.<br />
                  <strong>B2 (Track GRU):</strong> Recurrent spatiotemporal neural network predicting displacements.<br />
                  <strong>B3 (Hybrid Residual):</strong> Geodesic baseline with bounded neural residual corrections (±45 km at +6h, ±200 km at +24h). Intensity uses persistence wind due to an untrained neural wind head.
                </p>
              </div>

              <div>
                <h4 className="font-bold text-[#EDF3F9] mb-1">4. Wind Averaging Conventions & Rejection of Universal Multipliers</h4>
                <p>
                  IMD mandates 3-minute sustained wind averaging. NOAA and JTWC models employ 1-minute sustained wind. Universal scalar multipliers (e.g. 0.88 or 0.94) are rejected as scientifically invalid across turbulent boundary layers.
                </p>
              </div>
            </div>

            <div className="pt-2 border-t border-[#1E2E42] text-right">
              <button
                onClick={() => setShowScientificModal(false)}
                className="px-4 py-1.5 bg-[#61BACB] hover:bg-[#4EA8B9] text-[#0B111B] text-xs font-bold rounded cursor-pointer"
              >
                Understood & Acknowledged
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
