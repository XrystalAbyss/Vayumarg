"""Authentic TCIR (Tropical Cyclone Image-to-intensity Regression) PyTorch Dataset.

Provides production ingestion for authentic TCIR HDF5 archives:
- HDF5 Schema: 'matrix' (N, 201, 201, 4) and 'info' (metadata DataFrame / Table)
- Channels: IR1 (Index 0, 10.8 µm), WV (Index 1, 6.7 µm), VIS (Index 2), PMW (Index 3)
- Spatial Geometry: 201 x 201 grid at 0.07° (~7.8 km at equator) angular spacing
- Strict missingness / NaN handling with valid data masks
- Support for T0 (IR1 only) and T1 (IR1 + WV) experimental baselines
- Physical thermodynamic normalization (Kelvin brightness temperature)
"""

from pathlib import Path
from typing import Any, Sequence
import pickle
import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset
import torchvision.transforms.functional as TF
import h5py

from vayumarg.ml.vision.dataset import CATEGORY_NAMES, wind_to_category_index

# Channel indices in authentic TCIR matrix (N, 201, 201, 4)
TCIR_CHANNEL_INDICES: dict[str, int] = {
    "IR1": 0,  # 10.8 µm Clean Infrared window
    "WV": 1,   # 6.7 µm Water Vapour absorption
    "VIS": 2,  # 0.65 µm Visible albedo (daytime only)
    "PMW": 3,  # 85-91 GHz Passive Microwave rain/ice scattering
}

# Physical calibration bounds in Kelvin for transferable geostationary channels
TCIR_PHYSICAL_BOUNDS: dict[str, tuple[float, float]] = {
    "IR1": (170.0, 310.0),  # Clean IR window
    "WV": (190.0, 260.0),   # Upper tropospheric water vapor
}

# Supported experiment configurations
TCIR_CONFIGS: dict[str, list[str]] = {
    "T0": ["IR1"],          # Single-channel IR1 baseline
    "T1": ["IR1", "WV"],    # Dual-channel transferable representation
}


class TCIRMultispectralDataset(Dataset):
    """PyTorch Dataset for authentic TCIR multi-channel cyclone imagery."""

    def __init__(
        self,
        hdf5_path: Path | str,
        frame_indices: Sequence[int] | None = None,
        channels: Sequence[str] | str = "T1",
        target_size: int = 128,
        augment: bool = False,
        standardize: bool = True,
        grid_deg: float = 0.07,
    ):
        """Initialize TCIRMultispectralDataset.

        Args:
            hdf5_path: Path to authentic TCIR HDF5 archive.
            frame_indices: Optional explicit list of integer row indices to sample.
            channels: Either 'T0', 'T1', or an explicit list ['IR1', 'WV'].
            target_size: Target spatial height and width for tensor resizing.
            augment: Whether to apply spatial augmentations (flips, discrete 90° rotations).
            standardize: Whether to standardize normalized tensors (mean=0.45, std=0.22).
            grid_deg: Documented native grid spacing (0.07 degrees).
        """
        self.hdf5_path = Path(hdf5_path)
        if not self.hdf5_path.is_file():
            raise FileNotFoundError(f"TCIR archive not found at: {self.hdf5_path}")

        # Resolve channels
        if isinstance(channels, str):
            if channels.upper() in TCIR_CONFIGS:
                self.channels = TCIR_CONFIGS[channels.upper()]
            else:
                ch_clean = channels.upper().strip()
                if ch_clean not in TCIR_CHANNEL_INDICES:
                    raise ValueError(f"Invalid channel '{channels}'. Supported: {list(TCIR_CHANNEL_INDICES.keys())}")
                self.channels = [ch_clean]
        else:
            self.channels = [c.upper().strip() for c in channels]
            for c in self.channels:
                if c not in TCIR_CHANNEL_INDICES:
                    raise ValueError(f"Invalid channel '{c}'. Supported: {list(TCIR_CHANNEL_INDICES.keys())}")

        self.target_size = target_size
        self.augment = augment
        self.standardize = standardize
        self.grid_deg = grid_deg

        # Inspect HDF5 structure and load metadata
        self._load_metadata()

        if frame_indices is not None:
            self.indices = list(frame_indices)
        else:
            self.indices = list(range(len(self.metadata_df)))

    def _load_metadata(self) -> None:
        """Inspect HDF5 container and extract metadata DataFrame."""
        with h5py.File(self.hdf5_path, "r") as h5:
            if "matrix" not in h5:
                raise KeyError(f"Corrupt TCIR container: missing 'matrix' dataset in {self.hdf5_path}")
            self.total_rows = h5["matrix"].shape[0]

            if "info" not in h5:
                raise KeyError(f"Corrupt TCIR container: missing 'info' group/dataset in {self.hdf5_path}")

            info_node = h5["info"]
            if isinstance(info_node, h5py.Dataset):
                data = info_node[:]
                if data.dtype.names:
                    df = pd.DataFrame(data)
                else:
                    df = pd.DataFrame(data)
            elif "block0_values" in info_node and "block1_values" in info_node:
                # Native Pandas BlockManager parser (zero PyTables dependency)
                b0_vals = info_node["block0_values"][:]
                b0_items = [x.decode("utf-8") if isinstance(x, bytes) else str(x) for x in info_node["block0_items"][:]]
                b1_raw = info_node["block1_values"][0]
                b1_obj = pickle.loads(b1_raw.tobytes())
                b1_items = [x.decode("utf-8") if isinstance(x, bytes) else str(x) for x in info_node["block1_items"][:]]
                df0 = pd.DataFrame(b0_vals, columns=b0_items)
                df1 = pd.DataFrame(b1_obj, columns=b1_items)
                df = pd.concat([df1, df0], axis=1)
            else:
                try:
                    df = pd.read_hdf(self.hdf5_path, key="info", mode="r")
                except Exception:
                    cols = {}
                    for k in info_node.keys():
                        val = info_node[k][:]
                        cols[k] = [v.decode("utf-8") if isinstance(v, bytes) else v for v in val]
                    df = pd.DataFrame(cols)

        # Canonicalize column names
        df.columns = [str(c).strip().lower() for c in df.columns]
        if "id" in df.columns and "sid" not in df.columns:
            df["sid"] = df["id"].astype(str)
        if "data_set" in df.columns and "basin" not in df.columns:
            df["basin"] = df["data_set"].astype(str)
        if "vmax" in df.columns:
            df["vmax"] = pd.to_numeric(df["vmax"], errors="coerce").fillna(0.0)
        if "lat" in df.columns:
            df["lat"] = pd.to_numeric(df["lat"], errors="coerce").fillna(0.0)
        if "lon" in df.columns:
            df["lon"] = pd.to_numeric(df["lon"], errors="coerce").fillna(0.0)
        self.metadata_df = df

    def __len__(self) -> int:
        return len(self.indices)

    def get_storm_splits(self, train_ratio: float = 0.70, val_ratio: float = 0.15, seed: int = 42) -> dict[str, list[int]]:
        """Compute whole-storm disjoint splits across the indexed dataset."""
        df = self.metadata_df.iloc[self.indices].copy()
        sid_col = "sid" if "sid" in df.columns else ("id" if "id" in df.columns else "name")

        unique_storms = df[sid_col].unique()
        rng = np.random.default_rng(seed)
        shuffled_storms = rng.permutation(unique_storms)

        n_storms = len(shuffled_storms)
        n_train = int(n_storms * train_ratio)
        n_val = int(n_storms * val_ratio)

        train_storms = set(shuffled_storms[:n_train])
        val_storms = set(shuffled_storms[n_train : n_train + n_val])
        test_storms = set(shuffled_storms[n_train + n_val :])

        train_indices = [self.indices[i] for i, s in enumerate(df[sid_col]) if s in train_storms]
        val_indices = [self.indices[i] for i, s in enumerate(df[sid_col]) if s in val_storms]
        test_indices = [self.indices[i] for i, s in enumerate(df[sid_col]) if s in test_storms]

        return {
            "train": train_indices,
            "val": val_indices,
            "test": test_indices,
            "train_storms": list(train_storms),
            "val_storms": list(val_storms),
            "test_storms": list(test_storms),
        }

    def __getitem__(self, idx: int) -> dict[str, Any]:
        frame_idx = self.indices[idx]
        row = self.metadata_df.iloc[frame_idx]

        # Read channels from HDF5 matrix lazily
        ch_indices = [TCIR_CHANNEL_INDICES[c] for c in self.channels]
        with h5py.File(self.hdf5_path, "r") as h5:
            # Slicing shape: (201, 201, len(ch_indices))
            raw_matrix = h5["matrix"][frame_idx, :, :, ch_indices].astype(np.float32)

        channel_tensors = []
        channel_masks = []

        for i, ch_name in enumerate(self.channels):
            arr = raw_matrix[:, :, i]
            # Replace NaNs or fill values (-999.0) with climatological center
            nan_mask = np.isnan(arr) | (arr < 0.0) | (arr > 400.0)

            min_k, max_k = TCIR_PHYSICAL_BOUNDS.get(ch_name, (180.0, 310.0))
            clean_arr = np.where(nan_mask, (min_k + max_k) / 2.0, arr)

            # Inverted normalization: cold clouds -> bright
            norm_arr = np.clip((max_k - clean_arr) / (max_k - min_k), 0.0, 1.0)
            valid_mask = (~nan_mask).astype(np.float32)

            t = torch.from_numpy(norm_arr).unsqueeze(0).float()
            m = torch.from_numpy(valid_mask).unsqueeze(0).float()

            if t.shape[-1] != self.target_size or t.shape[-2] != self.target_size:
                t = TF.resize(t, [self.target_size, self.target_size], interpolation=TF.InterpolationMode.BILINEAR, antialias=True)
                m = TF.resize(m, [self.target_size, self.target_size], interpolation=TF.InterpolationMode.NEAREST)

            channel_tensors.append(t)
            channel_masks.append(m)

        tensor = torch.cat(channel_tensors, dim=0)
        mask_tensor = torch.cat(channel_masks, dim=0)

        # Data augmentation
        if self.augment:
            if torch.rand(1).item() > 0.5:
                tensor = TF.hflip(tensor)
                mask_tensor = TF.hflip(mask_tensor)
            if torch.rand(1).item() > 0.5:
                tensor = TF.vflip(tensor)
                mask_tensor = TF.vflip(mask_tensor)
            angle = int(torch.randint(0, 4, (1,)).item()) * 90
            if angle > 0:
                tensor = TF.rotate(tensor, angle)
                mask_tensor = TF.rotate(mask_tensor, angle)

        # Standardize (mean=0.45, std=0.22 per channel)
        if self.standardize:
            mean = torch.tensor([0.45] * len(self.channels)).view(-1, 1, 1)
            std = torch.tensor([0.22] * len(self.channels)).view(-1, 1, 1)
            tensor = (tensor - mean) / std

        # Intensity label in knots
        vmax_raw = row.get("vmax", row.get("wind", 0.0))
        try:
            wind_kt = float(vmax_raw) if pd.notna(vmax_raw) and float(vmax_raw) > 0 else 0.0
        except (ValueError, TypeError):
            wind_kt = 0.0

        cat_idx = wind_to_category_index(wind_kt)
        lat = float(row.get("lat", row.get("latitude", 0.0)))
        lon = float(row.get("lon", row.get("longitude", 0.0)))
        sid = str(row.get("sid", row.get("id", f"STORM_{frame_idx}"))).strip()
        name = str(row.get("name", "UNNAMED")).strip().upper()
        basin = str(row.get("basin", "IO")).strip().upper()

        # Compute physical scale in km per pixel based on local latitude
        lat_rad = np.radians(lat)
        km_per_deg_lon = 111.32 * np.cos(lat_rad)
        pixel_size_km = (111.0 * self.grid_deg + km_per_deg_lon * self.grid_deg) / 2.0

        return {
            "tensor": tensor,                                # Shape: (C, H, W)
            "valid_mask": mask_tensor,                       # Shape: (C, H, W)
            "wind_kt": torch.tensor(wind_kt, dtype=torch.float32),
            "category_idx": torch.tensor(cat_idx, dtype=torch.long),
            "frame_index": frame_idx,
            "storm_id": sid,
            "storm_name": name,
            "basin": basin,
            "latitude": lat,
            "longitude": lon,
            "pixel_scale_km": pixel_size_km,
            "channels": self.channels,
            "source": "TCIR_OFFICIAL_SCHEMA",
        }
