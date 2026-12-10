"""Vayumarg E2 Experimental Inference Runners (Isolated from Production Checkpoints).

Provides:
1. ExperimentalSatelliteRunner:
   - a1_resnet18_ir1 (TCIR 1-ch IR1 ResNet-18, seed 42)
   - a3_resnet18_ir1_wv (TCIR 2-ch IR1+WV ResNet-18, seed 42)
   Validates INSAT HDF5 channel identity, Kelvin calibration, 201x201->224x224 grid,
   and physical normalization before inference. Never silently routes incompatible inputs.

2. ExperimentalWindRunner:
   - imd_lgbm (IMD 3-min LightGBM 3-horizon regressor, seed 42)
   - imd_compact_gru (IMD 3-min CompactGRU 3-horizon regressor, seed 42)
   Uses exact M1/M2 causal feature engineering with explicit dt_hours and missingness flags.
   Enforces IMD 3-minute agency compatibility.
"""

from __future__ import annotations

import hashlib
import math
import pickle
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models

REPO_ROOT = Path(__file__).resolve().parents[3]
CANDIDATES_DIR = REPO_ROOT / "models" / "vayumarg" / "candidates" / "evaluation"
M4B_CANDIDATES_DIR = REPO_ROOT / "models" / "vayumarg" / "candidates" / "m4b"

EXPC_MODEL_ID = "ExpC_ResNet18_IR_WV_BoundedFullFT"


class IncompatibleSatelliteInputError(ValueError):
    """Raised when an INSAT HDF5 crop fails channel, Kelvin, or missing-pixel contracts."""


MODEL_A_CONFIGS = {
    "a1_resnet18_ir1": {
        "filename": "model_a_A1_resnet18_ir1_seed42.pt",
        "channels": 1,
        "required_keys": ["TIR1"],
        "architecture": "ResNet-18 IR1 (TCIR M1/M2 Seed 42)",
    },
    "a3_resnet18_ir1_wv": {
        "filename": "model_a_A3_resnet18_ir1_wv_seed42.pt",
        "channels": 2,
        "required_keys": ["TIR1", "WV"],
        "architecture": "ResNet-18 IR1+WV (TCIR M1/M2 Seed 42)",
    },
    EXPC_MODEL_ID: {
        "channels": 2,
        "required_keys": ["TIR1", "WV"],
        "architecture": "ResNet-18 IR1+WV Bounded Full Fine-Tuning (M4B 3-Seed Ensemble)",
        "ensemble_method": "arithmetic_mean_3_seeds",
        "seeds": [
            {
                "seed": 42,
                "path": M4B_CANDIDATES_DIR / "m4b_expc_resnet18_ir_wv_boundedfullft_seed42.pt",
                "sha256": "6c94364fac664d323771761d85eb057719117940c5945ba299de4d10b792d0ba",
            },
            {
                "seed": 123,
                "path": M4B_CANDIDATES_DIR / "m4b_expc_resnet18_ir_wv_boundedfullft_seed123.pt",
                "sha256": "df5e9bfbd1154e383cccd2c57117eb2355e1649d7cc7968fe74c2f3eccc5f9b0",
            },
            {
                "seed": 777,
                "path": M4B_CANDIDATES_DIR / "m4b_expc_resnet18_ir_wv_boundedfullft_seed777.pt",
                "sha256": "c6bd647a6009c4cb8dfc2a9b72814c1625ca54844e478671902a669fb05cb968",
            },
        ],
    },
}

MODEL_B_WIND_CONFIGS = {
    "imd_lgbm": {
        "filename": "model_b_wind_lgbm_seed42.pkl",
        "architecture": "LightGBM 3-Horizon Regressor (IMD 3-min Seed 42)",
    },
    "imd_compact_gru": {
        "filename": "model_b_wind_compactgru_seed42.pt",
        "architecture": "CompactGRU 3-Horizon Regressor (IMD 3-min Seed 42)",
    },
}


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def _build_resnet18(in_channels: int) -> nn.Module:
    m = models.resnet18(weights=None)
    old_conv = m.conv1
    m.conv1 = nn.Conv2d(
        in_channels,
        old_conv.out_channels,
        kernel_size=old_conv.kernel_size,
        stride=old_conv.stride,
        padding=old_conv.padding,
        bias=False,
    )
    m.fc = nn.Sequential(nn.Dropout(0.2), nn.Linear(m.fc.in_features, 1))
    return m


class CompactWindGRU(nn.Module):
    def __init__(
        self,
        in_dim: int = 6,
        hidden_size: int = 64,
        num_layers: int = 2,
        dropout: float = 0.15,
        residual_bound: float = 60.0,
    ):
        super().__init__()
        self.residual_bound = residual_bound
        self.gru = nn.GRU(
            in_dim,
            hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.head = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(32, 3),
        )

    def forward(self, x: torch.Tensor, w0: torch.Tensor) -> torch.Tensor:
        out, _ = self.gru(x)
        delta = torch.tanh(self.head(out[:, -1, :])) * self.residual_bound
        return torch.clamp(w0.unsqueeze(-1) + delta, min=5.0, max=160.0)


def _extract_insat_channel(hf: h5py.File, candidates: tuple[str, ...]) -> np.ndarray | None:
    for key in candidates:
        if key in hf:
            arr = hf[key][:]
            if arr.ndim == 3 and arr.shape[0] == 1:
                arr = arr[0]
            return arr.astype(np.float32)
    return None


def _parse_insat_attr_time(raw_val: Any) -> datetime | None:
    if raw_val is None:
        return None
    txt = raw_val.decode() if isinstance(raw_val, bytes) else str(raw_val)
    for fmt in ("%d-%b-%YT%H:%M:%S", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(txt.strip(), fmt).replace(tzinfo=UTC)
        except ValueError:
            pass
    return None


def get_insat_scan_metadata(crop_path: Path, nominal_start_dt: datetime | None) -> dict[str, Any]:
    """Return strictly provenance-tagged scan metadata without synthetic duration fallbacks."""
    raw_granule_name = None
    crop_start: datetime | None = None
    crop_end: datetime | None = None
    crop_sha: str | None = None
    raw_start: datetime | None = None
    raw_end: datetime | None = None
    prod_created: datetime | None = None
    raw_source_path: Path | None = None

    try:
        with h5py.File(crop_path, "r") as hf:
            crop_start = _parse_insat_attr_time(hf.attrs.get("Acquisition_Start_Time"))
            crop_end = _parse_insat_attr_time(hf.attrs.get("Acquisition_End_Time") or hf.attrs.get("scan_end_time_utc"))
            prod_created = _parse_insat_attr_time(hf.attrs.get("Product_Creation_Time"))
            gf = hf.attrs.get("granule_filename")
            if gf is not None:
                raw_granule_name = gf.decode() if isinstance(gf, bytes) else str(gf)
            sg_sha = hf.attrs.get("source_granule_sha256")
            if sg_sha is not None:
                crop_sha = sg_sha.decode() if isinstance(sg_sha, bytes) else str(sg_sha)
    except Exception:
        pass

    if raw_granule_name:
        from vayumarg.data.resolver import DataResolver, OfflineAssetUnavailableError

        resolver = DataResolver(repo_root=REPO_ROOT)
        for rel_dir in (
            "data/raw/satellite/insat_real",
            "data/raw/satellite/insat",
            "data/raw/satellite/insat/m4a_new_storms",
            "data/raw/satellite",
        ):
            rel_cand = f"{rel_dir}/{raw_granule_name}"
            try:
                cand = resolver.resolve(rel_cand, verify_hash=False, allow_remote=False)
            except (OfflineAssetUnavailableError, Exception):
                cand = REPO_ROOT / rel_cand
            if cand.is_file():
                raw_source_path = cand
                try:
                    with h5py.File(cand, "r") as rf:
                        raw_start = _parse_insat_attr_time(rf.attrs.get("Acquisition_Start_Time"))
                        raw_end = _parse_insat_attr_time(rf.attrs.get("Acquisition_End_Time"))
                        if prod_created is None:
                            prod_created = _parse_insat_attr_time(rf.attrs.get("Product_Creation_Time"))
                except Exception:
                    pass
                break

    # MEASURED_SOURCE only when backed by actual raw source granule metadata on disk
    # (or crop attrs whose source_granule_sha256 matches the raw source granule on disk).
    scan_start: datetime | None = None
    scan_end: datetime | None = None
    provenance_status = "UNVERIFIED"

    if raw_end is not None:
        scan_start = raw_start or crop_start
        scan_end = raw_end
        provenance_status = "MEASURED_SOURCE"
    elif crop_end is not None and raw_source_path is not None and crop_sha and compute_sha256(raw_source_path) == crop_sha:
        scan_start = crop_start or raw_start
        scan_end = crop_end
        provenance_status = "MEASURED_SOURCE"
    elif nominal_start_dt is not None:
        provenance_status = "INFERRED_NOMINAL"

    return {
        "nominal_filename_time_utc": nominal_start_dt,
        "scan_start_time_utc": scan_start,
        "scan_end_time_utc": scan_end,
        "product_creation_time_utc": prod_created,
        "ingestion_time_utc": None,
        "source_granule": raw_granule_name,
        "metadata_provenance_status": provenance_status,
    }


def get_insat_scan_end_utc(crop_path: Path, nominal_start_dt: datetime | None) -> datetime | None:
    """Return actual measured scan completion time, or None if unverified."""
    return get_insat_scan_metadata(crop_path, nominal_start_dt)["scan_end_time_utc"]


class ExperimentalSatelliteRunner:
    """Loads and runs M1/M2 experimental satellite intensity candidates with strict validation."""

    def __init__(self, device: str | None = None, candidates_dir: Path | None = None):
        self.device = torch.device(device if device else ("cuda" if torch.cuda.is_available() else "cpu"))
        self.candidates_dir = candidates_dir or CANDIDATES_DIR
        self._models: dict[str, tuple[nn.Module, str]] = {}

    def _load(self, model_id: str) -> tuple[list[tuple[int, nn.Module, str]], str]:
        if model_id in self._models:
            cached = self._models[model_id]
            if isinstance(cached, tuple) and len(cached) == 2 and isinstance(cached[0], list):
                return cached
        if model_id not in MODEL_A_CONFIGS:
            raise ValueError(f"Unknown experimental Model A ID: {model_id}")
        cfg = MODEL_A_CONFIGS[model_id]
        if "seeds" in cfg:
            loaded_seeds: list[tuple[int, nn.Module, str]] = []
            for s_entry in cfg["seeds"]:
                ckpt_path = Path(s_entry["path"])
                if not ckpt_path.is_file():
                    raise FileNotFoundError(f"Experimental checkpoint missing: {ckpt_path}")
                sha = compute_sha256(ckpt_path)
                if sha != s_entry["sha256"]:
                    raise RuntimeError(
                        f"Checkpoint SHA-256 mismatch for {ckpt_path.name}: {sha} != {s_entry['sha256']}"
                    )
                m = _build_resnet18(cfg["channels"])
                m.load_state_dict(torch.load(ckpt_path, map_location=self.device, weights_only=True))
                m.to(self.device)
                m.eval()
                loaded_seeds.append((int(s_entry["seed"]), m, sha))
            res = (loaded_seeds, cfg.get("ensemble_method", "arithmetic_mean_3_seeds"))
            self._models[model_id] = res  # type: ignore[assignment]
            return res

        ckpt_path = self.candidates_dir / cfg["filename"]
        if not ckpt_path.is_file() and self.candidates_dir == CANDIDATES_DIR:
            from vayumarg.data.resolver import DataResolver

            ckpt_path = DataResolver(repo_root=REPO_ROOT).resolve(
                f"models/vayumarg/candidates/evaluation/{cfg['filename']}",
                verify_hash=True,
                allow_remote=True,
            )
        if not ckpt_path.is_file():
            raise FileNotFoundError(f"Experimental checkpoint missing: {ckpt_path}")
        sha = compute_sha256(ckpt_path)
        m = _build_resnet18(cfg["channels"])
        m.load_state_dict(torch.load(ckpt_path, map_location=self.device, weights_only=True))
        m.to(self.device)
        m.eval()
        res = ([(42, m, sha)], "single_checkpoint")
        self._models[model_id] = res  # type: ignore[assignment]
        return res

    def predict_insat_crop(
        self,
        model_id: str,
        crop_path: Path,
        ground_truth_jtwc_1min: float | None = None,
    ) -> dict[str, Any]:
        cfg = MODEL_A_CONFIGS.get(model_id)
        if cfg is None:
            raise ValueError(f"Unsupported experimental satellite model: {model_id}")
        if not crop_path.is_file():
            raise FileNotFoundError(f"Satellite crop not found: {crop_path}")

        def _attr_str(val: Any) -> str:
            if val is None:
                return ""
            return val.decode() if isinstance(val, bytes) else str(val)

        with h5py.File(crop_path, "r") as hf:
            tir1 = _extract_insat_channel(
                hf, ("coregistered/TIR-1", "native/TIR-1/brightness_temperature_k", "TIR1", "IMG_TIR1_TEMP", "IR1")
            )
            wv = _extract_insat_channel(hf, ("coregistered/WV", "WV", "IMG_WV_TEMP"))
            attr_product_level = _attr_str(hf.attrs.get("product_level")).strip()
            attr_granule = _attr_str(hf.attrs.get("granule_filename")).strip()
            attr_projection = _attr_str(hf.attrs.get("projection")).strip()

        if attr_product_level:
            product_level = attr_product_level
        elif "L1C_SGP" in attr_granule:
            product_level = "L1C_SGP"
        elif "L1B_STD" in attr_granule:
            product_level = "L1B_STD"
        else:
            product_level = "UNKNOWN"

        if model_id == EXPC_MODEL_ID:
            if product_level != "L1C_SGP" or "L1C_SGP" not in attr_granule or attr_projection != "Mercator":
                raise IncompatibleSatelliteInputError(
                    f"INCOMPATIBLE_INPUT: {EXPC_MODEL_ID} requires genuine INSAT L1C_SGP Mercator imagery, "
                    f"but '{crop_path.name}' is '{product_level}' ({attr_granule or 'unknown granule'}). "
                    f"Select a genuine L1C_SGP asset such as 'ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5' "
                    f"or use the production 'satellite_cnn' baseline."
                )

        if tir1 is None:
            raise IncompatibleSatelliteInputError(
                f"INCOMPATIBLE_INPUT: HDF5 crop '{crop_path.name}' missing TIR1/IR1 channel."
            )
        if cfg["channels"] == 2 and wv is None:
            raise IncompatibleSatelliteInputError(
                f"INCOMPATIBLE_INPUT: HDF5 crop '{crop_path.name}' missing WV channel required by '{model_id}'."
            )

        # Verify physical Kelvin calibration (reject raw 10-bit DN counts 0..1023)
        tir_invalid_mask = (~np.isfinite(tir1)) | (tir1 < 100.0) | (tir1 > 360.0)
        missing_frac = float(np.mean(tir_invalid_mask))
        if missing_frac > 0.25:
            raise IncompatibleSatelliteInputError(
                f"INCOMPATIBLE_INPUT: Calibration/quality check failed on '{crop_path.name}': "
                f"{missing_frac:.1%} TIR1 pixels outside physical Kelvin [100, 360] K (>25% threshold)."
            )
        tir1_clean = np.where(tir_invalid_mask, np.nan, tir1)

        # Exact TCIR / M4B / M5B physical normalization
        ir1_norm = (np.clip(np.nan_to_num(tir1_clean, nan=245.0), 170.0, 320.0) - 245.0) / 35.0
        if cfg["channels"] == 2:
            assert wv is not None
            wv_invalid_mask = (~np.isfinite(wv)) | (wv < 100.0) | (wv > 360.0)
            wv_missing_frac = float(np.mean(wv_invalid_mask))
            if wv_missing_frac > 0.25:
                raise IncompatibleSatelliteInputError(
                    f"INCOMPATIBLE_INPUT: Calibration/quality check failed on '{crop_path.name}': "
                    f"{wv_missing_frac:.1%} WV pixels outside physical Kelvin [100, 360] K (>25% threshold)."
                )
            wv_clean = np.where(wv_invalid_mask, np.nan, wv)
            wv_norm = (np.clip(np.nan_to_num(wv_clean, nan=235.0), 180.0, 270.0) - 235.0) / 18.0
            arr = np.stack([ir1_norm, wv_norm], axis=0)
        else:
            arr = ir1_norm[np.newaxis, ...]

        tensor = torch.from_numpy(arr.astype(np.float32)).unsqueeze(0)
        tensor = F.interpolate(tensor, size=(224, 224), mode="bilinear", align_corners=False).to(self.device)

        loaded_seeds, ensemble_method = self._load(model_id)
        seed_preds: dict[str, float] = {}
        shas: list[str] = []
        with torch.no_grad():
            for seed_val, model, sha in loaded_seeds:
                raw_pred = float(model(tensor).squeeze().item())
                seed_preds[f"seed_{seed_val}"] = round(raw_pred, 2)
                shas.append(sha)

        mean_pred = float(np.mean([float(v) for v in seed_preds.values()]))
        if model_id == EXPC_MODEL_ID:
            pred_kt = round(mean_pred, 1)
            domain_status = "M4B_INSAT_BOUNDED_FULL_FT_EXPERIMENTAL"
        else:
            pred_kt = round(max(10.0, min(170.0, mean_pred)), 1)
            domain_status = "CROSS_SENSOR_TCIR_TO_INSAT_EXPERIMENTAL"

        abs_err = round(abs(pred_kt - ground_truth_jtwc_1min), 1) if ground_truth_jtwc_1min is not None else None
        return {
            "model_id": model_id,
            "model_identity": cfg["architecture"],
            "checkpoint_sha256": shas[0],
            "checkpoint_sha256s": shas,
            "ensemble_method": ensemble_method,
            "seed_predictions_knots": seed_preds,
            "epistemic_status": "EXPERIMENTAL_CANDIDATE",
            "input_sensor": "INSAT-3DR/3DS Imager (Calibrated Kelvin Crop, TIR1+WV)",
            "product_level": product_level,
            "target_wind_convention": "1-min",
            "wind_convention": "JTWC_1min",
            "predicted_wind_knots": pred_kt,
            "ground_truth_wind_jtwc_1min_kt": ground_truth_jtwc_1min,
            "absolute_error_kt": abs_err,
            "domain_compatibility_status": domain_status,
            "missing_pixel_fraction": round(missing_frac, 4),
            "device": str(self.device),
        }


class ExperimentalWindRunner:
    """Runs IMD-native 3-minute future wind candidates (+6h, +12h, +24h)."""

    def __init__(self, device: str | None = None, candidates_dir: Path | None = None):
        self.device = torch.device(device if device else ("cuda" if torch.cuda.is_available() else "cpu"))
        self.candidates_dir = candidates_dir or CANDIDATES_DIR
        self._lgbm: tuple[list[Any], str] | None = None
        self._gru: tuple[CompactWindGRU, int, str] | None = None

    def _load_lgbm(self) -> tuple[list[Any], str]:
        if self._lgbm is not None:
            return self._lgbm
        p = self.candidates_dir / MODEL_B_WIND_CONFIGS["imd_lgbm"]["filename"]
        if not p.is_file():
            from vayumarg.data.resolver import DataResolver

            p = DataResolver(repo_root=REPO_ROOT).resolve(
                f"models/vayumarg/candidates/evaluation/{MODEL_B_WIND_CONFIGS['imd_lgbm']['filename']}",
                verify_hash=True,
                allow_remote=True,
            )
        if not p.is_file():
            raise FileNotFoundError(f"LightGBM checkpoint missing: {p}")
        with p.open("rb") as f:
            mods = pickle.load(f)
        self._lgbm = (mods, compute_sha256(p))
        return self._lgbm

    def _load_gru(self) -> tuple[CompactWindGRU, int, str]:
        if self._gru is not None:
            return self._gru
        p = self.candidates_dir / MODEL_B_WIND_CONFIGS["imd_compact_gru"]["filename"]
        if not p.is_file():
            from vayumarg.data.resolver import DataResolver

            p = DataResolver(repo_root=REPO_ROOT).resolve(
                f"models/vayumarg/candidates/evaluation/{MODEL_B_WIND_CONFIGS['imd_compact_gru']['filename']}",
                verify_hash=True,
                allow_remote=True,
            )
        if not p.is_file():
            raise FileNotFoundError(f"CompactGRU checkpoint missing: {p}")
        sd = torch.load(p, map_location=self.device, weights_only=True)
        hs = sd["gru.weight_hh_l0"].shape[1]
        nl = sum(1 for k in sd if k.startswith("gru.weight_hh_l"))
        m = CompactWindGRU(hidden_size=hs, num_layers=nl)
        m.load_state_dict(sd)
        m.to(self.device)
        m.eval()
        self._gru = (m, 6, compute_sha256(p))
        return self._gru

    def predict(
        self,
        model_id: str,
        historical_obs: list[dict[str, Any]],
        issue_dt: datetime,
        agency: str = "IMD",
    ) -> dict[str, Any]:
        if model_id not in MODEL_B_WIND_CONFIGS:
            raise ValueError(f"Unknown experimental wind model: {model_id}")
        if agency.strip().upper() != "IMD":
            return {
                "status": "INCOMPATIBLE_AGENCY_CONVENTION",
                "model_id": model_id,
                "message": f"Model '{model_id}' is IMD 3-minute native only; incompatible with agency '{agency}'.",
            }
        if not historical_obs:
            return {
                "status": "INSUFFICIENT_HISTORY",
                "model_id": model_id,
                "message": "No causal historical observations available at issue time.",
            }

        # Filter strictly causal observations and verify authentic IMD 3-min NEWDELHI_WIND lineage
        valid_obs = []
        rejected_sources: set[str] = set()
        for obs in historical_obs:
            w = obs.get("wind_speed_knots") if obs.get("wind_speed_knots") is not None else obs.get("wind_knots")
            if w is None or float(w) <= 0:
                continue
            t_raw = obs.get("observation_time_utc") or obs.get("iso_time")
            t_dt = datetime.fromisoformat(str(t_raw).replace("Z", "+00:00"))
            if t_dt.tzinfo is None:
                t_dt = t_dt.replace(tzinfo=UTC)
            if t_dt <= issue_dt:
                src_ag = str(obs.get("source_agency") or "UNKNOWN").upper()
                avg_p = str(obs.get("wind_averaging_period") or obs.get("averaging_period") or "unknown")
                src_col = str(obs.get("source_column") or "UNKNOWN")
                if src_ag != "IMD" or avg_p != "3-min" or src_col not in ("NEWDELHI_WIND", "newdelhi_wind"):
                    rejected_sources.add(f"{src_ag}:{src_col}:{avg_p}")
                    continue
                subbasin = str(obs.get("subbasin") or "NI").upper()
                valid_obs.append((t_dt, float(obs["latitude"]), float(obs["longitude"]), float(w), subbasin))
        valid_obs.sort(key=lambda x: x[0])

        if rejected_sources and not valid_obs:
            return {
                "status": "INCOMPATIBLE_WIND_SOURCE",
                "model_id": model_id,
                "rejected_sources": sorted(rejected_sources),
                "message": (
                    f"IMD-native model '{model_id}' requires verified NEWDELHI_WIND (3-min) lineage; "
                    f"found incompatible/unverified source(s): {sorted(rejected_sources)}."
                ),
            }
        if rejected_sources and valid_obs:
            return {
                "status": "INCOMPATIBLE_WIND_SOURCE",
                "model_id": model_id,
                "rejected_sources": sorted(rejected_sources),
                "message": (
                    f"Mixed agency/source wind history detected ({sorted(rejected_sources)} mixed with IMD); "
                    "refusing to mix conventions."
                ),
            }

        if not valid_obs:
            return {
                "status": "MISSING_WIND_HISTORY",
                "model_id": model_id,
                "message": "Historical observations exist but contain no valid positive IMD 3-min NEWDELHI_WIND measurements.",
            }

        t0_dt, lat0, lon0, w0, subbasin0 = valid_obs[-1]

        if model_id == "imd_lgbm":
            mods, sha = self._load_lgbm()
            wm6 = next((w for t, _, _, w, _ in valid_obs if abs((t0_dt - t).total_seconds() - 21600) <= 60), None)
            wm12 = next((w for t, _, _, w, _ in valid_obs if abs((t0_dt - t).total_seconds() - 43200) <= 60), None)
            has_m6 = 1.0 if wm6 is not None else 0.0
            has_m12 = 1.0 if wm12 is not None else 0.0
            dt_prev = (t0_dt - valid_obs[-2][0]).total_seconds() / 3600.0 if len(valid_obs) >= 2 else 6.0
            month = t0_dt.month
            is_bb = 1.0 if subbasin0 == "BB" else (0.0 if subbasin0 == "AS" else (1.0 if lon0 >= 77.0 else 0.0))
            is_as = 1.0 if subbasin0 == "AS" else (0.0 if subbasin0 == "BB" else (1.0 if lon0 < 77.0 else 0.0))
            tab = np.array([[
                w0, lat0, lon0,
                is_bb,
                is_as,
                math.sin(2 * math.pi * month / 12.0),
                math.cos(2 * math.pi * month / 12.0),
                wm6 if has_m6 else w0, has_m6,
                wm12 if has_m12 else w0, has_m12,
                (w0 - wm6) if has_m6 else 0.0,
                (w0 - wm12) if has_m12 else 0.0,
                dt_prev,
            ]], dtype=np.float32)
            preds = [float(mods[i].predict(tab)[0]) for i in range(3)]
            missing_status = "COMPLETE_LAGS" if (has_m6 and has_m12) else "PARTIAL_LAGS_NATURAL_MISSINGNESS"
        else:
            model, max_hist, sha = self._load_gru()
            sub = valid_obs[-max_hist:]
            seq = np.zeros((1, max_hist, 6), dtype=np.float32)
            pad_start = max_hist - len(sub)
            prev_w = sub[0][3]
            for j, (t_dt, lat_v, lon_v, w_v, _sb) in enumerate(sub):
                pos = pad_start + j
                seq[0, pos, 0] = w_v / 100.0
                seq[0, pos, 1] = lat_v / 30.0
                seq[0, pos, 2] = lon_v / 100.0
                seq[0, pos, 3] = (t0_dt - t_dt).total_seconds() / 3600.0 / 24.0
                seq[0, pos, 4] = (w_v - prev_w) / 30.0 if j > 0 else 0.0
                seq[0, pos, 5] = 1.0
                prev_w = w_v
            with torch.no_grad():
                out = model(
                    torch.from_numpy(seq).to(self.device),
                    torch.tensor([w0], dtype=torch.float32, device=self.device),
                )
            preds = [float(v) for v in out[0].cpu().numpy()]
            missing_status = f"HISTORY_STEPS_{len(sub)}_OF_{max_hist}"

        horizons = []
        for idx, h in enumerate((6, 12, 24)):
            horizons.append({
                "lead_time_hours": h,
                "issue_time_utc": issue_dt.isoformat(),
                "valid_time_utc": (issue_dt + timedelta(hours=h)).isoformat(),
                "predicted_wind_knots": round(max(5.0, min(160.0, preds[idx])), 1),
                "wind_averaging_convention": "3-min",
                "model_id": model_id,
                "model_version": "1.0.0-m1_m2",
                "checkpoint_sha256": sha,
                "epistemic_status": "EXPERIMENTAL_CANDIDATE",
            })

        return {
            "status": "SUCCESS",
            "model_id": model_id,
            "model_identity": MODEL_B_WIND_CONFIGS[model_id]["architecture"],
            "checkpoint_sha256": sha,
            "wind_averaging_convention": "3-min",
            "required_history_coverage": f"{len(valid_obs)} causal fixes",
            "missing_data_status": missing_status,
            "epistemic_status": "EXPERIMENTAL_CANDIDATE",
            "horizons": horizons,
        }
