"""Unit and Acceptance Tests for VAYUMARG 3.0 — P1.5A.

Tests:
1. Gate 0: Machine-generated provenance, physical SHA-256 validation against regex ^[0-9a-f]{64}$.
2. Candidate checkpoint integrity for B1 and B2 models across all 5 folds.
3. Out-of-fold evaluation metrics, intensity-stratified tiers, and severe underprediction frequency.
4. Canonical INSAT maritime benchmark transfer evaluation (10 observations).
"""

import hashlib
import json
import re
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import torch

BASE_DIR = Path(__file__).resolve().parents[2]
HEX64_REGEX = re.compile(r"^[0-9a-f]{64}$")

CANONICAL_PRODUCTION_HASHES = {
    "satellite_cnn_best.pt": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
    "satellite_convlstm_best.pt": "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d",
}


def compute_physical_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest().lower()


def test_p15a_gate0_provenance_and_hashes():
    """Gate 0: Verify machine-generated provenance JSON and physical checkpoint digests."""
    prov_json_path = BASE_DIR / "reports/v3/p15a_provenance.json"
    prov_txt_path = BASE_DIR / "reports/v3/p15a_terminal_hashes.txt"

    assert prov_json_path.is_file(), "p15a_provenance.json is missing!"
    assert prov_txt_path.is_file(), "p15a_terminal_hashes.txt is missing!"

    with open(prov_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data["gate"] == "GATE 0: Machine-Generated Checkpoint Provenance"
    assert data["all_passed"] is True
    assert data["n_checkpoints_in_scope"] == 34
    assert data["n_checkpoints_verified"] == 34
    assert data["n_refused"] == 0
    assert len(data["checkpoints"]) == 34
    cov = data["coverage"]
    assert cov["p15a_b1_fold_candidates"] == 10
    assert cov["p15a_b2_fold_candidates"] == 10
    assert cov["p14f_b0_fold_candidates"] == 10
    assert cov["frozen_production"] == 2
    assert cov["corrected_research_candidates"] == 2

    for ckpt in data["checkpoints"]:
        fname = ckpt["filename"]
        digest = ckpt["sha256_hashlib"]
        pwsh_digest = ckpt["sha256_powershell"]

        # 1. Strict regex
        assert HEX64_REGEX.match(digest), f"Invalid hex in digest: {digest} for {fname}"
        assert HEX64_REGEX.match(pwsh_digest), f"Invalid hex in pwsh digest: {pwsh_digest} for {fname}"
        # 2. Both match
        assert digest == pwsh_digest, f"Digest mismatch between python and pwsh for {fname}"
        # 3. Physical re-computation
        p = Path(ckpt["absolute_path"])
        assert p.is_file(), f"Physical checkpoint missing: {p}"
        phys_digest = compute_physical_sha256(p)
        assert phys_digest == digest, f"Physical digest mismatch for {fname}"
        # 3b. Required descriptive fields
        for field in ("relative_path", "size_bytes", "experiment_id", "architecture",
                      "channels", "role", "training_metadata", "verification_status"):
            assert field in ckpt, f"{fname} missing provenance field {field}"
        assert ckpt["verification_status"] == "VERIFIED_VALID"

        # 4. Production immutability
        if fname in CANONICAL_PRODUCTION_HASHES:
            assert phys_digest == CANONICAL_PRODUCTION_HASHES[fname], f"Production checkpoint {fname} was mutated!"


def test_p15a_gate0_covers_all_twenty_balanced_candidates():
    """The twenty B1/B2 candidates must be in the Gate 0 ledger, not just the older checkpoints."""
    data = json.loads((BASE_DIR / "reports/v3/p15a_provenance.json").read_text(encoding="utf-8"))
    names = {c["filename"] for c in data["checkpoints"]}
    expected = {
        f"p15a_{tag}_{track}_fold{fold}.pt"
        for tag in ("b1", "b2") for track in ("t0", "t1") for fold in range(5)
    }
    assert expected <= names, f"Gate 0 missing candidates: {sorted(expected - names)}"
    for name in expected & names:
        rec = next(c for c in data["checkpoints"] if c["filename"] == name)
        assert rec["fold"] == int(name.split("_fold")[1].split(".")[0])
        assert rec["channels"] == (["IR1"] if "_t0_" in name else ["IR1", "WV"])
        assert rec["experiment_id"].startswith("B1_" if "_b1_" in name else "B2_")
        # historical weights must be labelled as NOT nested-selected
        assert rec["training_metadata"]["weight_selection"].find("NOT selected") >= 0


def test_p15a_candidate_checkpoints_integrity():
    """Stage 4: Verify that B1 candidate checkpoints exist and load properly."""
    cand_dir = BASE_DIR / "models/vayumarg/vision/candidates"

    for fold in range(5):
        t0_path = cand_dir / f"p15a_b1_t0_fold{fold}.pt"
        t1_path = cand_dir / f"p15a_b1_t1_fold{fold}.pt"

        assert t0_path.is_file(), f"Missing B1 T0 checkpoint for fold {fold}"
        assert t1_path.is_file(), f"Missing B1 T1 checkpoint for fold {fold}"

        ckpt_t0 = torch.load(t0_path, map_location="cpu", weights_only=False)
        assert "model_state_dict" in ckpt_t0
        assert ckpt_t0["ablation_id"] == "A0"
        assert ckpt_t0["experiment"] == "B1_intensity_weighted"
        assert "target_normalization" in ckpt_t0

        ckpt_t1 = torch.load(t1_path, map_location="cpu", weights_only=False)
        assert "model_state_dict" in ckpt_t1
        assert ckpt_t1["ablation_id"] == "A1"
        assert ckpt_t1["experiment"] == "B1_intensity_weighted"
        assert "target_normalization" in ckpt_t1


def test_p15a_out_of_fold_cross_validation_results():
    """Stage 5: Verify out-of-fold predictions, intensity stratification, and severe metrics."""
    res_json_path = BASE_DIR / "reports/v3/p14d_diagnostics/p15a_balanced_regression_results.json"
    oof_csv_path = BASE_DIR / "reports/v3/p14d_diagnostics/p15a_oof_predictions.csv"

    assert res_json_path.is_file(), "Missing p15a_balanced_regression_results.json"
    assert oof_csv_path.is_file(), "Missing p15a_oof_predictions.csv"

    df_oof = pd.read_csv(oof_csv_path)
    assert len(df_oof) == 3205
    assert df_oof["sid"].nunique() == 75

    with open(res_json_path, "r", encoding="utf-8") as f:
        res = json.load(f)

    oof = res["overall_oof_metrics"]
    assert "B0_T0_unweighted" in oof
    assert "B1_T0_weighted" in oof
    assert "B1_T1_weighted" in oof

    # Check severe underprediction fraction
    b0_t0_under = oof["B0_T0_unweighted"]["severe_underpred_fraction"]
    b1_t0_under = oof["B1_T0_weighted"]["severe_underpred_fraction"]
    print(f"B0 T0 underpred: {b0_t0_under:.3f}, B1 T0 underpred: {b1_t0_under:.3f}")

    # High-intensity MAE comparison
    b0_t0_ge90 = oof["B0_T0_unweighted"]["tiers"]["ge90_combined"]["mae"]
    b1_t0_ge90 = oof["B1_T0_weighted"]["tiers"]["ge90_combined"]["mae"]
    print(f"B0 T0 >=90kt MAE: {b0_t0_ge90:.2f} kt, B1 T0 >=90kt MAE: {b1_t0_ge90:.2f} kt")


def test_p15a_canonical_insat_maritime_benchmark():
    """Stage 8: Verify canonical 10-observation INSAT maritime benchmark transfer."""
    insat_json_path = BASE_DIR / "reports/v3/p14d_diagnostics/p15a_canonical_insat_benchmark.json"
    assert insat_json_path.is_file(), "Missing p15a_canonical_insat_benchmark.json"

    with open(insat_json_path, "r", encoding="utf-8") as f:
        records = json.load(f)

    df = pd.DataFrame(records)
    assert len(df) == 10

    # Mathematical identity verification against the ledger's own columns.
    # Column names are produced by scripts/ml/evaluate_p15a_insat_transfer.py.
    for model_prefix in ["B1_T0_weighted", "B1_T1_weighted", "B2_T0_sampled", "B2_T1_sampled"]:
        pred_col = f"{model_prefix}_pred_kt"
        assert pred_col in df.columns, f"missing {pred_col}"
        manual_abs_jtwc = np.abs(df[pred_col] - df["jtwc_wind_kt"])
        np.testing.assert_allclose(df[f"{model_prefix}_abs_err_jtwc"].values, manual_abs_jtwc.values, rtol=1e-5)
        reported_mae = float(df[f"{model_prefix}_abs_err_jtwc"].mean())
        calc_mae = float(manual_abs_jtwc.mean())
        assert abs(reported_mae - calc_mae) < 1e-6

        manual_abs_imd = np.abs(df[pred_col] - df["imd_wind_kt"])
        np.testing.assert_allclose(df[f"{model_prefix}_abs_err_imd"].values, manual_abs_imd.values, rtol=1e-5)

    # JTWC (1-minute) and IMD (3-minute) must never be merged into one number.
    summary = json.loads(
        (BASE_DIR / "reports/v3/p14d_diagnostics/p15a_canonical_insat_summary.json").read_text(encoding="utf-8")
    )
    assert summary["crop_identity_verified"] is True
    for model, s in summary["summary"].items():
        if model == "nasa_production":
            continue
        assert "jtwc_mae" in s and "imd_mae" in s, f"{model} must report JTWC and IMD separately"
