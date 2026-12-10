"""Gate D0.3/D0.8 Regression Tests for Repaired MOSDAC Downloader."""

from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "d0"))

import mosdac_batch_acquire as dl  # noqa: E402


def test_part_file_never_treated_as_valid(tmp_path: Path) -> None:
    part = tmp_path / "3RIMG_01DEC2017_0245_L1C_SGP_V01R00.h5.part"
    part.write_bytes(b"\x89HDF\r\n\x1a\n" + b"0" * 1024)
    ok, channels, reason = dl.verify_insat_hdf5(part)
    assert not ok
    assert reason == "incomplete_part_file"


def test_same_path_guard_preserves_file(tmp_path: Path) -> None:
    f = tmp_path / "granule.h5"
    f.write_bytes(b"payload")
    out = dl.safe_move_if_needed(f, f)
    assert out == f.resolve()
    assert f.is_file() and f.read_bytes() == b"payload"


def test_auth_failure_stops_immediately_without_retry() -> None:
    mock_dl = MagicMock()
    mock_dl.execute_bounded_download.side_effect = PermissionError("401 Invalid credentials")
    with pytest.raises(PermissionError):
        dl.download_granule_with_backoff(
            downloader=mock_dl,
            username="u",
            password="p",
            dataset_id="3RIMG_L1C_SGP",
            start_time="2017-11-29",
            end_time="2017-11-30",
            dest_dir=Path("."),
            granule_id="5613062",
            max_attempts=5,
            base_backoff_sec=0.01,
        )
    assert mock_dl.execute_bounded_download.call_count == 1
