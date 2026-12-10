"""E3C-R2 Gate 4 Regression Test Matrix: Scan-Time Causality, Provenance, and Archival Compatibility."""

from __future__ import annotations

import h5py
import numpy as np
from fastapi.testclient import TestClient

from vayumarg.api.app import app
from vayumarg.ml.experimental_e2 import EXPC_MODEL_ID, get_insat_scan_metadata
from vayumarg.services.cyclone_service import CROPS_DIR


def test_gate4_1_and_2_l1b_missing_or_nominal_scan_end_rejected_in_issuance_mode() -> None:
    """Tests 1 & 2: L1B_STD crop without MEASURED_SOURCE scan end -> 422 SCAN_END_UNVERIFIED."""
    meta = get_insat_scan_metadata(CROPS_DIR / "BIPARJOY_20230612_2058_MULTICHANNEL.h5", None)
    assert meta["metadata_provenance_status"] == "UNVERIFIED"
    assert meta["scan_end_time_utc"] is None

    with TestClient(app) as client:
        r = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "satellite_cnn",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        })
        assert r.status_code == 422
        d = r.json()["detail"]
        assert d["status"] == "SCAN_END_UNVERIFIED"
        assert d["metadata_provenance_status"] == "INFERRED_NOMINAL"
        assert d["requested_model_id"] == "satellite_cnn"
        assert d["satellite_asset_ref"] == "BIPARJOY_20230612_2058_MULTICHANNEL.h5"


def test_gate4_3_l1b_retrospective_allowed_for_satellite_cnn() -> None:
    """Test 3: L1B_STD without measured scan end is allowed in RETROSPECTIVE_IMAGE_ANALYSIS for satellite_cnn."""
    with TestClient(app) as client:
        r = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "satellite_cnn",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        })
        assert r.status_code == 200
        j = r.json()
        assert j["availability_status"] == "RETROSPECTIVE_ARCHIVAL_ANALYSIS"
        assert j["metadata_provenance_status"] == "INFERRED_NOMINAL"
        assert j["scan_end_time_utc"] is None
        assert j["acquisition_metadata"]["nominal_filename_time_utc"] == "2023-06-12T20:58:00+00:00"
        assert j["prediction_knots"] == 70.1


def test_gate4_4_5_and_8_genuine_l1c_measured_scan_end_and_expc() -> None:
    """Tests 4, 5 & 8: Genuine ASANI L1C_SGP accepted when scan_end <= T0, rejected when > T0."""
    with TestClient(app) as client:
        # Accepted at 06:30Z (measured scan end 06:07:10Z)
        r_ok = client.post("/v1/analysis", json={
            "storm_identifier": "ASANI",
            "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
            "model_id": EXPC_MODEL_ID,
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2022-05-08T06:30:00Z",
        })
        assert r_ok.status_code == 200
        j_ok = r_ok.json()
        assert j_ok["metadata_provenance_status"] == "MEASURED_SOURCE"
        assert j_ok["scan_end_time_utc"] == "2022-05-08T06:07:10+00:00"
        assert j_ok["prediction_knots"] == 37.9
        assert j_ok["acquisition_metadata"]["ingestion_availability"] == "UNVERIFIED"

        # Rejected at 06:05Z (before 06:07:10Z scan end)
        r_fut = client.post("/v1/analysis", json={
            "storm_identifier": "ASANI",
            "satellite_asset_ref": "ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5",
            "model_id": EXPC_MODEL_ID,
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2022-05-08T06:05:00Z",
        })
        assert r_fut.status_code == 422
        assert r_fut.json()["detail"]["status"] == "FUTURE_FRAME_REJECTED"


def test_gate4_6_client_timestamp_cannot_override_unverified_scan_end() -> None:
    """Test 6: Client-supplied observation_time_utc cannot bypass SCAN_END_UNVERIFIED."""
    with TestClient(app) as client:
        r = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "observation_time_utc": "2023-06-12T21:00:00Z",
            "model_id": "satellite_cnn",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        })
        assert r.status_code == 422
        assert r.json()["detail"]["status"] == "SCAN_END_UNVERIFIED"


def test_gate4_7_expc_on_l1b_fails_closed() -> None:
    """Test 7: ExpC on L1B_STD fails closed with INCOMPATIBLE_INPUT."""
    with TestClient(app) as client:
        r = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
            "model_id": EXPC_MODEL_ID,
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        })
        assert r.status_code == 422
        assert r.json()["detail"]["status"] == "INCOMPATIBLE_INPUT"


def test_gate4_9_and_10_default_model_and_module_b_leakage() -> None:
    """Tests 9 & 10: Default satellite_cnn preserved and Module B causal prefix intact."""
    with TestClient(app) as client:
        r = client.post("/v1/analysis", json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "analysis_mode": "RETROSPECTIVE_IMAGE_ANALYSIS",
        })
        assert r.status_code == 200
        assert r.json()["executed_model_id"] == "satellite_cnn"

        r_st = client.get("/v1/storms/BIPARJOY", params={"up_to_time_utc": "2023-06-08T00:00:00Z"})
        assert r_st.status_code == 200
        assert r_st.json()["summary_scope"] == "CAUSAL_PREFIX"
