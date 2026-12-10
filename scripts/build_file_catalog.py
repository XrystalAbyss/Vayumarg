#!/usr/bin/env python3
"""Build or refresh the local VAYUMARG file catalog.

Read-only with respect to the data: files are stat'ed and (optionally) hashed,
never modified, moved or deleted. Metadata goes to
``data/indexes/vayumarg_files.sqlite``.

Usage:
    python scripts/build_file_catalog.py
    python scripts/build_file_catalog.py --roots C:/path/one C:/path/two --label insat
    python scripts/build_file_catalog.py --no-hash
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parents[1]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.catalog import (  # noqa: E402
    IndexStats,
    SourceRoot,
    connect,
    find,
    index_sources,
    search,
    ingest_dataset_index,
)

DEFAULT_DB = REPO / "data" / "indexes" / "vayumarg_files.sqlite"

# The five folders that currently hold VAYUMARG work. Each is a source root so
# the catalog can be rebuilt before the physical consolidation completes.
DEFAULT_ROOTS = {
    "Vayumarg": "core",
    "Vayumarg_p13e": "insat",
    "Vayumarg-p13f": "trajectory",
    "Vayumarg-p13h": "demo",
    "Vayumarg-p13i": "knowledge",
}
PROJECT_PARENT = REPO.parent


def default_source_roots() -> list[SourceRoot]:
    roots: list[SourceRoot] = []
    for folder, dataset in DEFAULT_ROOTS.items():
        path = PROJECT_PARENT / folder
        if path.is_dir():
            roots.append(SourceRoot(path=path, dataset=dataset, provenance=f"worktree:{folder}"))
    return roots


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the VAYUMARG local file catalog")
    ap.add_argument("--db", default=str(DEFAULT_DB))
    ap.add_argument("--roots", nargs="*", default=None, help="Extra root folders to scan")
    ap.add_argument("--label", default="extra", help="Dataset label for --roots")
    ap.add_argument("--force", action="store_true", help="Re-hash everything")
    ap.add_argument("--no-hash", action="store_true", help="Skip SHA-256 entirely")
    ap.add_argument("--limit", type=int, default=None, help="Cap scanned files (smoke test)")
    ap.add_argument("--query", default=None, help="Run a full-text query after indexing")
    ap.add_argument("--storm", default=None)
    ap.add_argument("--dataset", default=None)
    ap.add_argument("--quality", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--min-wind-kt", type=float, default=None)
    args = ap.parse_args()

    roots = default_source_roots()
    if args.roots:
        roots += [SourceRoot(path=Path(r).expanduser(), dataset=args.label, provenance="cli") for r in args.roots]
    if not roots:
        print("No source roots found.", file=sys.stderr)
        return 1

    db = Path(args.db)
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db)

    total_bytes = 0
    for r in roots:
        total_bytes += sum(p.stat().st_size for p in r.path.rglob("*") if p.is_file()) if args.force else 0

    print(f"Indexing {len(roots)} source root(s) into {db}")
    stats = index_sources(
        conn, roots, force=args.force, hash_files=not args.no_hash, limit=args.limit
    )
    print(json.dumps(stats.as_dict(), indent=1))

    # Always include the manifest-driven INSAT/index metadata if present.
    index_json = REPO / "data" / "manifests" / "vayumarg_dataset_index.json"
    if index_json.is_file():
        print(f"dataset index present: {index_json}")

    idx = REPO / "data" / "manifests" / "vayumarg_dataset_index.json"
    if idx.is_file():
        n = ingest_dataset_index(conn, idx)
        print(f"dataset-index rows added: {n}")

    count = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    hashed = conn.execute("SELECT COUNT(*) FROM files WHERE sha256 IS NOT NULL").fetchone()[0]
    print(f"catalog rows: {count}  with sha256: {hashed}")

    if args.query:
        t0 = time.perf_counter()
        rows = search(conn, args.query)
        dt = (time.perf_counter() - t0) * 1000
        print(f"\nFTS query {args.query!r}: {len(rows)} hits in {dt:.2f} ms")
        for r in rows[:10]:
            print(f"  {r['dataset']:10s} {r['rel_path']}")
    if args.storm or args.dataset or args.quality or args.model or args.min_wind_kt:
        t0 = time.perf_counter()
        rows = find(
            conn, storm=args.storm, dataset=args.dataset, quality=args.quality,
            model=args.model, min_wind_kt=args.min_wind_kt,
        )
        dt = (time.perf_counter() - t0) * 1000
        print(f"\nfilter: {len(rows)} hits in {dt:.2f} ms")
        for r in rows[:10]:
            print(f"  {r['dataset']:10s} {r['storm_name'] or '-':8s} {r['rel_path']}")

    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
