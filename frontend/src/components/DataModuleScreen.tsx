import React, { useEffect, useMemo, useState } from 'react';
import {
  Database, Satellite, ShieldCheck, AlertTriangle, Layers, GitBranch,
  BookOpen, Filter, ChevronLeft, ChevronRight, CheckCircle2, XCircle,
  Clock, Thermometer, Droplets, Sun, Moon, CloudSun, FileText,
} from 'lucide-react';

/* ---------- types ---------- */

interface Summary {
  populations: {
    raw_observation_records: number;
    raw_on_disk: number;
    qualified_four_channel: number;
    partial_or_rejected: number;
    not_acquired: number;
    independent_cyclones: number;
    storms: string[];
    years_covered: number[];
    satellite_platforms: string[];
    spectral_channels: string[];
    best_track_records: number | null;
    usable_intensity_labels: number | null;
    label_offset_bins: Record<string, number>;
  };
  historical_baseline: { raw: number; qualified: number; partial: number; cyclones: number; note: string };
  integrity: { sha256_total_verified: number | null; sha256_problems: number | null; identifier_mismatches: number; verified_as_of_commit: string | null };
  governance: { model_training_authorized: boolean; production_models_frozen: boolean; status: string };
  tests: Record<string, number>;
}

interface Source {
  key: string; name: string; organisation: string; instrument: string;
  role: string; used_for: string; depends_on: string | null; note: string;
  local_evidence: string; product?: string; channels?: string[]; averaging?: string;
  fields?: string[];
}

interface Observation {
  identifier: string; storm: string; basin: string; source_era: string;
  acquisition_utc: string | null; gId: string | null; satellite: string; product: string;
  imd_wind_kt: number | null; imd_category: string | null; imd_category_code: string | null;
  label_offset_seconds: number | null; label_offset_bin: string | null;
  daylight: string; four_channel_ok: boolean; crop_valid_fraction: number | null;
  a0: boolean | null; a1: boolean | null; a2: boolean | null; a3: boolean | null;
  quality_status: string; reasons: string[]; partition: string; partition_basis: string;
  verified_on_disk: boolean;
}

interface Edges {
  images_per_cyclone: Record<string, number>;
  observations_by_year: Record<string, number>;
  basin_distribution: Record<string, number>;
  imd_category_distribution: Record<string, number>;
  raw_vs_qualified: { raw_on_disk: number; qualified_four_channel: number; partial_or_rejected: number; not_acquired: number };
  daylight_distribution: Record<string, number>;
  label_offset_histogram: Record<string, number>;
  partition_distribution: Record<string, number>;
  populations: { raw_on_disk: number; qualified: number; partial: number; denominator: string };
}

const API = '';

async function getJSON<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${API}${path}`, signal ? { signal } : undefined);
  if (!res.ok) throw new Error(`${path} -> ${res.status}`);
  return res.json() as Promise<T>;
}

/* True when a fetch was aborted, so a stale response never overwrites newer state. */
const isAbort = (e: unknown): boolean =>
  typeof e === 'object' && e !== null && (e as { name?: string }).name === 'AbortError';

/* ---------- small primitives ---------- */

const Card: React.FC<{ title: string; value: string | number; sub?: string; icon?: React.ReactNode; tone?: string }> = ({ title, value, sub, icon, tone }) => (
  <div className="bg-surface-container border border-outline-variant rounded-lg p-5 flex flex-col gap-1.5">
    <div className="flex items-center gap-1.5 text-[12px] font-mono uppercase tracking-wider text-on-surface-variant">
      {icon}{title}
    </div>
    <div className={`font-headline-md text-2xl font-bold ${tone || 'text-primary'}`}>{value}</div>
    {sub && <div className="text-[12px] text-on-surface-variant leading-snug">{sub}</div>}
  </div>
);

const Panel: React.FC<{ title: string; children: React.ReactNode; right?: React.ReactNode }> = ({ title, children, right }) => (
  <section className="bg-surface-container border border-outline-variant rounded-lg overflow-hidden">
    <header className="flex items-center justify-between px-5 py-3 border-b border-outline-variant">
      <h3 className="font-mono text-[12.5px] font-bold uppercase tracking-wider text-secondary">{title}</h3>
      {right}
    </header>
    <div className="p-5">{children}</div>
  </section>
);

const Bar: React.FC<{ label: string; value: number; max: number; hint?: string }> = ({ label, value, max, hint }) => (
  <div className="flex items-center gap-2 text-[12.5px]">
    <span className="w-32 shrink-0 truncate text-on-surface-variant" title={hint || label}>{label}</span>
    <div className="flex-1 h-3.5 bg-surface-container-high rounded overflow-hidden">
      <div className="h-full bg-primary/80 rounded" style={{ width: `${max ? (value / max) * 100 : 0}%` }} />
    </div>
    <span className="w-12 shrink-0 text-right font-mono font-bold text-primary">{value}</span>
  </div>
);

const Badge: React.FC<{ children: React.ReactNode; tone?: string }> = ({ children, tone }) => (
  <span className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[12px] font-mono font-bold ${tone || 'bg-surface-container-high text-on-surface-variant'}`}>
    {children}
  </span>
);

const DAY_ICON: Record<string, React.ReactNode> = {
  day: <Sun className="w-3 h-3" />, night: <Moon className="w-3 h-3" />,
  twilight: <CloudSun className="w-3 h-3" />,
};

const ROLE_TONE: Record<string, string> = {
  candidate_train: 'bg-emerald-100 text-emerald-800',
  candidate_val: 'bg-sky-100 text-sky-800',
  held_out: 'bg-amber-100 text-amber-800',
  development: 'bg-violet-100 text-violet-800',
  proposed_train: 'bg-emerald-50 text-emerald-700 border border-emerald-300',
  proposed_val: 'bg-sky-50 text-sky-700 border border-sky-300',
  unassigned: 'bg-surface-container-high text-on-surface-variant',
};

/* ---------- main screen ---------- */

type SubTab = 'overview' | 'library' | 'models' | 'sources' | 'explorer' | 'gallery' | 'eda' | 'pipeline' | 'splits' | 'qa';

const SUBTABS: { id: SubTab; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'library', label: 'Dataset Library' },
  { id: 'models', label: 'Models & Training' },
  { id: 'sources', label: 'Sources' },
  { id: 'explorer', label: 'Explorer' },
  { id: 'gallery', label: 'Image Gallery' },
  { id: 'eda', label: 'EDA' },
  { id: 'pipeline', label: 'Pipeline' },
  { id: 'splits', label: 'Splits & Readiness' },
  { id: 'qa', label: 'Evaluator Q&A' },
];

export const DataModuleScreen: React.FC = () => {
  const [tab, setTab] = useState<SubTab>('overview');

  // Switching subview resets the module's own scroll container to the top, so a
  // new tab never opens part-way down the previous one.
  const changeTab = (next: SubTab) => {
    setTab(next);
    const scroller = document.querySelector('[data-dm-scroll]');
    if (scroller) scroller.scrollTop = 0;
  };
  const [summary, setSummary] = useState<Summary | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [eda, setEda] = useState<Edges | null>(null);
  const [splits, setSplits] = useState<any>(null);
  const [pipeline, setPipeline] = useState<any>(null);
  const [qa, setQa] = useState<{ q: string; a: string }[]>([]);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [models, setModels] = useState<any[]>([]);
  const [comparison, setComparison] = useState<any>(null);
  const [options, setOptions] = useState<any>(null);
  const [crops, setCrops] = useState<any[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      getJSON<Summary>('/api/datamodule/summary'),
      getJSON<{ sources: Source[] }>('/api/datamodule/sources'),
      getJSON<Edges>('/api/datamodule/eda'),
      getJSON<any>('/api/datamodule/splits'),
      getJSON<any>('/api/datamodule/pipeline'),
      getJSON<{ questions: { q: string; a: string }[] }>('/api/datamodule/qa'),
      getJSON<any>('/api/datamodule/options'),
      getJSON<{ datasets: any[] }>('/api/datamodule/datasets'),
      getJSON<{ models: any[] }>('/api/datamodule/models'),
      getJSON<any>('/api/datamodule/compare'),
      getJSON<any[]>('/api/satellite/crops'),
    ]).then(([s, src, e, sp, pl, q, o, ds, ms, cmp, cr]) => {
      setSummary(s); setSources(src.sources); setEda(e); setSplits(sp); setPipeline(pl);
      setQa(q.questions); setOptions(o); setDatasets(ds.datasets); setModels(ms.models); setComparison(cmp);
      setCrops(Array.isArray(cr) ? cr : []);
    }).catch((err) => setError(String(err.message || err)));
  }, []);

  return (
    <div className="dm-root flex flex-col gap-4 flex-1 min-h-0 min-w-0">
      <div className="dm-col flex items-center gap-2 flex-wrap">
        <Database className="w-4 h-4 text-primary" />
        <h2 className="font-headline-md text-lg font-bold text-primary">DATA MODULE</h2>
        <Badge tone="bg-amber-100 text-amber-800">
          <ShieldCheck className="w-3 h-3" /> {summary?.governance.status || 'MODEL_TRAINING_NOT_AUTHORIZED'}
        </Badge>
        {summary && <Badge tone="bg-surface-container-high text-on-surface-variant">INSAT-3DR · 4 channels</Badge>}
      </div>

      {error && (
        <div className="bg-red-50 border border-red-300 text-red-800 rounded p-3 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4" /> Data module failed to load: {error}
        </div>
      )}

      <div className="dm-col flex gap-1 flex-wrap border-b border-outline-variant pb-2">
        {SUBTABS.map((s) => (
          <button
            key={s.id}
            onClick={() => changeTab(s.id)}
            className={`px-2.5 py-1.5 rounded text-[12.5px] font-mono font-bold uppercase tracking-wide cursor-pointer transition-colors ${
              tab === s.id ? 'bg-primary text-on-primary' : 'text-on-surface-variant hover:bg-surface-container-high'
            }`}
          >
            {s.label}
          </button>
        ))}
      </div>

      {!summary ? (
        <div className="text-xs text-on-surface-variant font-mono py-8 text-center">
          {error ? 'Unavailable offline — see above.' : 'Loading dataset index…'}
        </div>
      ) : (
        <div className="dm-col flex-1 min-h-0 flex flex-col min-w-0">
          <div className="flex-1 min-h-0 overflow-y-auto overflow-x-hidden" data-dm-scroll="">
          <div className="dm-content">
          {tab === 'overview' && <OverviewTab summary={summary} eda={eda} datasets={datasets} models={models} />}
          {tab === 'library' && <LibraryTab datasets={datasets} />}
          {tab === 'models' && <ModelsTab models={models} comparison={comparison} />}
          {tab === 'sources' && <SourcesTab sources={sources} />}
          {tab === 'explorer' && <ExplorerTab options={options} />}
          {tab === 'gallery' && <GalleryTab options={options} crops={crops} />}
          {tab === 'eda' && <EdaTab eda={eda} />}
          {tab === 'pipeline' && <PipelineTab pipeline={pipeline} />}
          {tab === 'splits' && <SplitsTab splits={splits} summary={summary} />}
          {tab === 'qa' && <QaTab qa={qa} />}
          </div>
          </div>
        </div>
      )}
    </div>
  );
};

/* ---------- overview ---------- */

const STORAGE_TONE: Record<string, string> = {
  LOCAL_CORE: 'bg-emerald-100 text-emerald-800',
  EXTERNAL_ARCHIVED: 'bg-sky-100 text-sky-800',
  HF_PRIVATE_ARCHIVED: 'bg-indigo-100 text-indigo-800',
  UNAVAILABLE: 'bg-amber-100 text-amber-800',
};

const OverviewTab: React.FC<{ summary: Summary & { cohorts?: any }; eda: Edges | null; datasets: any[]; models: any[] }> = ({ summary, eda, datasets, models }) => {
  const p = summary.populations;
  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
        <Card title="Raw records" value={p.raw_observation_records} sub={`${p.raw_on_disk} physically on disk · ${p.not_acquired} not acquired`} icon={<Database className="w-3 h-3" />} />
        <Card title="Qualified 4-channel" value={p.qualified_four_channel} sub="scientifically usable observations" icon={<CheckCircle2 className="w-3 h-3" />} tone="text-emerald-700" />
        <Card title="Partial / rejected" value={p.partial_or_rejected} sub="recorded rejection reasons" icon={<XCircle className="w-3 h-3" />} tone="text-amber-700" />
        <Card title="Independent cyclones" value={p.independent_cyclones} sub={p.storms.slice(0, 6).join(', ') + (p.storms.length > 6 ? '…' : '')} icon={<Layers className="w-3 h-3" />} />
        <Card title="Years covered" value={p.years_covered.length ? `${Math.min(...p.years_covered)}–${Math.max(...p.years_covered)}` : '—'} sub={p.years_covered.join(', ')} icon={<Clock className="w-3 h-3" />} />
        <Card title="Satellite" value={p.satellite_platforms.join(', ') || '—'} sub={`channels: ${p.spectral_channels.join(' ')}`} icon={<Satellite className="w-3 h-3" />} />
        <Card title="IMD labels" value={p.usable_intensity_labels ?? '—'} sub={`best-track records: ${p.best_track_records ?? '—'}`} icon={<FileText className="w-3 h-3" />} />
        <Card title="SHA-256 verified" value={summary.integrity.sha256_total_verified ?? '—'} sub={`problems: ${summary.integrity.sha256_problems} · id mismatches: ${summary.integrity.identifier_mismatches}`} icon={<ShieldCheck className="w-3 h-3" />} tone="text-emerald-700" />
      </div>

      <div className="rounded-xl border border-outline-variant bg-surface-container px-3 py-2 text-[12.5px] text-on-surface-variant">
        Figures below are <strong className="text-on-surface">corpus-level for the INSAT research cohort</strong> (2017–2024).
        The cyclone selector above is a linked IBTrACS reference and may show any archived season; it does not
        change the corpus totals.
      </div>

      {datasets.length > 0 && (
        <Panel title="Dataset families — six sources, six distinct sample units">
          <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
            {datasets.map((d) => (
              <div key={d.dataset_id} className="rounded-xl border border-outline-variant bg-surface-container-high p-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="font-bold text-on-surface text-[14px]">{d.name}</div>
                  <div className="flex flex-col items-end gap-1 shrink-0">
                    <span className="px-1.5 py-0.5 rounded text-[12.5px] font-bold text-primary">{d.source_type}</span>
                    {d.storage_status && (
                      <span className={`px-1.5 py-0.5 rounded text-[11px] font-mono font-bold ${STORAGE_TONE[d.storage_status] || STORAGE_TONE.UNAVAILABLE}`}>
                        {d.storage_status}
                      </span>
                    )}
                  </div>
                </div>
                <div className="text-on-surface-variant text-[12.5px] mt-0.5">{d.provider}</div>
                <div className="grid grid-cols-2 gap-x-3 gap-y-1 mt-2 text-[12.5px]">
                  <div className="text-on-surface-variant">{d.dataset_id === 'imd_rsmc_best_track' ? 'Best-track records' : 'Raw records'}</div>
                  <div className="text-on-surface font-mono font-bold text-right">{d.raw_file_count ?? '—'}</div>
                  <div className="text-on-surface-variant">{d.dataset_id === 'imd_rsmc_best_track' ? 'Usable intensity labels' : 'Valid samples'}</div>
                  <div className="text-on-surface font-mono font-bold text-right">{d.valid_sample_count ?? '—'}</div>
                  <div className="text-on-surface-variant">Independent storms</div>
                  <div className="text-on-surface font-mono font-bold text-right">{d.independent_storm_count ?? '—'}</div>
                </div>
                <div className="text-on-surface-variant text-[11.5px] mt-2 border-t border-outline-variant pt-2">
                  Role: {d.training_usage}
                </div>
              </div>
            ))}
          </div>
        </Panel>
      )}

      {(summary as any).cohorts && (
        <Panel title="VAYUMARG 4.0 Separate INSAT Cohorts (never summed across overlapping splits)">
          <div className="grid gap-3 md:grid-cols-3 text-[12.5px]">
            <div className="rounded-lg border border-outline-variant bg-surface-container-high p-3">
              <div className="font-mono font-bold text-primary">D0 INSAT Pilot</div>
              <div className="mt-1 text-on-surface">{(summary as any).cohorts.d0_insat_pilot.raw_on_disk} raw · {(summary as any).cohorts.d0_insat_pilot.qualified_four_channel} qualified · {(summary as any).cohorts.d0_insat_pilot.independent_cyclones} storms</div>
            </div>
            <div className="rounded-lg border border-outline-variant bg-surface-container-high p-3">
              <div className="font-mono font-bold text-primary">M4A Adaptation Cohort</div>
              <div className="mt-1 text-on-surface">{(summary as any).cohorts.m4a_adaptation_cohort.new_labelled_crops} crops · {(summary as any).cohorts.m4a_adaptation_cohort.new_unique_storms} storms (train 27 / val 7 / test 21)</div>
            </div>
            <div className="rounded-lg border border-outline-variant bg-surface-container-high p-3">
              <div className="font-mono font-bold text-primary">M5A / M5B Frozen Test</div>
              <div className="mt-1 text-on-surface">{(summary as any).cohorts.m5a_m5b_frozen_test_cohort.m5a_usable_labelled_crops} usable M5A crops · {(summary as any).cohorts.m5a_m5b_frozen_test_cohort.m5b_frozen_test_storms} storms / {(summary as any).cohorts.m5a_m5b_frozen_test_cohort.m5b_frozen_test_crops} M5B crops ({(summary as any).cohorts.m5a_m5b_frozen_test_cohort.m5b_ge_64kt_crops} &ge;64 kt)</div>
            </div>
          </div>
        </Panel>
      )}

      <Panel title="Acquisition and qualification funnel — planned, acquired and qualified are different things">
        <div className="grid gap-1.5">
          {[
            { label: 'Planned observations', value: p.raw_observation_records, tone: 'bg-outline' },
            { label: 'Acquired on disk', value: p.raw_on_disk, tone: 'bg-secondary' },
            { label: 'Qualified 4-channel', value: p.qualified_four_channel, tone: 'bg-primary' },
            { label: 'Not acquired', value: p.not_acquired, tone: 'bg-red-400' },
          ].map((r) => (
            <div key={r.label} className="grid grid-cols-[150px_minmax(0,1fr)_56px] items-center gap-2">
              <div className="text-[12.5px] text-on-surface truncate" title={r.label}>{r.label}</div>
              <div className="h-3 rounded bg-surface-container-high overflow-hidden">
                <div className={`h-full rounded ${r.tone}`} style={{ width: `${(r.value / p.raw_observation_records) * 100}%` }} />
              </div>
              <div className="text-[13px] font-mono font-bold text-on-surface text-right">{r.value}</div>
            </div>
          ))}
        </div>
        <p className="text-[12px] text-on-surface-variant mt-2">
          A planned sample is not an acquired file, and an acquired file is not necessarily a qualified
          ML sample. Denominator: {eda?.populations?.denominator || 'observations on disk'}.
        </p>
      </Panel>

      <Panel title="Population separation — these are NOT the same thing">
        <div className="grid gap-1.5">
          {[
            { label: 'Observation rows', value: p.raw_observation_records },
            { label: 'Independent cyclones', value: p.independent_cyclones },
            { label: 'Best-track fixes', value: p.best_track_records ?? 0 },
            { label: 'Usable IMD labels', value: p.usable_intensity_labels ?? 0 },
          ].map((r) => (
            <div key={r.label} className="grid grid-cols-[150px_minmax(0,1fr)_56px] items-center gap-2">
              <div className="text-[12.5px] text-on-surface truncate" title={r.label}>{r.label}</div>
              <div className="h-3 rounded bg-surface-container-high overflow-hidden">
                <div className="h-full rounded bg-outline" style={{ width: `${Math.max(2, (r.value / p.raw_observation_records) * 100)}%` }} />
              </div>
              <div className="text-[13px] font-mono font-bold text-on-surface text-right">{r.value}</div>
            </div>
          ))}
        </div>
        <p className="text-[12px] text-on-surface-variant mt-2">
          A granule, an image crop, an IBTrACS track fix, a storm and a temporal training window are
          different sample units and are never summed into one global row total.
        </p>
      </Panel>

      <Panel title="Historical baseline (P1.5D-A-R audit) vs current">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[12.5px] font-mono">
          {[
            ['Raw', summary.historical_baseline.raw, p.raw_on_disk],
            ['Qualified', summary.historical_baseline.qualified, p.qualified_four_channel],
            ['Partial', summary.historical_baseline.partial, p.partial_or_rejected],
            ['Cyclones', summary.historical_baseline.cyclones, p.independent_cyclones],
          ].map(([k, was, now]) => (
            <div key={k as string} className="bg-surface-container-high rounded p-2">
              <div className="text-on-surface-variant uppercase text-[12px]">{k}</div>
              <div className="font-bold text-primary">{now ?? '—'} <span className="text-on-surface-variant font-normal">now</span></div>
              <div className="text-on-surface-variant">{was ?? '—'} <span className="text-[12px]">baseline</span></div>
            </div>
          ))}
        </div>
        <p className="text-[12px] text-on-surface-variant mt-2">{summary.historical_baseline.note}</p>
      </Panel>

      {models.length > 0 && (
        <Panel title="Model lineage at a glance — trained, evaluated and proposed stay distinct">
          <div className="flex flex-wrap gap-2">
            {models.map((m) => (
              <span
                key={m.model_id}
                className={`px-2 py-1 rounded-lg text-[12.5px] font-semibold border ${STATUS_TONE[m.status] || STATUS_TONE.PROPOSED_NOT_TRAINED}`}
              >
                {m.model_id.replace(/_/g, ' ')}
                <span className="font-normal opacity-80"> · {m.status.replace(/_/g, ' ').toLowerCase()}</span>
              </span>
            ))}
          </div>
        </Panel>
      )}

      <Panel title="Integrity & tests">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[12.5px] font-mono">
          <div className="bg-surface-container-high rounded p-2">
            <div className="text-[12px] uppercase text-on-surface-variant">SHA-256 verified</div>
            <div className="font-bold text-emerald-700">{summary.integrity.sha256_total_verified ?? '—'}</div>
          </div>
          <div className="bg-surface-container-high rounded p-2">
            <div className="text-[12px] uppercase text-on-surface-variant">Milestone tests passed</div>
            <div className="font-bold text-primary">{summary.tests?.milestone_passed ?? '—'}</div>
          </div>
          <div className="bg-surface-container-high rounded p-2">
            <div className="text-[12px] uppercase text-on-surface-variant">Wider suite passed</div>
            <div className="font-bold text-primary">{summary.tests?.wider_passed ?? '—'}</div>
          </div>
          <div className="bg-surface-container-high rounded p-2">
            <div className="text-[12px] uppercase text-on-surface-variant">Wider suite failed</div>
            <div className="font-bold text-amber-700">{summary.tests?.wider_failed ?? '—'}</div>
          </div>
        </div>
        <p className="text-[12px] text-on-surface-variant mt-2">
          Wider-suite baseline debt: {summary.tests?.wider_failed ?? '—'} executed failures and {summary.tests?.collection_errors ?? '—'} collection errors — pre-existing, not claimed as fixed.
          {summary.integrity.verified_as_of_commit && ` Integrity audit at commit ${summary.integrity.verified_as_of_commit}.`}
        </p>
      </Panel>
    </div>
  );
};

/* ---------- sources ---------- */

const SourcesTab: React.FC<{ sources: Source[] }> = ({ sources }) => (
  <div className="grid gap-2">
    {sources.map((s) => (
      <div key={s.key} className="bg-surface-container border border-outline-variant rounded-lg p-3">
        <div className="flex items-start justify-between gap-2 flex-wrap">
          <div>
            <div className="font-bold text-primary text-sm">{s.name}</div>
            <div className="text-[12.5px] text-on-surface-variant font-mono">{s.organisation} · {s.instrument}</div>
          </div>
          <div className="flex gap-1 flex-wrap">
            <Badge tone="bg-primary/10 text-primary">{s.role}</Badge>
            <Badge tone={s.used_for === 'training' ? 'bg-emerald-100 text-emerald-800'
              : s.used_for === 'evaluation' ? 'bg-sky-100 text-sky-800'
              : s.used_for === 'labelling' ? 'bg-amber-100 text-amber-800'
              : 'bg-surface-container-high text-on-surface-variant'}>{s.used_for}</Badge>
          </div>
        </div>
        <p className="text-[12.5px] text-on-surface mt-1.5 leading-relaxed">{s.note}</p>
        <div className="text-[12px] font-mono text-on-surface-variant mt-2">
          {s.product && <span className="mr-3">product: {s.product}</span>}
          {s.averaging && <span className="mr-3">averaging: {s.averaging}</span>}
          {s.channels && <span className="mr-3">channels: {s.channels.join(', ')}</span>}
          {s.depends_on && <span className="mr-3">depends on: {s.depends_on}</span>}
        </div>
        <div className="text-[12px] text-on-surface-variant mt-1">evidence: {s.local_evidence}</div>
      </div>
    ))}
  </div>
);

/* ---------- explorer ---------- */

const ExplorerTab: React.FC<{ options: any }> = ({ options }) => {
  const [f, setF] = useState<Record<string, string>>({});
  const [page, setPage] = useState(1);
  const [data, setData] = useState<{ total: number; pages: number; rows: Observation[] } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pageSize = 20;

  const buildQuery = useMemo(() => {
    const p = new URLSearchParams();
    Object.entries(f).forEach(([k, v]) => { if (v) p.set(k, v); });
    p.set('page', String(page));
    p.set('page_size', String(pageSize));
    return p.toString();
  }, [f, page]);

  useEffect(() => { setPage(1); }, [f]);

  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true); setError(null);
    getJSON<any>(`/api/datamodule/observations?${buildQuery}`, ctrl.signal)
      .then((d) => {
        if (ctrl.signal.aborted) return;          // a newer filter already superseded this
        setData({ total: d.total, pages: d.pages, rows: d.rows });
      })
      .catch((e) => {
        if (isAbort(e) || ctrl.signal.aborted) return;
        setError(String(e.message || e));
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setLoading(false);
      });
    return () => ctrl.abort();
  }, [buildQuery]);

  const sel = (key: string, label: string, values: string[]) => (
    <label className="flex flex-col gap-0.5 text-[12px] font-mono uppercase tracking-wide text-on-surface-variant">
      {label}
      <select
        value={f[key] || ''}
        onChange={(e) => setF({ ...f, [key]: e.target.value })}
        className="bg-surface-container-high border border-outline-variant rounded px-2 py-1 text-[12.5px] text-on-surface font-sans normal-case tracking-normal"
      >
        <option value="">All</option>
        {values.map((v) => <option key={v} value={v}>{v}</option>)}
      </select>
    </label>
  );

  return (
    <div className="flex flex-col gap-2">
      <div className="bg-surface-container border border-outline-variant rounded-lg p-2 flex items-end gap-2 flex-wrap">
        <Filter className="w-3.5 h-3.5 text-on-surface-variant mb-1.5" />
        {sel('storm', 'Cyclone', options?.storms || [])}
        {sel('basin', 'Basin', options?.basins || [])}
        {sel('year', 'Year', (options?.years || []).map(String))}
        {sel('category', 'IMD category', options?.category_codes || [])}
        {sel('quality', 'Quality', ['qualified', 'partial'])}
        {sel('daylight', 'Daylight', options?.daylight || [])}
        {sel('partition', 'Partition', options?.partitions || [])}
        {sel('on_disk', 'On disk', ['true', 'false'])}
        <button
          onClick={() => { setF({}); setPage(1); }}
          className="px-2 py-1 rounded text-[12.5px] font-mono font-bold text-on-surface-variant hover:bg-surface-container-high cursor-pointer"
        >
          RESET
        </button>
      </div>

      <div className="text-[12.5px] font-mono text-on-surface-variant">
        {loading ? 'Filtering…' : error ? `Error: ${error}` : `${data?.total ?? 0} matching observations · page ${page}/${data?.pages ?? 1}`}
      </div>

      <div className="overflow-x-auto border border-outline-variant rounded-lg">
        <table className="w-full text-[12.5px]">
          <thead className="bg-surface-container-high text-on-surface-variant font-mono text-[12px] uppercase tracking-wide">
            <tr>
              {['Cyclone', 'Basin', 'Acquired UTC', 'IMD kt', 'Category', 'Label Δt', 'Daylight', 'Quality', 'Partition'].map((h) => (
                <th key={h} className="text-left px-2 py-1.5 whitespace-nowrap">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(data?.rows || []).map((r) => (
              <tr key={r.identifier} className="border-t border-outline-variant hover:bg-surface-container-high/60 align-top">
                <td className="px-2 py-1.5 font-bold text-primary whitespace-nowrap">
                  {r.storm}
                  {!r.verified_on_disk && <Badge tone="bg-red-100 text-red-700 ml-1">not acquired</Badge>}
                </td>
                <td className="px-2 py-1.5 font-mono">{r.basin}</td>
                <td className="px-2 py-1.5 font-mono whitespace-nowrap">{(r.acquisition_utc || '').replace('T', ' ').replace('Z', '')}</td>
                <td className="px-2 py-1.5 font-mono">{r.imd_wind_kt ?? '—'}</td>
                <td className="px-2 py-1.5">{r.imd_category ?? '—'}</td>
                <td className="px-2 py-1.5 font-mono">{r.label_offset_bin ?? '—'}</td>
                <td className="px-2 py-1.5 whitespace-nowrap">
                  <span className="inline-flex items-center gap-1">{DAY_ICON[r.daylight] || null}{r.daylight}</span>
                </td>
                <td className="px-2 py-1.5 whitespace-nowrap">
                  {!r.verified_on_disk
                    ? <span className="inline-flex items-center gap-1 text-on-surface-variant"><XCircle className="w-3 h-3" />not acquired</span>
                    : r.four_channel_ok
                    ? <span className="inline-flex items-center gap-1 text-emerald-700"><CheckCircle2 className="w-3 h-3" />qualified</span>
                    : <span className="inline-flex items-center gap-1 text-amber-700"><XCircle className="w-3 h-3" />partial</span>}
                </td>
                <td className="px-2 py-1.5 whitespace-nowrap">
                  <span className={`px-1.5 py-0.5 rounded text-[12px] font-mono font-bold ${ROLE_TONE[r.partition] || ROLE_TONE.unassigned}`}>
                    {r.partition}
                  </span>
                </td>
              </tr>
            ))}
            {data && data.rows.length === 0 && (
              <tr><td colSpan={9} className="px-3 py-6 text-center text-on-surface-variant font-mono">
                No observations match this filter combination. No rows are synthesised.
              </td></tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center gap-2">
        <button
          disabled={page <= 1}
          onClick={() => setPage(page - 1)}
          className="px-2 py-1 rounded border border-outline-variant text-[12.5px] font-mono font-bold disabled:opacity-40 cursor-pointer hover:bg-surface-container-high"
        >
          <ChevronLeft className="w-3.5 h-3.5" />
        </button>
        <span className="text-[12.5px] font-mono text-on-surface-variant">page {page} / {data?.pages ?? 1}</span>
        <button
          disabled={page >= (data?.pages || 1)}
          onClick={() => setPage(page + 1)}
          className="px-2 py-1 rounded border border-outline-variant text-[12.5px] font-mono font-bold disabled:opacity-40 cursor-pointer hover:bg-surface-container-high"
        >
          <ChevronRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  );
};

/* ---------- gallery ---------- */

const GALLERY_STORMS = ['AMPHAN', 'BIPARJOY', 'REMAL', 'DANA', 'FANI'];
const CHANNELS = [
  { key: 'TIR-1', label: 'TIR-1 · 10.8 µm · 4 km', icon: <Thermometer className="w-3 h-3" /> },
  { key: 'TIR-2', label: 'TIR-2 · 12.0 µm · 4 km', icon: <Thermometer className="w-3 h-3" /> },
  { key: 'WV', label: 'Water Vapour · 6.9 µm · native 8 km', icon: <Droplets className="w-3 h-3" /> },
  { key: 'MIR', label: 'MIR · 3.8 µm · daytime solar caveat', icon: <Sun className="w-3 h-3" /> },
];

/* Crop filenames encode the real acquisition time: STORM_YYYYMMDD_HHMM_MULTICHANNEL.h5 */
const cropAcquisitionUtc = (filename?: string): string | null => {
  const m = /(\d{8})_(\d{4})/.exec(filename || '');
  if (!m) return null;
  const [, d, t] = m;
  return `${d.slice(0, 4)}-${d.slice(4, 6)}-${d.slice(6, 8)}T${t.slice(0, 2)}:${t.slice(2, 4)}Z`;
};

const GalleryTab: React.FC<{ options: any; crops: any[] }> = ({ options, crops }) => {
  const [storm, setStorm] = useState('AMPHAN');
  const [channel, setChannel] = useState('TIR-1');
  const [compare, setCompare] = useState(false);
  // Preview availability comes from the crop registry, never from the observation registry:
  // a research storm may have observations without a generated preview.
  const cropStorms = crops.map((c) => c.storm_name).filter(Boolean);
  const storms = cropStorms.length ? cropStorms : GALLERY_STORMS;
  const crop = crops.find((c) => c.storm_name === storm) || null;
  const shown = compare ? CHANNELS.map((c) => c.key) : [channel];
  const obs = options?.observations?.find?.((o: any) => o.storm === storm) || null;

  return (
    <div
      className="grid gap-4"
      style={{
        gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
      }}
      data-three-panel=""
    >
      {/* LEFT: observation selector */}
      <div className="flex flex-col gap-2">
        <div className="dm-label uppercase">Observations</div>
        <div className="rounded-xl border border-outline-variant bg-surface-container p-2.5 flex flex-col gap-1.5">
          {storms.map((s) => (
            <button
              key={s}
              onClick={() => setStorm(s)}
              className={`text-left px-2.5 py-2 rounded-lg text-[13px] font-semibold cursor-pointer border transition-colors ${
                storm === s
                  ? 'bg-primary text-on-primary border-primary'
                  : 'border-outline-variant text-on-surface hover:bg-surface-container-high'
              }`}
            >
              {s}
            </button>
          ))}
        </div>
        <div className="rounded-xl border border-outline-variant bg-surface-container p-2.5">
          <div className="dm-label uppercase mb-1.5">Channels</div>
          <div className="grid grid-cols-2 gap-1.5">
            {CHANNELS.map((c) => (
              <button
                key={c.key}
                onClick={() => { setChannel(c.key); setCompare(false); }}
                className={`px-2 py-1.5 rounded-lg text-[12.5px] font-semibold cursor-pointer border transition-colors ${
                  !compare && channel === c.key
                    ? 'bg-primary text-on-primary border-primary'
                    : 'border-outline-variant text-on-surface-variant hover:bg-surface-container-high'
                }`}
              >
                {c.key}
              </button>
            ))}
          </div>
          <button
            onClick={() => setCompare(!compare)}
            className={`mt-2 w-full px-2 py-1.5 rounded-lg text-[12.5px] font-semibold cursor-pointer border ${
              compare ? 'bg-primary text-on-primary border-primary' : 'border-outline-variant text-on-surface hover:bg-surface-container-high'
            }`}
          >
            {compare ? 'SINGLE CHANNEL' : 'COMPARE 2×2'}
          </button>
        </div>
      </div>

      {/* CENTER: image viewport */}
      <div className="flex flex-col gap-3 min-w-0">
        <div className="rounded-xl border border-outline-variant bg-surface-container p-3">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <div className="font-bold text-on-surface text-[15px]">{storm} — calibrated brightness temperature</div>
            <div className="dm-mono text-on-surface-variant">kelvin</div>
          </div>
          <div className={`grid gap-3 mt-2 ${compare ? 'grid-cols-2' : 'grid-cols-1'}`}>
            {shown.map((ch) => {
              const c = CHANNELS.find((x) => x.key === ch)!;
              return (
                <figure key={ch} className="min-w-0">
                  <figcaption className="flex items-center justify-between text-[12.5px] mb-1">
                    <span className="font-semibold text-on-surface inline-flex items-center gap-1.5">{c.icon}{c.label}</span>
                    <span className="dm-mono text-on-surface-variant">K</span>
                  </figcaption>
                  <img
                    src={`/api/satellite/crop/${storm}/image?channel=${ch}`}
                    alt={`${storm} ${ch} calibrated brightness temperature`}
                    className="w-full rounded-lg bg-surface-container-high"
                    style={{ aspectRatio: '1 / 1', objectFit: 'contain' }}
                    onError={(e) => {
                      // Never leave a broken-image icon: state it honestly.
                      const el = e.currentTarget;
                      if (el.dataset.fallback) return;
                      el.dataset.fallback = '1';
                      el.style.visibility = 'hidden';
                      const box = el.parentElement;
                      if (box && !box.querySelector('[data-preview-missing]')) {
                        const note = document.createElement('div');
                        note.setAttribute('data-preview-missing', '1');
                        note.className =
                          'absolute inset-0 flex items-center justify-center text-[12.5px] text-on-surface-variant text-center px-3';
                        note.textContent = `Preview unavailable for ${storm} ${ch}. No generated crop exists for this observation; no other cyclone's image is substituted.`;
                        box.classList.add('relative');
                        box.appendChild(note);
                      }
                    }}
                  />
                </figure>
              );
            })}
          </div>
          <div className="mt-3 pt-2 border-t border-outline-variant text-[12px] text-on-surface-variant leading-relaxed">
            <strong className="text-on-surface">Scale:</strong> display-stretched for viewing; the underlying crop
            retains physical Kelvin values. IR channels are on a 4 km grid over an 800 km extent; water vapour is
            natively 8 km and is resampled to the common grid. Daylight MIR carries a solar-contamination caveat.
            No synthetic imagery is shown.
          </div>
        </div>
      </div>

      {/* RIGHT: scientific metadata inspector */}
      <div className="flex flex-col gap-2">
        <div className="dm-label uppercase">Observation inspector</div>
        <div className="rounded-xl border border-outline-variant bg-surface-container p-3 flex flex-col gap-2">
          <div>
            <div className="text-[15px] font-bold text-on-surface">{storm}</div>
            <div className="dm-mono text-on-surface-variant break-all">{crop?.crop_filename || '—'}</div>
            <div className="dm-mono text-on-surface mt-0.5">acquired {cropAcquisitionUtc(crop?.crop_filename) || '—'}</div>
          </div>
          <div className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-[12.5px] border-t border-outline-variant pt-2">
            <div className="text-on-surface-variant">IMD wind (joined)</div>
            <div className="text-on-surface font-mono font-bold text-right">{obs?.imd_wind_kt != null ? `${obs.imd_wind_kt} kt` : 'no joined IMD label'}</div>
            <div className="text-on-surface-variant">IMD category</div>
            <div className="text-on-surface text-right">{obs?.imd_category || '—'}</div>
            <div className="text-on-surface-variant">Label offset</div>
            <div className="text-on-surface font-mono text-right">{obs?.label_offset_bin || '—'}</div>
            <div className="text-on-surface-variant">Daylight</div>
            <div className="text-on-surface text-right">{obs?.daylight || '—'}</div>
            <div className="text-on-surface-variant">Grid</div>
            <div className="text-on-surface font-mono text-right">{crop ? `${crop.grid_shape.join('×')} · ${crop.grid_resolution_km} km` : '—'}</div>
            <div className="text-on-surface-variant">Extent</div>
            <div className="text-on-surface font-mono text-right">{crop ? `${crop.physical_extent_km} km` : '—'}</div>
            <div className="text-on-surface-variant">Sensor</div>
            <div className="text-on-surface text-right">{crop?.sensor || '—'}</div>
            <div className="text-on-surface-variant">Channels</div>
            <div className="text-on-surface text-right">{crop?.supported_channels?.join(', ') || '—'}</div>
            <div className="text-on-surface-variant">Crop size</div>
            <div className="text-on-surface font-mono text-right">{crop ? `${(crop.file_size_bytes / 1024).toFixed(0)} KB` : '—'}</div>
          </div>
          <div className="border-t border-outline-variant pt-2 text-[12px] text-on-surface-variant leading-relaxed">
            Provenance: <strong className="text-on-surface">{crop?.provenance || '—'}</strong>.
            Preview availability is real and per-record; a valid observation without a generated
            preview is never substituted with another record's image.
          </div>
        </div>
      </div>
    </div>
  );
};

/* ---------- eda ---------- */

const EdaTab: React.FC<{ eda: Edges | null }> = ({ eda }) => {
  if (!eda) return <div className="text-xs font-mono text-on-surface-variant">Loading…</div>;
  const maxOf = (o: Record<string, number>) => Math.max(1, ...Object.values(o));
  return (
    <div className="grid gap-3">
      <Panel title="Qualified vs raw — denominator stated">
        <div className="grid gap-1.5">
          <Bar label="Raw on disk" value={eda.raw_vs_qualified.raw_on_disk} max={eda.raw_vs_qualified.raw_on_disk} />
          <Bar label="Qualified 4-channel" value={eda.raw_vs_qualified.qualified_four_channel} max={eda.raw_vs_qualified.raw_on_disk} />
          <Bar label="Partial / rejected" value={eda.raw_vs_qualified.partial_or_rejected} max={eda.raw_vs_qualified.raw_on_disk} />
          <Bar label="Not acquired" value={eda.raw_vs_qualified.not_acquired} max={eda.raw_vs_qualified.raw_on_disk} />
        </div>
        <p className="text-[12px] text-on-surface-variant mt-2">{eda.populations.denominator}</p>
      </Panel>

      <div className="grid md:grid-cols-2 gap-3">
        <Panel title="Observations per cyclone"><div className="grid gap-1.5"><BarList data={eda.images_per_cyclone} max={maxOf(eda.images_per_cyclone)} /></div></Panel>
        <Panel title="Observations by acquisition year"><VBarChart data={eda.observations_by_year} unit="observations" denominator="observations on disk" /></Panel>
        <Panel title="Basin (AS = Arabian Sea, BOB = Bay of Bengal)"><div className="grid gap-1.5"><BarList data={eda.basin_distribution} max={maxOf(eda.basin_distribution)} /></div></Panel>
        <Panel title="IMD/RSMC intensity category — qualified observations"><VBarChart data={eda.imd_category_distribution} unit="observations" denominator="observations on disk with a usable IMD label" /></Panel>
        <Panel title="Daylight class"><div className="grid gap-1.5"><BarList data={eda.daylight_distribution} max={maxOf(eda.daylight_distribution)} /></div></Panel>
        <Panel title="Label-time offset bin"><div className="grid gap-1.5"><BarList data={eda.label_offset_histogram} max={maxOf(eda.label_offset_histogram)} /></div></Panel>
        <Panel title="Research partition"><div className="grid gap-1.5"><BarList data={eda.partition_distribution} max={maxOf(eda.partition_distribution)} /></div></Panel>
      </div>
    </div>
  );
};

/* Vertical bar chart with axis labels and a stated unit/denominator. */
const VBarChart: React.FC<{
  data: Record<string, number>;
  unit: string;
  denominator: string;
  color?: string;
  max?: number;
}> = ({ data, unit, denominator, color, max }) => {
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  const top = max || Math.max(1, ...entries.map(([, v]) => v));
  return (
    <div>
      <div className="flex items-center gap-2 mb-1">
        <span className="text-[12.5px] font-mono text-on-surface-variant">peak {top.toLocaleString()} {unit}</span>
        <span className="text-[12.5px] text-on-surface-variant">·</span>
        <span className="text-[12.5px] font-mono text-on-surface-variant">0</span>
      </div>
      <div className="flex items-end gap-1.5">
        {entries.slice(0, 10).map(([k, v]) => (
          <div key={k} className="flex-1 min-w-0 flex flex-col items-center">
            <div className="text-[12.5px] font-mono font-bold text-on-surface mb-1 whitespace-nowrap">{v.toLocaleString()}</div>
            <div className="w-full h-32 flex items-end">
              <div
                className="w-full rounded-t"
                style={{ height: `${top ? (v / top) * 100 : 0}%`, background: color || '#087F8C', minHeight: v ? 3 : 0 }}
              />
            </div>
            <div className="text-[10.5px] text-on-surface-variant mt-1 w-full text-center leading-tight break-words" title={k}>{k}</div>
          </div>
        ))}
      </div>
      <div className="text-[11.5px] text-on-surface-variant mt-2 border-t border-outline-variant pt-2">
        Unit: <strong className="text-on-surface">{unit}</strong> · Denominator: {denominator}
      </div>
    </div>
  );
};

const BarList: React.FC<{ data: Record<string, number>; max: number }> = ({ data, max }) => (
  <>
    {Object.entries(data).sort((a, b) => b[1] - a[1]).map(([k, v]) => (
      <Bar key={k} label={k} value={v} max={max} />
    ))}
  </>
);

/* ---------- pipeline ---------- */

const PipelineTab: React.FC<{ pipeline: any }> = ({ pipeline }) => {
  if (!pipeline) return <div className="text-xs font-mono text-on-surface-variant">Loading…</div>;
  return (
    <div className="grid gap-3">
      <Panel title="Satellite observation pipeline — MOSDAC imagery to intensity research input">
        <div className="flex flex-col gap-1.5">
          {pipeline.satellite_stages.map((s: string, i: number) => (
            <div key={s} className="flex items-center gap-3">
              <span className="w-6 h-6 shrink-0 rounded-full bg-primary text-on-primary text-[12px] font-bold flex items-center justify-center">{i + 1}</span>
              <div className="flex-1 px-3 py-2 rounded-lg bg-surface-container-high border border-outline-variant text-on-surface text-[13.5px]">{s}</div>
            </div>
          ))}
        </div>
        <p className="text-[12px] text-on-surface-variant mt-2 font-mono">
          Module B uses a separate best-track / trajectory pipeline: {pipeline.module_b_pipeline}
        </p>
      </Panel>

      <Panel title="INSAT processing facts">
        <div className="grid md:grid-cols-2 gap-2 text-[12.5px]">
          <div className="bg-surface-container-high rounded p-2">
            <div className="font-mono text-[12px] uppercase text-on-surface-variant">Calibration</div>
            <div className="text-on-surface">{pipeline.insat_details.calibration}</div>
            <div className="text-on-surface-variant text-[12px] mt-1">Source DN width: {pipeline.insat_details.source_dn_bits}-bit</div>
          </div>
          <div className="bg-surface-container-high rounded p-2">
            <div className="font-mono text-[12px] uppercase text-on-surface-variant">Crop geometry</div>
            <div className="text-on-surface">{pipeline.insat_details.crop_extent_km} km storm-centred window</div>
            <div className="text-on-surface-variant text-[12px] mt-1">Label matching: {pipeline.insat_details.label_temporal_matching}</div>
          </div>
          <div className="bg-surface-container-high rounded p-2">
            <div className="font-mono text-[12px] uppercase text-on-surface-variant">Rejection criteria</div>
            <div className="text-on-surface font-mono">{pipeline.insat_details.rejection_criteria.join(' · ')}</div>
          </div>
          <div className="bg-surface-container-high rounded p-2">
            <div className="font-mono text-[12px] uppercase text-on-surface-variant">Provenance</div>
            <div className="text-on-surface">{pipeline.insat_details.source_hash_linkage}</div>
          </div>
        </div>
        <p className="text-[12px] text-amber-700 mt-2 flex items-start gap-1">
          <AlertTriangle className="w-3 h-3 mt-0.5 shrink-0" /> {pipeline.insat_details.caveat}
        </p>
      </Panel>

      <Panel title="A0–A3 research input configurations">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {Object.entries(pipeline.input_configurations).filter(([k]) => k.startsWith('A')).map(([k, v]) => (
            <div key={k} className="bg-surface-container-high rounded p-2">
              <div className="font-mono font-bold text-primary">{k}</div>
              <div className="text-[12.5px] text-on-surface-variant">{(v as string[]).join(' + ')}</div>
            </div>
          ))}
        </div>
        <p className="text-[12px] text-on-surface-variant mt-2">{pipeline.input_configurations.status}</p>
      </Panel>
    </div>
  );
};

/* ---------- splits ---------- */

const SplitsTab: React.FC<{ splits: any; summary: Summary }> = ({ splits, summary }) => {
  if (!splits) return <div className="text-xs font-mono text-on-surface-variant">Loading…</div>;
  const h = splits.historical;
  const Row: React.FC<{ label: string; data: any; proposed?: boolean }> = ({ label, data, proposed }) => (
    <div className="bg-surface-container-high rounded p-2">
      <div className="flex items-center gap-2">
        <span className="font-mono text-[12.5px] font-bold text-primary">{label}</span>
        {proposed && <Badge tone="bg-amber-100 text-amber-800">proposed</Badge>}
      </div>
      <div className="text-[12.5px] text-on-surface mt-1">
        {Array.isArray(data.storms) ? data.storms.join(', ') : '—'}
      </div>
      {typeof data.valid_four_channel === 'number' && (
        <div className="text-[12px] text-on-surface-variant mt-1 font-mono">
          {data.valid_four_channel} qualified / {data.observations} observations
        </div>
      )}
    </div>
  );

  return (
    <div className="grid gap-3">
      <div className="bg-amber-50 border border-amber-300 rounded p-3 flex items-start gap-2">
        <ShieldCheck className="w-4 h-4 text-amber-700 mt-0.5 shrink-0" />
        <div className="text-[12.5px] text-amber-900">
          <div className="font-mono font-bold">{summary.governance.status}</div>
          <div>Production models are frozen. The newly acquired high-intensity cohort has not been trained.</div>
        </div>
      </div>

      <Panel title="Historical research roles (P1.5D-A-R audit)">
        <div className="grid md:grid-cols-3 gap-2">
          <Row label="Candidate train" data={h.candidate_train} />
          <Row label="Candidate validation" data={h.candidate_val} />
          <Row label="Held-out evaluation" data={h.held_out} />
        </div>
        <div className="text-[12px] text-on-surface-variant mt-2 font-mono">
          Development-only: {h.development_only.storms.join(', ')}
        </div>
      </Panel>

      <Panel title="Proposed P1.5E-1 preregistration — NOT executed">
        <div className="grid md:grid-cols-3 gap-2">
          <Row label="Candidate train" data={{ storms: splits.proposed_p15e_1.candidate_train }} proposed />
          <Row label="Candidate validation" data={{ storms: splits.proposed_p15e_1.candidate_val }} proposed />
          <Row label="Held-out (unchanged)" data={{ storms: splits.proposed_p15e_1.held_out }} proposed />
        </div>
        <div className="text-[12px] text-on-surface-variant mt-2 font-mono">
          status: {splits.proposed_p15e_1.status} · {splits.proposed_p15e_1.note}
        </div>
      </Panel>

      <Panel title="Why the split design matters">
        <ul className="flex flex-col gap-1.5 text-[12.5px] text-on-surface">
          {splits.rationale.map((r: string) => (
            <li key={r} className="flex items-start gap-2">
              <GitBranch className="w-3.5 h-3.5 text-primary mt-0.5 shrink-0" />{r}
            </li>
          ))}
          <li className="flex items-start gap-2">
            <AlertTriangle className="w-3.5 h-3.5 text-amber-600 mt-0.5 shrink-0" />
            Shared full-sector source granules across folds: {splits.shared_source_scenes} found by the audit.
          </li>
        </ul>
      </Panel>
    </div>
  );
};

/* ---------- Q&A ---------- */

const buildTopics = (qa: { q: string; a: string }[]): [string, number[]][] => {
  // Topics are derived from the existing question list; no answer text is altered.
  const rules: [string, RegExp][] = [
    ['Datasets & samples', /dataset|sample|NASA|TCIR|INSAT|IBTrACS|unit/i],
    ['Labels & intensity', /label|intensity|averaging|wind|calibrat|MIR|WV|HDF5/i],
    ['Leakage & splits', /leakage|split|train|validation|held|storm-disjoint/i],
    ['Models & training', /model|trained|GRU|CNN|checkpoint|training/i],
    ['Limitations & operations', /limitation|warning|operational|reproducib/i],
  ];
  return rules
    .map(([name, re]): [string, number[]] => [
      name,
      qa.map((item, i) => (re.test(item.q) ? i : -1)).filter((i) => i >= 0),
    ])
    .filter(([, idx]) => idx.length);
};

const QaTab: React.FC<{ qa: { q: string; a: string }[] }> = ({ qa }) => {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState<number | null>(null);
  const needle = query.trim().toLowerCase();

  const topics = buildTopics(qa).map(([name, idx]) => ({
    name,
    items: idx
      .map((i) => ({ ...qa[i], i }))
      .filter((it) => !needle || it.q.toLowerCase().includes(needle) || it.a.toLowerCase().includes(needle)),
  })).filter((t) => t.items.length);

  return (
    <Panel
      title="Questions an ML Evaluator May Ask"
      right={
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search questions…"
          className="bg-surface-container-high border border-outline-variant rounded-lg px-2.5 py-1.5 text-[13px] text-on-surface focus:border-[#087F8C] focus:outline-none w-48"
        />
      }
    >
      <div className="flex flex-col gap-4">
        {topics.map((t) => (
          <div key={t.name}>
            <div className="dm-label uppercase mb-1.5">{t.name} · {t.items.length}</div>
            <div className="flex flex-col gap-1.5">
              {t.items.map((item) => (
                <div key={item.i} className="rounded-lg border border-outline-variant bg-surface-container-high overflow-hidden">
                  <button
                    onClick={() => setOpen(open === item.i ? null : item.i)}
                    className="w-full text-left px-3 py-2.5 flex items-start gap-2 cursor-pointer"
                  >
                    <BookOpen className="w-4 h-4 mt-0.5 shrink-0 text-primary" />
                    <span className="text-on-surface text-[13.5px] font-semibold">{item.q}</span>
                  </button>
                  {open === item.i && (
                    <p className="px-3 pb-3 pl-9 text-on-surface text-[13.5px] leading-relaxed">{item.a}</p>
                  )}
                </div>
              ))}
            </div>
          </div>
        ))}
        {topics.length === 0 && (
          <p className="text-on-surface-variant text-[13px]">No questions match “{query}”.</p>
        )}
      </div>
    </Panel>
  );
};

/* ---------- dataset library ---------- */

const DATASET_LABELS: Record<string, string> = {
  nasa_tropical_cyclone: 'NASA',
  tcir: 'TCIR',
  ibtracs: 'IBTrACS',
  insat3dr_l1c: 'INSAT-3DR',
  imd_rsmc: 'IMD/RSMC',
  module_b_windows: 'Track Windows',
};

const KV: React.FC<{ k: string; v: any }> = ({ k, v }) => {
  if (v === null || v === undefined || v === '') return null;
  const text = Array.isArray(v) ? v.join(', ') : typeof v === 'object' ? JSON.stringify(v) : String(v);
  return (
    <div className="flex gap-2 text-[12.5px] border-b border-outline-variant/60 py-1">
      <span className="w-44 shrink-0 font-mono text-[12px] uppercase tracking-wide text-on-surface-variant">{k}</span>
      <span className="text-on-surface break-words">{text}</span>
    </div>
  );
};

const MiniBars: React.FC<{ data: Record<string, number>; max?: number }> = ({ data, max }) => {
  const m = max || Math.max(1, ...Object.values(data));
  return (
    <div className="grid gap-1">
      {Object.entries(data).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, v]) => (
        <Bar key={k} label={k} value={v} max={m} />
      ))}
      {Object.keys(data).length > 12 && (
        <div className="text-[12px] text-on-surface-variant font-mono">+ {Object.keys(data).length - 12} more</div>
      )}
    </div>
  );
};

const LibraryTab: React.FC<{ datasets: any[] }> = ({ datasets }) => {
  const [active, setActive] = useState('nasa_tropical_cyclone');
  const [detail, setDetail] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const ctrl = new AbortController();
    setLoading(true);
    getJSON<any>(`/api/datamodule/datasets/${active}`, ctrl.signal)
      .then((d) => { if (!ctrl.signal.aborted) setDetail(d); })
      .catch((e) => { if (!isAbort(e) && !ctrl.signal.aborted) setDetail(null); })
      .finally(() => { if (!ctrl.signal.aborted) setLoading(false); });
    return () => ctrl.abort();
  }, [active]);

  const ds: any = detail?.dataset || datasets.find((d) => d.dataset_id === active);
  const eda: any = detail?.eda;

  return (
    <div className="flex flex-col gap-2">
      <div className="flex gap-1 flex-wrap">
        {datasets.map((d) => (
          <button
            key={d.dataset_id}
            onClick={() => setActive(d.dataset_id)}
            className={`px-2.5 py-1.5 rounded text-[12.5px] font-mono font-bold cursor-pointer border ${
              active === d.dataset_id
                ? 'bg-primary text-on-primary border-primary'
                : 'border-outline-variant text-on-surface-variant hover:bg-surface-container-high'
            }`}
          >
            {DATASET_LABELS[d.dataset_id] || d.dataset_id}
          </button>
        ))}
      </div>

      {!ds ? (
        <div className="text-xs font-mono text-on-surface-variant py-6 text-center">
          {loading ? 'Loading dataset…' : 'Dataset unavailable.'}
        </div>
      ) : (
        <>
          <div className="bg-surface-container border border-outline-variant rounded-lg p-3">
            <div className="flex items-start justify-between gap-2 flex-wrap">
              <div>
                <h3 className="font-headline-md text-base font-bold text-primary">{ds.name}</h3>
                <div className="text-[12.5px] text-on-surface-variant font-mono">{ds.provider}</div>
              </div>
              <div className="flex gap-1.5 flex-wrap">
                {ds.storage_status && (
                  <Badge tone={STORAGE_TONE[ds.storage_status] || STORAGE_TONE.UNAVAILABLE}>{ds.storage_status}</Badge>
                )}
                <Badge tone="bg-primary/10 text-primary">{ds.source_type}</Badge>
              </div>
            </div>
            {ds.citation && <p className="text-[12px] text-on-surface-variant mt-2 italic">{ds.citation}</p>}
            <div className="mt-2">
              <KV k="Storage status" v={ds.storage_status} />
              <KV k="Storage detail" v={ds.storage_detail || ds.storage_note} />
              <KV k="Sample unit" v={ds.sample_unit} />
              <KV k="Raw files / records" v={ds.raw_file_count} />
              <KV k="Valid samples" v={ds.valid_sample_count} />
              <KV k="Independent storms" v={ds.independent_storm_count} />
              <KV k="Features" v={ds.feature_schema} />
              <KV k="Labels" v={ds.label_schema} />
              <KV k="Missing data" v={ds.missing_data_summary} />
              <KV k="Training usage" v={ds.training_usage} />
              <KV k="Evaluation usage" v={ds.evaluation_usage} />
              <KV k="Models" v={ds.model_dependencies} />
              <KV k="Preprocessing" v={ds.preprocessing_pipeline} />
              <KV k="Quality" v={ds.quality_status} />
              <KV k="Limitations" v={ds.limitations} />
              <KV k="Evidence" v={ds.source_evidence} />
            </div>
          </div>

          {ds.splits && (
            <Panel title="Verified splits">
              <div className="grid grid-cols-3 gap-2">
                {Object.entries(ds.splits).map(([k, v]: [string, any]) => (
                  <div key={k} className="bg-surface-container-high rounded p-2">
                    <div className="font-mono text-[12px] uppercase text-on-surface-variant">{k}</div>
                    <div className="text-[12.5px] text-on-surface mt-0.5">
                      {v.storms} storms · {v.frames} frames
                    </div>
                  </div>
                ))}
              </div>
            </Panel>
          )}

          <Panel title={`Source-specific EDA — ${DATASET_LABELS[ds.dataset_id] || ds.dataset_id}`}>
            {!eda ? (
              <p className="text-[12.5px] text-on-surface-variant">
                Chart data for this source is not materialised. Metadata above is verified; no figures are invented.
              </p>
            ) : (
              <div className="grid gap-3">
                {eda.population && <p className="text-[12.5px] text-on-surface">{eda.population}. <span className="text-on-surface-variant">Denominator: {eda.denominator}.</span></p>}
                {eda.dimension_distribution && (
                  <div><div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">Image dimensions</div><MiniBars data={eda.dimension_distribution} /></div>
                )}
                {eda.split_distribution && (
                  <div><div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">Split distribution (images)</div><MiniBars data={eda.split_distribution} /></div>
                )}
                {eda.images_per_storm && (
                  <div><div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">Images per storm</div><MiniBars data={eda.images_per_storm} /></div>
                )}
                {eda.fixes_by_year && (
                  <div><div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">Track fixes by year</div><MiniBars data={eda.fixes_by_year} /></div>
                )}
                {eda.basin_distribution && (
                  <div><div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">Basin</div><MiniBars data={eda.basin_distribution} /></div>
                )}
                {eda.imd_category_distribution && (
                  <div><div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">IMD category</div><MiniBars data={eda.imd_category_distribution} /></div>
                )}
                {eda.label_offset_histogram && (
                  <div><div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">Label time offset</div><MiniBars data={eda.label_offset_histogram} /></div>
                )}
                {eda.wind_summary && (
                  <div className="bg-surface-container-high rounded p-2 text-[12.5px] font-mono">
                    Wind (kt): min {eda.wind_summary.min_kt} · max {eda.wind_summary.max_kt} · mean {eda.wind_summary.mean_kt} · std {eda.wind_summary.std_kt}
                  </div>
                )}
                {eda.results && (
                  <div className="bg-surface-container-high rounded p-2">
                    <div className="font-mono text-[12px] uppercase text-on-surface-variant mb-1">Recorded experiments</div>
                    {Object.entries(eda.results).map(([k, v]: [string, any]) => (
                      <div key={k} className="text-[12.5px] text-on-surface font-mono">
                        {k}: MAE {v.test_mae_kt} kt · RMSE {v.test_rmse_kt} kt · bias {v.test_mean_bias_kt} kt
                      </div>
                    ))}
                  </div>
                )}
                <p className="text-[12px] text-on-surface-variant font-mono">
                  Storage status: {ds.storage_status || (eda.raw_data_available_locally ? 'LOCAL_CORE' : 'UNAVAILABLE')} — {ds.storage_detail || 'metadata and recorded evidence only'}
                </p>
              </div>
            )}
          </Panel>
        </>
      )}
    </div>
  );
};

/* ---------- models & training ---------- */

const STATUS_TONE: Record<string, string> = {
  PRODUCTION_BASELINE: 'bg-emerald-100 text-emerald-800',
  EXPERIMENTAL_CANDIDATE: 'bg-sky-100 text-sky-800',
  RESEARCH_BASELINE: 'bg-indigo-100 text-indigo-800',
  TRAINED_FROZEN_CHECKPOINT: 'bg-emerald-100 text-emerald-800',
  RESEARCH_EXPERIMENT_COMPLETE: 'bg-sky-100 text-sky-800',
  EVALUATION_ONLY_NO_TRAINING: 'bg-amber-100 text-amber-800',
  PROPOSED_NOT_TRAINED: 'bg-surface-container-high text-on-surface-variant',
};

const ModelsTab: React.FC<{ models: any[]; comparison: any }> = ({ models, comparison }) => {
  const [sel, setSel] = useState<string | null>(null);
  const chosen = models.find((m) => m.model_id === sel);

  return (
    <div className="flex flex-col gap-2">
      <Panel title="Model-to-dataset lineage — trained, evaluated and proposed are distinct">
        <div className="grid gap-3 md:grid-cols-2">
          {models.map((m) => (
            <button
              key={m.model_id}
              onClick={() => setSel(m.model_id)}
              className={`text-left p-3 rounded-xl border transition-all cursor-pointer ${
                sel === m.model_id
                  ? 'border-[#087F8C] bg-[#087F8C]/5 shadow-sm'
                  : 'border-outline-variant bg-surface-container-high hover:border-[#087F8C]/60'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <span className="font-bold text-on-surface text-sm break-all">{m.model_id}</span>
                <span className={`shrink-0 px-1.5 py-0.5 rounded text-[12.5px] font-bold whitespace-nowrap ${STATUS_TONE[m.status] || STATUS_TONE.PROPOSED_NOT_TRAINED}`}>
                  {m.status.replace(/_/g, ' ')}
                </span>
              </div>
              <div className="text-on-surface-variant text-[12.5px] mt-1">{m.architecture}</div>
              <div className="text-on-surface-variant text-[12.5px] mt-0.5 leading-snug">{m.dataset_used}</div>
              {typeof m.test_mae_kt === 'number' && (
                <div className="mt-2 text-[12.5px] text-on-surface">
                  Test MAE <strong className="text-primary">{m.test_mae_kt} kt</strong>
                  {typeof m.ge_64kt_mae_kt === 'number' && <span className="text-on-surface-variant"> · &ge;64 kt MAE {m.ge_64kt_mae_kt} kt</span>}
                  {typeof m.test_rmse_kt === 'number' && <span className="text-on-surface-variant"> · RMSE {m.test_rmse_kt} kt</span>}
                </div>
              )}
              {m.sha256 && (
                <div className="mt-1.5 text-on-surface-variant/70 text-[12.5px] font-mono break-all">{m.sha256.slice(0, 24)}…</div>
              )}
            </button>
          ))}
        </div>
        <p className="text-[12.5px] text-on-surface-variant mt-3">
          Select a card for evidence detail. A frozen checkpoint is not an INSAT-trained model, and a
          zero-shot evaluation is not a training result.
        </p>
      </Panel>

      {chosen && (
        <Panel title={`Model detail — ${chosen.model_id}`}>
          <div className="grid gap-1">
            <KV k="Name" v={chosen.name} />
            <KV k="Role" v={chosen.role || chosen.status} />
            <KV k="Architecture" v={chosen.architecture} />
            <KV k="Dataset / Cohort" v={chosen.dataset_used} />
            <KV k="Wind convention" v={chosen.wind_convention} />
            <KV k="Input requirement" v={chosen.input_requirement} />
            <KV k="Status" v={chosen.status} />
            <KV k="Checkpoint" v={chosen.checkpoint_path} />
            <KV k="SHA-256" v={chosen.sha256} />
            <KV k="Size bytes" v={chosen.file_size_bytes} />
            <KV k="Test MAE (kt)" v={chosen.test_mae_kt} />
            <KV k="High-intensity (>=64 kt) MAE" v={chosen.ge_64kt_mae_kt} />
            <KV k="Test RMSE (kt)" v={chosen.test_rmse_kt} />
            <KV k="Mean bias (kt)" v={chosen.test_mean_bias_kt} />
            <KV k="Evidence" v={chosen.source_evidence} />
          </div>
          {chosen.status === 'PROPOSED_NOT_TRAINED' && (
            <p className="text-[12px] text-amber-700 mt-2 flex items-start gap-1">
              <AlertTriangle className="w-3 h-3 mt-0.5 shrink-0" />
              Proposed only. No checkpoint, no training curve and no metric exists; none is shown.
            </p>
          )}
        </Panel>
      )}

      {comparison && (
        <Panel title="Dataset comparison — first point of reference">
          <div className="overflow-x-auto">
            <table className="w-full text-[12.5px]">
              <thead className="text-on-surface-variant font-mono text-[12px] uppercase tracking-wide">
                <tr>{comparison.columns.map((c: string) => <th key={c} className="text-left px-2 py-1.5">{c}</th>)}</tr>
              </thead>
              <tbody>
                {comparison.rows.map((r: string[], i: number) => (
                  <tr key={i} className="border-t border-outline-variant align-top">
                    {r.map((c, j) => <td key={j} className="px-2 py-1.5">{c}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-[12px] text-on-surface-variant mt-2">
            Sample units differ per dataset and are never summed into a single global row count.
          </p>
        </Panel>
      )}
    </div>
  );
};
