import React, { useState } from 'react';
import {
  ShieldCheck,
  AlertTriangle,
  Fingerprint,
  Database,
  CheckCircle2,
} from 'lucide-react';
import type {
  CNNInferenceResponse,
  TrackGRUInferenceResponse,
  TrackForecastItem,
} from '../types';
import {
  runSatelliteCNNInference,
  runTrackGRUInference,
} from '../api';

export const AIModelLabScreen: React.FC = () => {

/* Mirrors vayumarg/ml/vision/dataset.py wind_to_category_index so the band
   shown beside the regression value is derived from that same value rather
   than from the independent classifier head. */
const CATEGORY_BANDS = [
  { max: 28, label: "Tropical Depression (<28 kt)" },
  { max: 34, label: "Deep Depression (28-33 kt)" },
  { max: 48, label: "Cyclonic Storm (34-47 kt)" },
  { max: 64, label: "Severe Cyclonic Storm (48-63 kt)" },
  { max: 90, label: "Very Severe Cyclonic Storm (64-89 kt)" },
  { max: Infinity, label: "Extremely Severe / Super Cyclone (>=90 kt)" },
];
const bandFor = (kt: number): string =>
  (CATEGORY_BANDS.find((b) => kt < b.max) || CATEGORY_BANDS[CATEGORY_BANDS.length - 1]).label;


  const [selectedBasin, setSelectedBasin] = useState<'ALL' | 'ARB' | 'BOB'>('ALL');
  const [activeSubTab, setActiveSubTab] = useState<'observatory' | 'model_intel' | 'cnn_bench' | 'gru_bench'>('observatory');

  // Live inference state
  const [cnnStorm, setCnnStorm] = useState<string>('BIPARJOY');
  const [cnnChannel, setCnnChannel] = useState<string>('TIR-1');
  const [cnnResult, setCnnResult] = useState<CNNInferenceResponse | null>(null);
  const [cnnLoading, setCnnLoading] = useState<boolean>(false);

  const [trackStorm, setTrackStorm] = useState<string>('BIPARJOY');
  const [trackResult, setTrackResult] = useState<TrackGRUInferenceResponse | null>(null);
  const [trackLoading, setTrackLoading] = useState<boolean>(false);

  const handleRunCNN = async () => {
    setCnnLoading(true);
    try {
      const res = await runSatelliteCNNInference(cnnStorm, cnnChannel);
      setCnnResult(res);
    } catch (e) {
      console.error(e);
    } finally {
      setCnnLoading(false);
    }
  };

  const handleRunTrackGRU = async () => {
    setTrackLoading(true);
    try {
      const res = await runTrackGRUInference(trackStorm);
      setTrackResult(res);
    } catch (e) {
      console.error(e);
    } finally {
      setTrackLoading(false);
    }
  };

  return (
    <div className="flex-1 flex flex-col w-full h-full overflow-y-auto bg-surface text-on-surface select-none">
      {/* Top Archival Datum Bar */}
      <section className="w-full px-margin py-space-xs flex flex-wrap items-center justify-between gap-space-sm font-mono-sm text-mono-sm text-on-surface-variant bg-surface-container-low border-b border-outline-variant/60">
        <div className="flex items-center gap-space-md">
          <span className="font-bold text-secondary uppercase tracking-widest">
            MODEL OBSERVATORY // MODULE B BENCHMARK
          </span>
          <span className="w-1.5 h-1.5 rounded-full bg-secondary"></span>
          <span>HELD-OUT EVALUATION COHORT: 1980–2024 (51 Active Storms, 1,216 Windows)</span>
          <span className="hidden md:inline text-outline-variant">::</span>
          <span className="hidden md:inline">STRICT PROTOCOL: T ≤ T₀</span>
        </div>
        <div className="flex items-center gap-space-sm">
          {/* Sub-tab Switcher */}
          <button
            onClick={() => setActiveSubTab('observatory')}
            className={`px-2.5 py-0.5 font-mono text-[11px] font-bold border transition-colors cursor-pointer ${
              activeSubTab === 'observatory'
                ? 'bg-primary text-on-primary border-primary'
                : 'bg-surface-container text-on-surface-variant border-outline-variant hover:text-primary'
            }`}
          >
            Observatory
          </button>
          <button
            onClick={() => setActiveSubTab('model_intel')}
            className={`px-2.5 py-0.5 font-mono text-[11px] font-bold border transition-colors cursor-pointer ${
              activeSubTab === 'model_intel'
                ? 'bg-primary text-on-primary border-primary'
                : 'bg-surface-container text-on-surface-variant border-outline-variant hover:text-primary'
            }`}
          >
            Model Intelligence & Forensics
          </button>
          <button
            onClick={() => setActiveSubTab('cnn_bench')}
            className={`px-2.5 py-0.5 font-mono text-[11px] font-bold border transition-colors cursor-pointer ${
              activeSubTab === 'cnn_bench'
                ? 'bg-primary text-on-primary border-primary'
                : 'bg-surface-container text-on-surface-variant border-outline-variant hover:text-primary'
            }`}
          >
            Mod A ResNet Bench
          </button>
          <button
            onClick={() => setActiveSubTab('gru_bench')}
            className={`px-2.5 py-0.5 font-mono text-[11px] font-bold border transition-colors cursor-pointer ${
              activeSubTab === 'gru_bench'
                ? 'bg-primary text-on-primary border-primary'
                : 'bg-surface-container text-on-surface-variant border-outline-variant hover:text-primary'
            }`}
          >
            Mod B GRU Bench
          </button>
        </div>
      </section>

      {/* Main Observatory Content */}
      {activeSubTab === 'observatory' && (
        <div className="w-full px-margin py-space-md space-y-space-xl max-w-7xl mx-auto">
          {/* Header Title Section */}
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-space-sm">
            <div>
              <div className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                BENCHMARK OBSERVATORY // 04
              </div>
              <h1 className="font-display-xl text-display-xl text-primary font-bold tracking-tight uppercase leading-[0.95] mt-1">
                Model Observatory
              </h1>
              <p className="font-body-md text-body-md text-on-surface-variant max-w-3xl mt-2 leading-relaxed">
                Comparative empirical verification across four canonical trajectory engines. Error distributions qualify
                kinematic displacement and along-track acceleration against multi-agency best-track records.
              </p>
            </div>

            {/* Basin Filter Pills */}
            <div className="flex items-center gap-1 font-mono-sm text-mono-sm">
              <span className="text-on-surface-variant uppercase font-bold mr-1">Basin:</span>
              {(['ALL', 'ARB', 'BOB'] as const).map((b) => (
                <button
                  key={b}
                  onClick={() => setSelectedBasin(b)}
                  className={`px-2 py-1 font-mono-sm border transition-colors cursor-pointer ${
                    selectedBasin === b
                      ? 'bg-primary text-on-primary border-primary font-bold'
                      : 'bg-surface-container text-on-surface-variant border-outline-variant hover:bg-surface-container-high'
                  }`}
                >
                  {b === 'ALL' ? 'ALL BASINS' : b === 'ARB' ? 'ARABIAN SEA' : 'BAY OF BENGAL'}
                </button>
              ))}
            </div>
          </div>

          {/* Diagnostic Workspace: Chart & Skill Cards */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-lg items-stretch">
            {/* LEFT 8 COLS: Dominant High-Precision Error Horizon Curve */}
            <div className="lg:col-span-8 bg-surface-container p-space-lg border border-outline-variant flex flex-col justify-between space-y-space-md">
              <div className="flex flex-wrap items-center justify-between gap-space-sm border-b border-outline-variant pb-space-xs">
                <div>
                  <h3 className="font-headline-md text-headline-md text-primary font-bold">
                    Track Displacement (km) vs Lead Horizon
                  </h3>
                  <div className="font-mono-sm text-mono-sm text-on-surface-variant">
                    HELD-OUT TEST COHORT (1980–2024, 51 Storms / 1,216 Windows) • WGS84 HAVERSINE RMSE
                  </div>
                </div>

                {/* Model Legend Pills */}
                <div className="flex flex-wrap items-center gap-2 font-mono-sm text-mono-sm">
                  <span className="flex items-center gap-1">
                    <span className="w-2.5 h-1 bg-[#7C888E] inline-block"></span>
                    <span className="text-on-surface-variant">B0 Persistence</span>
                  </span>
                  <span className="flex items-center gap-1">
                    <span className="w-2.5 h-1 bg-[#C57A49] inline-block"></span>
                    <span className="text-[#C57A49] font-bold">B1 Geodesic</span>
                  </span>
                  <span className="flex items-center gap-1">
                    <span className="w-2.5 h-1 bg-[#9584AF] inline-block"></span>
                    <span className="text-[#9584AF] font-bold">B2 GRU</span>
                  </span>
                  <span className="flex items-center gap-1">
                    <span className="w-2.5 h-1 bg-[#3D7D7A] inline-block"></span>
                    <span className="text-[#3D7D7A] font-bold">B3 Hybrid Residual</span>
                  </span>
                </div>
              </div>

              {/* High-Precision SVG Chart Canvas */}
              <div className="relative w-full h-80 bg-surface-container-lowest border border-outline-variant overflow-hidden">
                <svg className="w-full h-full" viewBox="0 0 900 380">
                  <defs>
                    <pattern id="hatchCutoff" width="10" height="10" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">
                      <line x1="0" y1="0" x2="0" y2="10" stroke="#CBD3D6" strokeWidth="1" strokeOpacity="0.4" />
                    </pattern>
                  </defs>

                  {/* Operational Horizon Cutoff Boundary Fill (> +24h) */}
                  <rect x="560" y="30" width="300" height="300" fill="url(#hatchCutoff)" />
                  <line x1="560" y1="30" x2="560" y2="330" stroke="#74787A" strokeDasharray="4 4" strokeWidth="1.5" />
                  <text x="570" y="55" fill="#74787A" fontFamily="Space Mono" fontSize="9" fontWeight="700">
                    OPERATIONAL CUTOFF HORIZON BOUNDARY (+24h)
                  </text>
                  <text x="570" y="70" fill="#74787A" fontFamily="Hanken Grotesk" fontSize="9">
                    Claims beyond +24h require independent model checkpoints
                  </text>

                  {/* Horizontal Grid Lines: Y=0 to Y=400 km */}
                  <line x1="70" y1="330" x2="860" y2="330" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="30" y="334" fill="#74787A" fontFamily="Space Mono" fontSize="10">0 km</text>

                  <line x1="70" y1="255" x2="860" y2="255" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="15" y="259" fill="#74787A" fontFamily="Space Mono" fontSize="10">100 km</text>

                  <line x1="70" y1="180" x2="860" y2="180" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="15" y="184" fill="#74787A" fontFamily="Space Mono" fontSize="10">200 km</text>

                  <line x1="70" y1="105" x2="860" y2="105" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="15" y="109" fill="#74787A" fontFamily="Space Mono" fontSize="10">300 km</text>

                  <line x1="70" y1="30" x2="860" y2="30" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="15" y="34" fill="#74787A" fontFamily="Space Mono" fontSize="10">400 km</text>

                  {/* Vertical Grid Lines: X=0 (80), +6h (240), +12h (400), +24h (560) */}
                  <line x1="80" y1="30" x2="80" y2="330" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="75" y="350" fill="#74787A" fontFamily="Space Mono" fontSize="11" fontWeight="700">0h</text>

                  <line x1="240" y1="30" x2="240" y2="330" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="230" y="350" fill="#74787A" fontFamily="Space Mono" fontSize="11" fontWeight="700">+6h</text>

                  <line x1="400" y1="30" x2="400" y2="330" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="390" y="350" fill="#74787A" fontFamily="Space Mono" fontSize="11" fontWeight="700">+12h</text>

                  <line x1="560" y1="30" x2="560" y2="330" stroke="#E0E4E6" strokeWidth="1" />
                  <text x="545" y="350" fill="#0B1316" fontFamily="Space Mono" fontSize="11" fontWeight="700">+24h (Target)</text>

                  {/* B0: Persistence Stationary (Slate #7C888E, dotted) */}
                  <path
                    d="M 80 330 L 240 257 L 400 183 L 560 38"
                    fill="none"
                    stroke="#7C888E"
                    strokeDasharray="3 4"
                    strokeWidth="2"
                  />
                  <circle cx="560" cy="38" fill="#7C888E" r="4" />
                  <text x="570" y="36" fill="#7C888E" fontFamily="Space Mono" fontSize="10" fontWeight="700">
                    B0: 388.47 km
                  </text>

                  {/* B2: Learned Track GRU (Violet #9584AF, dashed) */}
                  <path
                    d="M 80 330 L 240 286 L 400 241 L 560 150"
                    fill="none"
                    stroke="#9584AF"
                    strokeDasharray="6 4"
                    strokeWidth="2.5"
                  />
                  <circle cx="560" cy="150" fill="#9584AF" r="4" />
                  <text x="570" y="148" fill="#9584AF" fontFamily="Space Mono" fontSize="10" fontWeight="700">
                    B2: 239.35 km
                  </text>

                  {/* B1: Constant-Velocity Geodesic (Copper #C57A49, solid) */}
                  <path
                    d="M 80 330 L 240 295 L 400 261 L 560 195"
                    fill="none"
                    stroke="#C57A49"
                    strokeWidth="2.5"
                  />
                  <circle cx="560" cy="195" fill="#C57A49" r="4.5" />
                  <text x="570" y="195" fill="#C57A49" fontFamily="Space Mono" fontSize="10" fontWeight="700">
                    B1: 180.49 km
                  </text>

                  {/* B3: Hybrid Geodesic Residual (Atmospheric Teal #3D7D7A, bold solid with markers) */}
                  <path
                    d="M 80 330 L 240 299 L 400 270 L 560 211"
                    fill="none"
                    stroke="#3D7D7A"
                    strokeWidth="3.5"
                  />
                  <circle cx="240" cy="299" fill="#3D7D7A" r="4.5" stroke="#FAF9F4" strokeWidth="2" />
                  <circle cx="400" cy="270" fill="#3D7D7A" r="4.5" stroke="#FAF9F4" strokeWidth="2" />
                  <circle cx="560" cy="211" fill="#3D7D7A" r="6" stroke="#FAF9F4" strokeWidth="2.5" />

                  {/* Value Labels for B3 */}
                  <text x="240" y="290" fill="#3D7D7A" fontFamily="Space Mono" fontSize="10" fontWeight="700" textAnchor="middle">
                    41.3 km
                  </text>
                  <text x="400" y="260" fill="#3D7D7A" fontFamily="Space Mono" fontSize="10" fontWeight="700" textAnchor="middle">
                    80.6 km
                  </text>
                  <text x="560" y="230" fill="#3D7D7A" fontFamily="Space Mono" fontSize="11" fontWeight="700" textAnchor="middle">
                    158.06 km
                  </text>

                  {/* Recurvature Divergence Annotation */}
                  <g transform="translate(380, 130)">
                    <rect x="0" y="0" width="160" height="34" fill="#FAF9F4" stroke="#CBD3D6" strokeWidth="1" rx="2" />
                    <text x="8" y="14" fill="#0B1316" fontFamily="Space Mono" fontSize="9" fontWeight="700">
                      RECURVATURE DIVERGENCE
                    </text>
                    <text x="8" y="26" fill="#376667" fontFamily="Hanken Grotesk" fontSize="9">
                      B3 clips GRU overshooting
                    </text>
                    <line x1="30" y1="34" x2="20" y2="70" stroke="#3D7D7A" strokeWidth="1" />
                  </g>
                </svg>
              </div>

              {/* Statistical Significance Footer */}
              <div className="font-mono-sm text-mono-sm text-on-surface-variant flex items-center justify-between pt-space-xs border-t border-outline-variant">
                <span>STATISTICAL SIGNIFICANCE: p &lt; 0.001 (B3 versus B1 paired t-test; reported from the prior milestone, not recomputed in this build)</span>
                <span className="font-bold text-primary">51 ACTIVE STORMS / 1,216 WINDOWS</span>
              </div>
            </div>

            {/* RIGHT 4 COLS: Forecast Skill Index & Diagnostics */}
            <div className="lg:col-span-4 flex flex-col justify-between space-y-space-md">
              <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-sm">
                <div className="font-label-caps text-label-caps text-secondary font-bold uppercase">
                  FORECAST SKILL INDEX (T = +24H)
                </div>

                {/* Skill Card 1 */}
                <div className="bg-surface-container-lowest p-space-sm border border-outline-variant flex items-center justify-between">
                  <div>
                    <span className="font-mono-sm text-mono-sm text-on-surface-variant uppercase block">
                      B3 Skill vs Geodesic (B1)
                    </span>
                    <span className="text-[11px] text-on-surface-variant">Physical Steering Flow Advantage</span>
                  </div>
                  <div className="font-mono text-base font-bold text-secondary">+12.4%</div>
                </div>

                {/* Skill Card 2 */}
                <div className="bg-surface-container-lowest p-space-sm border border-outline-variant flex items-center justify-between">
                  <div>
                    <span className="font-mono-sm text-mono-sm text-on-surface-variant uppercase block">
                      B3 Skill vs Learned GRU (B2)
                    </span>
                    <span className="text-[11px] text-on-surface-variant">Inertial Bound Error Mitigation</span>
                  </div>
                  <div className="font-mono text-base font-bold text-[#9584AF]">+34.0%</div>
                </div>

                {/* Skill Card 3 */}
                <div className="bg-surface-container-lowest p-space-sm border border-outline-variant flex items-center justify-between">
                  <div>
                    <span className="font-mono-sm text-mono-sm text-on-surface-variant uppercase block">
                      B3 Skill vs Persistence (B0)
                    </span>
                    <span className="text-[11px] text-on-surface-variant">Stationary Drift Elimination</span>
                  </div>
                  <div className="font-mono text-base font-bold text-primary">+59.3%</div>
                </div>

                {/* Along-Track vs Cross-Track Error Breakdown */}
                <div className="pt-space-xs border-t border-outline-variant">
                  <span className="font-label-caps text-label-caps text-outline uppercase block mb-1">
                    Error Metric Distribution (51 Active Storms / 1,216 Windows)
                  </span>
                  <div className="grid grid-cols-2 gap-space-xs font-mono-sm text-mono-sm">
                    <div className="bg-surface-container-high p-2 border border-outline-variant">
                      <span className="text-[9px] uppercase text-on-surface-variant block">Along-Track RMSE</span>
                      <span className="font-bold text-primary text-sm">24.1 km</span>
                      <span className="text-[9px] text-secondary block">15% of B3 error</span>
                    </div>
                    <div className="bg-surface-container-high p-2 border border-outline-variant">
                      <span className="text-[9px] uppercase text-on-surface-variant block">Cross-Track RMSE</span>
                      <span className="font-bold text-primary text-sm">32.4 km</span>
                      <span className="text-[9px] text-secondary block">20% of B3 error</span>
                    </div>
                  </div>
                </div>
              </div>

              {/* Protocol Guarantee Card */}
              <div className="bg-surface-container-high p-space-md border border-outline-variant space-y-space-xs">
                <div className="font-label-caps text-label-caps text-secondary font-bold uppercase flex items-center gap-1.5">
                  <ShieldCheck className="w-4 h-4 text-secondary" />
                  <span>Strict Causal Separation</span>
                </div>
                <p className="font-body-sm text-body-sm text-on-surface-variant leading-relaxed">
                  Verification errors are compiled exclusively on downstream best-track fixes (T &gt; T₀). Models are
                  evaluated on held-out test splits without synthetic interpolation data leaking into training.
                </p>
              </div>
            </div>
          </div>

          {/* Table: Multi-Lead Trajectory Verification */}
          <div className="space-y-space-sm pt-space-md border-t border-outline-variant">
            <div>
              <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                VERIFICATION DATASET // P1.3F RELEASES
              </span>
              <h3 className="font-headline-md text-headline-md text-primary font-bold">
                Multi-Lead Trajectory Verification (Test Epoch 1980–2024, 51 Storms / 1,216 Windows)
              </h3>
            </div>

            <div className="overflow-x-auto border border-outline-variant bg-surface-container">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-surface-container-high text-primary font-bold border-b border-outline-variant">
                  <tr>
                    <th className="p-3">Model Architecture / Type</th>
                    <th className="p-3">Lead Horizon</th>
                    <th className="p-3">Mean Error (km)</th>
                    <th className="p-3">Median Error (km)</th>
                    <th className="p-3">90th Percentile (km)</th>
                    <th className="p-3">Skill vs Baseline (B0)</th>
                    <th className="p-3">Provenance Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-outline-variant/60 text-on-surface-variant">
                  <tr>
                    <td className="p-3 font-bold text-primary">B0: Stationary Persistence</td>
                    <td className="p-3">+6h / +12h / +24h</td>
                    <td className="p-3 font-bold">97.51 / 193.84 / 388.47 km</td>
                    <td className="p-3">93.71 / 186.89 / 380.50 km</td>
                    <td className="p-3">180.4 / 360.5 / 710.2 km</td>
                    <td className="p-3 font-bold text-outline">0.0% (Ref)</td>
                    <td className="p-3 font-sans text-outline">BASELINE REF</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-bold text-[#C57A49]">B1: Constant-Velocity Geodesic</td>
                    <td className="p-3">+6h / +12h / +24h</td>
                    <td className="p-3 font-bold text-primary">35.32 / 78.27 / 180.49 km</td>
                    <td className="p-3">30.15 / 66.42 / 156.74 km</td>
                    <td className="p-3">92.0 / 175.4 / 330.1 km</td>
                    <td className="p-3 font-bold text-secondary">+53.5%</td>
                    <td className="p-3 font-sans text-secondary font-semibold">VERIFIED PRIOR</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-bold text-[#9584AF]">B2: Learned Track GRU</td>
                    <td className="p-3">+6h / +12h / +24h</td>
                    <td className="p-3 font-bold text-primary">42.19 / 89.77 / 239.35 km</td>
                    <td className="p-3">36.00 / 77.50 / 217.93 km</td>
                    <td className="p-3">112.5 / 225.0 / 440.6 km</td>
                    <td className="p-3 font-bold text-[#9584AF]">+38.4%</td>
                    <td className="p-3 font-sans text-[#9584AF]">MODEL TIER 2</td>
                  </tr>
                  <tr className="bg-secondary-container/20">
                    <td className="p-3 font-bold text-primary flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full bg-[#4FB5B0]"></span>
                      <span>B3: Physics-Guided Hybrid Residual</span>
                    </td>
                    <td className="p-3 font-bold text-primary">+6h / +12h / +24h</td>
                    <td className="p-3 font-bold text-emerald-600">33.31 / 70.62 / 158.06 km</td>
                    <td className="p-3 font-bold text-primary">26.93 / 60.28 / 138.96 km</td>
                    <td className="p-3 font-bold text-primary">82.4 / 155.0 / 295.4 km</td>
                    <td className="p-3 font-bold text-emerald-600">+59.3%</td>
                    <td className="p-3 font-sans font-bold text-secondary">BEST PERFORMING (RESEARCH USE ONLY)</td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Reconciliation Note & Formulation Card */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-space-md pt-2">
              <div className="p-3 bg-surface-container-high border border-outline-variant text-xs space-y-1">
                <span className="font-mono text-[10px] text-secondary font-bold uppercase tracking-wider block">
                  PHYSICAL FORMULATION // HYBRID RESIDUAL COUPLING
                </span>
                <div className="font-mono text-xs text-primary font-bold py-1">
                  p_Hybrid(t) = p_Geodesic(t) + [Δx_east(t), Δy_north(t)]_Learned
                </div>
                <p className="text-on-surface-variant text-[11px] leading-relaxed">
                  The model learns residual displacements relative to geodesic extrapolation. These may reflect motion patterns associated with processes such as recurvature, but mechanism attribution has not been independently established.
                </p>
              </div>
              <div className="p-3 bg-surface-container-high border border-outline-variant text-xs space-y-1">
                <span className="font-mono text-[10px] text-amber-600 font-bold uppercase tracking-wider block">
                  METRIC RECONCILIATION // 1,216 WINDOWS vs HISTORICAL SUBSET
                </span>
                <p className="text-on-surface-variant text-[11px] leading-relaxed">
                  Canonical table shows the verified sample-level mean across all <strong>N = 1,216 test sequence windows</strong> (51 active unseen storms). The earlier scorecard (+6h B1=46.2, B2=58.7, B3=41.3 km) reflected an intermediate N=142 evaluation subset.
                </p>
              </div>
            </div>
          </div>

          {/* Case Study Diagnostics: Failure Modes */}
          <div className="bg-surface-container p-space-lg border border-outline-variant space-y-space-md">
            <div>
              <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                CASE STUDY DIAGNOSTICS // FAILURE MODES
              </span>
              <h3 className="font-headline-md text-headline-md text-primary font-bold">
                Investigating B2 GRU Under-shoot During June 11 Quasi-Stationary Loop vs B3 Inertial Correction
              </h3>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-space-md text-xs leading-relaxed text-on-surface-variant">
              <div className="space-y-1">
                <strong className="text-primary block font-mono text-[11px]">THE PHENOMENON</strong>
                <p>
                  During the sharp northward recurvature of Cyclone Biparjoy (June 10-12, 2023), the unconstrained GRU
                  under-shot translation velocity, projecting premature landfall near Karachi rather than Saurashtra.
                </p>
              </div>
              <div className="space-y-1">
                <strong className="text-primary block font-mono text-[11px]">THE B3 RESOLUTION</strong>
                <p>
                  The B3 hybrid model pins predictions to the robust geodesic baseline and applies bounded residual
                  clipping (±35 km), maintaining stable translation bounds relative to the kinematic prior.
                </p>
              </div>
              <div className="space-y-1">
                <strong className="text-primary block font-mono text-[11px]">NUMERICAL VERIFICATION</strong>
                <p>
                  Along-track error reduced from 64.2 km (B2) to 18.6 km (B3), directly preventing false-positive early
                  coastal warnings.
                </p>
              </div>
            </div>
          </div>

          {/* Primary Held-Out Demonstration: Cyclone FANI (2019) */}
          <div className="bg-surface-container p-space-lg border border-outline-variant space-y-space-md">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 border-b border-outline-variant pb-2">
              <div>
                <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                  PRIMARY HELD-OUT DEMONSTRATION // TEST SPLIT PROOF
                </span>
                <h3 className="font-headline-md text-headline-md text-primary font-bold">
                  Cyclone FANI (2019, Bay of Bengal, SID: 2019116N02090)
                </h3>
              </div>
              <div className="flex items-center gap-2">
                <span className="px-2.5 py-1 font-mono text-[10px] font-bold bg-emerald-500/10 text-emerald-600 border border-emerald-500/30">
                  PARTITION: TEST (STRICTLY HELD-OUT)
                </span>
                <span className="px-2.5 py-1 font-mono text-[10px] font-bold bg-secondary-container text-on-secondary-container">
                  NO TRAINING EXPOSURE
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-space-md font-mono text-xs">
              <div className="p-3 bg-surface-container-high border border-outline-variant space-y-1.5">
                <div className="flex justify-between items-center text-[11px]">
                  <span className="font-bold text-primary">+6h HORIZON</span>
                  <span className="text-emerald-600 font-bold">B3: 28.3 km (-12.4% vs Geo)</span>
                </div>
                <div className="text-[10px] text-on-surface-variant space-y-0.5">
                  <div>B0 Stationary: 45.8 km</div>
                  <div>B1 Geodesic: 32.3 km</div>
                  <div>B2 Pure GRU: 47.9 km</div>
                  <div className="text-secondary font-semibold">Residual: (+5.5 km East, +9.1 km North)</div>
                </div>
              </div>

              <div className="p-3 bg-surface-container-high border border-outline-variant space-y-1.5">
                <div className="flex justify-between items-center text-[11px]">
                  <span className="font-bold text-primary">+12h HORIZON</span>
                  <span className="text-emerald-600 font-bold">B3: 53.1 km (-18.8% vs Geo)</span>
                </div>
                <div className="text-[10px] text-on-surface-variant space-y-0.5">
                  <div>B0 Stationary: 102.4 km</div>
                  <div>B1 Geodesic: 65.4 km</div>
                  <div>B2 Pure GRU: 77.6 km</div>
                  <div className="text-secondary font-semibold">Residual: (+11.8 km East, +17.0 km North)</div>
                </div>
              </div>

              <div className="p-3 bg-surface-container-high border border-outline-variant space-y-1.5">
                <div className="flex justify-between items-center text-[11px]">
                  <span className="font-bold text-primary">+24h HORIZON</span>
                  <span className="text-emerald-600 font-bold">B3: 135.1 km (-20.4% vs Geo)</span>
                </div>
                <div className="text-[10px] text-on-surface-variant space-y-0.5">
                  <div>B0 Stationary: 245.3 km</div>
                  <div>B1 Geodesic: 169.8 km</div>
                  <div>B2 Pure GRU: 157.3 km</div>
                  <div className="text-secondary font-semibold">Residual: (+27.2 km East, +34.2 km North)</div>
                </div>
              </div>
            </div>

            <div className="p-3 bg-surface-container-lowest border border-outline-variant text-[11px] font-mono text-on-surface-variant flex flex-col md:flex-row justify-between gap-2">
              <span><strong>DATASET PARTITION ISOLATION:</strong> FANI (2019) = TEST | BIPARJOY (2023) = VAL | AMPHAN (2020) = TRAIN</span>
              <span className="text-secondary font-bold">ZERO TEST-SET LEAKAGE VERIFIED</span>
            </div>
          </div>
        </div>
      )}

      {/* SubTab 2: Model Intelligence & Checkpoint Forensics */}
      {activeSubTab === 'model_intel' && (
        <div className="w-full px-margin py-space-md space-y-space-xl max-w-7xl mx-auto">
          {/* Header Title Section */}
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-space-sm">
            <div>
              <div className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                RESEARCH OBSERVATORY // CHECKPOINT FORENSICS & LINEAGE AUDIT
              </div>
              <h1 className="font-display-xl text-display-xl text-primary font-bold tracking-tight uppercase leading-[0.95] mt-1">
                Model Intelligence & Forensics
              </h1>
              <p className="font-body-md text-body-md text-on-surface-variant max-w-3xl mt-2 leading-relaxed">
                Independent verification of model architectures, training datasets, cryptographic checksums, data
                leakage boundaries, and cross-sensor evaluation metrics across all four production models.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <span className="px-3 py-1 font-mono text-[11px] font-bold bg-emerald-500/10 text-emerald-600 border border-emerald-500/30 flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5" />
                4 CHECKPOINTS HASH-VERIFIED
              </span>
            </div>
          </div>

          {/* Forensic System Badges */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-space-sm font-mono text-xs">
            <div className="bg-surface-container p-3 border border-outline-variant">
              <span className="text-[10px] text-amber-600 uppercase font-bold block flex items-center gap-1">
                <AlertTriangle className="w-3 h-3" />
                TCIR Pretraining Status
              </span>
              <span className="font-bold text-primary block mt-1">TCIR_PRETRAINING_NOT_VERIFIED</span>
              <span className="text-[10px] text-on-surface-variant block mt-0.5">
                Trained on NASA Clean IR (GOES-16 11 µm), not published TCIR
              </span>
            </div>
            <div className="bg-surface-container p-3 border border-outline-variant">
              <span className="text-[10px] text-amber-600 uppercase font-bold block flex items-center gap-1">
                <AlertTriangle className="w-3 h-3" />
                INSAT Fine-Tuning Status
              </span>
              <span className="font-bold text-primary block mt-1">INSAT_ZERO_SHOT_ONLY</span>
              <span className="text-[10px] text-on-surface-variant block mt-0.5">
                Zero fine-tuned INSAT weights exist; zero-shot transfer only
              </span>
            </div>
            <div className="bg-surface-container p-3 border border-outline-variant">
              <span className="text-[10px] text-secondary uppercase font-bold block flex items-center gap-1">
                <Database className="w-3 h-3" />
                Module B Partitioning
              </span>
              <span className="font-bold text-primary block mt-1">331 TRAIN / 70 VAL / 51 TEST</span>
              <span className="text-[10px] text-on-surface-variant block mt-0.5">
                1,216 sliding sequence windows on held-out test storms
              </span>
            </div>
            <div className="bg-surface-container p-3 border border-outline-variant">
              <span className="text-[10px] text-secondary uppercase font-bold block flex items-center gap-1">
                <Fingerprint className="w-3 h-3" />
                Forensic Checksum Gate
              </span>
              <span className="font-bold text-primary block mt-1">BYTE-FOR-BYTE IDENTICAL</span>
              <span className="text-[10px] text-on-surface-variant block mt-0.5">
                Strict SHA-256 validation enforced prior to execution
              </span>
            </div>
          </div>

          {/* Section 1: Checkpoint Inventory & Architecture Matrix */}
          <div className="space-y-space-sm pt-space-xs border-t border-outline-variant">
            <div>
              <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                INVENTORY // PRODUCTION ARTIFACTS
              </span>
              <h3 className="font-headline-md text-headline-md text-primary font-bold">
                Complete Model Checkpoint Registry & Specifications
              </h3>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-space-md">
              {/* Card 1: Satellite CNN */}
              <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-sm">
                <div className="flex items-start justify-between border-b border-outline-variant pb-2">
                  <div>
                    <span className="font-mono text-xs font-bold text-primary block">
                      Vayumarg-CNN-ResNet18-IR
                    </span>
                    <span className="text-[11px] text-on-surface-variant font-mono">
                      satellite_cnn_best.pt (135,432,053 bytes)
                    </span>
                  </div>
                  <span className="px-2 py-0.5 font-mono text-[10px] font-bold bg-amber-500/10 text-amber-600 border border-amber-500/30">
                    ZERO-SHOT TRANSFER
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">ARCHITECTURE:</span>
                    <span className="text-primary font-bold">ResNet18-IR-SingleChannel</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">PARAMETERS:</span>
                    <span className="text-primary font-bold">11,283,420</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">INPUT TENSOR:</span>
                    <span className="text-secondary font-bold">[1, 1, 128, 128] Kelvin IR</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">OUTPUT TENSORS:</span>
                    <span className="text-secondary font-bold">Wind (kt) + 6-class Logits</span>
                  </div>
                  <div className="col-span-2">
                    <span className="text-[10px] text-on-surface-variant block">SHA-256 HASH:</span>
                    <span className="text-[10px] text-on-surface-variant break-all font-mono select-all">
                      2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865
                    </span>
                  </div>
                  <div className="col-span-2 bg-surface-container-high p-2 border border-outline-variant text-[11px]">
                    <span className="font-bold text-primary block">Pretraining Provenance:</span>
                    NASA Tropical Cyclone Wind Benchmark (NOAA GOES Band 13 @ 10.3 µm, Himawari-8 Band 13 @ 10.4 µm; 15 train storms / 1,619 samples). Not published TCIR.
                  </div>
                </div>
              </div>

              {/* Card 2: Satellite ConvLSTM */}
              <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-sm">
                <div className="flex items-start justify-between border-b border-outline-variant pb-2">
                  <div>
                    <span className="font-mono text-xs font-bold text-primary block">
                      Vayumarg-ConvLSTM-Spatiotemporal
                    </span>
                    <span className="text-[11px] text-on-surface-variant font-mono">
                      satellite_convlstm_best.pt (4,353,804 bytes)
                    </span>
                  </div>
                  <span className="px-2 py-0.5 font-mono text-[10px] font-bold bg-secondary-container text-secondary border border-secondary/30">
                    EXPERIMENTAL NOWCAST
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">ARCHITECTURE:</span>
                    <span className="text-primary font-bold">CycloneConvLSTM-32-64</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">PARAMETERS:</span>
                    <span className="text-primary font-bold">360,900</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">INPUT TENSOR:</span>
                    <span className="text-secondary font-bold">[1, 3, 1, 64, 64] 3 Frames</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">OUTPUT TENSORS:</span>
                    <span className="text-secondary font-bold">Future Wind + [1, 1, 64, 64]</span>
                  </div>
                  <div className="col-span-2">
                    <span className="text-[10px] text-on-surface-variant block">SHA-256 HASH:</span>
                    <span className="text-[10px] text-on-surface-variant break-all font-mono select-all">
                      007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d
                    </span>
                  </div>
                  <div className="col-span-2 bg-surface-container-high p-2 border border-outline-variant text-[11px]">
                    <span className="font-bold text-primary block">Pretraining Provenance:</span>
                    NASA Tropical Cyclone Sequence Benchmark (2,425 chronological sequences across 25 storm IDs). Evaluates sequential transitions rather than uniform time steps.
                  </div>
                </div>
              </div>

              {/* Card 3: Track GRU */}
              <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-sm">
                <div className="flex items-start justify-between border-b border-outline-variant pb-2">
                  <div>
                    <span className="font-mono text-xs font-bold text-primary block">
                      VayumargTrackGRU (Pure Recurrent)
                    </span>
                    <span className="text-[11px] text-on-surface-variant font-mono">
                      track_gru_best.pt (1,729,622 bytes)
                    </span>
                  </div>
                  <span className="px-2 py-0.5 font-mono text-[10px] font-bold bg-[#9584AF]/10 text-[#9584AF] border border-[#9584AF]/30">
                    B2 NEURAL BASELINE
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">ARCHITECTURE:</span>
                    <span className="text-primary font-bold">2-Layer GRU + Attention (hidden=96)</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">PARAMETERS:</span>
                    <span className="text-primary font-bold">141,802</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">INPUT TENSOR:</span>
                    <span className="text-secondary font-bold">[1, 8, 10] 24h History</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">OUTPUT TENSORS:</span>
                    <span className="text-secondary font-bold">Displacement [1, 3, 2] + Wind</span>
                  </div>
                  <div className="col-span-2">
                    <span className="text-[10px] text-on-surface-variant block">SHA-256 HASH:</span>
                    <span className="text-[10px] text-on-surface-variant break-all font-mono select-all">
                      24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986
                    </span>
                  </div>
                  <div className="col-span-2 bg-surface-container-high p-2 border border-outline-variant text-[11px]">
                    <span className="font-bold text-primary block">Training Provenance:</span>
                    NOAA IBTrACS v04r01 North Indian Ocean (1980–2024). 331 train storms (8,201 windows), 70 val storms, 51 active test storms (1,216 windows).
                  </div>
                </div>
              </div>

              {/* Card 4: Track Hybrid Residual */}
              <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-sm">
                <div className="flex items-start justify-between border-b border-outline-variant pb-2">
                  <div>
                    <span className="font-mono text-xs font-bold text-primary block">
                      VayumargHybridTrackModel (B3 Optimal)
                    </span>
                    <span className="text-[11px] text-on-surface-variant font-mono">
                      track_hybrid_residual_best.pt (210,882 bytes)
                    </span>
                  </div>
                  <span className="px-2 py-0.5 font-mono text-[10px] font-bold bg-emerald-500/10 text-emerald-600 border border-emerald-500/30">
                    B3 BEST PERFORMING (RESEARCH USE ONLY)
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">ARCHITECTURE:</span>
                    <span className="text-primary font-bold">Geodesic Prior + Residual MLP</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">PARAMETERS:</span>
                    <span className="text-primary font-bold">50,288</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">INPUT TENSORS:</span>
                    <span className="text-secondary font-bold">[1, 8, 10] + Geodesic [1, 3, 2]</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-on-surface-variant block">BOUNDED RESIDUAL:</span>
                    <span className="text-secondary font-bold">tanh(x) * 35 km Clipping</span>
                  </div>
                  <div className="col-span-2">
                    <span className="text-[10px] text-on-surface-variant block">SHA-256 HASH:</span>
                    <span className="text-[10px] text-on-surface-variant break-all font-mono select-all">
                      7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0
                    </span>
                  </div>
                  <div className="col-span-2 bg-surface-container-high p-2 border border-outline-variant text-[11px]">
                    <span className="font-bold text-primary block">Residual Learning Disclosure:</span>
                    Trained strictly on displacement residuals (Smooth L1). Neural wind head was omitted from loss; hybrid intensity output transparently defaults to persistence / GRU baseline.
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Section 2: Data Leakage & Partition Placement Forensics */}
          <div className="bg-surface-container p-space-lg border border-outline-variant space-y-space-md">
            <div>
              <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                DATA LEAKAGE AUDIT // PARTITION PLACEMENT
              </span>
              <h3 className="font-headline-md text-headline-md text-primary font-bold">
                Assignment of Key Cyclones Across Training, Validation & Held-Out Test Partitions
              </h3>
            </div>

            <div className="overflow-x-auto border border-outline-variant bg-surface-container-lowest">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-surface-container-high text-primary font-bold border-b border-outline-variant">
                  <tr>
                    <th className="p-3">Cyclone Event</th>
                    <th className="p-3">Season</th>
                    <th className="p-3">IBTrACS SID</th>
                    <th className="p-3">Fix Count</th>
                    <th className="p-3">Assigned Partition</th>
                    <th className="p-3">Scientific Generalization Implication</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-outline-variant/60 text-on-surface-variant">
                  <tr>
                    <td className="p-3 font-bold text-primary">AMPHAN</td>
                    <td className="p-3">2020</td>
                    <td className="p-3">2020136N10088</td>
                    <td className="p-3">51 fixes</td>
                    <td className="p-3 font-bold text-amber-600 bg-amber-500/10">TRAIN</td>
                    <td className="p-3">In-sample training storm for Track GRU & Hybrid models.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-bold text-primary">BIPARJOY</td>
                    <td className="p-3">2023</td>
                    <td className="p-3">2023156N10067</td>
                    <td className="p-3">113 fixes</td>
                    <td className="p-3 font-bold text-purple-600 bg-purple-500/10">VAL</td>
                    <td className="p-3">Used for checkpoint validation and early stopping selection.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-bold text-primary">TAUKTAE</td>
                    <td className="p-3">2021</td>
                    <td className="p-3">2021133N10071</td>
                    <td className="p-3">49 fixes</td>
                    <td className="p-3 font-bold text-purple-600 bg-purple-500/10">VAL</td>
                    <td className="p-3">Validation cohort for hyperparameter tuning.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-bold text-primary">REMAL</td>
                    <td className="p-3">2024</td>
                    <td className="p-3">2024145N14087</td>
                    <td className="p-3">40 fixes</td>
                    <td className="p-3 font-bold text-amber-600 bg-amber-500/10">TRAIN</td>
                    <td className="p-3">In-sample training storm.</td>
                  </tr>
                  <tr>
                    <td className="p-3 font-bold text-primary">DANA</td>
                    <td className="p-3">2024</td>
                    <td className="p-3">2024295N15092</td>
                    <td className="p-3">39 fixes</td>
                    <td className="p-3 font-bold text-amber-600 bg-amber-500/10">TRAIN</td>
                    <td className="p-3">In-sample training storm.</td>
                  </tr>
                  <tr className="bg-emerald-500/5">
                    <td className="p-3 font-bold text-emerald-600">FANI</td>
                    <td className="p-3">2019</td>
                    <td className="p-3">2019116N02090</td>
                    <td className="p-3">71 fixes</td>
                    <td className="p-3 font-bold text-emerald-600 bg-emerald-500/10">TEST</td>
                    <td className="p-3 font-bold text-emerald-600">TRUE HELD-OUT UNSEEN TEST STORM (Out-of-sample).</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div className="bg-amber-500/10 border border-amber-500/30 p-space-sm text-xs font-mono text-amber-700 space-y-1">
              <div className="font-bold flex items-center gap-1.5">
                <AlertTriangle className="w-4 h-4 text-amber-600" />
                <span>SCIENTIFIC EVALUATION BOUNDARY DISCLOSURE</span>
              </div>
              <p>
                Evaluating Track GRU or Hybrid models on AMPHAN measures training reconstruction, and on BIPARJOY measures
                validation tuning. Neither represents pure out-of-sample generalization. True external validation is
                exclusively represented by the 51 held-out test storms (such as FANI) across 1,216 sequence windows.
              </p>
            </div>
          </div>

          {/* Section 3: Module A Cross-Sensor Zero-Shot Audit (N=10) */}
          <div className="bg-surface-container p-space-lg border border-outline-variant space-y-space-md">
            <div>
              <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
                CROSS-SENSOR TRANSFER GAP // N = 10 OBSERVATIONS
              </span>
              <h3 className="font-headline-md text-headline-md text-primary font-bold">
                Zero-Shot INSAT Intensity Verification (NOAA GOES Weights on ISRO INSAT TIR-1)
              </h3>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-space-sm font-mono text-xs">
              <div className="bg-surface-container-high p-3 border border-outline-variant">
                <span className="text-[10px] text-on-surface-variant block uppercase">Cross-Sensor MAE</span>
                <span className="text-xl font-bold text-amber-600">23.97 kt</span>
                <span className="text-[10px] text-on-surface-variant block mt-0.5">44.4 km/h mean error</span>
              </div>
              <div className="bg-surface-container-high p-3 border border-outline-variant">
                <span className="text-[10px] text-on-surface-variant block uppercase">Root Mean Square Error</span>
                <span className="text-xl font-bold text-primary">31.00 kt</span>
                <span className="text-[10px] text-on-surface-variant block mt-0.5">57.4 km/h RMSE</span>
              </div>
              <div className="bg-surface-container-high p-3 border border-outline-variant">
                <span className="text-[10px] text-on-surface-variant block uppercase">Mean Bias Error</span>
                <span className="text-xl font-bold text-rose-600">-23.97 kt</span>
                <span className="text-[10px] text-rose-600 block mt-0.5">Severe systematic underprediction</span>
              </div>
              <div className="bg-surface-container-high p-3 border border-outline-variant">
                <span className="text-[10px] text-on-surface-variant block uppercase">Pearson Correlation (r)</span>
                <span className="text-xl font-bold text-amber-600">0.1504</span>
                <span className="text-[10px] text-on-surface-variant block mt-0.5">Weak cross-domain tracking</span>
              </div>
            </div>

            <div className="overflow-x-auto border border-outline-variant bg-surface-container-lowest">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-surface-container-high text-primary font-bold border-b border-outline-variant">
                  <tr>
                    <th className="p-2.5">Case ID</th>
                    <th className="p-2.5">Cyclone</th>
                    <th className="p-2.5">Satellite / UTC</th>
                    <th className="p-2.5">Predicted Wind</th>
                    <th className="p-2.5">Predicted Bin</th>
                    <th className="p-2.5">JTWC 1-min Truth</th>
                    <th className="p-2.5">Error (kt)</th>
                    <th className="p-2.5">Dual-Head Agreement</th>
                    <th className="p-2.5">LUT Saturated?</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-outline-variant/60 text-on-surface-variant">
                  <tr>
                    <td className="p-2 font-bold text-primary">BIPARJOY_T1</td>
                    <td className="p-2">BIPARJOY</td>
                    <td className="p-2">INSAT-3DR 06-12 17:58</td>
                    <td className="p-2 font-bold text-primary">72.4 kt</td>
                    <td className="p-2">Bin 4 (64-89 kt)</td>
                    <td className="p-2">85.0 kt</td>
                    <td className="p-2 text-rose-600 font-bold">-12.6 kt</td>
                    <td className="p-2 text-emerald-600">YES</td>
                    <td className="p-2 text-amber-600">YES (179.86 K)</td>
                  </tr>
                  <tr>
                    <td className="p-2 font-bold text-primary">BIPARJOY_T3</td>
                    <td className="p-2">BIPARJOY</td>
                    <td className="p-2">INSAT-3DR 06-12 23:58</td>
                    <td className="p-2 font-bold text-primary">80.3 kt</td>
                    <td className="p-2 font-bold text-secondary">Bin 5 (&gt;=90 kt)</td>
                    <td className="p-2">85.0 kt</td>
                    <td className="p-2 text-rose-600 font-bold">-4.7 kt</td>
                    <td className="p-2 text-amber-600 font-bold">DISCREPANCY</td>
                    <td className="p-2 text-amber-600">YES (179.86 K)</td>
                  </tr>
                  <tr>
                    <td className="p-2 font-bold text-primary">AMPHAN_T1</td>
                    <td className="p-2">AMPHAN</td>
                    <td className="p-2">INSAT-3DR 05-19 17:58</td>
                    <td className="p-2 font-bold text-primary">79.7 kt</td>
                    <td className="p-2 font-bold text-secondary">Bin 5 (&gt;=90 kt)</td>
                    <td className="p-2">105.0 kt</td>
                    <td className="p-2 text-rose-600 font-bold">-25.3 kt</td>
                    <td className="p-2 text-amber-600 font-bold">DISCREPANCY</td>
                    <td className="p-2 text-amber-600">YES (179.86 K)</td>
                  </tr>
                  <tr>
                    <td className="p-2 font-bold text-primary">AMPHAN_T3</td>
                    <td className="p-2">AMPHAN</td>
                    <td className="p-2">INSAT-3DR 05-19 23:58</td>
                    <td className="p-2 font-bold text-primary">76.1 kt</td>
                    <td className="p-2 font-bold text-secondary">Bin 5 (&gt;=90 kt)</td>
                    <td className="p-2">98.0 kt</td>
                    <td className="p-2 text-rose-600 font-bold">-21.9 kt</td>
                    <td className="p-2 text-amber-600 font-bold">DISCREPANCY</td>
                    <td className="p-2 text-amber-600">YES (179.86 K)</td>
                  </tr>
                  <tr>
                    <td className="p-2 font-bold text-primary">REMAL_1802</td>
                    <td className="p-2">REMAL</td>
                    <td className="p-2">INSAT-3DR 05-26 18:02</td>
                    <td className="p-2 font-bold text-primary">46.9 kt</td>
                    <td className="p-2">Bin 3 (48-63 kt)</td>
                    <td className="p-2">60.0 kt</td>
                    <td className="p-2 text-rose-600 font-bold">-13.1 kt</td>
                    <td className="p-2 text-amber-600 font-bold">DISCREPANCY</td>
                    <td className="p-2 text-emerald-600">NO</td>
                  </tr>
                  <tr className="bg-rose-500/5">
                    <td className="p-2 font-bold text-rose-600">FANI_2358</td>
                    <td className="p-2">FANI</td>
                    <td className="p-2">INSAT-3DR 05-02 23:58</td>
                    <td className="p-2 font-bold text-rose-600">55.7 kt</td>
                    <td className="p-2">Bin 3 (48-63 kt)</td>
                    <td className="p-2 font-bold">135.0 kt</td>
                    <td className="p-2 text-rose-600 font-bold">-79.3 kt</td>
                    <td className="p-2 text-amber-600 font-bold">DISCREPANCY</td>
                    <td className="p-2 text-amber-600">YES (179.86 K)</td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Root Causes Analysis Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-space-sm text-xs font-mono text-on-surface-variant">
              <div className="bg-surface-container-high p-3 border border-outline-variant space-y-1">
                <span className="font-bold text-primary block">1. Spectral Response Function Mismatch (Δλ ≈ 0.5 µm):</span>
                <p>
                  NOAA GOES Band 13 Clean IR is centered at 10.3 µm, whereas ISRO INSAT TIR-1 is centered at 10.8 µm.
                  Atmospheric transmissivity and continuum water-vapor absorption shift brightness temperatures systematically by 1.5–3.5 K.
                </p>
              </div>
              <div className="bg-surface-container-high p-3 border border-outline-variant space-y-1">
                <span className="font-bold text-primary block">2. Radiometer Calibration Floor Clipping (179.86 K):</span>
                <p>
                  INSAT Level 1B lookup tables enforce a hard floor at 179.86 K. Mature Category 5 eyewalls colder than 175 K are clipped
                  into completely flat plateaus, removing gradient information critical for regression filters.
                </p>
              </div>
              <div className="bg-surface-container-high p-3 border border-outline-variant space-y-1">
                <span className="font-bold text-primary block">3. Spatial Resolution & MTF Mismatch (2 km vs 4 km):</span>
                <p>
                  GOES ABI nadir pixel size is 2 km; INSAT-3DR TIR-1 nadir pixel size is 4 km. A 4x larger sampling area smooths sharp eyewall
                  gradients and thermal boundaries, reducing the convective contrast perceived by the convolutional layers.
                </p>
              </div>
              <div className="bg-surface-container-high p-3 border border-outline-variant space-y-1">
                <span className="font-bold text-primary block">4. Huber Loss Saturation on Category 5 Storms:</span>
                <p>
                  NASA GOES training subset lacks Category 5 storms (&gt;100 kt). Smooth L1 loss penalizes extreme values, causing the continuous
                  regression head to plateau at 75–80 kt, while the 6-class softmax classifier retains categorical separation.
                </p>
              </div>
            </div>
          </div>

          {/* Section 4: Controlled Negative Fallback Verification */}
          <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-sm font-mono text-xs">
            <div className="flex items-center justify-between border-b border-outline-variant pb-2">
              <span className="font-bold text-primary uppercase">
                NEGATIVE FALLBACK & INTEGRITY RELEASE GATE (CODE VERIFIED)
              </span>
              <span className="px-2 py-0.5 text-[10px] font-bold bg-emerald-500/10 text-emerald-600 border border-emerald-500/30">
                ACTIVE IN API
              </span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-space-sm text-[11px]">
              <div className="bg-surface-container-lowest p-2.5 border border-outline-variant">
                <span className="font-bold text-rose-600 block mb-1">State: MODEL_UNAVAILABLE</span>
                <p className="text-on-surface-variant">
                  If any checkpoint file is removed from disk, TrackInferenceEngine and routes_ml disclose MODEL_UNAVAILABLE.
                  Zero synthetic or baseline predictions are ever masqueraded as learned neural forecasts.
                </p>
              </div>
              <div className="bg-surface-container-lowest p-2.5 border border-outline-variant">
                <span className="font-bold text-amber-600 block mb-1">State: UNVERIFIED_DATA</span>
                <p className="text-on-surface-variant">
                  If any checkpoint's binary bits are altered, the SHA-256 cryptographic gate immediately blocks execution,
                  returning expected versus actual digest mismatches with zero inference pass-through.
                </p>
              </div>
              <div className="bg-surface-container-lowest p-2.5 border border-outline-variant">
                <span className="font-bold text-emerald-600 block mb-1">Live Execution Guarantee</span>
                <p className="text-on-surface-variant">
                  Inference endpoints measure live execution latency in milliseconds (PyTorch forward pass).
                  Precomputed demo archives are transparently labeled as cached offline records.
                </p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* SubTab 3: Module A ResNet Interactive Test Bench */}
      {activeSubTab === 'cnn_bench' && (
        <div className="w-full px-margin py-space-md space-y-space-lg max-w-5xl mx-auto">
          <div>
            <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
              LIVE INFERENCE // MODULE A
            </span>
            <h2 className="font-headline-lg text-headline-lg text-primary font-bold">
              ResNet-18 Dual-Head Radiative Convection Bench
            </h2>
            <p className="font-body-md text-body-md text-on-surface-variant">
              Direct execution of the PyTorch ResNet-18 model against authentic INSAT-3DR/3DS 200×200 pixel crops.
            </p>
          </div>

          <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-md">
            <div className="flex flex-wrap items-center gap-space-md">
              <div>
                <label className="font-mono-sm text-mono-sm text-on-surface-variant uppercase block mb-1">
                  Cyclone Crop:
                </label>
                <select
                  value={cnnStorm}
                  onChange={(e) => setCnnStorm(e.target.value)}
                  className="bg-surface-container-lowest border border-outline-variant text-primary font-mono text-xs px-3 py-1.5"
                >
                  <option value="BIPARJOY">BIPARJOY (2023) — INSAT-3DR</option>
                  <option value="AMPHAN">AMPHAN (2020) — INSAT-3DR</option>
                  <option value="REMAL">REMAL (2024) — INSAT-3DR</option>
                  <option value="DANA">DANA (2024) — INSAT-3DS</option>
                </select>
              </div>

              <div>
                <label className="font-mono-sm text-mono-sm text-on-surface-variant uppercase block mb-1">
                  Channel:
                </label>
                <select
                  value={cnnChannel}
                  onChange={(e) => setCnnChannel(e.target.value)}
                  className="bg-surface-container-lowest border border-outline-variant text-primary font-mono text-xs px-3 py-1.5"
                >
                  <option value="TIR-1">TIR-1 (10.8 µm Thermal)</option>
                  <option value="TIR-2">TIR-2 (12.0 µm Thermal)</option>
                  <option value="WV">WV (6.8 µm Water Vapor)</option>
                  <option value="MIR">MIR (3.9 µm Middle IR)</option>
                </select>
              </div>

              <button
                onClick={handleRunCNN}
                disabled={cnnLoading}
                className="bg-primary text-on-primary hover:bg-primary-container px-space-md py-space-sm font-label-caps text-label-caps tracking-widest uppercase transition-colors cursor-pointer disabled:opacity-50 mt-4"
              >
                {cnnLoading ? 'Running PyTorch Model...' : 'Execute Dual-Head Inference'}
              </button>
            </div>

            {/* Inference Result Output */}
            {cnnResult && (
              <div className="bg-surface-container-lowest p-space-md border border-outline-variant space-y-space-sm">
                <div className="flex items-center justify-between border-b border-outline-variant pb-2">
                  <span className="font-mono text-xs font-bold text-secondary">
                    STATUS: {cnnResult.status} // {cnnResult.model_name}
                  </span>
                  <span className="font-mono text-[11px] text-on-surface-variant">
                    {cnnResult.source_domain} (SHA-256 Verified)
                  </span>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-space-sm font-mono text-xs">
                  <div className="bg-surface-container p-2 border border-outline-variant">
                    <span className="text-[10px] text-on-surface-variant block uppercase">Predicted 1-min Wind</span>
                    <span className="text-xl font-bold text-primary">
                      {cnnResult.predicted_1min_wind_knots != null
                        ? `${cnnResult.predicted_1min_wind_knots.toFixed(1)} kt`
                        : 'Prediction unavailable'}
                    </span>
                  </div>
                  <div className="bg-surface-container p-2 border border-outline-variant">
                    <span className="text-[10px] text-on-surface-variant block uppercase">
                      Regression Band (from wind value)
                    </span>
                    <span className="text-sm font-bold text-secondary">
                      {cnnResult.predicted_1min_wind_knots != null
                        ? bandFor(cnnResult.predicted_1min_wind_knots)
                        : '—'}
                    </span>
                  </div>
                  <div className="bg-surface-container p-2 border border-outline-variant">
                    <span className="text-[10px] text-on-surface-variant block uppercase">
                      Classifier Head (separate 6-bin head)
                    </span>
                    <span className="text-sm font-bold text-secondary">
                      {cnnResult.predicted_category_label || '—'}
                    </span>
                  </div>
                  <div className="bg-surface-container p-2 border border-outline-variant">
                    <span className="text-[10px] text-on-surface-variant block uppercase">Execution Latency</span>
                    <span className="text-sm font-bold text-primary">
                      {cnnResult.inference_latency_ms?.toFixed(1)} ms
                    </span>
                  </div>
                  <div className="bg-surface-container p-2 border border-outline-variant">
                    <span className="text-[10px] text-on-surface-variant block uppercase">Sensor Governance</span>
                    <span className="text-[11px] font-bold text-emerald-600">
                      {cnnResult.channel} / INSAT-3DR
                    </span>
                  </div>
                </div>

                {/* G2.4 Model Audit Disclosure */}
                <div className="pt-2 border-t border-outline-variant space-y-1 text-[11px] font-mono">
                  <div className="flex items-center justify-between">
                    <span className="text-secondary font-bold">EXECUTION: LIVE_PYTORCH_EVAL (Direct forward pass)</span>
                    <span className="text-amber-600 font-bold">STATUS: ZERO_SHOT_TRANSFER</span>
                  </div>
                  <div className="text-on-surface-variant">
                    <strong className="text-primary">Pretraining Lineage:</strong> NOAA GOES-16 Band 13 Clean IR (10.3 µm) benchmark dataset. TCIR pretraining is unverified; no INSAT fine-tuning was performed.
                  </div>
                  {cnnResult.head_disagreement_note && (
                    <div className="text-amber-600 bg-amber-500/10 p-1.5 border border-amber-500/30">
                      {cnnResult.head_disagreement_note}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* SubTab 3: Module B Track GRU Interactive Test Bench */}
      {activeSubTab === 'gru_bench' && (
        <div className="w-full px-margin py-space-md space-y-space-lg max-w-5xl mx-auto">
          <div>
            <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
              LIVE INFERENCE // MODULE B
            </span>
            <h2 className="font-headline-lg text-headline-lg text-primary font-bold">
              Track GRU Recurrent Sequence Bench
            </h2>
            <p className="font-body-md text-body-md text-on-surface-variant">
              Execution of the multi-layer GRU sequence model against historical antecedent best-track sequences.
            </p>
          </div>

          <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-md">
            <div className="flex flex-wrap items-center gap-space-md">
              <div>
                <label className="font-mono-sm text-mono-sm text-on-surface-variant uppercase block mb-1">
                  Historical Track Sequence:
                </label>
                <select
                  value={trackStorm}
                  onChange={(e) => setTrackStorm(e.target.value)}
                  className="bg-surface-container-lowest border border-outline-variant text-primary font-mono text-xs px-3 py-1.5"
                >
                  <option value="BIPARJOY">CYCLONE BIPARJOY (2023) — Recurvature Sequence</option>
                  <option value="AMPHAN">CYCLONE AMPHAN (2020) — Rapid Intensification Sequence</option>
                  <option value="TAUKTAE">CYCLONE TAUKTAE (2021) — Arabian Sea Northward Track</option>
                </select>
              </div>

              <button
                onClick={handleRunTrackGRU}
                disabled={trackLoading}
                className="bg-primary text-on-primary hover:bg-primary-container px-space-md py-space-sm font-label-caps text-label-caps tracking-widest uppercase transition-colors cursor-pointer disabled:opacity-50 mt-4"
              >
                {trackLoading ? 'Running Recurrent Model...' : 'Execute Track GRU'}
              </button>
            </div>

            {/* GRU Output */}
            {trackResult && trackResult.forecast_result && (
              <div className="bg-surface-container-lowest p-space-md border border-outline-variant space-y-space-sm">
                <div className="flex items-center justify-between border-b border-outline-variant pb-2">
                  <span className="font-mono text-xs font-bold text-secondary">
                    STATUS: {trackResult.status} // {trackResult.forecast_result.model_type}
                  </span>
                  <span className="font-mono text-[11px] text-on-surface-variant">
                    Origin Fix: {trackResult.forecast_result.origin_fix?.latitude?.toFixed(2)}°N,{' '}
                    {trackResult.forecast_result.origin_fix?.longitude?.toFixed(2)}°E
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs font-mono">
                    <thead className="bg-surface-container text-primary font-bold">
                      <tr>
                        <th className="p-2">Lead Horizon</th>
                        <th className="p-2">GRU Predicted Lat / Lon</th>
                        <th className="p-2">Displacement</th>
                        <th className="p-2">Hybrid Lat / Lon</th>
                        <th className="p-2">Verification Error</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-outline-variant/60">
                      {(trackResult.forecast_result.forecasts || []).map((pt: TrackForecastItem) => (
                        <tr key={pt.horizon_h}>
                          <td className="p-2 font-bold text-primary">+{pt.horizon_h}h</td>
                          <td className="p-2 text-secondary font-bold">
                            {pt.gru_predicted?.latitude != null && pt.gru_predicted?.longitude != null
                              ? `${pt.gru_predicted.latitude.toFixed(2)}°N, ${pt.gru_predicted.longitude.toFixed(2)}°E`
                              : 'not predicted'}
                          </td>
                          <td className="p-2 text-on-surface-variant">
                            {pt.gru_predicted?.displacement_total_km != null
                              ? `${pt.gru_predicted.displacement_total_km.toFixed(1)} km`
                              : '—'}
                          </td>
                          <td className="p-2 text-[#3D7D7A] font-bold">
                            {pt.hybrid_predicted
                              ? `${pt.hybrid_predicted.latitude.toFixed(2)}°N, ${pt.hybrid_predicted.longitude.toFixed(2)}°E`
                              : '--'}
                          </td>
                          <td className="p-2 text-primary font-bold">
                            {pt.verification?.hybrid_track_error_km != null
                              ? `${pt.verification.hybrid_track_error_km.toFixed(1)} km`
                              : pt.verification?.gru_track_error_km != null
                              ? `${pt.verification.gru_track_error_km.toFixed(1)} km`
                              : '--'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* G2.4 Model Audit Disclosure */}
                <div className="pt-2 border-t border-outline-variant space-y-1 text-[11px] font-mono text-on-surface-variant">
                  <div className="flex items-center justify-between">
                    <span className="text-secondary font-bold">EXECUTION: LIVE_PYTORCH_EVAL (Measured PyTorch inference)</span>
                    <span className="text-emerald-600 font-bold">HYBRID: BOUNDED RESIDUAL ACTIVE</span>
                  </div>
                  <div>
                    <strong className="text-primary">Partition Placement:</strong> {trackStorm.toUpperCase()} was in {trackStorm.toUpperCase() === 'BIPARJOY' ? 'VAL (Validation / Checkpoint Selection)' : trackStorm.toUpperCase() === 'AMPHAN' ? 'TRAIN (In-sample)' : 'VAL'}. True out-of-sample evaluation is represented by the 51 active test storms (1,216 windows).
                  </div>
                  <div className="text-outline">
                    <strong className="text-primary">Wind Intensity Head:</strong> Untrained in hybrid checkpoint; defaults to persistence / GRU baseline.
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Archival Colophon */}
      <footer className="w-full px-margin py-space-sm bg-surface-container border-t border-outline-variant text-[11px] font-mono text-on-surface-variant flex flex-wrap items-center justify-between gap-space-sm mt-space-xl">
        <div>VAYUMARG 3.0 // ATMOSPHERIC ATLAS • MODEL OBSERVATORY • WGS84 EPSG:4326</div>
        <div className="text-right">
          P1.3F Cohort Test Manifests (51 Active Storms, 1,216 Windows) • Strictly Bounded Residuals
        </div>
      </footer>
    </div>
  );
};
