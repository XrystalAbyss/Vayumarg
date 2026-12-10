"""Gates 0-3: Freeze Execution Environment, Confirm 5-Storm Test Cohort, Lock Protocol & Sensitivity Views."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import h5py
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
M4B_DIR = REPO / "reports/evaluation_sprint/M4B"
M5A_DIR = REPO / "reports/evaluation_sprint/M5A"
M5B_DIR = REPO / "reports/evaluation_sprint/M5B"
M5B_DIR.mkdir(parents=True, exist_ok=True)

M5A_CSV = REPO / "data/processed/datasets_m5a/dataset_a_insat_m5a_splits.csv"
M5A_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m5a.h5"
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
M3_A3_CKPT = REPO / "models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt"

EXPECTED_TEST_STORMS = {
    "2026299N16089": "ARNAB",
    "2020153N13072": "NISARGA",
    "2018314N12093": "GAJA",
    "2017147N14087": "MORA",
    "2018136N11054": "SAGAR",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_cmd(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def is_ancestor(commit: str) -> bool:
    rc = subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=REPO).returncode
    return rc == 0


def main() -> None:
    head = git_cmd("rev-parse", "HEAD")
    branch = git_cmd("rev-parse", "--abbrev-ref", "HEAD")
    m5a_commit = "588e1d5abd1193f70f346883bc1e455133762456"
    m4b_commit = "a7260f7c9efdb50efb08c841742c15a3cbd15898"
    assert is_ancestor(m5a_commit), f"M5A commit {m5a_commit} is not an ancestor of HEAD"
    assert is_ancestor(m4b_commit), f"M4B commit {m4b_commit} is not an ancestor of HEAD"

    # Load frozen contracts
    selected = json.loads((M4B_DIR / "SELECTED_CANDIDATES.json").read_text(encoding="utf-8"))
    ancestry = json.loads((M4B_DIR / "MODEL_ANCESTRY.json").read_text(encoding="utf-8"))
    holdout_lock = json.loads((M4B_DIR / "HOLDOUT_LOCK.json").read_text(encoding="utf-8"))
    pre_reg = json.loads((M5A_DIR / "EVALUATION_PRE_REGISTRATION.json").read_text(encoding="utf-8"))
    corpus = json.loads((M5A_DIR / "NEW_SATELLITE_CORPUS.json").read_text(encoding="utf-8"))

    # Verify checkpoints
    ckpt_checks: dict[str, dict[str, Any]] = {}
    for mid, mdata in selected["selected"].items():
        short = "ExpB" if mid.startswith("ExpB_") else "ExpC"
        for s_info in mdata["finalist_seeds"]:
            p = REPO / s_info["checkpoint"]
            actual_sha = sha256_file(p)
            expected_sha = s_info["checkpoint_sha256"]
            assert actual_sha == expected_sha, f"SHA mismatch for {p}: {actual_sha} != {expected_sha}"
            key = f"{short}_seed{s_info['seed']}"
            ckpt_checks[key] = {
                "model_id": mid,
                "seed": int(s_info["seed"]),
                "path": s_info["checkpoint"].replace("\\", "/"),
                "expected_sha256": expected_sha,
                "actual_sha256": actual_sha,
                "match": True,
            }

    m3_expected = ancestry["m3_parent_checkpoints"]["m3_a3_resnet18_ir1_wv_seed42"]
    m3_actual = sha256_file(M3_A3_CKPT)
    assert m3_actual == m3_expected, f"M3 A3 SHA mismatch: {m3_actual} != {m3_expected}"
    ckpt_checks["M3_A3_seed42"] = {
        "model_id": "M3_A3_resnet18_ir1_wv_seed42",
        "seed": 42,
        "path": "models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt",
        "expected_sha256": m3_expected,
        "actual_sha256": m3_actual,
        "match": True,
    }

    # Verify datasets
    h5_actual = sha256_file(M5A_H5)
    assert h5_actual == corpus["h5_sha256"], f"M5A H5 SHA mismatch: {h5_actual} != {corpus['h5_sha256']}"
    ibtracs_sha = sha256_file(IBTRACS_CSV)
    assert ibtracs_sha.startswith("6e0dd2dd"), f"IBTrACS SHA unexpected: {ibtracs_sha}"
    ibtracs_mtime = datetime.fromtimestamp(IBTRACS_CSV.stat().st_mtime, tz=timezone.utc).isoformat()

    # Verify Gate 1 cohort
    df = pd.read_csv(M5A_CSV)
    te = df[df["split"] == "test"].copy().reset_index(drop=True)
    assert len(te) == 50, f"Expected 50 test crops, got {len(te)}"
    assert len(te["source_file"].unique()) == 50, "Duplicate source_file in test crops"
    storm_counts = te.groupby("storm_id")["storm_name"].agg(["count", "first"]).to_dict(orient="index")
    assert set(storm_counts.keys()) == set(EXPECTED_TEST_STORMS.keys()), f"Storm IDs mismatch: {storm_counts}"
    for sid, sname in EXPECTED_TEST_STORMS.items():
        assert storm_counts[sid]["count"] == 10, f"Expected 10 crops for {sid}, got {storm_counts[sid]['count']}"
        assert storm_counts[sid]["first"] == sname, f"Storm name mismatch for {sid}"
    assert int((te["usa_wind_kt"] > 0).sum()) == 50, "Expected 50/50 valid USA_WIND > 0"
    ge64_all = int((te["usa_wind_kt"] >= 64).sum())
    ge64_no_arnab = int(((te["usa_wind_kt"] >= 64) & (te["storm_name"] != "ARNAB")).sum())
    assert ge64_all == 21, f"Expected 21 >=64 kt labels, got {ge64_all}"
    assert ge64_no_arnab == 16, f"Expected 16 >=64 kt labels excl ARNAB, got {ge64_no_arnab}"

    # Verify HDF5 crop count & shape
    with h5py.File(M5A_H5, "r") as hf:
        h5_shape = list(hf["crops"].shape)
    assert h5_shape == [69, 201, 201, 6], f"Unexpected HDF5 crop shape: {h5_shape}"

    # Look up TRACK_TYPE in IBTrACS v04r01
    ib = pd.read_csv(IBTRACS_CSV, skiprows=[1], low_memory=False, usecols=["SID", "TRACK_TYPE"])
    track_types: dict[str, list[str]] = {}
    for sid in EXPECTED_TEST_STORMS:
        vals = sorted(ib.loc[ib["SID"] == sid, "TRACK_TYPE"].dropna().unique().tolist())
        track_types[sid] = vals
    assert track_types["2026299N16089"] == ["PROVISIONAL"], f"ARNAB TRACK_TYPE unexpected: {track_types['2026299N16089']}"

    preflight = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "preflight_passed": True,
        "git": {
            "branch": branch,
            "head_commit": head,
            "m5a_frozen_commit": m5a_commit,
            "m5a_is_ancestor": True,
            "m4b_frozen_commit": m4b_commit,
            "m4b_is_ancestor": True,
            "note": "HEAD includes E3A acceptance commit on top of frozen M5A commit; no model/dataset files modified.",
        },
        "checkpoints_verified": ckpt_checks,
        "datasets_verified": {
            "m5a_h5_path": "data/processed/satellite/insat_l1c_crops_m5a.h5",
            "m5a_h5_sha256": h5_actual,
            "m5a_h5_shape": h5_shape,
            "m5a_csv_path": "data/processed/datasets_m5a/dataset_a_insat_m5a_splits.csv",
            "m5a_csv_sha256": sha256_file(M5A_CSV),
            "ibtracs_path": "data/raw/ibtracs_ni_v04r01.csv",
            "ibtracs_sha256": ibtracs_sha,
            "ibtracs_file_mtime_utc": ibtracs_mtime,
        },
        "cohort_verified": {
            "scope": "UNSEEN_SATELLITE_MODULE_A_EVALUATION",
            "n_crops": 50,
            "n_storms": 5,
            "valid_usa_wind_count": 50,
            "ge_64kt_all": ge64_all,
            "ge_64kt_excl_arnab": ge64_no_arnab,
            "storm_overlap_with_d0_or_m4a": pre_reg["storm_overlap_with_d0_or_m4a"],
            "storms": {
                sid: {
                    "storm_name": EXPECTED_TEST_STORMS[sid],
                    "crops": 10,
                    "track_type": track_types[sid],
                    "basin": str(te.loc[te["storm_id"] == sid, "basin"].iloc[0]),
                    "ge_64kt": int((te.loc[te["storm_id"] == sid, "usa_wind_kt"] >= 64).sum()),
                }
                for sid in EXPECTED_TEST_STORMS
            },
        },
        "m4b_holdout_lock_preserved": holdout_lock["protected_holdout_storms"],
    }
    (M5B_DIR / "M5B_PREFLIGHT_VERIFICATION.json").write_text(json.dumps(preflight, indent=2), encoding="utf-8")

    # Gate 2 & Gate 3: Frozen Evaluation Protocol
    prep = pre_reg["frozen_preprocessing"]
    prep_hash = hashlib.sha256(json.dumps(prep, sort_keys=True).encode("utf-8")).hexdigest()
    protocol = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "UNSEEN_SATELLITE_MODULE_A_EVALUATION",
        "models": {
            "MODEL_A": {
                "id": "ExpB_ResNet18_IR_WV_PartialFT_Bal",
                "aggregation": "3-seed arithmetic mean (seeds 42, 123, 777)",
                "seeds": [42, 123, 777],
            },
            "MODEL_B": {
                "id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
                "aggregation": "3-seed arithmetic mean (seeds 42, 123, 777)",
                "seeds": [42, 123, 777],
            },
            "BASELINE": {
                "id": "M3_A3_resnet18_ir1_wv_seed42",
                "aggregation": "single zero-shot checkpoint (seed 42)",
                "seeds": [42],
            },
        },
        "preprocessing": prep,
        "input_processing_hash": prep_hash,
        "target": "USA_WIND (JTWC 1-min sustained wind, kt)",
        "primary_metric": "storm_equal_mae_kt",
        "secondary_metrics": [
            "sample_mae_kt",
            "rmse_kt",
            "bias_kt",
            "pearson_r",
            "per_storm_mae_kt",
            "ge_64kt_mae_kt",
            "prediction_failure_rate",
            "inference_latency_ms_per_crop",
        ],
        "paired_comparison": {
            "convention": "ExpB minus comparator (negative means ExpB has lower error)",
            "bootstrap_method": "storm_cluster_bootstrap",
            "n_resamples": 2000,
            "seed": 42,
            "note": "With n=5 storms, bootstrap confidence intervals are exploratory only.",
        },
        "pre_registered_sensitivity_views": {
            "A_all_five_storms": {"n_crops": 50, "n_storms": 5, "storms": list(EXPECTED_TEST_STORMS.values())},
            "B_final_main_track_only": {"n_crops": 40, "n_storms": 4, "storms": ["MORA", "SAGAR", "GAJA", "NISARGA"]},
            "C_provisional_arnab_only": {"n_crops": 10, "n_storms": 1, "storms": ["ARNAB"], "track_type": "PROVISIONAL"},
            "D_high_intensity_all": {"n_crops": 21, "condition": "ground_truth_kt >= 64"},
            "E_high_intensity_excl_arnab": {"n_crops": 16, "condition": "ground_truth_kt >= 64 and storm_name != ARNAB"},
            "F_basin_descriptive": {"basins": ["BB", "AS"], "note": "descriptive only"},
        },
    }
    (M5B_DIR / "FROZEN_EVALUATION_PROTOCOL.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    print("Gates 0-3 preflight PASSED.")
    print(f"IBTrACS SHA-256: {ibtracs_sha}")
    print(f"Input processing hash: {prep_hash}")


if __name__ == "__main__":
    main()
