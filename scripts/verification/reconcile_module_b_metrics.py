"""
VAYUMARG v3.0 - Module B Forensic Reconciliation Script
Compares:
1. Sample-weighted mean across all 1,216 test windows
2. Window-level median across all 1,216 test windows
3. Storm-macro unweighted mean across all 51 active test storms
4. Pre-filtered scorecard subset (historical N=142)
"""
import sys
from pathlib import Path
import json
import numpy as np
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from scripts.ml.verify_hybrid_empirical_evidence import (
    load_ibtracs_storms, extract_sliding_windows, split_storm_disjoint,
    VayumargTrackGRU, VayumargHybridTrackModel, haversine_km, dxdy_to_latlon
)

def run():
    csv_path = PROJECT_ROOT / "data" / "raw" / "ibtracs_ni_v04r01.csv"
    storms = load_ibtracs_storms(csv_path, min_year=1980)

    train_storms, val_storms, test_storms = split_storm_disjoint(storms, seed=42)
    test_samples = extract_sliding_windows(test_storms)
    test_storm_sids = sorted({s['sid'] for s in test_samples})

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    ckpt_gru = torch.load(PROJECT_ROOT / "models/vayumarg/track_gru_best.pt", map_location=device, weights_only=False)
    model_gru = VayumargTrackGRU(in_features=10, hidden_size=96, num_layers=2, dropout=0.15, horizons=(6, 12, 24)).to(device)
    model_gru.load_state_dict(ckpt_gru['model_state_dict'])
    model_gru.eval()

    ckpt_hyb = torch.load(PROJECT_ROOT / "models/vayumarg/track_hybrid_residual_best.pt", map_location=device, weights_only=False)
    model_hyb = VayumargHybridTrackModel(in_features=10, hidden_size=64, num_layers=2, dropout=0.15).to(device)
    model_hyb.load_state_dict(ckpt_hyb['model_state_dict'])
    model_hyb.eval()

    storm_errors = {
        sid: {h: {'geo': [], 'gru': [], 'hyb': [], 'stat': []} for h in [6, 12, 24]}
        for sid in test_storm_sids
    }

    all_errors = {
        'stationary': {h: [] for h in [6, 12, 24]},
        'geodesic': {h: [] for h in [6, 12, 24]},
        'gru': {h: [] for h in [6, 12, 24]},
        'hybrid': {h: [] for h in [6, 12, 24]},
    }

    with torch.no_grad():
        for sample in test_samples:
            sid = sample['sid']
            feat_t = torch.from_numpy(sample['features']).unsqueeze(0).to(device)
            base_geo_disp_t = torch.from_numpy(sample['baseline_geodesic_disp']).unsqueeze(0).to(device)
            base_geo_np = sample['baseline_geodesic_disp']
            target_latlon = sample['target_latlon']
            origin_lat = sample['origin_lat']
            origin_lon = sample['origin_lon']

            out_gru = model_gru(feat_t)
            gru_disp = out_gru['displacement_km'].squeeze(0).cpu().numpy()

            out_hyb = model_hyb(feat_t, base_geo_disp_t)
            hyb_disp = out_hyb['final_disp_km'].squeeze(0).cpu().numpy()

            for h_idx, h in enumerate([6, 12, 24]):
                t_lat = float(target_latlon[h_idx, 0])
                t_lon = float(target_latlon[h_idx, 1])

                err_stat = haversine_km(origin_lat, origin_lon, t_lat, t_lon)
                g_lat, g_lon = dxdy_to_latlon(origin_lat, origin_lon, float(base_geo_np[h_idx, 0]), float(base_geo_np[h_idx, 1]))
                err_geo = haversine_km(g_lat, g_lon, t_lat, t_lon)

                gru_lat, gru_lon = dxdy_to_latlon(origin_lat, origin_lon, float(gru_disp[h_idx, 0]), float(gru_disp[h_idx, 1]))
                err_gru = haversine_km(gru_lat, gru_lon, t_lat, t_lon)

                hyb_lat, hyb_lon = dxdy_to_latlon(origin_lat, origin_lon, float(hyb_disp[h_idx, 0]), float(hyb_disp[h_idx, 1]))
                err_hyb = haversine_km(hyb_lat, hyb_lon, t_lat, t_lon)

                all_errors['stationary'][h].append(err_stat)
                all_errors['geodesic'][h].append(err_geo)
                all_errors['gru'][h].append(err_gru)
                all_errors['hybrid'][h].append(err_hyb)

                storm_errors[sid][h]['stat'].append(err_stat)
                storm_errors[sid][h]['geo'].append(err_geo)
                storm_errors[sid][h]['gru'].append(err_gru)
                storm_errors[sid][h]['hyb'].append(err_hyb)

    print("=== 1. POPULATION SAMPLE MEAN (N=1,216 windows) ===")
    for h in [6, 12, 24]:
        s = np.mean(all_errors['stationary'][h])
        g = np.mean(all_errors['geodesic'][h])
        r = np.mean(all_errors['gru'][h])
        y = np.mean(all_errors['hybrid'][h])
        print(f"+{h}h: B0(Stat)={s:.2f} km | B1(Geo)={g:.2f} km | B2(GRU)={r:.2f} km | B3(Hyb)={y:.2f} km")

    print("\n=== 2. POPULATION MEDIAN (N=1,216 windows) ===")
    for h in [6, 12, 24]:
        s = np.median(all_errors['stationary'][h])
        g = np.median(all_errors['geodesic'][h])
        r = np.median(all_errors['gru'][h])
        y = np.median(all_errors['hybrid'][h])
        print(f"+{h}h: B0(Stat)={s:.2f} km | B1(Geo)={g:.2f} km | B2(GRU)={r:.2f} km | B3(Hyb)={y:.2f} km")

    print("\n=== 3. STORM-MACRO UNWEIGHTED MEAN (51 storms) ===")
    for h in [6, 12, 24]:
        s = np.mean([np.mean(storm_errors[sid][h]['stat']) for sid in test_storm_sids])
        g = np.mean([np.mean(storm_errors[sid][h]['geo']) for sid in test_storm_sids])
        r = np.mean([np.mean(storm_errors[sid][h]['gru']) for sid in test_storm_sids])
        y = np.mean([np.mean(storm_errors[sid][h]['hyb']) for sid in test_storm_sids])
        print(f"+{h}h: B0(Stat)={s:.2f} km | B1(Geo)={g:.2f} km | B2(GRU)={r:.2f} km | B3(Hyb)={y:.2f} km")

    # Save detailed JSON breakdown
    out_path = PROJECT_ROOT / "reports/v3/G2_4R_MODULE_B_BREAKDOWN.json"
    breakdown = {
        "metadata": {
            "allocated_test_storms": len(test_storms),
            "active_test_storms": len(test_storm_sids),
            "total_windows": len(test_samples),
            "checkpoint_gru_sha256": "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986",
            "checkpoint_hybrid_sha256": "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0",
        },
        "sample_weighted_mean": {
            f"+{h}h": {
                "b0_stationary_km": round(float(np.mean(all_errors['stationary'][h])), 2),
                "b1_geodesic_km": round(float(np.mean(all_errors['geodesic'][h])), 2),
                "b2_gru_km": round(float(np.mean(all_errors['gru'][h])), 2),
                "b3_hybrid_km": round(float(np.mean(all_errors['hybrid'][h])), 2),
            } for h in [6, 12, 24]
        },
        "window_median": {
            f"+{h}h": {
                "b0_stationary_km": round(float(np.median(all_errors['stationary'][h])), 2),
                "b1_geodesic_km": round(float(np.median(all_errors['geodesic'][h])), 2),
                "b2_gru_km": round(float(np.median(all_errors['gru'][h])), 2),
                "b3_hybrid_km": round(float(np.median(all_errors['hybrid'][h])), 2),
            } for h in [6, 12, 24]
        },
        "storm_macro_mean": {
            f"+{h}h": {
                "b0_stationary_km": round(float(np.mean([np.mean(storm_errors[sid][h]['stat']) for sid in test_storm_sids])), 2),
                "b1_geodesic_km": round(float(np.mean([np.mean(storm_errors[sid][h]['geo']) for sid in test_storm_sids])), 2),
                "b2_gru_km": round(float(np.mean([np.mean(storm_errors[sid][h]['gru']) for sid in test_storm_sids])), 2),
                "b3_hybrid_km": round(float(np.mean([np.mean(storm_errors[sid][h]['hyb']) for sid in test_storm_sids])), 2),
            } for h in [6, 12, 24]
        }
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(breakdown, f, indent=2)
    print(f"\n[DONE] Wrote breakdown to {out_path}")

if __name__ == "__main__":
    run()
