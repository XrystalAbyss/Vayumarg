"""
Unit test asserting strict storm-disjoint partitioning and causal invariants for Phase V4.0.
"""
import json
import pytest
from pathlib import Path

CANONICAL_ROOT = Path(__file__).resolve().parent.parent.parent

def test_module_a_storm_disjointness():
    splits_file = CANONICAL_ROOT / "reports/scientific/v4/FROZEN_SPLITS.json"
    assert splits_file.exists(), "FROZEN_SPLITS.json not found"
    
    with open(splits_file) as f:
        splits = json.load(f)
    
    # NASA Benchmark
    nasa = splits["module_a"]["nasa_cyclone_benchmark"]
    train_s = set(nasa["train_storms"])
    val_s = set(nasa["val_storms"])
    test_s = set(nasa["test_storms"])
    
    assert len(train_s & val_s) == 0, f"Train-Val storm leakage detected: {train_s & val_s}"
    assert len(train_s & test_s) == 0, f"Train-Test storm leakage detected: {train_s & test_s}"
    assert len(val_s & test_s) == 0, f"Val-Test storm leakage detected: {val_s & test_s}"
    assert len(test_s) == 5
    assert nasa["counts"]["test_samples"] == 414

    # TCIR NIO
    tcir = splits["module_a"]["tcir_nio_benchmark"]
    t_train = set(tcir["train_storms"])
    t_val = set(tcir["val_storms"])
    t_test = set(tcir["test_storms"])
    assert len(t_train & t_val) == 0
    assert len(t_train & t_test) == 0
    assert len(t_val & t_test) == 0
    assert len(t_test) == 12

def test_module_b_temporal_causality():
    leakage_file = CANONICAL_ROOT / "reports/scientific/v4/LEAKAGE_TEST_RESULTS.json"
    assert leakage_file.exists(), "LEAKAGE_TEST_RESULTS.json not found"
    
    with open(leakage_file) as f:
        res = json.load(f)
    
    assert res["all_leakage_tests_passed"] is True
    mod_b = res["checks"]["module_b_ibtracs"]
    assert mod_b["status"] == "PASS"
    assert mod_b["feature_shape_valid"] is True
    assert mod_b["nan_feature_count"] == 0
    assert mod_b["feature_target_leakage_detected"] is False
    assert mod_b["test_sequence_windows"] == 1216
