# VAYUMARG — UNIFIED PROJECT CONSOLIDATION: MIGRATION INVENTORY & PLAN

**STATUS:** GATE 0 COMPLETE · PHASE 6 (FILE CATALOG) COMPLETE · PHASE 7 PARTIAL
· PHYSICAL CONSOLIDATION **NOT PERFORMED** — requires owner approval
**DATE:** 20 November 2026
**DEMO COMMIT (unchanged, verified working):** `8e7d504` on `feat/v3-p13h-unified-prototype`

---

## SOURCE WORKTREES DISCOVERED

One Git repository, five working folders. `Vayumarg` is the **main** worktree;
the other four are **linked worktrees** whose `.git` is a pointer file into
`Vayumarg/.git/worktrees/<name>`.

| Folder | Role | Branch | HEAD | Size | Tracked | Dirty | Untracked |
|---|---|---|---|---|---|---|---|
| `Vayumarg` | **main repo** | `feat/v3-p13d-scientific-correction-validation` | `45406f8` | 28.93 GiB | 618 | 6 | 16 |
| `Vayumarg_p13e` | linked worktree | `feat/v3-p15e-1-cohort-acquisition` | `d6a4eda` | 14.83 GiB | 1071 | 0 | 0 |
| `Vayumarg-p13f` | linked worktree | `feat/v3-p13f-module-b-forecast` | `ddcfa30` | 2.50 GiB | 620 | 0 | 0 |
| `Vayumarg-p13h` | linked worktree | `feat/v3-p13h-unified-prototype` | `8e7d504` | 9.53 GiB | 1125 | 0 | 1 |
| `Vayumarg-p13i` | linked worktree | `chore/v3-p13i-knowledge-consolidation` | `8f2ebfa` | 0.01 GiB | 639 | 0 | 0 |

Total ≈ **55.8 GiB**. Disk free: **142 GB** — sufficient for safe staging.

Largest directories in the main repo: `data` 21.86 GiB, `.venv` 4.74 GiB,
`models` 2.08 GiB, `frontend` 0.17 GiB.

**Uncommitted work that must be preserved** (main worktree): 6 modified
(`data/manifests/p13d_scientific_correction_manifest.json`, four
`reports/v3/P1_3D_*.md`, `tests/unit/test_p13d_scientific_correction.py`) and
16 untracked (10 demo screenshots, `p13d_review_closure_manifest.json`,
`p14_prompt_extracted.txt`, two `reports/v3/test_logs_*.txt`, `tcir_ntu_page.html`,
`01_atlas_landing_screen.png`).

## GIT BRANCHES PRESERVED

**24 local branches**, all tips recorded in
`_vayumarg_backup/branch-tips.txt`. Notable:

- `main` → `51a0a88` (tracks `origin/main`)
- `release/v3-p1-sanitized` → `f4bb08f` (tracks origin)
- `feat/v3-p13h-unified-prototype` → `8e7d504` ← **certified demo**
- research: p15b, p15d, p15d-a, p15e-0, p15e-0r, p15e-1, p14, p13a–p13f, p12a–p12e

**Offline recovery artefact created and verified:**

```
C:\Users\astra\Desktop\Project\_vayumarg_backup\vayumarg-full-history.bundle
```

`git bundle verify` reports: *"The bundle records a complete history."*
(34.7 MB, all branches and tags, sha1.)

## CANONICAL APPLICATION

`Vayumarg` is the main worktree but currently checked out on the **p13d research
branch**, not the demo branch. The certified demo branch is checked out in the
`-p13h` worktree.

**Decision: the physical switch was NOT performed.** Changing the main
worktree's branch is a hard-to-reverse-in-place change to the protected main
repository, and the main worktree carries 6 modified and 16 untracked files that
are not committed. The brief directs that cleanup and consolidation steps
require explicit owner approval. The application remains functional at
`8e7d504` throughout.

## UNIFIED PROJECT LOCATION

Target: `C:\Users\astra\Desktop\Project\Vayumarg` (already the main repo root).
Proposed final layout is as specified in the brief; no files were moved.

## RAW DATA VERIFIED

The application's own inventory (recomputed from the physical files, not the
UI) reports **204/204 acquired INSAT granules SHA-256 verified, 0 mismatches**;
populations 284 planned / 204 acquired / 196 qualified / 8 partial / 80 not
acquired. Live API re-checked after this session's changes: health 200,
204 on disk, 204/204 verified, 0 problems.

## DUPLICATES IDENTIFIED

- **Checkpoints: 130 files, 6.36 GiB, only 42 unique SHA-256 values** — 88
  duplicate hashes, almost entirely the same checkpoints present in more than
  one worktree (e.g. `track_gru_best.pt` `24d4788f…`,
  `track_hybrid_residual_best.pt` `7f23988c…`).
- Full five-folder inventory with per-folder sizes, tracked counts, dirty and
  untracked lists: `_vayumarg_backup/five-folder-inventory.json`.

No deduplication was performed. The brief requires the originals to remain
untouched until migration acceptance.

## MODEL CHECKPOINTS VERIFIED

`_vayumarg_backup/checkpoint-registry.json` — 130 entries with path, size and
SHA-256. The four frozen release checkpoints are present and match the
application's registry (`trusted_sha256 == actual_sha256`).

## DATASET CATALOG

New local catalog built and benchmarked (see
`VAYUMARG_FILE_STORAGE_AND_RETRIEVAL.md`): SQLite + FTS5, 13,266 rows,
12,974 physical files plus 292 dataset-index observation/model rows.

## OLD PATH DEPENDENCIES

`scripts/build_dataset_index.py` hardcoded
`C:\Users\astra\Desktop\Project\Vayumarg-p13h` and `Vayumarg_p13e`. **Fixed**:
paths now derive from the script's own location and the ledger directory is
found by probing for a real ledger. Rebuilt index is **byte-identical** to the
pre-refactor artifact (8 models, 284/204/196/8/80, 204/204 verified).

Remaining cross-references are confined to `scripts/build_file_catalog.py`
(source-root labels, intentional) and historical report text.

## LAUNCHER RESULT

`Launch-Vayumarg.bat` (canonical, project root) and
`%USERPROFILE%\Desktop\VAYUMARG 3.0.lnk` both verified earlier this session;
the application launches, health 200.

## ROLLBACK PROCEDORY

1. History: `_vayumarg_backup/vayumarg-full-history.bundle` (verified complete).
2. Branch tips: `_vayumarg_backup/branch-tips.txt`.
3. Every worktree remains on its original branch; nothing was moved, pruned or
   reset. `git worktree list` is unchanged from discovery.
4. To restore any branch: `git bundle unbundle <bundle>` or
   `git fetch <bundle> <ref>`.

## FILES REQUIRING CLEANUP

**None removed.** Candidate list (requires explicit owner approval):
the four linked worktrees, the main repo's `.venv` (4.74 GiB, rebuildable),
`node_modules`/`dist`, and the 88 duplicate checkpoint copies. Estimated
reclaim if fully consolidated: roughly 15–20 GiB, dominated by duplicate
checkpoints and dependency trees — **not** by unique scientific data.

## OWNER APPROVAL REQUIRED

Per the brief's Phase 10 gate, the following need explicit approval and were
**not** performed:

1. Checking out the demo branch in the main `Vayumarg` worktree.
2. Moving/merging data and checkpoints into a single physical tree.
3. Deleting or pruning any worktree, `.venv`, `node_modules` or duplicate.
4. Removing the Desktop `.bat` copy (replaced by a forwarding wrapper, kept in place).

## FINAL VERDICT

**`MIGRATION_STAGED_NOT_EXECUTED`**

Gate 0 discovery, offline history backup, the SQLite/FTS5 file catalog and the
worktree-independent path repair are complete and verified. The physical
consolidation and all cleanup remain gated on owner approval, with a verified
rollback available. The certified demo at `8e7d504` is untouched and working.
