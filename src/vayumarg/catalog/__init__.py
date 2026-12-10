"""Local file catalog: SQLite metadata index with FTS5 full-text search.

The project spans several former worktrees and holds tens of thousands of
scientific files. This catalog records *metadata only* — never HDF5 binary
content — and points at files where they already live, so indexing duplicates
nothing and relocation only requires re-pointing the source roots.

Design:
* one ``files`` table with B-tree indexes on the fields engineers filter by;
* one ``files_fts`` FTS5 virtual table over the searchable text;
* incremental updates keyed on (size, mtime) so a 10+ GiB archive is not
  re-hashed on every launch;
* hashes cached per file, so re-indexing only hashes what changed.
"""

from __future__ import annotations

import hashlib
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

SCHEMA = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS catalog_meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS files (
    id             INTEGER PRIMARY KEY,
    source_root    TEXT NOT NULL,
    rel_path       TEXT NOT NULL,
    abs_path       TEXT NOT NULL,
    dataset        TEXT,
    file_type      TEXT,
    size_bytes     INTEGER NOT NULL,
    sha256         TEXT,
    mtime          REAL,
    storm_name     TEXT,
    canonical_id   TEXT,
    basin          TEXT,
    acquisition_utc TEXT,
    satellite      TEXT,
    product        TEXT,
    channels       TEXT,
    imd_wind_kt    REAL,
    quality        TEXT,
    partition      TEXT,
    experiment_id  TEXT,
    model_id       TEXT,
    provenance     TEXT,
    indexed_at     TEXT NOT NULL,
    UNIQUE(source_root, rel_path)
);

CREATE INDEX IF NOT EXISTS idx_files_storm    ON files(canonical_id);
CREATE INDEX IF NOT EXISTS idx_files_dataset   ON files(dataset);
CREATE INDEX IF NOT EXISTS idx_files_acq       ON files(acquisition_utc);
CREATE INDEX IF NOT EXISTS idx_files_quality   ON files(quality);
CREATE INDEX IF NOT EXISTS idx_files_model     ON files(model_id);
CREATE INDEX IF NOT EXISTS idx_files_type      ON files(file_type);

CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
    rel_path, storm_name, canonical_id, provenance, file_type, product, dataset,
    content='files', content_rowid='id'
);

CREATE TRIGGER IF NOT EXISTS files_ai AFTER INSERT ON files BEGIN
  INSERT INTO files_fts(rowid, rel_path, storm_name, canonical_id, provenance,
                        file_type, product, dataset)
  VALUES (new.id, new.rel_path, new.storm_name, new.canonical_id, new.provenance,
          new.file_type, new.product, new.dataset);
END;
CREATE TRIGGER IF NOT EXISTS files_ad AFTER DELETE ON files BEGIN
  INSERT INTO files_fts(files_fts, rowid, rel_path, storm_name, canonical_id,
                        provenance, file_type, product, dataset)
  VALUES ('delete', old.id, old.rel_path, old.storm_name, old.canonical_id,
          old.provenance, old.file_type, old.product, old.dataset);
END;
"""

# Extensions that hold scientific payload. Hashed once, never read into SQLite.
HASHED_EXTENSIONS = {".h5", ".hdf5", ".nc", ".pt", ".pth", ".ckpt", ".onnx", ".bin"}
TEXT_EXTENSIONS = {".json", ".md", ".txt", ".csv", ".yaml", ".yml", ".py", ".ts", ".tsx", ".html"}
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", ".playwright-mcp", "dist", "build", ".github"}
# Worktree pointer files and Git metadata are not project content.
SKIP_FILES = {".git", ".gitattributes", ".gitignore", ".gitmodules", ".env", ".env.example"}


@dataclass
class SourceRoot:
    """A folder to scan, with the dataset label it contributes."""

    path: Path
    dataset: str
    provenance: str = ""


@dataclass
class IndexStats:
    scanned: int = 0
    inserted: int = 0
    updated: int = 0
    unchanged: int = 0
    hashed: int = 0
    skipped: int = 0
    missing: int = 0
    elapsed_sec: float = 0.0
    errors: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "scanned": self.scanned,
            "inserted": self.inserted,
            "updated": self.updated,
            "unchanged": self.unchanged,
            "hashed": self.hashed,
            "skipped": self.skipped,
            "missing": self.missing,
            "elapsed_sec": round(self.elapsed_sec, 3),
            "errors": self.errors[:20],
        }


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def _classify(rel: str, dataset: str) -> tuple[str, str | None]:
    """Return (file_type, product) inferred from the path, never from content."""
    lower = rel.lower()
    if "/models/" in lower or lower.startswith("models/"):
        return "model", None
    if "/reports/" in lower or lower.startswith("reports/"):
        return "report", None
    if "/data/manifests/" in lower or "/manifests/" in lower:
        return "manifest", None
    if "/data/raw/" in lower or lower.startswith("data/raw/"):
        for product in ("3RIMG_L1C_SGP", "3RIMG_L1B_STD"):
            if product.lower() in lower:
                return "raw_satellite", product
        return "raw", None
    if "/data/processed/" in lower or lower.startswith("data/processed/"):
        return "processed", None
    if lower.endswith((".h5", ".hdf5")):
        return "hdf5", None
    if lower.endswith(".pt") or lower.endswith(".pth"):
        return "model", None
    return "file", None


def _storm_from_rel(rel: str) -> tuple[str | None, str | None]:
    """Extract a storm name/SID from a filename where one is present."""
    name = Path(rel).name.upper()
    known = [
        "AMPHAN", "BIPARJOY", "REMAL", "FANI", "DANA", "KYARR", "OCKHI", "TITLI",
        "TAUKTAE", "GATI", "NIVAR", "MANDOUS", "HAMOON", "MIDHILI", "FENGAL",
        "MEKUNU", "MAHA", "TEJ", "MOCHA", "VAYU", "HIKKA", "BULBUL",
    ]
    for s in known:
        if s in name:
            return s, None
    return None, None


def index_sources(
    conn: sqlite3.Connection,
    roots: Iterable[SourceRoot],
    *,
    force: bool = False,
    hash_files: bool = True,
    limit: int | None = None,
) -> IndexStats:
    """Incrementally index every file under ``roots``.

    A file is re-hashed only when its size or mtime changed, so repeat runs do
    not re-read the multi-gigabyte archive.
    """
    stats = IndexStats()
    started = time.perf_counter()
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    existing: dict[tuple[str, str], tuple[int, int, float | None, str | None]] = {}
    for row in conn.execute("SELECT id, size_bytes, mtime, sha256, source_root, rel_path FROM files"):
        existing[(row[4], row[5])] = (row[0], row[1], row[2], row[3])

    seen: set[tuple[str, str]] = set()

    for root in roots:
        base = root.path
        if not base.is_dir():
            stats.errors.append(f"source root missing: {base}")
            continue
        for dirpath, dirnames, filenames in _walk(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for fname in filenames:
                if fname in SKIP_FILES:
                    continue
                path = Path(dirpath) / fname
                rel = path.relative_to(base).as_posix()
                key = (str(base), rel)
                seen.add(key)
                stats.scanned += 1
                if limit and stats.scanned > limit:
                    break
                try:
                    st = path.stat()
                except OSError as exc:
                    stats.errors.append(f"stat failed {path}: {exc}")
                    continue

                file_type, product = _classify(rel, root.dataset)
                storm, canonical = _storm_from_rel(rel)

                prev = existing.get(key)
                changed = force or prev is None or prev[1] != st.st_size or (prev[2] or 0) != st.st_mtime

                digest = prev[3] if (prev and not changed and hash_files) else None
                if hash_files and (digest is None):
                    try:
                        digest = sha256_file(path)
                        stats.hashed += 1
                    except OSError as exc:
                        stats.errors.append(f"hash failed {path}: {exc}")

                # Column order must match the INSERT below exactly:
                # source_root, rel_path, abs_path, dataset, file_type, size_bytes,
                # sha256, mtime, storm_name, canonical_id, basin, acquisition_utc,
                # satellite, product, channels, imd_wind_kt, quality, partition,
                # experiment_id, model_id, provenance, indexed_at
                row = (
                    str(base), rel, str(path), root.dataset, file_type, st.st_size,
                    digest, st.st_mtime, storm, canonical, None, None, None,
                    product, None, None, None, None, None, None,
                    root.provenance, now,
                )
                if prev is None:
                    conn.execute(
                        "INSERT INTO files (source_root, rel_path, abs_path, dataset, file_type, "
                        "size_bytes, sha256, mtime, storm_name, canonical_id, basin, acquisition_utc, "
                        "satellite, product, channels, imd_wind_kt, quality, partition, experiment_id, "
                        "model_id, provenance, indexed_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        row,
                    )
                    stats.inserted += 1
                elif changed:
                    conn.execute(
                        "UPDATE files SET abs_path=?, dataset=?, file_type=?, size_bytes=?, sha256=?, "
                        "mtime=?, storm_name=?, product=?, provenance=?, indexed_at=? "
                        "WHERE source_root=? AND rel_path=?",
                        (row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[13], row[20], row[21],
                         str(base), rel),
                    )
                    stats.updated += 1
                else:
                    stats.unchanged += 1

    # Files that vanished from disk are reported, never silently deleted.
    for key in set(existing) - seen:
        stats.missing += 1

    conn.commit()
    stats.elapsed_sec = time.perf_counter() - started
    conn.execute(
        "INSERT INTO catalog_meta(key,value) VALUES('last_index', ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (now,),
    )
    conn.commit()
    return stats


def _walk(base: Path):
    import os

    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        yield dirpath, dirnames, filenames


def ingest_dataset_index(conn: sqlite3.Connection, index_path: Path) -> int:
    """Add one catalog row per observation from the dataset index.

    These rows carry the scientific metadata engineers actually filter by
    (storm, quality, IMD wind label, partition, product, acquisition time) that
    filenames alone cannot express.
    """
    import json

    if not index_path.is_file():
        return 0
    payload = json.loads(index_path.read_text(encoding="utf-8"))
    observations = payload.get("observations", [])
    models = payload.get("models", [])
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    inserted = 0

    for obs in observations:
        name = obs.get("storm") or ""
        rel = f"data/manifests/{index_path.name}::{obs.get('identifier')}"
        conn.execute(
            "INSERT OR IGNORE INTO files (source_root, rel_path, abs_path, dataset, file_type, "
            "size_bytes, sha256, mtime, storm_name, canonical_id, basin, acquisition_utc, satellite, "
            "product, channels, imd_wind_kt, quality, partition, experiment_id, model_id, provenance, "
            "indexed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                str(index_path.parent), rel, str(index_path), "insat3dr", "observation",
                0, obs.get("sha256"), None, name, name, obs.get("basin"),
                obs.get("acquisition_utc"), obs.get("satellite"), obs.get("product"),
                None, obs.get("imd_wind_kt"),
                obs.get("quality_status") or ("qualified" if obs.get("four_channel_ok") else "partial"),
                obs.get("partition"), None, None,
                "vayumarg_dataset_index.json", now,
            ),
        )
        inserted += 1

    for model in models:
        if not isinstance(model, dict):
            continue
        mid = model.get("model_id") or ""
        if not mid:
            continue
        conn.execute(
            "INSERT OR IGNORE INTO files (source_root, rel_path, abs_path, dataset, file_type, "
            "size_bytes, sha256, mtime, storm_name, canonical_id, basin, acquisition_utc, satellite, "
            "product, channels, imd_wind_kt, quality, partition, experiment_id, model_id, provenance, "
            "indexed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                str(index_path.parent), f"models::{mid}", str(index_path), "models", "model",
                0, model.get("sha256"), None, None, None, None, None, None, None, None, None, None,
                None, model.get("experiment_id"), mid, "vayumarg_dataset_index.json", now,
            ),
        )
        inserted += 1

    conn.commit()
    return inserted


def search(conn: sqlite3.Connection, query: str, *, limit: int = 50) -> list[dict[str, Any]]:
    """FTS5 full-text search across names, aliases and provenance."""
    try:
        rows = conn.execute(
            "SELECT f.* FROM files f JOIN files_fts m ON m.rowid = f.id "
            "WHERE files_fts MATCH ? ORDER BY rank LIMIT ?",
            (query, limit),
        ).fetchall()
    except sqlite3.OperationalError:
        rows = []
    return [dict(r) for r in rows]


def find(
    conn: sqlite3.Connection,
    *,
    storm: str | None = None,
    dataset: str | None = None,
    quality: str | None = None,
    model: str | None = None,
    file_type: str | None = None,
    product: str | None = None,
    min_wind_kt: float | None = None,
    text: str | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if storm:
        clauses.append("(canonical_id = ? OR storm_name = ? OR UPPER(canonical_id) LIKE ?)")
        params += [storm, storm, f"%{storm.upper()}%"]
    if dataset:
        clauses.append("dataset = ?")
        params.append(dataset)
    if quality:
        clauses.append("quality = ?")
        params.append(quality)
    if model:
        clauses.append("(model_id = ? OR rel_path LIKE ?)")
        params += [model, f"%{model}%"]
    if file_type:
        clauses.append("file_type = ?")
        params.append(file_type)
    if product:
        clauses.append("product = ?")
        params.append(product)
    if min_wind_kt is not None:
        clauses.append("imd_wind_kt >= ?")
        params.append(min_wind_kt)
    if text:
        clauses.append(
            "(UPPER(rel_path) LIKE ? OR UPPER(storm_name) LIKE ? OR UPPER(provenance) LIKE ?)"
        )
        like = f"%{text.upper()}%"
        params += [like, like, like]

    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        f"SELECT * FROM files {where} ORDER BY dataset, rel_path LIMIT ?", (*params, limit)
    ).fetchall()
    return [dict(r) for r in rows]
