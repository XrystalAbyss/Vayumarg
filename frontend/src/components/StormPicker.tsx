import React, { useMemo, useState } from 'react';

export interface PickerStorm {
  canonical_name: string;
  canonical_sid?: string;
  storm_sid?: string;
  season_year: number | null;
  primary_basin?: string;
  display_label?: string;
  is_unnamed?: boolean;
  insat_acquired?: number;
  insat_qualified?: number;
  insat_preview_available?: boolean;
  track_ready?: boolean;
  availability?: string[];
}

/* Mirrors vayumarg/services/storm_ordering.py so the picker and the API order
   identically: named first alphabetically, duplicates by year then SID, unnamed
   systems afterwards by year then SID. */
const UNNAMED_TOKENS = new Set(['UNNAMED', 'NOT_NAMED', 'NOT NAMED', 'UNKNOWN', 'NAMELESS', '']);
const UNNAMED_PREFIX = /^UNNAMED[_\s:-]*/i;

export const isUnnamed = (name?: string | null): boolean => {
  if (name == null) return true;
  const key = String(name).trim().toUpperCase();
  return UNNAMED_TOKENS.has(key) || UNNAMED_PREFIX.test(key);
};

const yearOf = (s: PickerStorm): number => {
  const y = Number(s.season_year);
  return Number.isFinite(y) ? y : 0;
};

const sidOf = (s: PickerStorm): string =>
  String(s.canonical_sid || s.storm_sid || '').toUpperCase();

const baseSort = (a: PickerStorm, b: PickerStorm): number => {
  const au = isUnnamed(a.canonical_name) ? 1 : 0;
  const bu = isUnnamed(b.canonical_name) ? 1 : 0;
  if (au !== bu) return au - bu;
  if (au === 0) {
    const an = String(a.canonical_name || '').toUpperCase();
    const bn = String(b.canonical_name || '').toUpperCase();
    if (an !== bn) return an < bn ? -1 : 1;
  }
  if (yearOf(a) !== yearOf(b)) return yearOf(b) - yearOf(a);
  const as = sidOf(a);
  const bs = sidOf(b);
  return as === bs ? 0 : as < bs ? -1 : 1;
};

const relevance = (s: PickerStorm, tokens: string[]): number => {
  const name = String(s.canonical_name || '').toUpperCase();
  const sid = sidOf(s);
  const year = String(yearOf(s));
  if (tokens.some((t) => t === name || t === sid)) return 0;
  if (tokens.some((t) => name.startsWith(t) || sid.startsWith(t))) return 1;
  if (tokens.some((t) => name.includes(t) || sid.includes(t) || t === year)) return 2;
  return 9;
};

export const rankStorms = (rows: PickerStorm[], query: string): PickerStorm[] => {
  const tokens = query.toUpperCase().split(/\s+/).filter(Boolean);
  if (tokens.length === 0) return [...rows].sort(baseSort);
  return [...rows]
    .map((s) => ({ s, r: relevance(s, tokens) }))
    .sort((a, b) => {
      if (a.r !== b.r) return a.r - b.r;
      const au = isUnnamed(a.s.canonical_name) ? 1 : 0;
      const bu = isUnnamed(b.s.canonical_name) ? 1 : 0;
      if (au !== bu) return au - bu;
      if (au === 0) {
        const an = String(a.s.canonical_name || '').toUpperCase();
        const bn = String(b.s.canonical_name || '').toUpperCase();
        if (an !== bn) return an < bn ? -1 : 1;
      }
      if (yearOf(a.s) !== yearOf(b.s)) return yearOf(b.s) - yearOf(a.s);
      const as = sidOf(a.s);
      const bs = sidOf(b.s);
      return as === bs ? 0 : as < bs ? -1 : 1;
    })
    .map((x) => x.s);
};

export type StormFilter = 'named' | 'insat' | 'tracks' | 'unnamed';

const FILTERS: { id: StormFilter; label: string }[] = [
  { id: 'named', label: 'Named cyclones' },
  { id: 'insat', label: 'INSAT observations' },
  { id: 'tracks', label: 'Historical tracks' },
  { id: 'unnamed', label: 'Unnamed systems' },
];

interface Props {
  storms: PickerStorm[];
  selectedStormName: string;
  onSelectStorm: (name: string) => void;
}

/**
 * Searchable cyclone picker.
 *
 * Replaces a flat <select> over the whole 473-system archive, which led with
 * 1980 UNNAMED entries and buried the storms a demonstrator needs. Named
 * systems are the default; unnamed systems stay reachable behind an explicit
 * filter and are never deleted from the source.
 */
export const StormPicker: React.FC<Props> = ({ storms, selectedStormName, onSelectStorm }) => {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState<StormFilter>('named');



  const visible = useMemo(() => {
    let rows = storms;
    if (filter === 'unnamed') rows = rows.filter((s) => isUnnamed(s.canonical_name));
    else if (filter === 'named') rows = rows.filter((s) => !isUnnamed(s.canonical_name));
    else if (filter === 'insat') rows = rows.filter((s) => (s.insat_acquired || 0) > 0 || s.insat_preview_available);
    else if (filter === 'tracks') rows = rows.filter((s) => s.track_ready !== false);
    return rankStorms(rows, query).slice(0, 60);
  }, [storms, filter, query]);

  const selected = storms.find((s) => s.canonical_name === selectedStormName) || null;

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-2 bg-surface-container border border-outline-variant text-primary font-mono text-xs font-semibold px-2.5 py-1.5 cursor-pointer hover:bg-surface-container-high transition-colors min-w-[240px] justify-between"
        aria-haspopup="listbox"
        aria-expanded={open}
      >
        <span className="truncate">{selected?.display_label || selected?.canonical_name || 'Select cyclone'}</span>
        <span className="text-on-surface-variant text-[10px] shrink-0">▼</span>
      </button>

      {open && (
        <div className="absolute left-0 top-full mt-1 z-[60] w-[380px] max-w-[90vw] bg-surface border border-outline-variant rounded-lg shadow-lg overflow-hidden">
          <div className="p-2 border-b border-outline-variant bg-surface-container">
            <input
              autoFocus
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, year, SID or basin…"
              className="w-full bg-surface border border-outline-variant rounded px-2 py-1.5 text-[12.5px] text-on-surface placeholder:text-on-surface-variant focus:outline-none focus:border-secondary"
            />
            <div className="flex flex-wrap gap-1 mt-2">
              {FILTERS.map((f) => (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setFilter(f.id)}
                  className={`px-2 py-1 rounded text-[11px] font-semibold cursor-pointer border transition-colors ${
                    filter === f.id
                      ? 'bg-primary text-on-primary border-primary'
                      : 'border-outline-variant text-on-surface-variant hover:bg-surface-container-high'
                  }`}
                >
                  {f.label}
                </button>
              ))}
            </div>
          </div>

          <div className="max-h-[320px] overflow-y-auto" role="listbox">
            {visible.length === 0 && (
              <div className="px-3 py-6 text-center text-[12.5px] text-on-surface-variant">
                No systems match this filter.
                {filter === 'unnamed' && ' Unnamed systems are historical; enable this filter to see them.'}
              </div>
            )}
            {visible.map((s, idx) => {
              const active = s.canonical_name === selectedStormName;
              const flags: string[] = [];
              if (s.is_unnamed) flags.push('UNNAMED');
              if ((s.insat_acquired || 0) > 0) flags.push(`INSAT ${s.insat_acquired}`);
              else if (s.insat_preview_available) flags.push('PREVIEW');
              else if (!s.is_unnamed) flags.push('NO IMAGERY');
              return (
                <button
                  // SID is part of the key: the archive genuinely contains
                  // duplicate name+year records (e.g. two HERBERT systems in
                  // 1983), and a colliding key leaves a stale option node that
                  // leaks across filter changes.
                  key={`${s.canonical_name}_${s.season_year}_${s.canonical_sid || s.storm_sid || idx}`}
                  type="button"
                  role="option"
                  aria-selected={active}
                  onClick={() => {
                    onSelectStorm(s.canonical_name);
                    setOpen(false);
                    setQuery('');
                  }}
                  className={`w-full text-left px-3 py-2 flex items-center justify-between gap-2 cursor-pointer border-b border-outline-variant/60 transition-colors ${
                    active ? 'bg-secondary-container' : 'hover:bg-surface-container-high'
                  }`}
                >
                  <span className="min-w-0">
                    <span className="block text-[12.5px] font-semibold text-on-surface truncate">
                      {s.display_label || s.canonical_name}
                    </span>
                    <span className="block text-[11px] text-on-surface-variant font-mono truncate">
                      {s.canonical_sid || s.storm_sid || ''}
                    </span>
                  </span>
                  <span className="flex gap-1 shrink-0">
                    {flags.map((f) => (
                      <span
                        key={f}
                        className={`text-[9.5px] font-bold px-1 py-0.5 rounded ${
                          f.startsWith('INSAT')
                            ? 'bg-secondary-container text-primary'
                            : f === 'NO IMAGERY'
                              ? 'bg-surface-container-high text-on-surface-variant'
                              : 'bg-surface-container-high text-on-surface-variant'
                        }`}
                      >
                        {f}
                      </span>
                    ))}
                  </span>
                </button>
              );
            })}
          </div>
          <div className="px-2 py-1.5 border-t border-outline-variant bg-surface-container text-[10.5px] text-on-surface-variant font-mono">
            {visible.length} shown{FILTERS.find((f) => f.id === filter) ? ` · ${FILTERS.find((f) => f.id === filter)!.label.toLowerCase()}` : ''}
          </div>
        </div>
      )}
    </div>
  );
};
