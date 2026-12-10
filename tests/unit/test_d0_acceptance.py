"""Gate D0.8: Comprehensive Acceptance Test Suite for Phase D0."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pytest
import torch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts" / "d0"))

import mosdac_batch_acquire as dl  # noqa: E402
from vayumarg.data.resolver import DataResolver  # noqa: E402
from vayumarg.ingestion.mosdac_date_utils import generate_date_range  # noqa: E402

D0_DIR = REPO / "reports/evaluation_sprint/D0"
_RESOLVER = DataResolver(repo_root=REPO)


def _resolve(rel: str) -> Path:
    return _RESOLVER.resolve(rel, verify_hash=False, allow_remote=False)


def test_d0_required_reports_exist() -> None:
    required = [
        "DATA_INVENTORY.json",
        "DATA_INVENTORY.md",
        "MOSDAC_ACQUISITION_STATUS.json",
        "TCIR_INTEGRITY.json",
        "INSAT_DATA_READINESS.json",
        "TRAINING_CORPUS_SUMMARY.json",
        "DATASET_SPLITS.json",
        "DOWNLOAD_FAILURES.json",
    ]
    for name in required:
        p = D0_DIR / name
        assert p.is_file() and p.stat().st_size > 0, f"Missing or empty report: {p}"


def test_tcir_hdf5_integrity_and_no_synthetic_contamination() -> None:
    tcir_h5 = _resolve("data/processed/satellite/tcir_io_clean.h5")
    tcir_csv = _resolve("data/processed/satellite/tcir_io_metadata.csv")
    assert tcir_h5.is_file() and tcir_csv.is_file()
    with h5py.File(tcir_h5, "r") as f:
        assert "matrix" in f
        shape = f["matrix"].shape
        assert shape[0] == 3205 and shape[1:] == (201, 201, 4)
        sample = f["matrix"][0]
        assert np.isfinite(sample[:, :, 0]).any()
    df = pd.read_csv(tcir_csv)
    assert len(df) == 3205
    assert df.duplicated(subset=["ID", "time"]).sum() == 0


def test_insat_calibration_and_storm_matching() -> None:
    insat_h5 = _resolve("data/processed/satellite/insat_l1c_crops_d0.h5")
    insat_csv = _resolve("data/processed/satellite/insat_l1c_crops_d0_metadata.csv")
    assert insat_h5.is_file() and insat_csv.is_file()
    df = pd.read_csv(insat_csv)
    assert len(df) >= 200
    assert (df["best_track_dt_min"] <= 90.0).all()
    assert df["source_file"].duplicated().sum() == 0
    # Verify physical Kelvin calibration (not 0..1023 DN counts)
    with h5py.File(insat_h5, "r") as f:
        crops = f["crops"]
        sample = crops[0, :, :, 0]  # TIR1
        valid = sample[np.isfinite(sample)]
        assert valid.size > 0
        assert 150.0 <= float(valid.min()) <= float(valid.max()) <= 350.0


def test_storm_split_disjointness() -> None:
    splits_doc = json.loads((D0_DIR / "DATASET_SPLITS.json").read_text(encoding="utf-8"))
    for ds_name, sp in splits_doc["splits"].items():
        tr, va, te = set(sp["train"]), set(sp["val"]), set(sp["test"])
        assert tr.isdisjoint(va), f"{ds_name} train/val overlap"
        assert tr.isdisjoint(te), f"{ds_name} train/test overlap"
        assert va.isdisjoint(te), f"{ds_name} val/test overlap"


def test_label_provenance_separation() -> None:
    summary = json.loads((D0_DIR / "TRAINING_CORPUS_SUMMARY.json").read_text(encoding="utf-8"))["datasets"]
    assert summary["DATASET_A_TCIR"]["wind_convention"] == "JTWC_1min_sustained_kt"
    assert summary["DATASET_B_IMD"]["wind_convention"] == "IMD_3min_ONLY (NEWDELHI_WIND)"
    assert "IMD_3min" in summary["DATASET_A_INSAT"]["wind_conventions_kept_separate"][0]
    assert "JTWC_1min" in summary["DATASET_A_INSAT"]["wind_conventions_kept_separate"][1]


def test_dataloader_smoke() -> None:
    from build_training_datasets import H5ImageDataset

    tcir_df = pd.read_csv(_resolve("data/processed/datasets_d0/dataset_a_tcir_splits.csv"))
    ds = H5ImageDataset(
        _resolve("data/processed/satellite/tcir_io_clean.h5"),
        "matrix",
        tcir_df["h5_index"].values[:8],
        tcir_df["Vmax"].values[:8],
    )
    x, y = next(iter(torch.utils.data.DataLoader(ds, batch_size=4)))
    assert x.shape == (4, 4, 201, 201)
    assert torch.isfinite(x).all()
    assert y.shape == (4,)


def test_downloader_resume_and_date_and_same_path(tmp_path: Path) -> None:
    s, e = generate_date_range("2017-11-29T00:14:00Z")
    assert s < e
    f = tmp_path / "g.h5"
    f.write_bytes(b"abc")
    assert dl.safe_move_if_needed(f, f) == f.resolve()
    assert f.read_bytes() == b"abc"
    p = tmp_path / "g.h5.part"
    p.write_bytes(b"abc")
    ok, _, reason = dl.verify_insat_hdf5(p)
    assert not ok and reason == "incomplete_part_file"


def test_production_checkpoints_preserved() -> None:
    reg = json.loads((REPO / "reports/consolidation/U2/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    for _mid, m in reg["models"].items():
        cp = REPO / m["checkpoint_path"]
        assert cp.is_file(), f"Missing production checkpoint: {cp}"
        assert dl.sha256_of(cp) == m["trusted_sha256"], f"Checkpoint modified: {cp}"
