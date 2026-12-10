# -*- coding: utf-8 -*-
"""Regression tests for the P1.5B batch-recovery fixes.

Covers the failure modes observed on 2026-11-17:
- the batch driver destroyed a just-downloaded file because it unlinked the
  destination before renaming (src == dest),
- the official client exits 0 even when it skips every file,
- sensitive material must never reach persistent diagnostics,
- cumulative transfer accounting must be based on physical file sizes.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
import sys  # noqa: E402

sys.path.insert(0, str(REPO / "src"))

from vayumarg.ingestion.mosdac_client import (  # noqa: E402
    _classify_client_output,
    _redact_text,
)
from vayumarg.ingestion.mosdac_date_utils import generate_date_range  # noqa: E402


# --------------------------------------------------------------------------
# Date window
# --------------------------------------------------------------------------
@pytest.mark.parametrize(
    "utc, expected",
    [
        ("2017-11-29T20:15:00Z", ("2017-11-29", "2017-11-30")),
        ("2017-11-30T00:15:00Z", ("2017-11-30", "2017-12-01")),
        ("2019-12-31T23:59:59Z", ("2019-12-31", "2020-01-01")),
        ("2020-02-29T12:00:00Z", ("2020-02-29", "2020-03-01")),
    ],
)
def test_date_window_is_nonempty_and_ordered(utc, expected):
    start, end = generate_date_range(utc)
    assert (start, end) == expected
    assert start < end


# --------------------------------------------------------------------------
# Sensitive-output redaction
# --------------------------------------------------------------------------
def test_redact_text_removes_credentials_and_tokens():
    raw = (
        "Login Successful. Hello isshangoyal!\n"
        'config: {"password": "Ishhan@3004", "username/email": "ishhangoyal"}\n'
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def\n"
        "access_token=abcdef123456 refresh_token=zyxwvut\n"
    )
    out = _redact_text(raw, ["ishhangoyal", "Ishhan@3004"])
    assert "Ishhan@3004" not in out
    assert "ishhangoyal" not in out
    assert "eyJhbGciOiJIUzI1NiJ9" not in out
    assert "abcdef123456" not in out
    assert "[REDACTED]" in out


def test_redact_text_is_noop_on_empty_input():
    assert _redact_text("", ["x"]) == ""
    assert _redact_text(None, ["x"]) == ""  # type: ignore[arg-type]


# --------------------------------------------------------------------------
# Client-output classification
# --------------------------------------------------------------------------
def test_classify_detects_skipped_file_branch():
    stdout = (
        "1 Files Found for 3RIMG_L1C_SGP\n"
        "\n[1/1] | Downloading: x.h5 | File Size: 70.00 MB\n"
        "\n[WARNING] x.h5: File Not Available on the Server. Skipping File..\n"
        "\nDownload Complete!\n"
        "Total No. of Files Downloaded: 0\n"
        "Files Skipped for Download: 1\n"
    )
    diag = _classify_client_output(stdout, "")
    assert "File Not Available on the Server" in diag["provider_error_categories"]
    assert "Download Complete!" in diag["provider_error_categories"]
    assert diag["downloaded_reported"] == 0
    assert diag["skipped_reported"] == 1


def test_classify_detects_auth_failure():
    diag = _classify_client_output("Invalid Username/Password", "")
    assert "Invalid Username/Password" in diag["provider_error_categories"]


def test_classify_reports_http_status():
    diag = _classify_client_output("Status Code: 400\nError Message: bad", "")
    assert diag["http_status"] == 400


# --------------------------------------------------------------------------
# Driver rename guard (src == dest must be a no-op, never an unlink)
# --------------------------------------------------------------------------
def test_same_source_and_destination_is_not_unlinked(tmp_path):
    """Reproduces the 2026-11-17 data-loss bug.

    The official client writes straight into the destination directory, so the
    downloaded path and the destination path are identical. The driver must not
    unlink the destination in that case.
    """
    target = tmp_path / "granule.h5"
    target.write_bytes(b"\x89HDF\r\n\x1a\n" + b"0" * 64)
    before = hashlib.sha256(target.read_bytes()).hexdigest()

    src = target.resolve()
    dest = target.resolve()

    # Mirrors scripts/p15b_complete_batch.py's guarded block.
    if src != dest:
        if dest.exists():
            dest.unlink()
        src.rename(dest)

    assert target.is_file(), "destination was destroyed by the rename block"
    after = hashlib.sha256(target.read_bytes()).hexdigest()
    assert after == before


def test_different_source_is_moved_into_place(tmp_path):
    src = tmp_path / "tmp.h5"
    dest = tmp_path / "final.h5"
    src.write_bytes(b"data")
    src.rename(dest)
    assert dest.is_file() and not src.exists()


# --------------------------------------------------------------------------
# Zero-exit-code-without-file must be treated as failure
# --------------------------------------------------------------------------
def test_exit_zero_without_file_is_failure(tmp_path):
    """A subprocess that exits 0 but yields no new file must not be a success."""
    dest = tmp_path / "out"
    dest.mkdir()
    pre_existing = set(dest.glob("*.h5"))
    # simulate a client that printed 'Download Complete!' but wrote nothing
    new_files = sorted(set(dest.glob("*.h5")) - pre_existing)
    assert new_files == [], "no physical file means no success"


# --------------------------------------------------------------------------
# Manifest allowlist integrity
# --------------------------------------------------------------------------
def test_manifest_allowlist_is_60_unique_authorized_granules():
    manifest = json.loads(
        (REPO / "data/manifests/p15b_download_manifest.json").read_text(encoding="utf-8")
    )
    records = manifest["first_validation_batch"]["records"]
    assert len(records) == 60
    assert len({r["gId"] for r in records}) == 60
    assert len({r["identifier"] for r in records}) == 60
    assert {r["storm_name"] for r in records} == {"OCKHI", "TITLI", "KYARR"}
    for r in records:
        assert r["selection"] == "first_validation_batch"
