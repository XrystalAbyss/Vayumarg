# -*- coding: utf-8 -*-
"""P1.5D-A - the ephemeral MOSDAC client copy must actually be resume-hardened.

Regression guard: the wrapper computes the patched client text, but if
``dest_script.write_text`` is ever dropped the hardening is silently discarded
and every download reverts to the upstream delete-and-restart behaviour.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from vayumarg.ingestion.mosdac_client import SecureMOSDACDownloader


def _fake_search(monkeypatch, identifier: str) -> None:
    res = MagicMock()
    res.total_results = 1
    res.total_size_mb = 80.0
    res.entries = [MagicMock(record_id="14676283", identifier=identifier, file_size_mb=80.0)]
    monkeypatch.setattr(
        "vayumarg.ingestion.mosdac_client.MOSDACSearchClient.search", lambda *a, **k: res
    )


def test_ephemeral_client_copy_is_resume_hardened(tmp_path, monkeypatch):
    _fake_search(monkeypatch, "3RIMG_27NOV2024_1815_L1C_SGP_V01R00.h5")
    captured: dict[str, str] = {}

    def fake_run(cmd, *args, **kwargs):
        script = Path([c for c in cmd if str(c).endswith("mdapi.py")][0])
        captured["text"] = script.read_text(encoding="utf-8")
        proc = MagicMock()
        proc.returncode = 0
        proc.stdout = "Download Complete!"
        proc.stderr = ""
        return proc

    monkeypatch.setattr(subprocess, "run", fake_run)

    downloader = SecureMOSDACDownloader()
    target = tmp_path / "dl"
    target.mkdir()
    # the fake subprocess writes no file, so the call returns an empty list
    downloader.execute_bounded_download(
        username="u",
        password="p",
        dataset_id="3RIMG_L1C_SGP",
        start_time="2024-11-27",
        end_time="2024-11-28",
        download_target_dir=target,
        granule_id="14676283",
    )

    text = captured["text"]
    assert "# Range-resume hardening" in text, "resume hardening missing from the client copy"
    assert "Deleting and Restarting" not in text, "upstream delete-and-restart still present"
    assert "os.remove(tmp_file_path)" not in text, "partial payload would be deleted"
    assert "_expected_total = (_resume_bytes + total_size)" in text, "206 remaining-length guard missing"
    assert "if not tmp_file_path and file_path:" in text, "first-attempt resume missing"


def test_hardening_is_idempotent():
    from vayumarg.ingestion.mosdac_client import _apply_resume_hardening

    src = (
        Path(__file__).resolve().parents[2]
        / "data/tools/mosdac_client/extracted/mdapi.py"
    ).read_text(encoding="utf-8")
    once = _apply_resume_hardening(src)
    assert _apply_resume_hardening(once) == once
