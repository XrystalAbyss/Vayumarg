"""E3E Gate 0: Synchronize data/manifests/vayumarg_dataset_index.json with VAYUMARG 4.0 M4A/M4B/M5A/M5B & S1-E."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
INDEX_PATH = REPO / "data/manifests/vayumarg_dataset_index.json"


def _sha256_or_none(rel: str) -> tuple[str | None, int | None]:
    p = REPO / rel
    if p.is_file():
        h = hashlib.sha256()
        with p.open("rb") as fh:
            for ch in iter(lambda: fh.read(1 << 20), b""):
                h.update(ch)
        return h.hexdigest(), p.stat().st_size
    return None, None


def main() -> int:
    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))

    # 1. Keep D0 cohort intact and add separate M4A and M5A/M5B cohort summaries (never summed)
    m4a = json.loads((REPO / "reports/evaluation_sprint/M4A/NEW_CORPUS_READINESS.json").read_text(encoding="utf-8"))
    m5a = json.loads((REPO / "reports/evaluation_sprint/M5A/NEW_SATELLITE_CORPUS.json").read_text(encoding="utf-8"))
    m5b = json.loads((REPO / "reports/evaluation_sprint/M5B/M5B_ENSEMBLE_RESULTS.json").read_text(encoding="utf-8"))
    s1e_storage = json.loads((REPO / "reports/storage_migration/S1_E/POST_DELETE_STORAGE.json").read_text(encoding="utf-8"))

    idx["summary"]["cohorts"] = {
        "d0_insat_pilot": {
            "raw_on_disk": idx["summary"]["populations"]["raw_on_disk"],
            "qualified_four_channel": idx["summary"]["populations"]["qualified_four_channel"],
            "independent_cyclones": idx["summary"]["populations"]["independent_cyclones"],
            "note": "D0 INSAT-3DR L1C pilot cohort (2017-2024); raw MOSDAC granules archived on D:\\VAYUMARG_ARCHIVE\\mosdac_raw.",
        },
        "m4a_adaptation_cohort": {
            "new_unique_storms": m4a["new_unique_storms"],
            "new_verified_granules": m4a["new_verified_granules"],
            "new_labelled_crops": m4a["new_labelled_crops"],
            "splits": m4a["splits"],
            "note": "M4A INSAT-3DR/3DS L1C_SGP adaptation corpus (train: 27, val: 7, test: 21; 3 protected holdout storms).",
        },
        "m5a_m5b_frozen_test_cohort": {
            "m5a_verified_granules": m5a["total_verified_granules"],
            "m5a_usable_labelled_crops": m5a["usable_labelled_crops"],
            "m5a_unique_storms": m5a["unique_storms"],
            "m5b_frozen_test_storms": 5,
            "m5b_frozen_test_crops": 50,
            "m5b_ge_64kt_crops": 21,
            "note": "M5B independent 5-storm (ASANI, BIPARJOY, MANDOUS, MOCHA, TEJ / ARNAB provisional) 50-crop JTWC 1-min test cohort.",
        },
        "storage_footprint_c": {
            "total_deleted_files": s1e_storage["total_deleted_files"],
            "total_deleted_bytes": s1e_storage["total_deleted_bytes"],
            "c_project_logical_gb": s1e_storage["c_project_logical_gb_after"],
        },
    }

    # 2. Enrich dataset profiles with exact storage provenance & sample_unit
    ds_meta: dict[str, dict[str, Any]] = {
        "nasa_tropical_cyclone": {
            "sample_unit": "single-channel IR storm crop (256x256)",
            "archive_bucket": "hf_research",
            "probe_rel_path": "data/raw/satellite/nasa_cyclone/images/nasa_tropical_storm_competition_train_source_gme_361.jpg",
            "hf_hosted": True,
            "storage_note": "Archived in D:\\VAYUMARG_ARCHIVE\\hf_research and XrystalAbyss/Vayumarg-Research-Archive (HF private).",
        },
        "tcir": {
            "sample_unit": "4-channel Geo/PMW typhoon frame (201x201)",
            "archive_bucket": "hf_research",
            "probe_rel_path": "data/processed/satellite/tcir_io_clean.h5",
            "hf_hosted": True,
            "storage_note": "Archived in D:\\VAYUMARG_ARCHIVE\\hf_research and XrystalAbyss/Vayumarg-Research-Archive (HF private, MIT license).",
        },
        "ibtracs": {
            "sample_unit": "6-hourly cyclone best-track fix",
            "archive_bucket": "local_core",
            "probe_rel_path": "data/raw/ibtracs_ni_v04r01.csv",
            "hf_hosted": False,
            "storage_note": "Core local offline CSV on C: (data/raw/ibtracs_ni_v04r01.csv). Preserves agency-native wind conventions.",
        },
        "insat3dr_l1c": {
            "sample_unit": "4-channel INSAT-3DR/3DS L1C_SGP crop (201x201)",
            "archive_bucket": "mosdac_raw",
            "probe_rel_path": "data/raw/satellite/insat/m4a_new_storms/3RIMG_03OCT2025_0615_L1C_SGP_V01R00.h5",
            "hf_hosted": False,
            "storage_note": "Raw MOSDAC granules archived exclusively on external drive D:\\VAYUMARG_ARCHIVE\\mosdac_raw (NOT hosted on HF per SAC/ISRO terms). 18 demo crops remain local on C:.",
        },
        "imd_rsmc": {
            "sample_unit": "IMD 3-min sustained best-track fix",
            "archive_bucket": "local_core",
            "probe_rel_path": "data/raw/ibtracs_ni_v04r01.csv",
            "hf_hosted": False,
            "storage_note": "Core local IBTrACS/IMD reference on C: (3-min sustained wind convention).",
        },
        "module_b_windows": {
            "sample_unit": "12h/24h causal synoptic track + wind sequence",
            "archive_bucket": "hf_research",
            "probe_rel_path": "data/processed/datasets_d0/dataset_b_imd_sequences.csv",
            "hf_hosted": True,
            "storage_note": "Sequence CSV archived in D:\\VAYUMARG_ARCHIVE\\hf_research and HF private; production B3 checkpoint local on C:.",
        },
    }
    for ds in idx["datasets"]:
        meta = ds_meta.get(ds["dataset_id"], {})
        ds.update(meta)

    # 3. Synchronize Models list with PRODUCTION_BASELINE, EXPERIMENTAL_CANDIDATE, RESEARCH_BASELINE roles
    expc = m5b["all_5_storms_50_crops"]["ExpC_ResNet18_IR_WV_BoundedFullFT"]
    expb = m5b["all_5_storms_50_crops"]["ExpB_ResNet18_IR_WV_PartialFT_Bal"]
    m3_zs = m5b["all_5_storms_50_crops"]["M3_A3_resnet18_ir1_wv_seed42"]

    cnn_sha, cnn_sz = _sha256_or_none("models/vayumarg/vision/satellite_cnn_best.pt")
    clstm_sha, clstm_sz = _sha256_or_none("models/vayumarg/vision/satellite_convlstm_best.pt")
    b3_sha, b3_sz = _sha256_or_none("models/vayumarg/track_hybrid_residual_best.pt")
    b2_sha, b2_sz = _sha256_or_none("models/vayumarg/track_gru_best.pt")

    idx["models"] = [
        {
            "model_id": "satellite_cnn",
            "name": "Module A Production Baseline (ResNet-18 TIR-1)",
            "role": "PRODUCTION_BASELINE",
            "status": "PRODUCTION_BASELINE",
            "architecture": "ResNet-18 single-frame TIR-1 regressor",
            "dataset_used": "TCIR + INSAT L1B_STD / L1C_SGP archival crops",
            "wind_convention": "JTWC_1min",
            "checkpoint_path": "models/vayumarg/vision/satellite_cnn_best.pt",
            "sha256": cnn_sha,
            "file_size_bytes": cnn_sz,
            "test_mae_kt": None,
            "source_evidence": "Production baseline default in Satellite Laboratory; immutable on C:.",
        },
        {
            "model_id": "ExpC_ResNet18_IR_WV_BoundedFullFT",
            "name": "ExpC INSAT IR+WV ResNet-18 (3-Seed Bounded Full FT)",
            "role": "EXPERIMENTAL_CANDIDATE",
            "status": "EXPERIMENTAL_CANDIDATE",
            "architecture": "ResNet-18 dual-channel (TIR-1 + WV) 3-seed ensemble",
            "dataset_used": "M4A INSAT L1C_SGP -> Frozen M5B 5-storm test cohort (50 crops, 21 >=64 kt)",
            "wind_convention": "JTWC_1min",
            "input_requirement": "L1C_SGP_ONLY (rejects L1B_STD with 422 INCOMPATIBLE_INPUT)",
            "checkpoint_path": "models/vayumarg/candidates/m4b/expc_seed{42,123,777}.pt",
            "sha256": "6-seed M4B finalist registry (local C:)",
            "test_mae_kt": expc["storm_equal_mae_kt"],
            "test_rmse_kt": expc["rmse_kt"],
            "test_mean_bias_kt": expc["bias_kt"],
            "ge_64kt_mae_kt": expc["ge_64kt_mae_kt"],
            "pearson_r": expc["pearson_r"],
            "cohort": "M5B_5_STORM_50_CROPS",
            "source_evidence": "reports/evaluation_sprint/M5B/M5B_ENSEMBLE_RESULTS.json (M5B_ACCEPTED_WITH_CONDITIONS; 4-storm sensitivity excl. ARNAB: 16.0983 kt).",
        },
        {
            "model_id": "ExpB_ResNet18_IR_WV_PartialFT_Bal",
            "name": "ExpB INSAT IR+WV ResNet-18 (3-Seed Partial FT Balanced)",
            "role": "EXPERIMENTAL_CANDIDATE",
            "status": "EXPERIMENTAL_CANDIDATE",
            "architecture": "ResNet-18 dual-channel (TIR-1 + WV) 3-seed ensemble",
            "dataset_used": "M4A INSAT L1C_SGP -> Frozen M5B 5-storm test cohort (50 crops, 21 >=64 kt)",
            "wind_convention": "JTWC_1min",
            "checkpoint_path": "models/vayumarg/candidates/m4b/expb_seed{42,123,777}.pt",
            "test_mae_kt": expb["storm_equal_mae_kt"],
            "test_rmse_kt": expb["rmse_kt"],
            "test_mean_bias_kt": expb["bias_kt"],
            "ge_64kt_mae_kt": expb["ge_64kt_mae_kt"],
            "pearson_r": expb["pearson_r"],
            "cohort": "M5B_5_STORM_50_CROPS",
            "source_evidence": "reports/evaluation_sprint/M5B/M5B_ENSEMBLE_RESULTS.json (same M5B 5-storm cohort as ExpC).",
        },
        {
            "model_id": "M3_A3_resnet18_ir1_wv_seed42",
            "name": "M3 A3 ResNet-18 IR+WV Zero-Shot Baseline",
            "role": "RESEARCH_BASELINE",
            "status": "RESEARCH_BASELINE",
            "architecture": "ResNet-18 TCIR IR+WV zero-shot transfer",
            "dataset_used": "TCIR -> Zero-shot on Frozen M5B 5-storm test cohort (50 crops)",
            "wind_convention": "JTWC_1min",
            "checkpoint_path": "models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt",
            "test_mae_kt": m3_zs["storm_equal_mae_kt"],
            "test_rmse_kt": m3_zs["rmse_kt"],
            "test_mean_bias_kt": m3_zs["bias_kt"],
            "ge_64kt_mae_kt": m3_zs["ge_64kt_mae_kt"],
            "pearson_r": m3_zs["pearson_r"],
            "cohort": "M5B_5_STORM_50_CROPS",
            "source_evidence": "reports/evaluation_sprint/M5B/M5B_ENSEMBLE_RESULTS.json (same M5B 5-storm cohort as ExpB/ExpC).",
        },
        {
            "model_id": "track_hybrid_residual",
            "name": "Module B Production Track (B3 Geodesic + Hybrid Residual)",
            "role": "PRODUCTION_BASELINE",
            "status": "PRODUCTION_BASELINE",
            "architecture": "Geodesic kinematics + neural residual correction (+6h/+12h/+24h)",
            "dataset_used": "IBTrACS North Indian Ocean causal best-track sequences",
            "wind_convention": "DECOUPLED_TRACK_ONLY (paired with W0 / LightGBM / CompactGRU 3-min wind)",
            "checkpoint_path": "models/vayumarg/track_hybrid_residual_best.pt",
            "sha256": b3_sha,
            "file_size_bytes": b3_sz,
            "source_evidence": "Production Module B track default; decoupled from Module A.",
        },
        {
            "model_id": "track_gru",
            "name": "Module B Track GRU Candidate (B2)",
            "role": "RESEARCH_BASELINE",
            "status": "RESEARCH_BASELINE",
            "architecture": "Sequence GRU displacement regressor (+6h/+12h/+24h)",
            "dataset_used": "IBTrACS North Indian Ocean causal best-track sequences",
            "wind_convention": "DECOUPLED_TRACK_ONLY",
            "checkpoint_path": "models/vayumarg/track_gru_best.pt",
            "sha256": b2_sha,
            "file_size_bytes": b2_sz,
            "source_evidence": "Research track baseline in Replay Studio.",
        },
        {
            "model_id": "imd_lgbm",
            "name": "Module B Future Wind (LightGBM 3-min)",
            "role": "EXPERIMENTAL_CANDIDATE",
            "status": "EXPERIMENTAL_CANDIDATE",
            "architecture": "LightGBM tabular horizon regressor (+6h/+12h/+24h)",
            "dataset_used": "IBTrACS IMD NEWDELHI_WIND 3-min sequences",
            "wind_convention": "IMD_3min",
            "checkpoint_path": "models/vayumarg/candidates/evaluation/model_b_wind_lgbm_seed42.pkl",
            "sha256": "5832b40dc6011dae0d3015fa9e52b8eff6899b814c3fb32d172e0e338dc7635e",
            "source_evidence": "Archived in D:\\VAYUMARG_ARCHIVE\\hf_research & HF private; resolved via DataResolver.",
        },
        {
            "model_id": "imd_compact_gru",
            "name": "Module B Future Wind (CompactGRU 3-min)",
            "role": "EXPERIMENTAL_CANDIDATE",
            "status": "EXPERIMENTAL_CANDIDATE",
            "architecture": "CompactGRU temporal wind regressor (+6h/+12h/+24h)",
            "dataset_used": "IBTrACS IMD NEWDELHI_WIND 3-min sequences",
            "wind_convention": "IMD_3min",
            "checkpoint_path": "models/vayumarg/candidates/evaluation/model_b_wind_compactgru_seed42.pt",
            "sha256": "34f1b504c6441ead018fed3eaceed4a9d8d60fc58fee97632b4a123ffeb62a96",
            "source_evidence": "Archived in D:\\VAYUMARG_ARCHIVE\\hf_research & HF private; resolved via DataResolver.",
        },
        {
            "model_id": "satellite_convlstm",
            "name": "Module A Nowcasting (Spatiotemporal ConvLSTM)",
            "role": "PRODUCTION_BASELINE",
            "status": "PRODUCTION_BASELINE",
            "architecture": "Spatiotemporal ConvLSTM (+3h Suite B Earth-fixed nowcasting)",
            "dataset_used": "Sequential INSAT IR frames",
            "wind_convention": "BRIGHTNESS_TEMP_KELVIN",
            "checkpoint_path": "models/vayumarg/vision/satellite_convlstm_best.pt",
            "sha256": clstm_sha,
            "file_size_bytes": clstm_sz,
            "source_evidence": "Production ConvLSTM checkpoint; Suite B causal evaluation only.",
        },
    ]

    INDEX_PATH.write_text(json.dumps(idx, indent=2), encoding="utf-8")
    print("Synchronized vayumarg_dataset_index.json successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
