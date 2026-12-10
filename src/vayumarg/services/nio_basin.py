"""Authoritative North Indian Ocean sub-basin resolution.

The historical archive stores ``primary_basin`` coarsely as
``"North Indian Ocean (NI)"`` for every storm, which makes an
Arabian-Sea / Bay-of-Bengal filter useless.  The NOAA IBTrACS v04r01
source carries the authoritative ``SUBBASIN`` code (``AS`` / ``BB``) per
observation, so the per-storm sub-basin is resolved from that source
rather than guessed from a longitude threshold.

Nothing here invents a basin: if the source CSV is absent or a SID is
unknown, the coarse value is returned unchanged.
"""

from __future__ import annotations

import csv
import threading
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CSV = REPO_ROOT / "data" / "raw" / "ibtracs_ni_v04r01.csv"

_AS = {"AS": "Arabian Sea (AS)", "ARB": "Arabian Sea (AS)"}
_BB = {"BB": "Bay of Bengal (BB)", "BOB": "Bay of Bengal (BB)"}
_CODES = {**_AS, **_BB}

_lock = threading.Lock()
_cache: dict[str, str] | None = None


def _load(csv_path: Path = DEFAULT_CSV) -> dict[str, str]:
    """Return SID -> sub-basin code from the IBTrACS source, majority vote."""
    votes: dict[str, dict[str, int]] = {}
    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.DictReader(fh):
            sid = (row.get("SID") or "").strip()
            sub = (row.get("SUBBASIN") or "").strip().upper()
            if not sid or sub not in _CODES:
                continue
            bucket = votes.setdefault(sid, {})
            bucket[sub] = bucket.get(sub, 0) + 1
    return {sid: max(c, key=lambda k: c[k]) for sid, c in votes.items() if c}


def subbasin_map(csv_path: Path = DEFAULT_CSV) -> dict[str, str]:
    global _cache
    if _cache is None:
        with _lock:
            if _cache is None:
                try:
                    _cache = _load(csv_path)
                except OSError:
                    _cache = {}
    return _cache


def refine_basin(primary_basin: str | None, sid: str | None) -> str:
    """Return a fine NIO sub-basin when the authoritative source has one.

    Only refines the coarse ``"North Indian Ocean (NI)"`` label; any basin
    that is already specific is left untouched.
    """
    coarse = (primary_basin or "").strip()
    if coarse and "North Indian Ocean" not in coarse:
        return coarse
    code = subbasin_map().get((sid or "").strip())
    return _CODES.get(code, coarse) if code else coarse
