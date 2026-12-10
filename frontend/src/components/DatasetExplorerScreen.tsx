import React, { useState, useEffect } from 'react';
import {
  Search,
  Satellite,
  ArrowRight,
  MapPin,
} from 'lucide-react';
import type { StormProfile } from '../types';
import { fetchStorms } from '../api';

const API_BASE = '/api';

interface DatasetExplorerScreenProps {
  onSelectStormAndLaunch?: (stormName: string, tab: string) => void;
}

export const DatasetExplorerScreen: React.FC<DatasetExplorerScreenProps> = ({
  onSelectStormAndLaunch,
}) => {
  const [storms, setStorms] = useState<StormProfile[]>([]);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedBasin, setSelectedBasin] = useState<'ALL' | 'ARB' | 'BOB'>('ALL');
  const [selectedIntensity, setSelectedIntensity] = useState<string>('ALL');
  const [filterInsatOnly, setFilterInsatOnly] = useState<boolean>(false);
  const [filterReplayOnly, setFilterReplayOnly] = useState<boolean>(false);
  const [filterTestCohortOnly, setFilterTestCohortOnly] = useState<boolean>(false);
  const [selectedStormName, setSelectedStormName] = useState<string>('BIPARJOY');
  // Server-side archive search: the default list is the 100-system front page, so a
  // query is sent to the backend to search the whole archive instead of only these 100.
  const [searchResults, setSearchResults] = useState<StormProfile[] | null>(null);
  const [fixCount, setFixCount] = useState<number | null>(null);
  const [searchMeta, setSearchMeta] = useState<{ total: number; query: string } | null>(null);

  useEffect(() => {
    fetchStorms()
      .then((data) => {
        setStorms(data);
      })
      .catch(console.error);
    fetch(`${API_BASE}/health`)
      .then((r) => (r.ok ? r.json() : null))
      .then((h) => { if (h && typeof h.total_track_observations === 'number') setFixCount(h.total_track_observations); })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const q = searchQuery.trim();
    if (q.length < 2) {
      setSearchResults(null);
      setSearchMeta(null);
      return;
    }
    const handle = setTimeout(() => {
      fetch(`${API_BASE}/storms?search=${encodeURIComponent(q)}&limit=200`)
        .then((r) => {
          if (!r.ok) throw new Error(String(r.status));
          return r.json();
        })
        .then((data: StormProfile[]) => {
          setSearchResults(data);
          setSearchMeta({ total: data.length, query: q });
        })
        .catch(() => {
          setSearchResults(null);
          setSearchMeta(null);
        });
    }, 200);
    return () => clearTimeout(handle);
  }, [searchQuery]);

  const candidateStorms = searchResults ?? storms;

  const selectedStorm = storms.find(
    (s) => s.canonical_name.toUpperCase() === selectedStormName.toUpperCase()
  ) || storms[0];

  const filteredStorms = candidateStorms.filter((s) => {
    // Search query (matches canonical name, season year, basin, SID, or display name)
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const matchName = s.canonical_name.toLowerCase().includes(q);
      const matchYear = s.season_year.toString().includes(q);
      const matchBasin = s.primary_basin.toLowerCase().includes(q);
      const sid = (s.canonical_sid || (s as any).storm_sid || s.storm_id || '').toLowerCase();
      const matchSid = sid.includes(q);
      const matchDisplay = (s.display_name || '').toLowerCase().includes(q);
      if (!matchName && !matchYear && !matchBasin && !matchSid && !matchDisplay) return false;
    }

    // Basin filter
    if (selectedBasin === 'ARB' && !s.primary_basin.toLowerCase().includes('arabian')) return false;
    if (selectedBasin === 'BOB' && !s.primary_basin.toLowerCase().includes('bengal')) return false;

    // Intensity filter
    if (selectedIntensity !== 'ALL') {
      // The archive does not carry a category for every storm; an unguarded
      // .includes() on undefined crashed the whole SPA when a chip was clicked.
      const category = (s.official_category || '').toString();
      if (selectedIntensity === 'VSCS' && !category.includes('Very Severe')) return false;
      if (selectedIntensity === 'ESCS' && !category.includes('Extremely Severe')) return false;
      if (selectedIntensity === 'SuCS' && !category.includes('Super')) return false;
      if (selectedIntensity === 'CS' && !category.includes('Cyclonic')) return false;
    }

    // Telemetry flags
    if (filterInsatOnly && !s.has_satellite_crop) return false;
    if (filterTestCohortOnly && !(s as any).is_test_cohort) return false;
    if (filterReplayOnly && !(s as any).track_ready && !['BIPARJOY', 'AMPHAN', 'TAUKTAE', 'FANI', 'REMAL', 'DANA', 'YAAS'].includes(s.canonical_name.toUpperCase())) {
      return false;
    }

    return true;
  });

  const handleLaunch = (stormName: string, tab: 'trajectory-studio' | 'satellite-laboratory') => {
    if (onSelectStormAndLaunch) {
      onSelectStormAndLaunch(stormName, tab);
    }
  };

  return (
    <div className="flex-1 flex flex-col w-full h-full overflow-y-auto bg-surface text-on-surface select-none">
      {/* Sub-Header / Telemetry Utility Strip */}
      <section className="w-full px-margin py-space-xs flex flex-wrap items-center justify-between gap-space-sm font-mono-sm text-mono-sm text-on-surface-variant bg-surface-container-low border-b border-outline-variant/60">
        <div className="flex items-center gap-space-md">
          <span className="font-bold text-secondary uppercase tracking-widest">
            ARCHIVE REPOSITORY // 05
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-secondary"></span>
          <span>NIO BASIN (45°E – 100°E / 0°N – 30°N)</span>
          <span className="hidden md:inline text-outline-variant">::</span>
          <span className="hidden md:inline">HISTORICAL HOMOGENIZATION V4.2</span>
        </div>
        <div className="flex items-center gap-space-lg font-label-caps text-label-caps">
          <span>TEMPORAL SPAN: 1982 – 2024</span>
          <span className="bg-surface-container px-space-xs py-0.5 text-primary font-bold border border-outline-variant">
            {fixCount === null ? '…' : fixCount.toLocaleString('en-US')} SYNOPTIC FIXES
          </span>
        </div>
      </section>

      {/* Query & Filtering Matrix Panel */}
      <section className="w-full px-margin py-space-md bg-surface border-b border-outline-variant space-y-space-sm">
        <div className="flex flex-col md:flex-row items-stretch md:items-center justify-between gap-space-md">
          {/* Search Input */}
          <div className="relative flex-1 max-w-xl">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by storm name (e.g. Biparjoy, Amphan, 2021, BOB-02)..."
              className="w-full bg-surface-container border border-outline-variant pl-9 pr-4 py-2 text-xs font-mono text-primary placeholder-on-surface-variant focus:outline-none focus:border-secondary"
            />
          </div>

          {/* Quick Stats */}
          <div className="flex items-center gap-space-md font-mono-sm text-mono-sm text-on-surface-variant">
            <span>SHOWING: <strong className="text-primary">{filteredStorms.length}</strong> SYSTEMS</span>
            {searchMeta && (
              <span className="text-secondary">
                FULL-ARCHIVE SEARCH “{searchMeta.query}” → {searchMeta.total} MATCHES BEYOND THE 100-SYSTEM PAGE
              </span>
            )}
            <span>TOTAL ARCHIVED: <strong className="text-primary">{storms.length}</strong></span>
          </div>
        </div>

        {/* Filter Controls Row */}
        <div className="flex flex-wrap items-center justify-between gap-space-sm pt-space-xs text-xs font-mono">
          {/* Basin Chips */}
          <div className="flex items-center gap-1">
            <span className="font-bold text-on-surface-variant uppercase text-[10px] mr-1">Basin:</span>
            {(['ALL', 'ARB', 'BOB'] as const).map((b) => (
              <button
                key={b}
                onClick={() => setSelectedBasin(b)}
                className={`px-2 py-0.5 text-[11px] border cursor-pointer transition-colors ${
                  selectedBasin === b
                    ? 'bg-primary text-on-primary border-primary font-bold'
                    : 'bg-surface-container text-on-surface-variant border-outline-variant hover:bg-surface-container-high'
                }`}
              >
                {b === 'ALL' ? 'ALL BASINS' : b === 'ARB' ? 'ARABIAN SEA (ARB)' : 'BAY OF BENGAL (BOB)'}
              </button>
            ))}
          </div>

          {/* Intensity Selectors */}
          <div className="flex items-center gap-1">
            <span className="font-bold text-on-surface-variant uppercase text-[10px] mr-1">Intensity:</span>
            {(['ALL', 'CS', 'VSCS', 'ESCS', 'SuCS'] as const).map((cat) => (
              <button
                key={cat}
                onClick={() => setSelectedIntensity(cat)}
                className={`px-2 py-0.5 text-[11px] border cursor-pointer transition-colors ${
                  selectedIntensity === cat
                    ? 'bg-secondary text-on-secondary border-secondary font-bold'
                    : 'bg-surface-container text-on-surface-variant border-outline-variant hover:bg-surface-container-high'
                }`}
              >
                {cat === 'ALL' ? 'ALL TIERS' : cat}
              </button>
            ))}
          </div>

          {/* Telemetry Flags */}
          <div className="flex items-center gap-space-md text-[11px]">
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={filterInsatOnly}
                onChange={(e) => setFilterInsatOnly(e.target.checked)}
                className="rounded bg-surface-container border-outline-variant text-secondary"
              />
              <span className="text-primary font-medium">INSAT L1B Granule</span>
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={filterTestCohortOnly}
                onChange={(e) => setFilterTestCohortOnly(e.target.checked)}
                className="rounded bg-surface-container border-outline-variant text-secondary"
              />
              <span className="text-primary font-medium">Verified Test Cohort (51 Active)</span>
            </label>
            <label className="flex items-center gap-1.5 cursor-pointer">
              <input
                type="checkbox"
                checked={filterReplayOnly}
                onChange={(e) => setFilterReplayOnly(e.target.checked)}
                className="rounded bg-surface-container border-outline-variant text-secondary"
              />
              <span className="text-primary font-medium">Trajectory Replay Ready</span>
            </label>
          </div>
        </div>
      </section>

      {/* Main Asymmetric Workspace Layout */}
      <div className="flex-1 w-full px-margin py-space-md grid grid-cols-1 lg:grid-cols-12 gap-space-lg items-stretch">
        {/* LEFT PANE: Geographic Basin Mini-Atlas (Cols 1-5) */}
        <div className="lg:col-span-5 flex flex-col justify-between bg-primary-container text-on-primary-fixed border border-outline-variant min-h-[520px] overflow-hidden">
          {/* Atlas Viewport Header */}
          <div className="w-full px-space-md py-space-xs bg-primary/90 flex items-center justify-between border-b border-[#3D4F58]/50">
            <div className="flex items-center gap-1 font-mono-sm text-mono-sm text-secondary-fixed">
              <MapPin className="w-3.5 h-3.5 text-secondary" />
              <span className="font-bold tracking-widest uppercase">BASIN TRACK PROJECTOR // NIO WGS84</span>
            </div>
            <span className="font-mono-sm text-mono-sm text-primary-fixed-dim">
              {selectedStorm?.canonical_name} ({selectedStorm?.season_year})
            </span>
          </div>

          {/* Interactive Nautical Vector Map */}
          <div className="relative flex-1 w-full min-h-[340px] bg-[#0D1519] flex items-center justify-center overflow-hidden">
            <svg className="w-full h-full object-cover select-none" viewBox="0 0 700 500">
              <defs>
                <radialGradient cx="32%" cy="56%" id="bathyArabianMini" r="42%">
                  <stop offset="0%" stopColor="#182e30" stopOpacity="0.6" />
                  <stop offset="100%" stopColor="#0b1316" stopOpacity="0" />
                </radialGradient>
                <radialGradient cx="74%" cy="48%" id="bathyBayMini" r="40%">
                  <stop offset="0%" stopColor="#233a38" stopOpacity="0.55" />
                  <stop offset="100%" stopColor="#0b1316" stopOpacity="0" />
                </radialGradient>
              </defs>

              {/* Ocean base */}
              <rect fill="#0d1519" height="500" width="700" />
              <rect fill="url(#bathyArabianMini)" height="500" width="700" />
              <rect fill="url(#bathyBayMini)" height="500" width="700" />

              {/* Grid Lines */}
              <g opacity="0.3" stroke="#3D4F58" strokeDasharray="2 4" strokeWidth="0.7">
                <line x1="120" x1-offset="0" x2="120" y1="0" y2="500" />
                <line x1="240" x2="240" y1="0" y2="500" />
                <line x1="360" x2="360" y1="0" y2="500" />
                <line x1="480" x2="480" y1="0" y2="500" />
                <line x1="600" x2="600" y1="0" y2="500" />
                <line x1="0" x2="700" y1="120" y2="120" />
                <line x1="0" x2="700" y1="240" y2="240" />
                <line x1="0" x2="700" y1="360" y2="360" />
              </g>

              {/* Coastline Polygon */}
              <path
                d="M 30 140 L 90 145 L 150 150 L 210 155 L 240 170 L 260 190 L 255 220 L 280 230 L 310 215 L 330 240 L 335 280 L 345 340 L 360 400 L 380 440 L 390 470 L 400 450 L 415 390 L 430 330 L 450 280 L 490 230 L 530 200 L 550 180 L 580 190 L 600 230 L 620 280 L 650 340 L 700 370 L 700 0 L 0 0 L 0 140 Z"
                fill="#17242A"
                stroke="#48606B"
                strokeWidth="1.2"
              />

              {/* Basin Names */}
              <text fill="#2A3C44" fontFamily="Syne" fontSize="16" fontWeight="700" letterSpacing="3" x="140" y="380">
                ARABIAN SEA
              </text>
              <text fill="#2A3C44" fontFamily="Syne" fontSize="16" fontWeight="700" letterSpacing="3" x="480" y="320">
                BAY OF BENGAL
              </text>

              {/* Tracks */}
              {/* Amphan (Bay of Bengal) */}
              <path
                d="M 520 450 Q 515 340 510 260 T 540 160"
                fill="none"
                stroke={selectedStormName === 'AMPHAN' ? '#E05A47' : '#C57A49'}
                strokeWidth={selectedStormName === 'AMPHAN' ? '3.5' : '1.5'}
                opacity={selectedStormName === 'AMPHAN' ? '1' : '0.4'}
              />
              {/* Biparjoy (Arabian Sea) */}
              <path
                d="M 230 460 L 232 400 L 235 340 L 238 280 Q 242 220 270 200 L 305 190"
                fill="none"
                stroke={selectedStormName === 'BIPARJOY' ? '#4FB5B0' : '#FAF9F4'}
                strokeWidth={selectedStormName === 'BIPARJOY' ? '3.5' : '1.5'}
                opacity={selectedStormName === 'BIPARJOY' ? '1' : '0.4'}
              />
              {/* Tauktae */}
              <path
                d="M 270 470 L 280 400 L 290 320 L 300 260 L 305 210"
                fill="none"
                stroke="#FAF9F4"
                strokeWidth="1.5"
                opacity="0.3"
              />
              {/* Fani */}
              <path
                d="M 480 460 Q 490 350 510 270 L 535 200"
                fill="none"
                stroke="#FAF9F4"
                strokeWidth="1.5"
                opacity="0.3"
              />
            </svg>

            {/* Floating Focal Card */}
            {selectedStorm && (
              <div className="absolute bottom-3 left-3 right-3 bg-primary/90 backdrop-blur-md p-space-sm border border-[#3D4F58]/60 space-y-space-xs">
                <div className="flex items-center justify-between font-mono-sm text-mono-sm">
                  <span className="text-secondary font-bold">
                    {selectedStorm.primary_basin} // {selectedStorm.season_year}
                  </span>
                  <span className="text-white font-bold">{selectedStorm.official_category}</span>
                </div>
                <div className="font-headline-md text-headline-md text-white font-bold leading-tight">
                  CYCLONE {selectedStorm.canonical_name}
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs font-mono text-primary-fixed-dim pt-1 border-t border-[#3D4F58]/50">
                  <div>
                    <span className="text-[9px] uppercase block text-on-surface-variant">Peak Wind (IMD)</span>
                    <span className="text-sm font-bold text-white">
                      {selectedStorm.peak_imd_wind_knots ?? '--'} kt
                    </span>
                  </div>
                  <div>
                    <span className="text-[9px] uppercase block text-on-surface-variant">Min Central Pressure</span>
                    <span className="text-sm font-bold text-white">
                      {selectedStorm.min_central_pressure_hpa ?? '--'} hPa
                    </span>
                  </div>
                </div>

                {/* Direct Launch Buttons */}
                <div className="flex gap-2 pt-1">
                  <button
                    onClick={() => handleLaunch(selectedStorm.canonical_name, 'trajectory-studio')}
                    className="flex-1 bg-secondary hover:bg-secondary-fixed text-on-secondary hover:text-primary py-1.5 px-2 font-label-caps text-label-caps font-bold transition-colors flex items-center justify-center gap-1 cursor-pointer"
                  >
                    <span>Launch in Studio</span>
                    <ArrowRight className="w-3 h-3" />
                  </button>

                  {selectedStorm.has_satellite_crop && (
                    <button
                      onClick={() => handleLaunch(selectedStorm.canonical_name, 'satellite-laboratory')}
                      className="bg-surface-container hover:bg-surface-container-high text-primary py-1.5 px-2.5 font-label-caps text-label-caps font-bold transition-colors flex items-center justify-center gap-1 cursor-pointer"
                    >
                      <Satellite className="w-3 h-3 text-secondary" />
                      <span>Mod A</span>
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Historical Landfall Distribution Snapshot */}
          <div className="p-space-sm bg-primary border-t border-[#3D4F58]/50 text-xs font-mono text-primary-fixed-dim flex items-center justify-between">
            <span>Historical Landfall Distribution (NIO):</span>
            <div className="flex gap-space-md font-bold">
              <span className="text-[#4FB5B0]">Bay of Bengal: 67.4%</span>
              <span className="text-[#C57A49]">Arabian Sea: 32.6%</span>
            </div>
          </div>
        </div>

        {/* RIGHT PANE: Catalog Dossier & Benchmark Showcases (Cols 6-12) */}
        <div className="lg:col-span-7 flex flex-col justify-between space-y-space-md">
          {/* Primary Editorial Benchmark Showcases */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-space-md">
            {/* Benchmark Card 1: BIPARJOY */}
            <div
              onClick={() => setSelectedStormName('BIPARJOY')}
              className={`p-space-md border transition-all cursor-pointer ${
                selectedStormName === 'BIPARJOY'
                  ? 'bg-surface-container-high border-secondary shadow-sm'
                  : 'bg-surface-container border-outline-variant hover:bg-surface-container-high'
              }`}
            >
              <div className="flex items-center justify-between font-mono-sm text-mono-sm mb-1">
                <span className="text-secondary font-bold">BENCHMARK 01 // ARB</span>
                <span className="text-primary font-bold">90 kt</span>
              </div>
              <h3 className="font-headline-md text-base font-bold text-primary">BIPARJOY (2023)</h3>
              <div className="text-[11px] text-on-surface-variant font-mono mt-1">
                June 6-19, 2023 • Gujarat Landfall
              </div>
              <div className="flex flex-wrap gap-1 mt-2 font-mono text-[10px]">
                <span className="px-1.5 py-0.5 bg-secondary-container text-primary font-bold">
                  INSAT-3DR L1B
                </span>
                <span className="px-1.5 py-0.5 bg-surface-container-lowest border border-outline-variant text-secondary font-bold">
                  Replay Ready
                </span>
              </div>
            </div>

            {/* Benchmark Card 2: AMPHAN */}
            <div
              onClick={() => setSelectedStormName('AMPHAN')}
              className={`p-space-md border transition-all cursor-pointer ${
                selectedStormName === 'AMPHAN'
                  ? 'bg-surface-container-high border-[#C57A49] shadow-sm'
                  : 'bg-surface-container border-outline-variant hover:bg-surface-container-high'
              }`}
            >
              <div className="flex items-center justify-between font-mono-sm text-mono-sm mb-1">
                <span className="text-[#C57A49] font-bold">BENCHMARK 02 // BOB</span>
                <span className="text-primary font-bold">130 kt IMD</span>
              </div>
              <h3 className="font-headline-md text-base font-bold text-primary">AMPHAN (2020)</h3>
              <div className="text-[11px] text-on-surface-variant font-mono mt-1">
                May 16-21, 2020 • Sundarbans Landfall
              </div>
              <div className="flex flex-wrap gap-1 mt-2 font-mono text-[10px]">
                <span className="px-1.5 py-0.5 bg-[#FFDBC8] text-primary font-bold">
                  INSAT-3DR L1B
                </span>
                <span className="px-1.5 py-0.5 bg-surface-container-lowest border border-outline-variant text-[#C57A49] font-bold">
                  Replay Ready
                </span>
              </div>
            </div>
          </div>

          {/* Historical Storm Registry Table */}
          <div className="flex-1 bg-surface-container border border-outline-variant flex flex-col justify-between overflow-hidden">
            <div className="p-space-sm border-b border-outline-variant bg-surface-container-high flex items-center justify-between">
              <span className="font-label-caps text-label-caps text-primary font-bold uppercase">
                Cataloged Storm Registry (2019 – 2024)
              </span>
              <span className="font-mono-sm text-mono-sm text-on-surface-variant">
                Showing {filteredStorms.length} matches
              </span>
            </div>

            {/* Scrollable List of Storm Items */}
            <div className="overflow-y-auto max-h-[380px] divide-y divide-outline-variant/60">
              {filteredStorms.map((storm) => {
                const isSelected = storm.canonical_name.toUpperCase() === selectedStormName.toUpperCase();
                return (
                  <div
                    key={storm.storm_id}
                    onClick={() => setSelectedStormName(storm.canonical_name)}
                    className={`p-space-sm flex items-center justify-between gap-space-sm transition-colors cursor-pointer ${
                      isSelected
                        ? 'bg-secondary-container/30 border-l-4 border-secondary'
                        : 'hover:bg-surface-container-high'
                    }`}
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-sm text-primary font-mono">
                          {storm.display_name || (storm.canonical_name === 'UNNAMED' ? `Unnamed Cyclone — ${storm.season_year} — ${storm.canonical_sid}` : `${storm.canonical_name} (${storm.season_year})`)}
                        </span>
                        <span className="px-1 py-0.2 text-[9px] font-mono uppercase bg-surface-container border border-outline-variant text-on-surface-variant">
                          {storm.primary_basin}
                        </span>
                      </div>
                      <div className="text-[11px] text-on-surface-variant font-mono mt-0.5 flex items-center gap-2">
                        <span>{storm.official_category || 'Cyclonic System'} • Peak: {storm.peak_imd_wind_knots != null ? `${storm.peak_imd_wind_knots} kt` : 'not in this archive'}</span>
                        <span className="text-[10px] text-outline">SID: {storm.canonical_sid || (storm as any).storm_sid || storm.storm_id}</span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      {(storm as any).is_test_cohort && (
                        <span className="px-1.5 py-0.5 text-[9px] font-mono bg-indigo-500/10 text-indigo-600 border border-indigo-500/30 font-bold">
                          TEST COHORT
                        </span>
                      )}
                      {storm.has_satellite_crop ? (
                        <span className="px-1.5 py-0.5 text-[9px] font-mono bg-secondary/10 text-secondary border border-secondary/30 font-bold">
                          {['BIPARJOY', 'AMPHAN'].includes(storm.canonical_name.toUpperCase()) ? '4 L1B CROPS' : '1 L1B CROP'}
                        </span>
                      ) : (
                        <span className="px-1.5 py-0.5 text-[9px] font-mono bg-surface-container text-on-surface-variant border border-outline-variant">
                          TRACK ONLY
                        </span>
                      )}

                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          const launchId = (storm.canonical_name === 'UNNAMED' || storm.canonical_name.startsWith('UNNAMED_'))
                            ? (storm.canonical_sid || (storm as any).storm_sid || storm.canonical_name)
                            : storm.canonical_name;
                          handleLaunch(launchId, 'trajectory-studio');
                        }}
                        className="p-1 text-primary hover:text-secondary cursor-pointer"
                        title="Launch in Trajectory Studio"
                      >
                        <ArrowRight className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Archival Rigor & Integrity Note */}
            <div className="p-space-sm bg-surface-container-low border-t border-outline-variant text-[10px] font-mono text-on-surface-variant leading-relaxed">
              <strong>HISTORICAL RE-ANALYSIS NOTE:</strong> The archival record acknowledges data gaps; only historical
              storms with verified ISRO / MOSDAC Level-1B Standard pixel matrices and synoptic IBTrACS components are
              enabled for multi-model trajectory replay under strict causal separation (T ≤ T₀).
            </div>
          </div>
        </div>
      </div>

      {/* Colophon & Archival Footer */}
      <footer className="w-full px-margin py-space-sm bg-surface-container border-t border-outline-variant text-[11px] font-mono text-on-surface-variant flex flex-wrap items-center justify-between gap-space-sm">
        <div>VAYUMARG 3.0 // ATMOSPHERIC ATLAS • CYCLONE EXPLORER • WGS84 EPSG:4326</div>
        <div className="text-right">
          Joint re-analysis telemetry compiled via IMD, ISRO MOSDAC, JTWC &amp; IBTrACS v04r01
        </div>
      </footer>
    </div>
  );
};
