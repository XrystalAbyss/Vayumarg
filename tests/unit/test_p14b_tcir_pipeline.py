"""Unit test suite for VAYUMARG P1.4B TCIR Ingestion and Experiment Pipeline.

Verifies:
1. TCIRMultispectralDataset schema compliance with official TCIR matrix/info structure.
2. Channel extraction for T0 (IR1) and T1 (IR1+WV).
3. Coordinate-derived geographic scale calculation (0.07° grid).
4. Missing value masking and NaN sanitization.
5. Whole-storm disjoint train/val/test splitting.
6. Pre-flight acquisition gate behavior.
"""

from pathlib import Path
import tempfile
import pytest
import numpy as np
import pandas as pd
import h5py
import torch

from vayumarg.ml.vision.tcir_dataset import (
    TCIRMultispectralDataset,
    TCIR_CHANNEL_INDICES,
    TCIR_CONFIGS,
)
from scripts.ml.train_tcir_ir_wv_experiment import (
    find_authentic_tcir_archive,
    run_preflight_acquisition_audit,
)


@pytest.fixture
def mock_tcir_hdf5():
    """Create a temporary HDF5 file matching the authentic TCIR schema."""
    with tempfile.NamedTemporaryFile(suffix=".h5", delete=False) as tmp:
        tmp_path = Path(tmp.name)

    n_samples = 6
    # Matrix shape: (N, 201, 201, 4)
    # Channels: 0: IR1, 1: WV, 2: VIS, 3: PMW
    matrix_data = np.random.uniform(200.0, 300.0, size=(n_samples, 201, 201, 4)).astype(np.float32)
    # Inject missing / NaN pixels
    matrix_data[0, :10, :10, 0] = np.nan
    matrix_data[1, :5, :5, 1] = -999.0

    metadata = {
        "sid": ["2019116N02090", "2019116N02090", "2020137N10087", "2020137N10087", "2023160N12067", "2023160N12067"],
        "name": ["FANI", "FANI", "AMPHAN", "AMPHAN", "BIPARJOY", "BIPARJOY"],
        "vmax": [105.0, 110.0, 120.0, 115.0, 85.0, 90.0],
        "lat": [14.0, 15.2, 16.5, 17.8, 19.5, 20.1],
        "lon": [85.0, 85.5, 87.0, 87.2, 67.0, 67.2],
        "basin": ["IO", "IO", "IO", "IO", "IO", "IO"],
    }
    df = pd.DataFrame(metadata)

    with h5py.File(tmp_path, "w") as h5:
        h5.create_dataset("matrix", data=matrix_data)
        # Store metadata in info table
        info_grp = h5.create_group("info")
        for col in df.columns:
            vals = df[col].values
            if pd.api.types.is_string_dtype(df[col]):
                # Convert string array to S20 fixed-length ASCII strings
                info_grp.create_dataset(col, data=np.array([str(v).encode("ascii") for v in vals], dtype="S20"))
            else:
                info_grp.create_dataset(col, data=vals.astype(np.float32))

    yield tmp_path

    if tmp_path.exists():
        tmp_path.unlink()


def test_tcir_dataset_initialization_and_shapes(mock_tcir_hdf5):
    """Verify dataset loads T0 (1 ch) and T1 (2 ch) with correct tensor shapes."""
    # Test T0 (IR1)
    ds_t0 = TCIRMultispectralDataset(mock_tcir_hdf5, channels="T0", target_size=128)
    assert len(ds_t0) == 6
    item0 = ds_t0[0]
    assert item0["tensor"].shape == (1, 128, 128)
    assert item0["valid_mask"].shape == (1, 128, 128)
    assert item0["wind_kt"].item() == 105.0
    assert item0["storm_name"] == "FANI"
    assert item0["channels"] == ["IR1"]

    # Test T1 (IR1 + WV)
    ds_t1 = TCIRMultispectralDataset(mock_tcir_hdf5, channels="T1", target_size=128)
    assert len(ds_t1) == 6
    item1 = ds_t1[0]
    assert item1["tensor"].shape == (2, 128, 128)
    assert item1["valid_mask"].shape == (2, 128, 128)
    assert item1["channels"] == ["IR1", "WV"]


def test_tcir_geographic_scale_derivation(mock_tcir_hdf5):
    """Verify that geographic pixel scale is derived from latitude and 0.07° grid."""
    ds = TCIRMultispectralDataset(mock_tcir_hdf5, channels="T0", grid_deg=0.07)
    item_equator = ds[0]  # Lat ~14 deg
    scale_14 = item_equator["pixel_scale_km"]

    # At 14°N: km_per_deg_lon = 111.32 * cos(14°) ≈ 108.0 km
    # Pixel scale ≈ (111 * 0.07 + 108 * 0.07) / 2 ≈ 7.66 km/px
    assert 7.0 <= scale_14 <= 8.0


def test_tcir_missingness_and_nan_handling(mock_tcir_hdf5):
    """Verify that NaNs and negative fill values are caught and masked."""
    ds = TCIRMultispectralDataset(mock_tcir_hdf5, channels="T1", target_size=128)
    # Frame 0 had NaNs in IR1; Frame 1 had -999.0 in WV
    item0 = ds[0]
    # Tensor should have no NaNs
    assert not torch.isnan(item0["tensor"]).any()
    # Mask should flag the missing region
    assert (item0["valid_mask"][0] == 0.0).any()

    item1 = ds[1]
    assert not torch.isnan(item1["tensor"]).any()
    assert (item1["valid_mask"][1] == 0.0).any()


def test_tcir_whole_storm_disjoint_splits(mock_tcir_hdf5):
    """Verify that whole storms are never split across train, val, and test."""
    ds = TCIRMultispectralDataset(mock_tcir_hdf5, channels="T1")
    splits = ds.get_storm_splits(train_ratio=0.5, val_ratio=0.25, seed=42)

    train_storms = set(splits["train_storms"])
    val_storms = set(splits["val_storms"])
    test_storms = set(splits["test_storms"])

    # Disjointness check
    assert len(train_storms.intersection(val_storms)) == 0
    assert len(train_storms.intersection(test_storms)) == 0
    assert len(val_storms.intersection(test_storms)) == 0

    # Ensure all frames of each storm are grouped cleanly
    df = ds.metadata_df
    for idx in splits["train"]:
        assert df.iloc[idx]["sid"] in train_storms
    for idx in splits["val"]:
        assert df.iloc[idx]["sid"] in val_storms
    for idx in splits["test"]:
        assert df.iloc[idx]["sid"] in test_storms


def test_preflight_acquisition_gate():
    """Verify that pre-flight audit correctly identifies pending data status."""
    audit = run_preflight_acquisition_audit()
    assert "status" in audit
    assert "official_reference" in audit
    assert audit["dataset_statistics_official"]["indian_ocean_cyclones"] == 75
    assert audit["dataset_statistics_official"]["indian_ocean_frames"] == 3205
    assert audit["download_specifications"]["archive_size_compressed_gb"] in (4.14, 14.2)
    assert audit["download_specifications"]["packaging_format"] == ".h5.tar.gz (compressed tarball)"
