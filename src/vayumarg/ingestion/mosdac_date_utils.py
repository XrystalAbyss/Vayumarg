"""Utility helpers for MOSDAC date-range construction.

The official MOSDAC catalog API expects a non-empty interval for
`startTime` and `endTime`.  The batch driver previously passed the same
date for both values, which produced an empty interval and a `400` error.
This module centralises the generation of a valid, non‑empty interval
that covers the full acquisition date of a granule.

Convention (per the owner's notes):
- start_time: acquisition date at 00:00:00 UTC
- end_time  : the following day at 00:00:00 UTC
"""


import datetime
from datetime import timedelta, timezone
from pathlib import Path
from typing import Tuple


def generate_date_range(utc_str: str) -> Tuple[str, str]:
    """Return a (start_time, end_time) pair for a UTC acquisition timestamp.

    The official MOSDAC API expects *date-only* strings (``YYYY-MM-DD``)
    for ``startTime`` and ``endTime``.  This helper therefore returns the
    acquisition date at ``00:00:00Z`` and the *following* day as
    ``YYYY-MM-DD`` strings.

    Parameters
    ----------
    utc_str : str
        ISO‑8601 UTC timestamp, e.g. ``"2017-11-29T00:14:00Z"``.

    Returns
    -------
    Tuple[str, str]
        ``(start_time, end_time)`` where each is a ``YYYY-MM-DD`` string.
        The interval is guaranteed to be non‑empty (start < end).
    """
    # Normalise the trailing "Z" and parse to a timezone‑aware datetime.
    dt = datetime.datetime.fromisoformat(utc_str.replace("Z", "+00:00"))
    # Ensure we are working in UTC.
    dt = dt.astimezone(timezone.utc)

    # Start: the acquisition date at midnight UTC.
    start = dt.date().isoformat()
    # End: the following day (still just a date – matches API expectations).
    end = (dt.date() + timedelta(days=1)).isoformat()
    return start, end
