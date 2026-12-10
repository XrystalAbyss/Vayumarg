import React from 'react';
import {
  BookOpen,
  Database,
  ShieldCheck,
  Scale,
  Copy,
} from 'lucide-react';

export const MethodologyScreen: React.FC = () => {
  const [copiedCitation, setCopiedCitation] = React.useState(false);

  const citationText = `VAYUMARG Technical Consortium, "Physics-Guided Spatial Trajectory and Satellite Convective Intensity Estimation in the North Indian Ocean Basin," Technical Report VAYU-TR-2026-G2, 2026.`;

  const handleCopyCitation = () => {
    navigator.clipboard.writeText(citationText);
    setCopiedCitation(true);
    setTimeout(() => setCopiedCitation(false), 2000);
  };

  return (
    <div className="flex-1 flex flex-col w-full h-full overflow-y-auto bg-surface text-on-surface select-none">
      {/* Sub-bar / Telemetry Status */}
      <section className="w-full px-margin py-space-xs flex flex-wrap items-center justify-between gap-space-sm font-mono-sm text-mono-sm text-on-surface-variant bg-surface-container-low border-b border-outline-variant/60">
        <div className="flex items-center gap-space-md">
          <span className="font-bold text-secondary uppercase tracking-widest">
            HISTORICAL HOMOGENIZATION V4.2
          </span>
          <span className="text-outline-variant">•</span>
          <span className="text-primary font-bold">STRICT CAUSAL ISOLATION: T ≤ T₀</span>
          <span className="text-outline-variant">•</span>
          <span>NIO BASIN: 1982-2024</span>
          <span className="text-outline-variant">•</span>
          <span>WGS 84 / EPSG:4326</span>
        </div>
        <div className="font-label-caps text-label-caps text-on-surface-variant">
          ISRO MOSDAC + NOAA IBTrACS v04r01
        </div>
      </section>

      {/* Main Container */}
      <div className="w-full px-margin py-space-lg max-w-7xl mx-auto space-y-space-xl">
        {/* Monograph Header */}
        <div className="space-y-space-sm">
          <div className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-secondary" />
            <span>ACADEMIC MONOGRAPH // SCIENTIFIC ARCHITECTURE // 06</span>
          </div>

          <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-space-md">
            <div>
              <h1 className="font-display-xl text-display-xl text-primary font-bold tracking-tight uppercase leading-[0.95]">
                Scientific Architecture,
                <br />
                Causal Protocols &
                <br />
                <span className="text-secondary">Verification Framework.</span>
              </h1>
            </div>

            {/* Quick Action Button */}
            <div className="flex items-center gap-space-sm pb-2">
              <button
                onClick={handleCopyCitation}
                className="bg-primary text-on-primary hover:bg-primary-container px-space-md py-space-xs font-label-caps text-label-caps tracking-widest uppercase transition-colors flex items-center gap-2 cursor-pointer shadow-xs"
              >
                <Copy className="w-3.5 h-3.5" />
                <span>{copiedCitation ? 'COPIED TO CLIPBOARD' : 'EXPORT CITATION (BIBTEX / IEEE)'}</span>
              </button>
            </div>
          </div>
        </div>

        {/* Executive Abstract & Causal Guarantee Box */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-space-md items-stretch">
          <div className="lg:col-span-9 bg-surface-container p-space-md border border-outline-variant space-y-space-xs">
            <div className="font-label-caps text-label-caps text-secondary uppercase flex items-center gap-1.5 font-bold">
              <span className="w-2 h-2 rounded-full bg-secondary"></span>
              <span>Executive Abstract & Operational Disclaimer</span>
            </div>
            <p className="font-body-md text-body-md text-on-surface-variant leading-relaxed">
              <strong>Executive Abstract:</strong> VAYUMARG is an open-source scientific research platform designed
              for empirical validation of physics-guided machine learning architectures against historical
              meteorological surface-observation records and synthesized storm tracks. Projections, kinematic vectors,
              and synthesized storm fields are experimental research inferences and do not substitute for official
              cyclone bulletins issued by the India Meteorological Department (IMD) or RSMC New Delhi. Operational
              emergency management decisions must refer exclusively to designated nationally-mandated meteorological
              authorities.
            </p>
          </div>

          <div className="lg:col-span-3 bg-surface-container-high p-space-md border border-outline-variant flex flex-col justify-between space-y-space-xs">
            <div className="font-label-caps text-label-caps text-outline uppercase tracking-wider">
              Causal Guarantee
            </div>
            <div>
              <div className="font-display-xl text-headline-lg font-bold text-primary font-mono leading-none">
                T ≤ T₀
              </div>
              <div className="font-mono-sm text-mono-sm text-secondary font-bold uppercase mt-1">
                Zero Lookahead Leakage
              </div>
            </div>
            <p className="font-body-sm text-[12px] text-on-surface-variant leading-snug">
              Every inference model receives exclusively historical observations antecedent to issue point T₀.
            </p>
          </div>
        </div>

        {/* Section 1: The Five Invariant Layers of Atmospheric Reconstruction */}
        <div className="space-y-space-md pt-space-md border-t border-outline-variant">
          <div>
            <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
              SECTION 01 // TAXONOMY
            </span>
            <h2 className="font-headline-lg text-headline-lg text-primary font-bold tracking-tight">
              The Five Invariant Layers of Atmospheric Reconstruction
            </h2>
            <p className="font-body-md text-body-md text-on-surface-variant max-w-3xl mt-1">
              To eliminate cognitive ambiguity between verified meteorological measurements, physical priors, and
              stochastic predictions, VAYUMARG enforces an unambiguous 5-tier cartographic hierarchy across all views.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-space-sm">
            {/* Layer 01: Observed Past */}
            <div className="bg-primary text-on-primary p-space-md flex flex-col justify-between space-y-space-md border border-primary">
              <div className="space-y-space-xs">
                <span className="font-mono-sm text-[10px] text-primary-fixed-dim uppercase tracking-wider">
                  LAYER 01
                </span>
                <div className="font-headline-md text-base font-bold text-white">Observed Past</div>
                <div className="font-mono-sm text-[10px] text-secondary-fixed">Verified History [t ≤ T₀]</div>
                <p className="font-body-sm text-[12px] text-primary-fixed-dim leading-snug pt-1">
                  Empirical best-track fixes confirmed by post-season synoptic homogenization (RSMC New Delhi best-track
                  re-analysis). Strictly immutable ground coordinates.
                </p>
              </div>
              <div className="font-mono-sm text-[10px] text-primary-fixed border-t border-outline/30 pt-space-xs">
                ENCODING: 2.5px solid <span className="text-white font-bold">#FAF9F4</span>
              </div>
            </div>

            {/* Layer 02: Numerical Projection */}
            <div className="bg-surface-container p-space-md flex flex-col justify-between space-y-space-md border border-outline-variant">
              <div className="space-y-space-xs">
                <span className="font-mono-sm text-[10px] text-secondary uppercase tracking-wider">
                  LAYER 02
                </span>
                <div className="font-headline-md text-base font-bold text-primary">Numerical Projection</div>
                <div className="font-mono-sm text-[10px] text-on-surface-variant">Kinematic Geodesic [B1]</div>
                <p className="font-body-sm text-[12px] text-on-surface-variant leading-snug pt-1">
                  B1 Constant-velocity Geodesic Extrapolation projected onto the WGS 84 ellipsoid. Deterministic baseline
                  governed by physical inertia with zero stochastic drift.
                </p>
              </div>
              <div className="font-mono-sm text-[10px] text-on-surface-variant border-t border-outline-variant pt-space-xs">
                ENCODING: Copper <span className="text-[#C57A49] font-bold">#C57A49</span>
              </div>
            </div>

            {/* Layer 03: Model Prediction */}
            <div className="bg-surface-container p-space-md flex flex-col justify-between space-y-space-md border border-outline-variant">
              <div className="space-y-space-xs">
                <span className="font-mono-sm text-[10px] text-secondary uppercase tracking-wider">
                  LAYER 03
                </span>
                <div className="font-headline-md text-base font-bold text-primary">Model Prediction</div>
                <div className="font-mono-sm text-[10px] text-on-surface-variant">Learned Dispersion [B2, B3]</div>
                <p className="font-body-sm text-[12px] text-on-surface-variant leading-snug pt-1">
                  Recurrent GRU (B2) and Physics-Guided Hybrid Residual (B3) multi-lead predictions. Resolves steering flow
                  recurvature while respecting kinematic boundaries (±35 km).
                </p>
              </div>
              <div className="font-mono-sm text-[10px] text-on-surface-variant border-t border-outline-variant pt-space-xs">
                ENCODING: Violet <span className="text-[#9584AF] font-bold">#9584AF</span> / Teal{' '}
                <span className="text-[#4FB5B0] font-bold">#4FB5B0</span>
              </div>
            </div>

            {/* Layer 04: Visual Interpretation */}
            <div className="bg-surface-container p-space-md flex flex-col justify-between space-y-space-md border border-outline-variant">
              <div className="space-y-space-xs">
                <span className="font-mono-sm text-[10px] text-secondary uppercase tracking-wider">
                  LAYER 04
                </span>
                <div className="font-headline-md text-base font-bold text-primary">Visual Interpretation</div>
                <div className="font-mono-sm text-[10px] text-on-surface-variant">Radiometric Convection [Mod A]</div>
                <p className="font-body-sm text-[12px] text-on-surface-variant leading-snug pt-1">
                  Authentic geostationary satellite radiometry (INSAT-3DR L1B Standard). Deep convective eyewall and CDO
                  structure interpreted by dual-head convolutional network.
                </p>
              </div>
              <div className="font-mono-sm text-[10px] text-on-surface-variant border-t border-outline-variant pt-space-xs">
                ENCODING: Planck Kelvin Scale (185K – 300K)
              </div>
            </div>

            {/* Layer 05: Retrospective Truth */}
            <div className="bg-surface-container p-space-md flex flex-col justify-between space-y-space-md border border-outline-variant">
              <div className="space-y-space-xs">
                <span className="font-mono-sm text-[10px] text-emerald-600 uppercase tracking-wider">
                  LAYER 05
                </span>
                <div className="font-headline-md text-base font-bold text-primary">Retrospective Truth</div>
                <div className="font-mono-sm text-[10px] text-on-surface-variant">Hindsight Evaluation [t &gt; T₀]</div>
                <p className="font-body-sm text-[12px] text-on-surface-variant leading-snug pt-1">
                  Actual downstream cyclone track revealed post-facto strictly for verification and model skill scorecard
                  calculation. Causally blocked during operational simulation.
                </p>
              </div>
              <div className="font-mono-sm text-[10px] text-on-surface-variant border-t border-outline-variant pt-space-xs">
                ENCODING: Emerald Dashed <span className="text-emerald-500 font-bold">#34D399</span>
              </div>
            </div>
          </div>
        </div>

        {/* Section 2: Dual-Module Telemetry & Physics-Guided Neural Formulation */}
        <div className="space-y-space-md pt-space-md border-t border-outline-variant">
          <div>
            <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
              SECTION 02 // MATHEMATICAL FOUNDATIONS
            </span>
            <h2 className="font-headline-lg text-headline-lg text-primary font-bold tracking-tight">
              Dual-Module Telemetry & Physics-Guided Neural Formulation
            </h2>
            <p className="font-body-md text-body-md text-on-surface-variant max-w-3xl mt-1">
              Decoupled architecture separating instantaneous Radiative Convection Sensing (Module A) from Kinematic
              Geodesic Trajectory Dynamics (Module B).
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-space-lg">
            {/* Module A Formulation */}
            <div className="bg-surface-container p-space-lg border border-outline-variant space-y-space-md">
              <div className="flex items-center justify-between border-b border-outline-variant pb-space-xs">
                <span className="font-label-caps text-label-caps text-secondary font-bold uppercase">
                  MODULE A // DIAGNOSTIC SENSING
                </span>
                <span className="font-mono-sm text-mono-sm text-on-surface-variant">CHECKPOINT: satellite_cnn_best.pt</span>
              </div>

              <h3 className="font-headline-md text-headline-md text-primary font-bold">
                Radiative Convection & Nowcasting
              </h3>

              <div className="space-y-space-sm text-xs text-on-surface-variant leading-relaxed">
                <div>
                  <strong className="text-primary block font-mono text-[11px] mb-0.5">
                    1. INPUT TENSORS &amp; RADIOMETRIC NORMALIZATION
                  </strong>
                  Calibrated Planck brightness temperatures from INSAT-3DR/3DS Level 1B Standard telemetry. Normalized on a
                  200 × 200 pixel matrix (800 km × 800 km extent) across four channels:
                  <div className="grid grid-cols-4 gap-1 text-[11px] font-mono mt-1 text-primary">
                    <span className="bg-surface-container-lowest p-1 border border-outline-variant">TIR-1 (10.8 µm)</span>
                    <span className="bg-surface-container-lowest p-1 border border-outline-variant">TIR-2 (12.0 µm)</span>
                    <span className="bg-surface-container-lowest p-1 border border-outline-variant">WV (6.8 µm)</span>
                    <span className="bg-surface-container-lowest p-1 border border-outline-variant">MIR (3.9 µm)</span>
                  </div>
                </div>

                <div className="pt-space-xs">
                  <strong className="text-primary block font-mono text-[11px] mb-0.5">
                    2. DUAL-HEAD RESNET-18 INTENSITY ESTIMATION
                  </strong>
                  Shared spatial feature extraction backbone feeding two specialized prediction heads:
                  <ul className="list-disc pl-4 mt-1 space-y-1">
                    <li>
                      <strong>Continuous Regression Head:</strong> Estimates native 1-minute sustained wind speed (knots)
                      supervised on JTWC best-track re-analysis.
                    </li>
                    <li>
                      <strong>6-Class Categorical Head:</strong> Computes probability distribution over standard cyclonic
                      intensity stages (Depression, Deep Depression, CS, SCS, VSCS, ESCS/SuCS).
                    </li>
                  </ul>
                </div>

                <div className="pt-space-xs">
                  <strong className="text-primary block font-mono text-[11px] mb-0.5">
                    3. EXPERIMENTAL CONVLSTM CLOUD-TOP NOWCASTING
                  </strong>
                  Spatiotemporal sequence learning predicts cloud-top evolution at +3h lead time. Evaluated strictly as an
                  exploratory diagnostic without influencing operational steering vectors.
                </div>
              </div>
            </div>

            {/* Module B Formulation */}
            <div className="bg-surface-container p-space-lg border border-outline-variant space-y-space-md">
              <div className="flex items-center justify-between border-b border-outline-variant pb-space-xs">
                <span className="font-label-caps text-label-caps text-secondary font-bold uppercase">
                  MODULE B // TRAJECTORY DYNAMICS
                </span>
                <span className="font-mono-sm text-mono-sm text-on-surface-variant">CHECKPOINT: track_gru_best.pt</span>
              </div>

              <h3 className="font-headline-md text-headline-md text-primary font-bold">
                Physics-Guided Trajectory Dynamics
              </h3>

              <div className="space-y-space-sm text-xs text-on-surface-variant leading-relaxed">
                <div>
                  <strong className="text-primary block font-mono text-[11px] mb-0.5">
                    1. B1 DETERMINISTIC GEODESIC BASELINE
                  </strong>
                  Instantaneous translation velocity computed from the two antecedent synoptic observations on the WGS 84
                  ellipsoid. Constant forward velocity orthodromic continuation:
                  <div className="bg-surface-container-lowest p-2 font-mono text-[11px] text-primary border border-outline-variant mt-1">
                    x_geo(t + Δt) = GeodesicExtrapolate(x(t), v_mean, bearing)
                  </div>
                </div>

                <div className="pt-space-xs">
                  <strong className="text-primary block font-mono text-[11px] mb-0.5">
                    2. B3 HYBRID RESIDUAL COUPLING &amp; CLIPPING
                  </strong>
                  The hybrid trajectory couples the unyielding geodesic baseline to learned atmospheric steering offsets
                  predicted by the recurrent GRU:
                  <div className="bg-surface-container-lowest p-2 font-mono text-[11px] text-primary border border-outline-variant mt-1">
                    x_hybrid(t + Δt) = x_geo(t + Δt) + Clip(δ_GRU(t), ±35 km)
                  </div>
                  Bounding the neural residual ensures the model cannot predict non-physical jumps through islands or
                  unrealistic reverse loops.
                </div>

                <div className="pt-space-xs">
                  <strong className="text-primary block font-mono text-[11px] mb-0.5">
                    3. CONTINUOUS SLERP SPHERICAL INTERPOLATION
                  </strong>
                  Great-circle Spherical Linear Interpolation (Slerp) generates smooth sub-hourly positions between discrete
                  synoptic fixes, ensuring coastline crossing angles and times are mathematically defensible.
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Section 3: Causal Separation, Averaging Standards & Reproducibility */}
        <div className="space-y-space-md pt-space-md border-t border-outline-variant">
          <div>
            <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
              SECTION 03 // SCIENTIFIC HONESTY &amp; PROTOCOLS
            </span>
            <h2 className="font-headline-lg text-headline-lg text-primary font-bold tracking-tight">
              Causal Separation, Averaging Standards & Reproducibility
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-space-md">
            {/* Card 1: Strict Temporal Separation */}
            <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-xs">
              <div className="flex items-center gap-2 text-secondary font-bold">
                <ShieldCheck className="w-4 h-4 text-secondary" />
                <span className="font-mono-sm text-mono-sm uppercase">Strict Temporal Separation (T ≤ T₀)</span>
              </div>
              <p className="font-body-sm text-body-sm text-on-surface-variant leading-relaxed">
                Zero lookahead bias guarantee. Historical replay steps hide all future fixes. Inferences use only data
                available at or before the simulated forecast issue time T₀.
              </p>
            </div>

            {/* Card 2: Wind Averaging Conventions */}
            <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-xs">
              <div className="flex items-center gap-2 text-secondary font-bold">
                <Scale className="w-4 h-4 text-secondary" />
                <span className="font-mono-sm text-mono-sm uppercase">Multi-Agency Wind Averaging Standards</span>
              </div>
              <p className="font-body-sm text-body-sm text-on-surface-variant leading-relaxed">
                IMD 3-minute sustained wind vs JTWC 1-minute sustained wind vs WMO 10-minute sustained wind are explicitly
                isolated. <strong>Rejection of universal 0.88 / 0.94 multipliers</strong>; raw values are preserved without
                distorting category thresholds.
              </p>
            </div>

            {/* Card 3: Benchmark Dataset & Reproducibility */}
            <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-xs">
              <div className="flex items-center gap-2 text-secondary font-bold">
                <Database className="w-4 h-4 text-secondary" />
                <span className="font-mono-sm text-mono-sm uppercase">Benchmark Dataset &amp; Reproducibility</span>
              </div>
              <p className="font-body-sm text-body-sm text-on-surface-variant leading-relaxed">
                NOAA IBTrACS v04r01 best-track records (62,886 fixes) paired with authenticated ISRO MOSDAC Level 1B
                telemetry. SHA-256 verification ledgers ensure bit-level reproducibility.
              </p>
            </div>
          </div>
        </div>

        {/* Section 4: Empirical Benchmark Verification Summary Table */}
        <div className="space-y-space-md pt-space-md border-t border-outline-variant">
          <div>
            <span className="font-mono-sm text-mono-sm text-secondary font-bold uppercase tracking-widest">
              SECTION 04 // BENCHMARK RESULTS
            </span>
            <h2 className="font-headline-lg text-headline-lg text-primary font-bold tracking-tight">
              Empirical Benchmark Verification Summary (1980–2024 NIO Corpus, Test Cohort: 51 Active Storms, 1,216 Windows)
            </h2>
          </div>

          <div className="overflow-x-auto border border-outline-variant bg-surface-container">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-surface-container-high text-primary font-bold border-b border-outline-variant">
                <tr>
                  <th className="p-3">Model Architecture / Type</th>
                  <th className="p-3">Lead Horizon</th>
                  <th className="p-3">Mean Track Error (km)</th>
                  <th className="p-3">Median Error (km)</th>
                  <th className="p-3">90th Percentile Error (km)</th>
                  <th className="p-3">Skill vs Baseline (B0)</th>
                  <th className="p-3">Operational Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-outline-variant/60 text-on-surface-variant">
                <tr>
                  <td className="p-3 font-bold text-primary">B0: Stationary Persistence</td>
                  <td className="p-3 font-semibold">+6h / +12h / +24h</td>
                  <td className="p-3">97.51 / 193.84 / 388.47 km</td>
                  <td className="p-3">85.2 / 168.0 / 340.2 km</td>
                  <td className="p-3">180.4 / 360.5 / 710.2 km</td>
                  <td className="p-3 font-bold text-outline">0.0% (Ref)</td>
                  <td className="p-3 font-sans text-outline">BASELINE REF</td>
                </tr>
                <tr>
                  <td className="p-3 font-bold text-[#C57A49]">B1: Constant-Velocity Geodesic</td>
                  <td className="p-3 font-semibold">+6h / +12h / +24h</td>
                  <td className="p-3">35.32 / 78.27 / 180.49 km</td>
                  <td className="p-3">38.4 / 78.2 / 152.0 km</td>
                  <td className="p-3">92.0 / 175.4 / 330.1 km</td>
                  <td className="p-3 font-bold text-secondary">+53.5%</td>
                  <td className="p-3 font-sans text-secondary font-semibold">VERIFIED PRIOR</td>
                </tr>
                <tr>
                  <td className="p-3 font-bold text-[#9584AF]">B2: Learned Track GRU</td>
                  <td className="p-3 font-semibold">+6h / +12h / +24h</td>
                  <td className="p-3">42.19 / 89.77 / 239.35 km</td>
                  <td className="p-3">49.1 / 102.5 / 205.8 km</td>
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
                  <td className="p-3 font-bold text-primary">33.31 / 70.62 / 158.06 km</td>
                  <td className="p-3 font-bold text-primary">34.0 / 68.5 / 134.2 km</td>
                  <td className="p-3 font-bold text-primary">82.4 / 155.0 / 295.4 km</td>
                  <td className="p-3 font-bold text-emerald-600">+59.3%</td>
                  <td className="p-3 font-sans font-bold text-secondary">BEST PERFORMING (RESEARCH USE ONLY)</td>
                </tr>
              </tbody>
            </table>
            <p className="text-on-surface-variant text-[11px] leading-relaxed pt-2">
              <span className="font-mono text-[10px] text-amber-600 font-bold uppercase tracking-wider">METRIC RECONCILIATION // CANONICAL N = 1,216 WINDOWS</span><br />
              Figures above are the verified sample-level means across all <strong>N = 1,216 test sequence windows</strong> (51 active unseen storms), identical to the Model Observatory table. An earlier scorecard (+6h B1=46.2, B2=58.7, B3=41.3 km) reflected an intermediate N=142 evaluation subset and is superseded.
            </p>
          </div>
        </div>

        {/* Suggested Citation Block */}
        <div className="bg-surface-container p-space-md border border-outline-variant space-y-space-xs">
          <div className="flex items-center justify-between">
            <span className="font-label-caps text-label-caps text-secondary font-bold uppercase">
              SUGGESTED CITATION // REPRODUCIBILITY
            </span>
            <button
              onClick={handleCopyCitation}
              className="font-mono-sm text-mono-sm text-primary hover:text-secondary font-bold flex items-center gap-1 cursor-pointer"
            >
              <Copy className="w-3 h-3" />
              <span>{copiedCitation ? 'COPIED' : 'COPY CITATION'}</span>
            </button>
          </div>
          <div className="font-mono text-xs text-on-surface-variant bg-surface-container-lowest p-space-sm border border-outline-variant">
            {citationText}
          </div>
        </div>
      </div>

      {/* Colophon & Archival Footer */}
      <footer className="w-full px-margin py-space-sm bg-surface-container border-t border-outline-variant text-[11px] font-mono text-on-surface-variant flex flex-wrap items-center justify-between gap-space-sm mt-space-xl">
        <div>VAYUMARG 3.0 // ATMOSPHERIC ATLAS • STRICT CAUSAL SEPARATION T ≤ T₀ • WGS84 EPSG:4326</div>
        <div className="text-right">
          Joint re-analysis telemetry compiled via IMD, ISRO MOSDAC, JTWC &amp; IBTrACS v04r01
        </div>
      </footer>
    </div>
  );
};
