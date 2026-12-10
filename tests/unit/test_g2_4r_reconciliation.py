"""
VAYUMARG v3.0 - Unit & Regression Suite for Milestone G2.4R
Tests:
  1. Module B population metrics parity (1,216 windows across 51 test storms)
  2. CNN intensity reconciliation (Biparjoy T1 vs T3, Amphan T1 vs T3)
  3. Cyclone FANI held-out demonstration and partition isolation
  4. Authoritative Authentic INSAT Sample Ledger integrity
  5. INSAT expansion feasibility study compliance
"""
import pytest
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

def test_module_b_reconciliation_breakdown_exists():
    path = PROJECT_ROOT / "reports/v3/G2_4R_MODULE_B_BREAKDOWN.json"
    assert path.exists(), f"Missing breakdown artifact: {path}"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    assert data["metadata"]["total_windows"] == 1216
    assert data["metadata"]["active_test_storms"] == 51
    
    # Check sample-weighted mean
    s = data["sample_weighted_mean"]
    assert s["+6h"]["b1_geodesic_km"] == 35.32
    assert s["+6h"]["b2_gru_km"] == 42.19
    assert s["+6h"]["b3_hybrid_km"] == 33.31

    assert s["+12h"]["b1_geodesic_km"] == 78.27
    assert s["+12h"]["b2_gru_km"] == 89.77
    assert s["+12h"]["b3_hybrid_km"] == 70.62

    assert s["+24h"]["b1_geodesic_km"] == 180.49
    assert s["+24h"]["b2_gru_km"] == 239.35
    assert s["+24h"]["b3_hybrid_km"] == 158.06

def test_cnn_biparjoy_and_amphan_reconciliation():
    path = PROJECT_ROOT / "data/manifests/p13e_module_a_benchmark_manifest.json"
    assert path.exists(), f"Missing manifest: {path}"
    with open(path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    
    obs_map = {row["case_id"]: row for row in manifest.get("detailed_observations", [])}
    
    # Biparjoy T1 vs T3
    assert "BIPARJOY_T1" in obs_map
    assert obs_map["BIPARJOY_T1"]["predicted_native_wind_kt"] == 72.4
    assert obs_map["BIPARJOY_T1"]["predicted_category_name"] == "Very Severe Cyclonic Storm (64-89 kt)"

    assert "BIPARJOY_T3" in obs_map
    assert obs_map["BIPARJOY_T3"]["predicted_native_wind_kt"] == 80.3
    assert obs_map["BIPARJOY_T3"]["predicted_category_name"] == "Extremely Severe / Super Cyclone (>=90 kt)"
    assert obs_map["BIPARJOY_T3"]["dual_head_agreement"] is False

    # Amphan T1 vs T3
    assert "AMPHAN_T1" in obs_map
    assert obs_map["AMPHAN_T1"]["predicted_native_wind_kt"] == 79.7

    assert "AMPHAN_T3" in obs_map
    assert obs_map["AMPHAN_T3"]["predicted_native_wind_kt"] == 76.1

def test_fani_held_out_demonstration_artifact():
    path = PROJECT_ROOT / "reports/v3/G2_4R_FANI_HELD_OUT_DEMONSTRATION.json"
    assert path.exists(), f"Missing FANI demonstration artifact: {path}"
    with open(path, "r", encoding="utf-8") as f:
        fani = json.load(f)
    
    assert fani["storm_name"] == "FANI"
    assert fani["sid"] == "2019116N02090"
    assert "TEST" in fani["split_partition"]

    # Verify B3 outperforms B1 and B0 at all horizons
    for h in ["+6h", "+12h", "+24h"]:
        h_data = fani["horizons"][h]
        b0_err = h_data["b0_stationary"]["error_km"]
        b1_err = h_data["b1_geodesic"]["error_km"]
        b3_err = h_data["b3_hybrid"]["error_km"]
        assert b3_err < b1_err, f"Hybrid {b3_err} not lower than Geodesic {b1_err} at {h}"
        assert b3_err < b0_err, f"Hybrid {b3_err} not lower than Stationary {b0_err} at {h}"

def test_authentic_insat_sample_ledger():
    path = PROJECT_ROOT / "reports/v3/G2_4R_AUTHENTIC_INSAT_SAMPLE_LEDGER.json"
    assert path.exists(), f"Missing ledger artifact: {path}"
    with open(path, "r", encoding="utf-8") as f:
        ledger = json.load(f)
    
    catalog = ledger["cyclone_catalog"]
    assert "BIPARJOY_2023" in catalog
    assert "AMPHAN_2020" in catalog
    assert "FANI_2019" in catalog
    assert "REMAL_2024" in catalog
    assert "DANA_2024" in catalog

    assert catalog["BIPARJOY_2023"]["available_frames"] == 4
    assert catalog["AMPHAN_2020"]["available_frames"] == 4
    assert catalog["DANA_2024"]["frames"][0]["status"] == "VERIFIED_AUTHENTIC_BUT_INELIGIBLE_FOR_MARITIME_SCORECARDS"

def test_insat_expansion_feasibility_study_exists():
    path = PROJECT_ROOT / "reports/v3/G2_4R_INSAT_EXPANSION_FEASIBILITY.md"
    assert path.exists(), f"Missing feasibility document: {path}"
    text = path.read_text(encoding="utf-8")
    assert "30 to 50 North Indian Ocean" in text
    assert "3RIMG_L1B_STD" in text
    assert "LUT Lower-Bound Clamping" in text
