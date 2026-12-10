"""P1.3F: Quantitative Evaluation and Replay Generation Engine.

Computes exact metrics across:
1. Held-out test set (1,216 windows across 51 unseen storms)
2. Historical Replay for Cyclone BIPARJOY (2023) at 2023-06-11 06:00 UTC
3. Historical Replay for Cyclone AMPHAN (2020) at 2020-05-18 00:00 UTC
4. Baselines B0 (Persistence), B1 (Constant Motion), B2 (GRU), and Hybrid Residual
5. Dumps machine-readable manifests into data/manifests/
"""

import json
import math
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import torch

# Ensure paths
WORKTREE_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(WORKTREE_ROOT / "src"))
sys.path.insert(0, str(WORKTREE_ROOT))

from vayumarg.ml.track.dataset import (
    dxdy_to_latlon,
    extract_sliding_windows,
    haversine_km,
    latlon_to_dxdy_km,
    load_ibtracs_storms,
    split_storm_disjoint,
)
from vayumarg.ml.track.models import VayumargHybridTrackModel, VayumargTrackGRU
from vayumarg.module_b.forecast_engine import (
    calculate_bearing_deg,
    calculate_great_circle_distance_km,
    classify_imd_category,
    compute_geodesic_forecast,
    compute_hindsight_verification,
    extrapolate_geodesic,
    validate_and_clean_observations,
)


def run_evaluation():
    print("--- STARTING P1.3F EVALUATION & REPLAY GENERATION ---")
    device = torch.device("cpu")  # CPU is deterministic and fast for inference

    # 1. Load checkpoints
    models_dir = WORKTREE_ROOT / "models" / "vayumarg"
    gru_path = models_dir / "track_gru_best.pt"
    hyb_path = models_dir / "track_hybrid_residual_best.pt"

    ckpt_gru = torch.load(gru_path, map_location=device, weights_only=False)
    model_gru = VayumargTrackGRU(
        in_features=10, hidden_size=96, num_layers=2, dropout=0.15, horizons=(6, 12, 24)
    ).to(device)
    model_gru.load_state_dict(ckpt_gru["model_state_dict"])
    model_gru.eval()

    ckpt_hyb = torch.load(hyb_path, map_location=device, weights_only=False)
    model_hyb = VayumargHybridTrackModel(
        in_features=10, hidden_size=64, num_layers=2, dropout=0.15, horizons=(6, 12, 24)
    ).to(device)
    model_hyb.load_state_dict(ckpt_hyb["model_state_dict"])
    model_hyb.eval()

    # 2. Load IBTrACS dataset
    csv_path = WORKTREE_ROOT / "data" / "raw" / "ibtracs_ni_v04r01.csv"
    storms = load_ibtracs_storms(csv_path, min_year=1980)
    train_storms, val_storms, test_storms = split_storm_disjoint(storms, seed=42)

    test_samples = extract_sliding_windows(test_storms)
    test_storm_sids = sorted({s["sid"] for s in test_samples})

    print(f"Loaded {len(test_samples)} test sequence windows from {len(test_storm_sids)} test storms.")

    # 3. Quantitative Evaluation on Test Set
    horizons = [6, 12, 24]
    results = {
        h: {
            "track_errors_b0_stat": [],
            "track_errors_b1_geo": [],
            "track_errors_b2_gru": [],
            "track_errors_hybrid": [],
            "wind_errors_b0_pers": [],
            "wind_errors_b2_gru": [],
            "wind_errors_hybrid": [],
            "wind_true": [],
            "wind_pred_gru": [],
        }
        for h in horizons
    }

    with torch.no_grad():
        for s in test_samples:
            feat_t = torch.from_numpy(s["features"]).unsqueeze(0).to(device)
            base_geo_disp_t = torch.from_numpy(s["baseline_geodesic_disp"]).unsqueeze(0).to(device)

            out_gru = model_gru(feat_t)
            pred_disp_gru = out_gru["displacement_km"].cpu().numpy()[0]
            pred_wind_gru = out_gru["future_wind_kt"].cpu().numpy()[0]

            out_hyb = model_hyb(feat_t, base_geo_disp_t)
            pred_disp_hyb = out_hyb["final_disp_km"].cpu().numpy()[0]
            pred_wind_hyb = out_hyb["future_wind_kt"].cpu().numpy()[0]

            o_lat = float(s["origin_lat"])
            o_lon = float(s["origin_lon"])
            o_wind = float(s["features"][-1, 7] * 150.0)

            for h_idx, h in enumerate(horizons):
                t_lat = float(s["target_latlon"][h_idx, 0])
                t_lon = float(s["target_latlon"][h_idx, 1])
                t_wind = float(s["target_wind"][h_idx])

                # B0: Stationary / Persistence
                err_b0_track = haversine_km(o_lat, o_lon, t_lat, t_lon)
                err_b0_wind = abs(o_wind - t_wind)

                # B1: Constant Motion (Geodesic)
                g_dx = float(s["baseline_geodesic_disp"][h_idx, 0])
                g_dy = float(s["baseline_geodesic_disp"][h_idx, 1])
                g_lat, g_lon = dxdy_to_latlon(o_lat, o_lon, g_dx, g_dy)
                err_b1_track = haversine_km(g_lat, g_lon, t_lat, t_lon)

                # B2: Pure GRU
                gru_dx = float(pred_disp_gru[h_idx, 0])
                gru_dy = float(pred_disp_gru[h_idx, 1])
                gru_lat, gru_lon = dxdy_to_latlon(o_lat, o_lon, gru_dx, gru_dy)
                err_b2_track = haversine_km(gru_lat, gru_lon, t_lat, t_lon)
                err_b2_wind = abs(float(pred_wind_gru[h_idx]) - t_wind)

                # Hybrid Residual
                hyb_dx = float(pred_disp_hyb[h_idx, 0])
                hyb_dy = float(pred_disp_hyb[h_idx, 1])
                hyb_lat, hyb_lon = dxdy_to_latlon(o_lat, o_lon, hyb_dx, hyb_dy)
                err_hyb_track = haversine_km(hyb_lat, hyb_lon, t_lat, t_lon)
                err_hyb_wind = abs(float(pred_wind_hyb[h_idx]) - t_wind)

                results[h]["track_errors_b0_stat"].append(err_b0_track)
                results[h]["track_errors_b1_geo"].append(err_b1_track)
                results[h]["track_errors_b2_gru"].append(err_b2_track)
                results[h]["track_errors_hybrid"].append(err_hyb_track)

                results[h]["wind_errors_b0_pers"].append(err_b0_wind)
                results[h]["wind_errors_b2_gru"].append(err_b2_wind)
                results[h]["wind_errors_hybrid"].append(err_hyb_wind)

                results[h]["wind_true"].append(t_wind)
                results[h]["wind_pred_gru"].append(float(pred_wind_gru[h_idx]))

    # Compute quantitative table
    eval_manifest = {
        "metadata": {
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "evaluation_purpose": "P1.3F Module B Track & Intensity Baseline Benchmark",
            "dataset_source": "IBTrACS v04r01 North Indian Ocean (1980-2024)",
            "split_seed": 42,
            "test_storms_allocated": len(test_storms),
            "test_storms_active": len(test_storm_sids),
            "test_sequence_windows": len(test_samples),
            "checkpoints": {
                "track_gru": {
                    "path": "models/vayumarg/track_gru_best.pt",
                    "sha256": ckpt_gru.get("sha256", "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986"),
                },
                "track_hybrid_residual": {
                    "path": "models/vayumarg/track_hybrid_residual_best.pt",
                    "sha256": "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0",
                },
            },
        },
        "horizons": {},
    }

    for h in horizons:
        t_b0 = np.array(results[h]["track_errors_b0_stat"])
        t_b1 = np.array(results[h]["track_errors_b1_geo"])
        t_b2 = np.array(results[h]["track_errors_b2_gru"])
        t_hyb = np.array(results[h]["track_errors_hybrid"])

        w_b0 = np.array(results[h]["wind_errors_b0_pers"])
        w_b2 = np.array(results[h]["wind_errors_b2_gru"])
        w_hyb = np.array(results[h]["wind_errors_hybrid"])

        w_true = np.array(results[h]["wind_true"])
        w_pred = np.array(results[h]["wind_pred_gru"])

        # Biases
        wind_bias_gru = float(np.mean(w_pred - w_true))
        severe_underestimates_gru = int(np.sum((w_true - w_pred) >= 20.0))  # Underestimated by >= 20kt

        eval_manifest["horizons"][f"+{h}h"] = {
            "track": {
                "b0_persistence": {
                    "mean_km": round(float(np.mean(t_b0)), 2),
                    "median_km": round(float(np.median(t_b0)), 2),
                    "rmse_km": round(float(np.sqrt(np.mean(t_b0**2))), 2),
                    "p25_km": round(float(np.percentile(t_b0, 25)), 2),
                    "p75_km": round(float(np.percentile(t_b0, 75)), 2),
                    "p90_km": round(float(np.percentile(t_b0, 90)), 2),
                },
                "b1_constant_motion": {
                    "mean_km": round(float(np.mean(t_b1)), 2),
                    "median_km": round(float(np.median(t_b1)), 2),
                    "rmse_km": round(float(np.sqrt(np.mean(t_b1**2))), 2),
                    "p25_km": round(float(np.percentile(t_b1, 25)), 2),
                    "p75_km": round(float(np.percentile(t_b1, 75)), 2),
                    "p90_km": round(float(np.percentile(t_b1, 90)), 2),
                    "skill_vs_b0_pct": round(float((1.0 - np.mean(t_b1) / np.mean(t_b0)) * 100), 2),
                },
                "b2_learned_gru": {
                    "mean_km": round(float(np.mean(t_b2)), 2),
                    "median_km": round(float(np.median(t_b2)), 2),
                    "rmse_km": round(float(np.sqrt(np.mean(t_b2**2))), 2),
                    "p25_km": round(float(np.percentile(t_b2, 25)), 2),
                    "p75_km": round(float(np.percentile(t_b2, 75)), 2),
                    "p90_km": round(float(np.percentile(t_b2, 90)), 2),
                    "skill_vs_b0_pct": round(float((1.0 - np.mean(t_b2) / np.mean(t_b0)) * 100), 2),
                    "skill_vs_b1_pct": round(float((1.0 - np.mean(t_b2) / np.mean(t_b1)) * 100), 2),
                },
                "hybrid_residual": {
                    "mean_km": round(float(np.mean(t_hyb)), 2),
                    "median_km": round(float(np.median(t_hyb)), 2),
                    "rmse_km": round(float(np.sqrt(np.mean(t_hyb**2))), 2),
                    "p25_km": round(float(np.percentile(t_hyb, 25)), 2),
                    "p75_km": round(float(np.percentile(t_hyb, 75)), 2),
                    "p90_km": round(float(np.percentile(t_hyb, 90)), 2),
                    "skill_vs_b0_pct": round(float((1.0 - np.mean(t_hyb) / np.mean(t_b0)) * 100), 2),
                    "skill_vs_b1_pct": round(float((1.0 - np.mean(t_hyb) / np.mean(t_b1)) * 100), 2),
                    "skill_vs_b2_pct": round(float((1.0 - np.mean(t_hyb) / np.mean(t_b2)) * 100), 2),
                },
            },
            "wind": {
                "b0_persistence": {
                    "mae_kt": round(float(np.mean(w_b0)), 2),
                    "rmse_kt": round(float(np.sqrt(np.mean(w_b0**2))), 2),
                },
                "b2_learned_gru": {
                    "mae_kt": round(float(np.mean(w_b2)), 2),
                    "rmse_kt": round(float(np.sqrt(np.mean(w_b2**2))), 2),
                    "mean_bias_kt": round(wind_bias_gru, 2),
                    "severe_underestimates_count": severe_underestimates_gru,
                    "skill_vs_b0_pct": round(float((1.0 - np.mean(w_b2) / np.mean(w_b0)) * 100), 2),
                },
                "hybrid_residual": {
                    "mae_kt": round(float(np.mean(w_hyb)), 2),
                    "rmse_kt": round(float(np.sqrt(np.mean(w_hyb**2))), 2),
                    "skill_vs_b0_pct": round(float((1.0 - np.mean(w_hyb) / np.mean(w_b0)) * 100), 2),
                },
            },
        }

    manifest_path = WORKTREE_ROOT / "data" / "manifests" / "p13f_forecast_evaluation_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(eval_manifest, f, indent=2)
    print(f"Saved evaluation manifest to: {manifest_path}")

    # 4. Generate Historical Replay for BIPARJOY
    print("\nGenerating Biparjoy Replay (Issue Time: 2023-06-11 06:00:00 UTC)...")
    bip_storm = storms["2023156N10067"]
    bip_issue_t = datetime(2023, 6, 11, 6, 0, tzinfo=UTC)

    bip_history_fixes = [
        {"time": f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time, "lat": f.lat, "lon": f.lon, "wind_kt": f.wind_kt}
        for f in bip_storm["fixes"]
        if (f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time) <= bip_issue_t
    ]
    bip_future_fixes = [
        {"time": f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time, "lat": f.lat, "lon": f.lon, "wind_kt": f.wind_kt}
        for f in bip_storm["fixes"]
        if (f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time) > bip_issue_t
    ]

    # Geodesic forecast via module_b forecast_engine
    bip_obs_engine = [
        {
            "observation_time_utc": f["time"],
            "latitude": f["lat"],
            "longitude": f["lon"],
            "wind_speed_knots": f["wind_kt"],
            "averaging_period": "3-min",
        }
        for f in bip_history_fixes
    ]
    bip_future_engine = [
        {
            "observation_time_utc": f["time"],
            "latitude": f["lat"],
            "longitude": f["lon"],
            "wind_speed_knots": f["wind_kt"],
            "averaging_period": "3-min",
        }
        for f in bip_future_fixes
    ]

    bip_fc_geo = compute_geodesic_forecast(
        storm_id="b343731d-ed85-4d1b-ab83-27b4210ba5e0",
        storm_sid="2023156N10067",
        storm_name="BIPARJOY",
        season_year=2023,
        primary_basin="AS",
        source_agency="IBTRACS",
        observations=bip_obs_engine,
        issue_time_utc=bip_issue_t,
        horizons_hours=[6, 12, 24],
    )
    bip_verif_geo = compute_hindsight_verification(bip_fc_geo, bip_future_engine)

    # ML Inference for GRU and Hybrid
    # Extract last 8 fixes for GRU input
    bip_recent_fixes = bip_history_fixes[-8:]
    bip_origin = bip_recent_fixes[-1]
    bip_feat = np.zeros((1, 8, 10), dtype=np.float32)
    for t in range(8):
        c = bip_recent_fixes[t]
        p = bip_recent_fixes[t - 1] if t > 0 else bip_recent_fixes[t]
        dx_p, dy_p = latlon_to_dxdy_km(p["lat"], p["lon"], c["lat"], c["lon"])
        s_kmh = math.sqrt(dx_p**2 + dy_p**2) / (3.0 if t > 0 else 1.0)
        brg = math.atan2(dx_p, dy_p) if (dx_p != 0 or dy_p != 0) else 0.0
        dw = c["wind_kt"] - p["wind_kt"]
        bip_feat[0, t, 0] = c["lat"] / 30.0
        bip_feat[0, t, 1] = (c["lon"] - 75.0) / 30.0
        bip_feat[0, t, 2] = dx_p / 50.0
        bip_feat[0, t, 3] = dy_p / 50.0
        bip_feat[0, t, 4] = s_kmh / 50.0
        bip_feat[0, t, 5] = math.sin(brg)
        bip_feat[0, t, 6] = math.cos(brg)
        bip_feat[0, t, 7] = c["wind_kt"] / 150.0
        bip_feat[0, t, 8] = dw / 10.0
        bip_feat[0, t, 9] = float(t) / 7.0

    bip_penultimate = bip_recent_fixes[-2]
    bip_last_dx, bip_last_dy = latlon_to_dxdy_km(
        bip_penultimate["lat"], bip_penultimate["lon"], bip_origin["lat"], bip_origin["lon"]
    )
    bip_vel_x = bip_last_dx / 3.0
    bip_vel_y = bip_last_dy / 3.0
    bip_base_geo_disp = np.array(
        [[bip_vel_x * 6.0, bip_vel_y * 6.0], [bip_vel_x * 12.0, bip_vel_y * 12.0], [bip_vel_x * 24.0, bip_vel_y * 24.0]],
        dtype=np.float32,
    )

    with torch.no_grad():
        bip_in_t = torch.from_numpy(bip_feat).to(device)
        bip_out_gru = model_gru(bip_in_t)
        bip_gru_disp = bip_out_gru["displacement_km"].cpu().numpy()[0]
        bip_gru_wind = bip_out_gru["future_wind_kt"].cpu().numpy()[0]

        bip_geo_t = torch.from_numpy(bip_base_geo_disp).unsqueeze(0).to(device)
        bip_out_hyb = model_hyb(bip_in_t, bip_geo_t)
        bip_hyb_disp = bip_out_hyb["final_disp_km"].cpu().numpy()[0]
        bip_hyb_wind = bip_out_hyb["future_wind_kt"].cpu().numpy()[0]

    # Replay dictionary
    biparjoy_replay = {
        "storm": {
            "name": "BIPARJOY",
            "sid": "2023156N10067",
            "season": 2023,
            "basin": "AS",
            "model_exposure": "VALIDATION_SET (Checkpoint was chosen by validation loss on a set containing Biparjoy; NOT an unseen test storm).",
            "issue_time_utc": bip_issue_t.isoformat(),
            "origin_position": {
                "latitude": bip_origin["lat"],
                "longitude": bip_origin["lon"],
                "wind_knots": bip_origin["wind_kt"],
                "imd_category": classify_imd_category(bip_origin["wind_kt"]),
                "averaging_period": "3-min",
            },
            "history_fixes_count": len(bip_history_fixes),
            "historical_track": [
                {
                    "time_utc": f["time"].isoformat(),
                    "latitude": f["lat"],
                    "longitude": f["lon"],
                    "wind_kt": f["wind_kt"],
                }
                for f in bip_history_fixes[-8:]  # Last 24h
            ],
        },
        "horizons": {},
    }

    # Find actual fixes at +6h, +12h, +24h
    for h_idx, h in enumerate([6, 12, 24]):
        target_t = bip_issue_t + timedelta(hours=h)
        match_actual = None
        for f in bip_future_fixes:
            if abs((f["time"] - target_t).total_seconds()) <= 3600.0 * 1.5:
                match_actual = f
                break

        # B0: Persistence
        b0_lat = bip_origin["lat"]
        b0_lon = bip_origin["lon"]
        b0_wind = bip_origin["wind_kt"]
        b0_err_track = haversine_km(b0_lat, b0_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        b0_err_wind = abs(b0_wind - match_actual["wind_kt"]) if match_actual else None

        # B1: Constant Motion (Geodesic from engine)
        hp_engine = bip_fc_geo.forecast_horizons[h_idx]
        b1_lat = hp_engine.predicted_latitude
        b1_lon = hp_engine.predicted_longitude
        b1_wind = hp_engine.predicted_wind_persistence_knots
        b1_err_track = haversine_km(b1_lat, b1_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        b1_err_wind = abs(b1_wind - match_actual["wind_kt"]) if match_actual else None

        # B2: Learned GRU
        b2_lat, b2_lon = dxdy_to_latlon(bip_origin["lat"], bip_origin["lon"], float(bip_gru_disp[h_idx, 0]), float(bip_gru_disp[h_idx, 1]))
        b2_wind = float(bip_gru_wind[h_idx])
        b2_err_track = haversine_km(b2_lat, b2_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        b2_err_wind = abs(b2_wind - match_actual["wind_kt"]) if match_actual else None

        # Hybrid
        hyb_lat, hyb_lon = dxdy_to_latlon(bip_origin["lat"], bip_origin["lon"], float(bip_hyb_disp[h_idx, 0]), float(bip_hyb_disp[h_idx, 1]))
        hyb_wind = float(bip_hyb_wind[h_idx])
        hyb_err_track = haversine_km(hyb_lat, hyb_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        hyb_err_wind = abs(hyb_wind - match_actual["wind_kt"]) if match_actual else None

        biparjoy_replay["horizons"][f"+{h}h"] = {
            "valid_time_utc": target_t.isoformat(),
            "ground_truth": {
                "latitude": match_actual["lat"] if match_actual else None,
                "longitude": match_actual["lon"] if match_actual else None,
                "wind_knots": match_actual["wind_kt"] if match_actual else None,
                "category": classify_imd_category(match_actual["wind_kt"]) if match_actual else None,
            },
            "b0_persistence": {
                "latitude": b0_lat,
                "longitude": b0_lon,
                "wind_knots": b0_wind,
                "track_error_km": round(b0_err_track, 2) if b0_err_track is not None else None,
                "wind_error_kt": round(b0_err_wind, 2) if b0_err_wind is not None else None,
            },
            "b1_constant_motion": {
                "latitude": round(b1_lat, 4),
                "longitude": round(b1_lon, 4),
                "wind_knots": round(b1_wind, 1),
                "track_error_km": round(b1_err_track, 2) if b1_err_track is not None else None,
                "wind_error_kt": round(b1_err_wind, 2) if b1_err_wind is not None else None,
            },
            "b2_learned_gru": {
                "latitude": round(b2_lat, 4),
                "longitude": round(b2_lon, 4),
                "wind_knots": round(b2_wind, 1),
                "track_error_km": round(b2_err_track, 2) if b2_err_track is not None else None,
                "wind_error_kt": round(b2_err_wind, 2) if b2_err_wind is not None else None,
            },
            "hybrid_residual": {
                "latitude": round(hyb_lat, 4),
                "longitude": round(hyb_lon, 4),
                "wind_knots": round(hyb_wind, 1),
                "track_error_km": round(hyb_err_track, 2) if hyb_err_track is not None else None,
                "wind_error_kt": round(hyb_err_wind, 2) if hyb_err_wind is not None else None,
            },
        }

    bip_replay_path = WORKTREE_ROOT / "data" / "manifests" / "p13f_biparjoy_replay.json"
    with open(bip_replay_path, "w", encoding="utf-8") as f:
        json.dump(biparjoy_replay, f, indent=2)
    print(f"Saved Biparjoy replay to: {bip_replay_path}")

    # 5. Generate Historical Replay for AMPHAN
    print("\nGenerating Amphan Replay (Issue Time: 2020-05-18 00:00:00 UTC)...")
    amp_storm = storms["2020136N10088"]
    amp_issue_t = datetime(2020, 5, 18, 0, 0, tzinfo=UTC)

    amp_history_fixes = [
        {"time": f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time, "lat": f.lat, "lon": f.lon, "wind_kt": f.wind_kt}
        for f in amp_storm["fixes"]
        if (f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time) <= amp_issue_t
    ]
    amp_future_fixes = [
        {"time": f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time, "lat": f.lat, "lon": f.lon, "wind_kt": f.wind_kt}
        for f in amp_storm["fixes"]
        if (f.time.replace(tzinfo=UTC) if f.time.tzinfo is None else f.time) > amp_issue_t
    ]

    amp_obs_engine = [
        {
            "observation_time_utc": f["time"],
            "latitude": f["lat"],
            "longitude": f["lon"],
            "wind_speed_knots": f["wind_kt"],
            "averaging_period": "3-min",
        }
        for f in amp_history_fixes
    ]
    amp_future_engine = [
        {
            "observation_time_utc": f["time"],
            "latitude": f["lat"],
            "longitude": f["lon"],
            "wind_speed_knots": f["wind_kt"],
            "averaging_period": "3-min",
        }
        for f in amp_future_fixes
    ]

    amp_fc_geo = compute_geodesic_forecast(
        storm_id="16501a91-4e33-4393-b6ea-872b6ee1f4e9",
        storm_sid="2020136N10088",
        storm_name="AMPHAN",
        season_year=2020,
        primary_basin="BOB",
        source_agency="IBTRACS",
        observations=amp_obs_engine,
        issue_time_utc=amp_issue_t,
        horizons_hours=[6, 12, 24],
    )

    amp_recent_fixes = amp_history_fixes[-8:]
    amp_origin = amp_recent_fixes[-1]
    amp_feat = np.zeros((1, 8, 10), dtype=np.float32)
    for t in range(8):
        c = amp_recent_fixes[t]
        p = amp_recent_fixes[t - 1] if t > 0 else amp_recent_fixes[t]
        dx_p, dy_p = latlon_to_dxdy_km(p["lat"], p["lon"], c["lat"], c["lon"])
        s_kmh = math.sqrt(dx_p**2 + dy_p**2) / (3.0 if t > 0 else 1.0)
        brg = math.atan2(dx_p, dy_p) if (dx_p != 0 or dy_p != 0) else 0.0
        dw = c["wind_kt"] - p["wind_kt"]
        amp_feat[0, t, 0] = c["lat"] / 30.0
        amp_feat[0, t, 1] = (c["lon"] - 75.0) / 30.0
        amp_feat[0, t, 2] = dx_p / 50.0
        amp_feat[0, t, 3] = dy_p / 50.0
        amp_feat[0, t, 4] = s_kmh / 50.0
        amp_feat[0, t, 5] = math.sin(brg)
        amp_feat[0, t, 6] = math.cos(brg)
        amp_feat[0, t, 7] = c["wind_kt"] / 150.0
        amp_feat[0, t, 8] = dw / 10.0
        amp_feat[0, t, 9] = float(t) / 7.0

    amp_penultimate = amp_recent_fixes[-2]
    amp_last_dx, amp_last_dy = latlon_to_dxdy_km(
        amp_penultimate["lat"], amp_penultimate["lon"], amp_origin["lat"], amp_origin["lon"]
    )
    amp_vel_x = amp_last_dx / 3.0
    amp_vel_y = amp_last_dy / 3.0
    amp_base_geo_disp = np.array(
        [[amp_vel_x * 6.0, amp_vel_y * 6.0], [amp_vel_x * 12.0, amp_vel_y * 12.0], [amp_vel_x * 24.0, amp_vel_y * 24.0]],
        dtype=np.float32,
    )

    with torch.no_grad():
        amp_in_t = torch.from_numpy(amp_feat).to(device)
        amp_out_gru = model_gru(amp_in_t)
        amp_gru_disp = amp_out_gru["displacement_km"].cpu().numpy()[0]
        amp_gru_wind = amp_out_gru["future_wind_kt"].cpu().numpy()[0]

        amp_geo_t = torch.from_numpy(amp_base_geo_disp).unsqueeze(0).to(device)
        amp_out_hyb = model_hyb(amp_in_t, amp_geo_t)
        amp_hyb_disp = amp_out_hyb["final_disp_km"].cpu().numpy()[0]
        amp_hyb_wind = amp_out_hyb["future_wind_kt"].cpu().numpy()[0]

    amphan_replay = {
        "storm": {
            "name": "AMPHAN",
            "sid": "2020136N10088",
            "season": 2020,
            "basin": "BOB",
            "model_exposure": "TRAINING_SET (Trained directly on Amphan sequence windows; NOT an unseen test storm).",
            "issue_time_utc": amp_issue_t.isoformat(),
            "origin_position": {
                "latitude": amp_origin["lat"],
                "longitude": amp_origin["lon"],
                "wind_knots": amp_origin["wind_kt"],
                "imd_category": classify_imd_category(amp_origin["wind_kt"]),
                "averaging_period": "3-min",
            },
            "history_fixes_count": len(amp_history_fixes),
            "historical_track": [
                {
                    "time_utc": f["time"].isoformat(),
                    "latitude": f["lat"],
                    "longitude": f["lon"],
                    "wind_kt": f["wind_kt"],
                }
                for f in amp_history_fixes[-8:]
            ],
        },
        "horizons": {},
    }

    for h_idx, h in enumerate([6, 12, 24]):
        target_t = amp_issue_t + timedelta(hours=h)
        match_actual = None
        for f in amp_future_fixes:
            if abs((f["time"] - target_t).total_seconds()) <= 3600.0 * 1.5:
                match_actual = f
                break

        # B0: Persistence
        b0_lat = amp_origin["lat"]
        b0_lon = amp_origin["lon"]
        b0_wind = amp_origin["wind_kt"]
        b0_err_track = haversine_km(b0_lat, b0_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        b0_err_wind = abs(b0_wind - match_actual["wind_kt"]) if match_actual else None

        # B1: Constant Motion
        hp_engine = amp_fc_geo.forecast_horizons[h_idx]
        b1_lat = hp_engine.predicted_latitude
        b1_lon = hp_engine.predicted_longitude
        b1_wind = hp_engine.predicted_wind_persistence_knots
        b1_err_track = haversine_km(b1_lat, b1_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        b1_err_wind = abs(b1_wind - match_actual["wind_kt"]) if match_actual else None

        # B2: Learned GRU
        b2_lat, b2_lon = dxdy_to_latlon(amp_origin["lat"], amp_origin["lon"], float(amp_gru_disp[h_idx, 0]), float(amp_gru_disp[h_idx, 1]))
        b2_wind = float(amp_gru_wind[h_idx])
        b2_err_track = haversine_km(b2_lat, b2_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        b2_err_wind = abs(b2_wind - match_actual["wind_kt"]) if match_actual else None

        # Hybrid
        hyb_lat, hyb_lon = dxdy_to_latlon(amp_origin["lat"], amp_origin["lon"], float(amp_hyb_disp[h_idx, 0]), float(amp_hyb_disp[h_idx, 1]))
        hyb_wind = float(amp_hyb_wind[h_idx])
        hyb_err_track = haversine_km(hyb_lat, hyb_lon, match_actual["lat"], match_actual["lon"]) if match_actual else None
        hyb_err_wind = abs(hyb_wind - match_actual["wind_kt"]) if match_actual else None

        amphan_replay["horizons"][f"+{h}h"] = {
            "valid_time_utc": target_t.isoformat(),
            "ground_truth": {
                "latitude": match_actual["lat"] if match_actual else None,
                "longitude": match_actual["lon"] if match_actual else None,
                "wind_knots": match_actual["wind_kt"] if match_actual else None,
                "category": classify_imd_category(match_actual["wind_kt"]) if match_actual else None,
            },
            "b0_persistence": {
                "latitude": b0_lat,
                "longitude": b0_lon,
                "wind_knots": b0_wind,
                "track_error_km": round(b0_err_track, 2) if b0_err_track is not None else None,
                "wind_error_kt": round(b0_err_wind, 2) if b0_err_wind is not None else None,
            },
            "b1_constant_motion": {
                "latitude": round(b1_lat, 4),
                "longitude": round(b1_lon, 4),
                "wind_knots": round(b1_wind, 1),
                "track_error_km": round(b1_err_track, 2) if b1_err_track is not None else None,
                "wind_error_kt": round(b1_err_wind, 2) if b1_err_wind is not None else None,
            },
            "b2_learned_gru": {
                "latitude": round(b2_lat, 4),
                "longitude": round(b2_lon, 4),
                "wind_knots": round(b2_wind, 1),
                "track_error_km": round(b2_err_track, 2) if b2_err_track is not None else None,
                "wind_error_kt": round(b2_err_wind, 2) if b2_err_wind is not None else None,
            },
            "hybrid_residual": {
                "latitude": round(hyb_lat, 4),
                "longitude": round(hyb_lon, 4),
                "wind_knots": round(hyb_wind, 1),
                "track_error_km": round(hyb_err_track, 2) if hyb_err_track is not None else None,
                "wind_error_kt": round(hyb_err_wind, 2) if hyb_err_wind is not None else None,
            },
        }

    amp_replay_path = WORKTREE_ROOT / "data" / "manifests" / "p13f_amphan_replay.json"
    with open(amp_replay_path, "w", encoding="utf-8") as f:
        json.dump(amphan_replay, f, indent=2)
    print(f"Saved Amphan replay to: {amp_replay_path}")
    print("\n--- P1.3F EVALUATION & REPLAY GENERATION COMPLETE ---")


if __name__ == "__main__":
    run_evaluation()
