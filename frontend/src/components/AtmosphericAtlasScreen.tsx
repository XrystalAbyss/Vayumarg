import React, { useMemo, useState } from 'react';
import type { StormProfile } from '../types';

interface AtmosphericAtlasScreenProps {
  storms: StormProfile[];
  selectedStormName: string;
  onSelectStorm: (stormName: string) => void;
  onNavigate: (tab: string) => void;
}

export const AtmosphericAtlasScreen: React.FC<AtmosphericAtlasScreenProps> = ({
  storms,
  selectedStormName,
  onSelectStorm,
  onNavigate,
}) => {
  const [highlightedStorm, setHighlightedStorm] = useState<'BIPARJOY' | 'AMPHAN'>(
    selectedStormName === 'AMPHAN' ? 'AMPHAN' : 'BIPARJOY'
  );
  // Atlas mode: authentic historical track, or acquired INSAT observations.
  const [atlasMode, setAtlasMode] = useState<'tracks' | 'insat'>('tracks');
  const [activeTimestamp, setActiveTimestamp] = useState<string | null>(null);

  // The globally selected cyclone wins; the case-study highlight is only a
  // fallback so an INSAT inventory selection is never ignored.
  const selectedProfile = storms.find(
    (s) => s.canonical_name.toUpperCase() === String(selectedStormName).toUpperCase()
  ) || storms.find((s) => s.canonical_name.toUpperCase() === highlightedStorm);

  const handleSelectCase = (name: 'BIPARJOY' | 'AMPHAN') => {
    setHighlightedStorm(name);
    onSelectStorm(name);
  };

  return (
    <div className="flex-1 flex flex-col w-full overflow-y-auto bg-surface text-on-surface select-none">
      {/* Top Archival Datum Bar */}
      <section className="w-full px-margin py-space-xs flex flex-wrap items-center justify-between gap-space-sm font-mono-sm text-mono-sm text-on-surface-variant bg-surface-container-low border-b border-outline-variant/60">
        <div className="flex items-center gap-space-md">
          <span className="font-bold tracking-widest text-primary uppercase">
            ARCHIVAL ATLAS // EXPEDITION MODE
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-secondary"></span>
          <span>NORTH INDIAN OCEAN BASIN [NIOB-4326]</span>
          <span className="hidden md:inline text-outline-variant">::</span>
          <span className="hidden md:inline">TEMPORAL WINDOW: 1982-2024 RE-ANALYSIS</span>
        </div>
        <div className="flex items-center gap-space-lg font-label-caps text-label-caps">
          <span className="tracking-widest">ISRO-INSAT 3D/3DR + NOAA IBTrACS v04r01</span>
          <span className="bg-surface-container px-space-xs py-0.5 text-primary font-bold border border-outline-variant/80">
            NON-OPERATIONAL RESEARCH BENCHMARK
          </span>
        </div>
      </section>

      {/* Mode selector: historical track vs acquired INSAT observations */}
      <section className="w-full px-margin pt-space-md">
        <div className="inline-flex rounded-lg border border-outline-variant overflow-hidden">
          {(
            [
              { id: 'tracks', label: 'Historical Tracks' },
              { id: 'insat', label: 'INSAT Satellite Observations' },
            ] as const
          ).map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setAtlasMode(m.id)}
              className={`px-3 py-1.5 text-[12px] font-semibold cursor-pointer transition-colors ${
                atlasMode === m.id
                  ? 'bg-primary text-on-primary'
                  : 'bg-surface-container text-on-surface-variant hover:bg-surface-container-high'
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </section>

      {/* INSAT observation panel — populated only from the physical acquisition inventory */}
      {atlasMode === 'insat' && (
        <InsatAtlasPanel
          profile={selectedProfile ?? null}
          storms={storms}
          activeTimestamp={activeTimestamp}
          onPickTimestamp={setActiveTimestamp}
          onSelectStorm={onSelectStorm}
          onOpenLaboratory={() => onNavigate('satellite-laboratory')}
        />
      )}

      {/* Editorial Canvas: Dual Register Broadsheet Hero */}
      <div className="w-full px-margin py-space-md grid grid-cols-1 xl:grid-cols-12 gap-space-lg items-stretch">
        {/* LEFT PANEL: 5 Columns Editorial Register */}
        <div className="xl:col-span-5 flex flex-col justify-between space-y-space-xl pr-0 xl:pr-space-md">
          {/* Monograph Header Block */}
          <div className="space-y-space-md">
            <div className="inline-flex items-center gap-space-xs font-mono-sm text-mono-sm text-secondary bg-secondary-container/50 px-space-sm py-space-xs border border-secondary/20">
              <span className="material-symbols-outlined text-[15px]">history_edu</span>
              <span className="tracking-widest font-bold uppercase">Geospatial Re-analysis Dossier</span>
            </div>
            <div className="relative pt-space-xs">
              <h1 className="font-display-xl text-display-xl text-primary tracking-tighter uppercase leading-[0.92]">
                The Storm
                <br />
                Has A<br />
                <span className="italic font-light text-on-surface-variant">Path.</span>
              </h1>
              <div className="w-16 h-1 bg-primary mt-space-sm"></div>
            </div>
            <p className="font-body-lg text-body-lg text-on-surface-variant max-w-xl leading-relaxed">
              Explore cyclone kinematic evolution, simulate multi-model trajectory dispersion, and verify
              physics-guided machine learning representations against empirical North Indian Ocean oceanic
              re-analysis records.
            </p>
          </div>

          {/* Active Storm Metric Architecture */}
          <div className="space-y-space-sm">
            <div className="font-label-caps text-label-caps text-outline uppercase tracking-widest flex items-center justify-between">
              <span>Featured Atmospheric Trajectory</span>
              <span className="text-[10px] text-secondary font-mono">T ≤ T₀ CAUSALLY ENFORCED</span>
            </div>
            <div className="grid grid-cols-2 gap-space-md bg-surface-container p-space-md border border-outline-variant">
              <div className="space-y-space-xs">
                <span className="font-mono-sm text-mono-sm text-on-surface-variant uppercase">
                  Active Storm System
                </span>
                <div className="font-headline-md text-headline-md text-primary font-bold">
                  {selectedProfile ? selectedProfile.canonical_name : highlightedStorm}
                </div>
                <div className="font-mono-sm text-mono-sm text-secondary flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-secondary animate-pulse"></span>
                  {highlightedStorm === 'BIPARJOY' ? 'ARABIAN SEA RECURVATURE' : 'BAY OF BENGAL RAPID INTENSIFICATION'}
                </div>
              </div>

              <div className="space-y-space-xs">
                <span className="font-mono-sm text-mono-sm text-on-surface-variant uppercase">
                  Peak Intensity (IMD 3-min)
                </span>
                <div className="font-headline-md text-headline-md text-primary font-bold">
                  {highlightedStorm === 'BIPARJOY' ? '90' : '130'}{' '}
                  <span className="text-body-sm font-normal text-on-surface-variant">kt</span>
                </div>
                <div className="font-mono-sm text-mono-sm text-on-surface-variant">
                  {highlightedStorm === 'BIPARJOY' ? '960 hPa MIN PRES' : '920 hPa MIN PRES'}
                </div>
              </div>

              <div className="space-y-space-xs pt-space-xs border-t border-outline-variant/60">
                <div className="font-mono-md text-mono-md text-primary font-bold">T ≤ T₀ ENFORCED</div>
                <div className="font-mono-sm text-mono-sm text-on-surface-variant">
                  Zero-leakage inference anchor
                </div>
              </div>

              <div className="space-y-space-xs pt-space-xs border-t border-outline-variant/60">
                <div className="font-headline-md text-headline-md text-on-tertiary-container font-bold">
                  {highlightedStorm === 'BIPARJOY' ? '36.4' : '48.2'}{' '}
                  <span className="text-body-sm font-normal text-on-surface-variant">km @ +24h</span>
                </div>
                <div className="font-mono-sm text-mono-sm text-secondary font-bold">
                  B3 Hybrid Geodesic Residual
                </div>
              </div>
            </div>

            {/* Direct Navigation Actions */}
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-space-sm pt-space-xs">
              <button
                onClick={() => {
                  onSelectStorm(highlightedStorm);
                  onNavigate('trajectory-studio');
                }}
                className="flex-1 bg-primary text-on-primary hover:bg-primary-container px-space-md py-space-sm font-label-caps text-label-caps tracking-widest uppercase transition-colors flex items-center justify-center gap-2 cursor-pointer shadow-sm"
              >
                <span>Enter Trajectory Studio</span>
                <span className="material-symbols-outlined text-[16px]">arrow_forward</span>
              </button>

              <button
                onClick={() => {
                  onSelectStorm(highlightedStorm);
                  onNavigate('satellite-laboratory');
                }}
                className="bg-surface-container-high hover:bg-surface-container-highest text-primary border border-outline-variant px-space-md py-space-sm font-label-caps text-label-caps tracking-widest uppercase transition-colors flex items-center justify-center gap-2 cursor-pointer"
              >
                <span className="material-symbols-outlined text-[16px] text-secondary">satellite_alt</span>
                <span>Module A: Satellite Lab</span>
              </button>
            </div>
          </div>

          {/* Theoretical Foundations Note */}
          <div className="pt-space-xs text-on-surface-variant font-mono-sm text-mono-sm flex items-center gap-2 border-t border-outline-variant/50">
            <span className="material-symbols-outlined text-[16px] text-secondary">shield</span>
            <span>Continuous Slerp Geodesic Interpolation • Pure Great-Circle Orthodromic Physics</span>
          </div>
        </div>

        {/* RIGHT PANEL: 7 Columns Cartographic Broadsheet */}
        <div className="xl:col-span-7 flex flex-col justify-between bg-primary-container text-on-primary-fixed min-h-[580px] xl:min-h-[720px] relative overflow-hidden border border-outline-variant">
          {/* Top Cartographic HUD Metadata Bar */}
          <div className="w-full px-space-md py-space-sm flex items-center justify-between z-20 bg-primary/90 backdrop-blur-md border-b border-[#3D4F58]/50">
            <div className="flex items-center gap-space-md">
              <div className="flex items-center gap-space-xs font-mono-sm text-mono-sm text-secondary-fixed">
                <span className="w-2 h-2 rounded-full bg-secondary"></span>
                <span className="tracking-widest uppercase">PROJECTION: MERCATOR (EPSG:3857)</span>
              </div>
              <span className="text-outline-variant font-mono-sm text-mono-sm">|</span>
              <span className="font-mono-sm text-mono-sm text-primary-fixed-dim">CTR: 18.0°N, 75.0°E</span>
            </div>

            {/* Quick Storm Highlight Switcher */}
            <div className="flex items-center gap-space-xs font-mono-sm text-mono-sm">
              <button
                onClick={() => handleSelectCase('AMPHAN')}
                className={`px-space-sm py-1 font-mono-sm transition-colors flex items-center gap-1.5 cursor-pointer ${
                  highlightedStorm === 'AMPHAN'
                    ? 'bg-secondary-fixed text-primary font-bold'
                    : 'bg-surface-container-highest/20 hover:bg-surface-container-highest/40 text-surface'
                }`}
              >
                <span className="w-2 h-2 bg-on-tertiary-container inline-block"></span>
                AMPHAN [2020]
              </button>

              <button
                onClick={() => handleSelectCase('BIPARJOY')}
                className={`px-space-sm py-1 font-mono-sm transition-colors flex items-center gap-1.5 cursor-pointer ${
                  highlightedStorm === 'BIPARJOY'
                    ? 'bg-secondary-fixed text-primary font-bold'
                    : 'bg-surface-container-highest/20 hover:bg-surface-container-highest/40 text-surface'
                }`}
              >
                <span className="w-2 h-2 bg-primary inline-block"></span>
                BIPARJOY [2023]
              </button>
            </div>
          </div>

          {/* Bathymetric Map Viewport with SVG Vector GIS Data */}
          <div className="relative flex-1 w-full h-full min-h-[480px] overflow-hidden flex items-center justify-center bg-[#0D1519]">
            <svg className="w-full h-full object-cover select-none" viewBox="0 0 1000 700">
              <defs>
                <radialGradient cx="32%" cy="56%" id="bathyArabian" r="38%">
                  <stop offset="0%" stopColor="#182e30" stopOpacity="0.6" />
                  <stop offset="60%" stopColor="#0e171b" stopOpacity="0.2" />
                  <stop offset="100%" stopColor="#0b1316" stopOpacity="0" />
                </radialGradient>
                <radialGradient cx="74%" cy="48%" id="bathyBay" r="35%">
                  <stop offset="0%" stopColor="#233a38" stopOpacity="0.55" />
                  <stop offset="50%" stopColor="#18272b" stopOpacity="0.2" />
                  <stop offset="100%" stopColor="#0b1316" stopOpacity="0" />
                </radialGradient>
                <linearGradient id="b3TealGrad" x1="0%" x2="100%" y1="100%" y2="0%">
                  <stop offset="0%" stopColor="#376667" />
                  <stop offset="100%" stopColor="#4FB5B0" />
                </linearGradient>
                <pattern height="70" id="graticuleSubtle" patternUnits="userSpaceOnUse" width="80">
                  <path
                    d="M 80 0 L 0 0 0 70"
                    fill="none"
                    stroke="#3D4F58"
                    strokeDasharray="1 4"
                    strokeOpacity="0.45"
                    strokeWidth="0.6"
                  />
                </pattern>
              </defs>

              {/* Ocean Base & Bathymetry */}
              <rect fill="#0d1519" height="700" width="1000" />
              <rect fill="url(#bathyArabian)" height="700" width="1000" />
              <rect fill="url(#bathyBay)" height="700" width="1000" />
              <rect fill="url(#graticuleSubtle)" height="700" width="1000" />

              {/* Bathymetric Contours */}
              <g opacity="0.25" stroke="#376667" strokeDasharray="2 6" strokeWidth="0.8">
                <path d="M 100 680 C 180 560, 240 460, 310 400 S 370 300, 390 190" fill="none" />
                <path d="M 160 700 C 230 600, 290 510, 340 440 S 390 340, 420 220" fill="none" />
                <path d="M 660 700 C 700 580, 740 460, 780 360 S 840 250, 920 180" fill="none" />
                <path d="M 710 700 C 740 600, 770 510, 810 420 S 870 320, 950 240" fill="none" />
              </g>

              {/* Coordinates Grid Labels */}
              <g fontFamily="Space Mono" fontSize="9" opacity="0.7" stroke="none">
                <text fill="#74787a" letterSpacing="1" x="160" y="26">60°E</text>
                <text fill="#74787a" letterSpacing="1" x="340" y="26">70°E</text>
                <text fill="#74787a" letterSpacing="1" x="520" y="26">80°E</text>
                <text fill="#74787a" letterSpacing="1" x="700" y="26">90°E</text>
                <text fill="#74787a" letterSpacing="1" x="880" y="26">100°E</text>

                <text fill="#74787a" letterSpacing="1" x="20" y="140">25°N</text>
                <text fill="#74787a" letterSpacing="1" x="20" y="280">20°N</text>
                <text fill="#74787a" letterSpacing="1" x="20" y="420">15°N</text>
                <text fill="#74787a" letterSpacing="1" x="20" y="560">10°N</text>
              </g>

              {/* Geographic Basin Titles */}
              <text fill="#2A3C44" fontFamily="Syne" fontSize="22" fontWeight="700" letterSpacing="4" x="220" y="520">
                ARABIAN SEA
              </text>
              <text fill="#2A3C44" fontFamily="Syne" fontSize="22" fontWeight="700" letterSpacing="4" x="710" y="450">
                BAY OF BENGAL
              </text>

              {/* Vector Coastlines: Authentic Regional Geometry */}
              <g fill="#17242A" stroke="#48606B" strokeWidth="1.2">
                {/* Pakistan / Indus Delta & Gujarat (Kutch & Saurashtra) */}
                <path d="M 40 180 L 120 185 L 200 195 L 280 200 L 310 215 L 340 235 L 355 255 L 345 285 L 380 295 L 420 280 L 450 310 L 455 350 L 465 420 L 485 500 L 510 560 L 530 620 L 540 640 L 550 620 L 570 540 L 585 470 L 610 400 L 650 350 L 720 300 L 780 270 L 800 240 L 840 250 L 860 290 L 880 340 L 920 400 L 950 480 L 1000 500 L 1000 0 L 0 0 L 0 180 Z" />
                {/* Sri Lanka */}
                <path d="M 545 640 C 555 650, 565 670, 560 690 C 550 705, 535 695, 530 675 C 525 655, 535 645, 545 640 Z" />
              </g>

              {/* Cyclone Tracks Layer */}
              {/* AMPHAN (Bay of Bengal, 2020) */}
              <g opacity={highlightedStorm === 'AMPHAN' ? '1' : '0.35'}>
                {/* Historical Track */}
                <path
                  d="M 740 620 Q 735 480 730 380 T 770 240"
                  fill="none"
                  stroke="#C57A49"
                  strokeWidth={highlightedStorm === 'AMPHAN' ? '3' : '1.5'}
                />
                <circle cx="740" cy="620" fill="#FAF9F4" r="3" />
                <circle cx="735" cy="480" fill="#FAF9F4" r="3" />
                <circle cx="730" cy="380" fill="#FAF9F4" r="4" stroke="#C57A49" strokeWidth="2" />
                <circle cx="770" cy="240" fill="#E05A47" r="5" stroke="#FAF9F4" strokeWidth="2" />
                <text fill="#FAF9F4" fontFamily="Space Mono" fontSize="10" fontWeight="700" x="780" y="244">
                  AMPHAN LANDFALL (130 kt)
                </text>
                <text fill="#C77C4B" fontFamily="Space Mono" fontSize="9" x="740" y="470">
                  SuCS Peak (145 kt)
                </text>
              </g>

              {/* BIPARJOY (Arabian Sea, 2023) */}
              <g opacity={highlightedStorm === 'BIPARJOY' ? '1' : '0.35'}>
                {/* South-to-North Track with Acute Recurvature */}
                <path
                  d="M 330 650 L 332 580 L 335 490 L 338 410 L 342 360 Q 345 310 375 285 L 420 270"
                  fill="none"
                  stroke="#FAF9F4"
                  strokeWidth={highlightedStorm === 'BIPARJOY' ? '3' : '1.5'}
                />

                {/* Model Forecast Dispersion Fan from T0 (342, 360) */}
                {highlightedStorm === 'BIPARJOY' && (
                  <>
                    {/* B1 Constant Geodesic (Copper) */}
                    <line stroke="#C57A49" strokeDasharray="3 3" strokeWidth="2" x1="342" x2="330" y1="360" y2="230" />
                    <text fill="#C57A49" fontFamily="Space Mono" fontSize="9" fontWeight="700" x="300" y="225">
                      B1 Geodesic (+24h)
                    </text>

                    {/* B2 Learned GRU (Violet) */}
                    <path d="M 342 360 Q 355 310 390 270" fill="none" stroke="#9584AF" strokeDasharray="4 4" strokeWidth="2" />
                    <text fill="#9584AF" fontFamily="Space Mono" fontSize="9" fontWeight="700" x="395" y="265">
                      B2 GRU (+24h)
                    </text>

                    {/* B3 Hybrid Residual (Teal) */}
                    <path d="M 342 360 Q 360 305 420 270" fill="none" stroke="#4FB5B0" strokeWidth="3.5" />
                    <text fill="#4FB5B0" fontFamily="Space Mono" fontSize="10" fontWeight="700" x="430" y="270">
                      B3 Hybrid (+24h) [Jakhau Landfall]
                    </text>

                    {/* Ground Truth Revealed (Emerald) */}
                    <circle cx="420" cy="270" fill="#E05A47" r="6" stroke="#FAF9F4" strokeWidth="2" />
                    <circle cx="342" cy="360" fill="#3D7D7A" r="7" stroke="#FAF9F4" strokeWidth="2.5" />
                    <text fill="#FAF9F4" fontFamily="Space Mono" fontSize="11" fontWeight="700" x="250" y="365">
                      T₀ CAUSAL ANCHOR
                    </text>
                  </>
                )}
              </g>
            </svg>

            {/* Floating Map Bottom Controls */}
            <div className="absolute bottom-3 left-4 right-4 z-20 flex items-center justify-between bg-primary/85 backdrop-blur-md px- space-md py-space-xs border border-[#3D4F58]/60 text-xs">
              <div className="flex items-center gap-space-md font-mono-sm text-mono-sm text-[#BFC8CC]">
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-1 bg-[#FAF9F4] inline-block"></span> Observed Track
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-1 bg-[#C57A49] inline-block"></span> B1 Geodesic
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-1 bg-[#9584AF] inline-block"></span> B2 GRU
                </span>
                <span className="flex items-center gap-1.5">
                  <span className="w-2.5 h-1 bg-[#4FB5B0] inline-block"></span> B3 Hybrid
                </span>
              </div>

              <button
                onClick={() => {
                  onSelectStorm(highlightedStorm);
                  onNavigate('trajectory-studio');
                }}
                className="bg-secondary text-on-secondary hover:bg-secondary-fixed hover:text-primary px-space-sm py-1 font-label-caps text-label-caps font-bold transition-colors flex items-center gap-1 cursor-pointer"
              >
                <span>OPEN STUDIO</span>
                <span className="material-symbols-outlined text-[13px]">open_in_new</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Case Studies Grid Section */}
      <section className="w-full px-margin py-space-lg bg-surface-container-low border-t border-outline-variant">
        <div className="flex flex-col md:flex-row md:items-end justify-between mb-space-md gap-space-sm">
          <div>
            <span className="font-mono-sm text-mono-sm text-secondary font-bold tracking-widest uppercase">
              Benchmark Evaluation Registry
            </span>
            <h2 className="font-headline-md text-headline-md text-primary font-bold tracking-tight mt-space-xs">
              Historical Case Studies & Baseline Performance
            </h2>
          </div>
          <div className="font-mono-sm text-mono-sm text-on-surface-variant flex items-center gap-space-xs bg-surface-container px-space-sm py-space-xs border border-outline-variant">
            <span className="material-symbols-outlined text-[16px] text-secondary">verified_user</span>
            <span>Strict Temporal Separation: No Lookahead Bias (T ≤ T₀) • Non-Operational Scientific Research</span>
          </div>
        </div>

        {/* Case Study Multi-Column Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-space-md">
          {/* Case 01: BIPARJOY */}
          <div
            onClick={() => handleSelectCase('BIPARJOY')}
            className={`p-space-lg flex flex-col justify-between space-y-space-md border transition-all cursor-pointer ${
              highlightedStorm === 'BIPARJOY'
                ? 'bg-surface-container-high border-secondary shadow-sm'
                : 'bg-surface-container border-outline-variant hover:bg-surface-container-high'
            }`}
          >
            <div className="space-y-space-xs">
              <div className="flex items-center justify-between font-mono-sm text-mono-sm">
                <span className="text-secondary font-bold">CASE 01 // ARABIAN SEA BASIN</span>
                <span className="text-on-surface-variant">JUNE 06 - 19, 2023</span>
              </div>
              <h3 className="font-headline-md text-headline-md text-primary">CYCLONE BIPARJOY (2023)</h3>
              <p className="font-body-md text-body-md text-on-surface-variant leading-relaxed">
                Characterized by an unprecedented quasi-stationary stall in the central Arabian Sea followed by an
                acute northward recurvature toward Gujarat and Pakistan's Sindh coastline. Peak intensity: 90 kt (Very
                Severe Cyclonic Storm).
              </p>
            </div>

            <div className="grid grid-cols-3 gap-space-sm pt-space-xs bg-surface-container-lowest p-space-sm font-mono-sm text-mono-sm border border-outline-variant">
              <div>
                <span className="text-outline uppercase text-[9px] block">Overpass Track</span>
                <span className="font-bold text-primary">MOSDAC-3D</span>
              </div>
              <div>
                <span className="text-outline uppercase text-[9px] block">Model Dispersion</span>
                <span className="font-bold text-secondary">36.4 km @ 24h</span>
              </div>
              <div>
                <span className="text-outline uppercase text-[9px] block">Validation</span>
                <span className="font-bold text-on-tertiary-container">Overpass 3 Pass</span>
              </div>
            </div>

            <div className="flex items-center justify-between font-label-caps text-label-caps pt-space-xs">
              <span className="tracking-widest uppercase text-on-surface-variant">
                Re-analysis Status: Completed
              </span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectStorm('BIPARJOY');
                  onNavigate('trajectory-studio');
                }}
                className="text-primary font-bold flex items-center gap-1 hover:text-secondary cursor-pointer"
              >
                <span>Examine In Studio</span>
                <span className="material-symbols-outlined text-[14px]">arrow_forward</span>
              </button>
            </div>
          </div>

          {/* Case 02: AMPHAN */}
          <div
            onClick={() => handleSelectCase('AMPHAN')}
            className={`p-space-lg flex flex-col justify-between space-y-space-md border transition-all cursor-pointer ${
              highlightedStorm === 'AMPHAN'
                ? 'bg-surface-container-high border-on-tertiary-container shadow-sm'
                : 'bg-surface-container border-outline-variant hover:bg-surface-container-high'
            }`}
          >
            <div className="space-y-space-xs">
              <div className="flex items-center justify-between font-mono-sm text-mono-sm">
                <span className="text-on-tertiary-container font-bold">CASE 02 // BAY OF BENGAL BASIN</span>
                <span className="text-on-surface-variant">MAY 16 - 21, 2020</span>
              </div>
              <h3 className="font-headline-md text-headline-md text-primary">CYCLONE AMPHAN (2020)</h3>
              <p className="font-body-md text-body-md text-on-surface-variant leading-relaxed">
                The benchmark case of rapid intensification over anomalous warm ocean heat content. Exploded from a
                Category 1 equivalent to a Category 5 Super Cyclonic Storm with peak sustained winds of 130 kt prior to
                Sundarbans landfall.
              </p>
            </div>

            <div className="grid grid-cols-3 gap-space-sm pt-space-xs bg-surface-container-lowest p-space-sm font-mono-sm text-mono-sm border border-outline-variant">
              <div>
                <span className="text-outline uppercase text-[9px] block">Overpass Track</span>
                <span className="font-bold text-primary">MOSDAC-3DR</span>
              </div>
              <div>
                <span className="text-outline uppercase text-[9px] block">Model Dispersion</span>
                <span className="font-bold text-secondary">48.2 km @ 24h</span>
              </div>
              <div>
                <span className="text-outline uppercase text-[9px] block">Validation</span>
                <span className="font-bold text-on-tertiary-container">Super Cyclonic</span>
              </div>
            </div>

            <div className="flex items-center justify-between font-label-caps text-label-caps pt-space-xs">
              <span className="tracking-widest uppercase text-on-surface-variant">
                Re-analysis Status: Completed
              </span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectStorm('AMPHAN');
                  onNavigate('trajectory-studio');
                }}
                className="text-primary font-bold flex items-center gap-1 hover:text-on-tertiary-container cursor-pointer"
              >
                <span>Examine In Studio</span>
                <span className="material-symbols-outlined text-[14px]">arrow_forward</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Theoretical Formulation: Coupling Dynamics with Deep Learning */}
      <section className="w-full px-margin py-space-xl bg-surface border-t border-outline-variant">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg items-start">
          <div className="lg:col-span-4 space-y-space-sm">
            <span className="font-mono-sm text-mono-sm text-secondary font-bold tracking-widest uppercase">
              Scientific Theory // Module B Architecture
            </span>
            <h3 className="font-headline-lg text-headline-lg text-primary leading-tight font-bold">
              Beyond Pure Data-Driven Drift.
            </h3>
            <p className="font-body-md text-body-md text-on-surface-variant leading-relaxed">
              Statistical ML methods frequently suffer non-physical spatial extrapolation when predicting cyclone
              trajectories through unfamiliar steering currents. VAYUMARG couples conservative vorticity dynamics to
              residual deep learning representations.
            </p>
          </div>

          <div className="lg:col-span-8 grid grid-cols-1 md:grid-cols-3 gap-space-md">
            <div className="bg-surface-container p-space-md space-y-space-xs border border-outline-variant">
              <div className="font-mono-sm text-mono-sm text-secondary font-bold uppercase">Component 01</div>
              <div className="font-headline-md text-headline-md text-primary font-bold">Beta-Advection</div>
              <p className="font-body-sm text-body-sm text-on-surface-variant">
                Atmospheric steering flow integration using potential vorticity conservation across non-divergent
                barotropic levels.
              </p>
              <div className="pt-space-xs font-mono-sm text-mono-sm text-outline-variant">
                ∇ · (v_g ζ) = 0
              </div>
            </div>

            <div className="bg-surface-container p-space-md space-y-space-xs border border-outline-variant">
              <div className="font-mono-sm text-mono-sm text-secondary font-bold uppercase">Component 02</div>
              <div className="font-headline-md text-headline-md text-primary font-bold">Satellite IR CNN</div>
              <p className="font-body-sm text-body-sm text-on-surface-variant">
                Direct ingestion of INSAT-3D/3DR thermal infrared brightness temperatures to resolve convective core
                asymmetries and eye formation.
              </p>
              <div className="pt-space-xs font-mono-sm text-mono-sm text-outline-variant">
                TIR1 (10.8 µm) Overpass
              </div>
            </div>

            <div className="bg-surface-container p-space-md space-y-space-xs border border-outline-variant">
              <div className="font-mono-sm text-mono-sm text-secondary font-bold uppercase">Component 03</div>
              <div className="font-headline-md text-headline-md text-primary font-bold">GRU Residual</div>
              <p className="font-body-sm text-body-sm text-on-surface-variant">
                Sequence learning corrects analytical drift baseline, resolving track curvature without violating
                kinematic limits (bounded ±35 km).
              </p>
              <div className="pt-space-xs font-mono-sm text-mono-sm text-outline-variant">
                {'h_t = GRU(x_t, h_{t-1})'}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Colophon & Archival Footer */}
      <footer className="w-full px-margin py-space-sm bg-surface-container border-t border-outline-variant text-[11px] font-mono text-on-surface-variant flex flex-wrap items-center justify-between gap-space-sm">
        <div>
          VAYUMARG 3.0 // ATMOSPHERIC ATLAS • STRICT CAUSAL SEPARATION T ≤ T₀ • WGS84 EPSG:4326
        </div>
        <div className="text-right">
          Joint re-analysis telemetry compiled via IMD, ISRO MOSDAC, JTWC & IBTrACS v04r01
        </div>
      </footer>
    </div>
  );
};


/* --------------------------------------------------------------------------
 * INSAT Atlas panel
 *
 * Lists only physically acquired observations for the selected cyclone, with
 * the real acquisition timestamp, channel set, product level and quality
 * status. Never counts a planned-but-not-acquired record as viewable imagery,
 * and never substitutes another cyclone's image.
 * ------------------------------------------------------------------------ */

const INSAT_CHANNELS = ['TIR-1', 'TIR-2', 'WV', 'MIR'] as const;

interface InsatAtlasPanelProps {
  profile: StormProfile | null;
  storms: StormProfile[];
  activeTimestamp: string | null;
  onPickTimestamp: (ts: string | null) => void;
  onSelectStorm: (name: string) => void;
  onOpenLaboratory: () => void;
}

const InsatAtlasPanel: React.FC<InsatAtlasPanelProps> = ({
  profile,
  storms,
  activeTimestamp,
  onPickTimestamp,
  onSelectStorm,
  onOpenLaboratory,
}) => {
  const inventory = useMemo(() => storms.filter((s) => (s.insat_acquired || 0) > 0 || s.insat_preview_available), [storms]);
  const name = profile?.canonical_name || '';
  const acquired = profile?.insat_acquired || 0;
  const qualified = profile?.insat_qualified || 0;
  const timestamps = profile?.insat_timestamps || [];
  const preview = profile?.insat_preview_available || false;
  const products = profile?.insat_products || [];
  const imdLabels = profile?.insat_imd_labels || 0;

  return (
    <section className="w-full px-margin pb-space-md">
      <div className="bg-surface-container border border-outline-variant rounded-lg overflow-hidden">
        <header className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 border-b border-outline-variant bg-surface-container-high">
          <h3 className="font-mono text-[11px] font-bold uppercase tracking-wider text-secondary">
            INSAT Satellite Observations
          </h3>
          <span className="font-mono text-[11px] text-on-surface-variant">
            {acquired} acquired · {qualified} qualified · {imdLabels} IMD labels
          </span>
        </header>

        <div className="grid grid-cols-1 lg:grid-cols-[240px_minmax(0,1fr)]">
          {/* Storm selector limited to cyclones with real acquired data */}
          <div className="border-b lg:border-b-0 lg:border-r border-outline-variant p-2.5 max-h-[300px] overflow-y-auto">
            <div className="text-[10.5px] font-mono uppercase tracking-wide text-on-surface-variant mb-1.5">
              Cyclones with acquired INSAT data
            </div>
            {inventory.length === 0 && (
              <div className="text-[12px] text-on-surface-variant py-3">
                No acquired INSAT observations are registered for this archive view.
              </div>
            )}
            {inventory.map((s) => (
              <button
                key={s.canonical_name}
                type="button"
                onClick={() => {
                  onSelectStorm(s.canonical_name);
                  onPickTimestamp(null);
                }}
                className={`w-full text-left px-2 py-1.5 rounded mb-1 cursor-pointer border transition-colors ${
                  s.canonical_name === name
                    ? 'bg-primary text-on-primary border-primary'
                    : 'border-outline-variant hover:bg-surface-container-high'
                }`}
              >
                <span className="block text-[12.5px] font-semibold truncate">{s.display_label || s.canonical_name}</span>
                <span className={`block text-[10.5px] font-mono ${s.canonical_name === name ? 'text-on-primary/80' : 'text-on-surface-variant'}`}>
                  {s.insat_acquired || 0} acquired · {s.insat_qualified || 0} qualified
                  {s.insat_preview_available ? ' · preview' : ''}
                </span>
              </button>
            ))}
          </div>

          {/* Observation detail */}
          <div className="p-3">
            {!profile && (
              <div className="text-[12.5px] text-on-surface-variant py-6 text-center">
                Select a cyclone with acquired INSAT data.
              </div>
            )}

            {profile && acquired === 0 && !preview && (
              <div className="py-6 text-center">
                <div className="text-[13px] font-semibold text-on-surface">No imagery available</div>
                <div className="text-[12px] text-on-surface-variant mt-1 max-w-md mx-auto">
                  {name} has an authentic historical track but no physically acquired INSAT
                  observation. Nothing is substituted.
                </div>
              </div>
            )}

            {profile && (acquired > 0 || preview) && (
              <div className="grid grid-cols-1 md:grid-cols-[minmax(0,1fr)_220px] gap-3">
                <div>
                  <div className="text-[11px] font-mono uppercase tracking-wide text-on-surface-variant mb-1.5">
                    Acquisition timestamps ({timestamps.length || 'preview only'})
                  </div>
                  <div className="max-h-[180px] overflow-y-auto rounded border border-outline-variant divide-y divide-outline-variant/60">
                    {timestamps.length === 0 && (
                      <div className="px-2.5 py-3 text-[12px] text-on-surface-variant">
                        A legacy crop is registered; per-observation timestamps were not recorded for it.
                      </div>
                    )}
                    {timestamps.map((ts) => (
                      <button
                        key={ts}
                        type="button"
                        onClick={() => onPickTimestamp(ts)}
                        className={`w-full text-left px-2.5 py-1.5 font-mono text-[12px] cursor-pointer transition-colors ${
                          activeTimestamp === ts ? 'bg-secondary-container text-primary' : 'hover:bg-surface-container-high'
                        }`}
                      >
                        {ts}
                      </button>
                    ))}
                  </div>
                  <div className="mt-2 text-[11.5px] text-on-surface-variant">
                    Product: <span className="text-on-surface font-medium">{products.join(', ') || 'INSAT-3DR'}</span>
                    {profile.satellite_sensor ? ` · Sensor: ${profile.satellite_sensor}` : ''}
                  </div>
                </div>

                <div>
                  <div className="text-[11px] font-mono uppercase tracking-wide text-on-surface-variant mb-1.5">
                    Observation preview
                  </div>
                  {preview ? (
                    <>
                      <img
                        src={`/api/satellite/crop/${encodeURIComponent(name)}/image?channel=TIR-1`}
                        alt={`${name} authentic INSAT TIR-1 observation`}
                        className="w-full rounded border border-outline-variant bg-surface-container-high"
                        style={{ aspectRatio: '1 / 1', objectFit: 'contain' }}
                        onError={(e) => {
                          const el = e.currentTarget;
                          if (el.dataset.fb) return;
                          el.dataset.fb = '1';
                          el.style.visibility = 'hidden';
                        }}
                      />
                      <div className="mt-1.5 text-[10.5px] font-mono text-on-surface-variant">
                        {INSAT_CHANNELS.join(' · ')} — brightness temperature (K)
                      </div>
                    </>
                  ) : (
                    <div className="rounded border border-dashed border-outline-variant py-8 text-center text-[12px] text-on-surface-variant px-3">
                      Preview unavailable.
                      <br />
                      Acquired observations exist but no crop preview was generated.
                    </div>
                  )}
                  <button
                    type="button"
                    onClick={onOpenLaboratory}
                    disabled={!preview}
                    className="mt-2 w-full px-2 py-1.5 rounded text-[12px] font-semibold cursor-pointer border border-outline-variant hover:bg-surface-container-high disabled:opacity-40 disabled:cursor-not-allowed"
                  >
                    Open in Satellite Laboratory
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
};
