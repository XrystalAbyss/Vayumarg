# VAYUMARG — FILE STORAGE & RETRIEVAL

**STATUS:** CATALOG BUILT AND BENCHMARKED
**DB:** `data/indexes/vayumarg_files.sqlite` (gitignored; rebuildable)

---

## DESIGN

SQLite **3.49.1** with **FTS5** available and in use. No external database, no
cloud service.

- `files` table — one row per file, **metadata only**. Multi-gigabyte HDF5
  payloads are never stored in SQLite; the catalog points at files where they
  already live.
- B-tree indexes on `canonical_id` (storm), `dataset`, `acquisition_utc`,
  `quality`, `model_id`, `file_type`.
- `files_fts` — FTS5 virtual table over `rel_path`, `storm_name`,
  `canonical_id`, `provenance`, `file_type`, `product`, `dataset`, kept in sync
  by triggers.
- `catalog_meta` — last-index timestamp.

**Incremental policy:** a file is re-hashed only when its size or mtime
changes, so repeat runs do not re-read the 55 GiB archive. Files that vanish
are counted as `missing`, never silently deleted.

**Skipped by design:** `.git`, `.venv`, `node_modules`, `dist`, `build`,
`__pycache__`, `.github`, and Git/env metadata files. These are dependency or
VCS trees, not project content.

## INDEX STATISTICS

| Metric | Value |
|---|---|
| Physical files indexed | 12,974 |
| Dataset-index observation/model rows | 292 |
| **Total catalog rows** | **13,266** |
| Full stat-only index time | **10.0 s** |
| Smoke run (500 files) | 0.24 s |
| Errors | 0 |

By source root: demo 4,014 · core 3,617 · trajectory 3,256 · insat 1,478 ·
knowledge 645.

## REQUIRED RETRIEVAL WORKFLOWS — MEASURED

| Request | Hits | Latency |
|---|---|---|
| All qualified images of DANA | 14 | 1.06 ms |
| All DANA observations | 50 | 7.91 ms |
| INSAT qualified observations | 50 | 1.71 ms |
| Observations ≥ 90 kt | 21 | 7.83 ms |
| Locate the CNN checkpoint | 5 | 10.48 ms |
| GRU checkpoint | 5 | 11.87 ms |
| Every file belonging to Kyarr | 25 | 8.07 ms |
| Images rejected (partial channel) | 8 | 0.32 ms |
| P1.5D-A qualification report (FTS) | 50 | 1.32 ms |
| Latest verified demo release (FTS) | 50 | 5.02 ms |
| Model evaluation artifacts (FTS) | 50 | 0.83 ms |

All latencies are sub-12 ms. These are indexed lookups, not full-tree scans.

**Real scientific values returned**, e.g. qualified DANA observations:

```
2024-10-22T00:15:33Z  20.0 kt  held_out
2024-10-22T07:15:33Z  25.0 kt  held_out
2024-10-22T14:45:33Z  30.0 kt  held_out
2024-10-22T22:15:33Z  35.0 kt  held_out
2024-10-23T06:15:33Z  40.0 kt  held_out
```

≥ 90 kt returns MAHA 100 kt, TAUKTAE 100 kt, MEKUNU 90 kt — matching the
verified ledger, not approximations.

## CLI

Wired into the existing Typer application (no second implementation):

```
vayumarg files rebuild [--force] [--no-hash]
vayumarg files find --storm DANA --quality VALID_FOUR_CHANNEL_LABELED
vayumarg files find --dataset insat --type manifest
vayumarg files find --model satellite_cnn_best
vayumarg files find --min-wind-kt 90
vayumarg files search kyarr
vayumarg files stats
```

Standalone builder: `scripts/build_file_catalog.py`.
Workflow demos: `scripts/catalog_workflows.py`, `scripts/catalog_query_demo.py`.

## STORAGE FINDINGS

- Five folders, ≈ **55.8 GiB**, 142 GB free.
- **130 checkpoints, 6.36 GiB, only 42 unique SHA-256 values** → 88 duplicate
  hashes, overwhelmingly the same checkpoints checked out in more than one
  worktree.
- Main repo: `data` 21.86 GiB, `.venv` 4.74 GiB (rebuildable), `models` 2.08 GiB.

No deduplication performed; originals must remain until migration acceptance.

## LIMITATIONS

- Catalog rows for observations carry metadata from
  `vayumarg_dataset_index.json`; they are pointers into that manifest, not new
  copies of the data.
- `imd_wind_kt`, `channels` and `experiment_id` are populated only where the
  source manifest provides them.
- Hash coverage is currently partial (SHA-256 only where already recorded);
  a full `--force` pass over ~40 GiB of HDF5 would be required for 100% and was
  deliberately not run during this session.
- The catalog is rebuilt from source roots; after physical consolidation the
  source-root list should be narrowed to the single canonical tree.
