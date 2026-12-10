"""Phase E2.1 — Acceptance & Regression Tests (Gates 1, 2, 3, 5)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.api.server import app  # noqa: E402
from vayumarg.database.engine import DBUnavailableError, get_db_session  # noqa: E402
from vayumarg.services.replay_service import ReplayService  # noqa: E402


def test_biparjoy_2358_rejected_at_0000z_and_unverified_2058_not_promoted() -> None:
    """Gate 1 (E3C-R2 reconciled): 2358 scan ends at 00:02:47Z (FUTURE_FRAME_REJECTED), while 2058/1758 lack measured scan end (SCAN_END_UNVERIFIED)."""
    res = ReplayService.get_replay_step("BIPARJOY", "2023-06-13T00:00:00Z", model_id="track_hybrid_residual")
    mod_a = res["module_a"]
    rejected_by_name = {r["crop_filename"]: r["rejection_reason"] for r in mod_a.get("rejected_future_crops", [])}
    assert rejected_by_name.get("BIPARJOY_20230612_2358_MULTICHANNEL.h5") == "FUTURE_OR_INCOMPLETE_SCAN_AT_T0"
    assert rejected_by_name.get("BIPARJOY_20230612_2058_MULTICHANNEL.h5") == "SCAN_END_UNVERIFIED"
    assert rejected_by_name.get("BIPARJOY_20230612_1758_MULTICHANNEL.h5") == "SCAN_END_UNVERIFIED"

    # Archival L1B processing remains available in RETROSPECTIVE_IMAGE_ANALYSIS
    client = TestClient(app)
    r_arch = client.post("/v1/analysis", json={
        "storm_identifier": "BIPARJOY",
        "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
        "model_id": "satellite_cnn",
        "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
    })
    assert r_arch.status_code == 200
    assert r_arch.json()["availability_status"] == "RETROSPECTIVE_ARCHIVAL_ANALYSIS"


def test_remal_scan_end_causality_preserved() -> None:
    """Gate 1: REMAL_20240526_1802 scan ends at 18:07:16Z -> rejected at 18:02Z, accepted at 18:10Z."""
    r1 = ReplayService.get_replay_step("REMAL", "2024-05-26T18:02:00Z", model_id="track_hybrid_residual")
    assert r1["module_a"]["causal_status"] == "FUTURE_FRAME_REJECTED"
    r2 = ReplayService.get_replay_step("REMAL", "2024-05-26T18:10:00Z", model_id="track_hybrid_residual")
    assert r2["module_a"]["causal_status"] == "AVAILABLE_HISTORICAL_FRAME"


def test_offline_cache_only_flag_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    """Gate 3: VAYUMARG_OFFLINE_CACHE_ONLY=1 bypasses PostgreSQL immediately."""
    monkeypatch.setenv("VAYUMARG_OFFLINE_CACHE_ONLY", "1")
    with pytest.raises(DBUnavailableError):
        with get_db_session():
            pass


def test_v1_health_ready_and_scientific_invariants() -> None:
    """Gate 5: Verify /v1/health READY and no future observations in historical replay."""
    client = TestClient(app)
    h = client.get("/v1/health").json()
    assert h["modules"]["module_a"]["status"] == "READY"
    assert h["modules"]["module_a"]["checkpoint_verified"] is True

    step = client.post("/api/replay/step", json={
        "storm_name": "BIPARJOY",
        "issue_time_utc": "2023-06-13T00:00:00Z",
        "model_id": "track_hybrid_residual",
    }).json()
    for obs in step["historical_track"]:
        assert obs["observation_time_utc"] <= "2023-06-13T00:00:00+00:00"
