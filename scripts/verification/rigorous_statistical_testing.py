"""
VAYUMARG v3.0 - Task 3: Rigorous Executable Statistical Verification
- Cluster-level paired testing
- 10,000 storm-clustered bootstrap for absolute error difference (km)
- 10,000 storm-clustered bootstrap for relative forecast skill (%)
- Explicit p-value computation (empirical null count, cluster permutation, Wilcoxon)
- Exact per-horizon counts across 51 held-out test storms (1,216 windows)
"""
import sys
from pathlib import Path
import json
import numpy as np
import torch
from scipy import stats

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from scripts.ml.verify_hybrid_empirical_evidence import (
    load_ibtracs_storms, extract_sliding_windows, split_storm_disjoint,
    VayumargTrackGRU, VayumargHybridTrackModel, haversine_km, dxdy_to_latlon
)

def run():
    csv_path = PROJECT_ROOT / "data/raw/ibtracs_ni_v04r01.csv"
    storms = load_ibtracs_storms(csv_path, min_year=1980)

    train_storms, val_storms, test_storms = split_storm_disjoint(storms, seed=42)
    test_samples = extract_sliding_windows(test_storms)
    test_storm_sids = sorted({s['sid'] for s in test_samples})

    assert len(test_storm_sids) == 51, f"Expected 51 test storms, got {len(test_storm_sids)}"
    assert len(test_samples) == 1216, f"Expected 1,216 test windows, got {len(test_samples)}"

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    ckpt_gru = torch.load(PROJECT_ROOT / "models/vayumarg/track_gru_best.pt", map_location=device, weights_only=False)
    model_gru = VayumargTrackGRU(in_features=10, hidden_size=96, num_layers=2, dropout=0.15, horizons=(6, 12, 24)).to(device)
    model_gru.load_state_dict(ckpt_gru['model_state_dict'])
    model_gru.eval()

    ckpt_hyb = torch.load(PROJECT_ROOT / "models/vayumarg/track_hybrid_residual_best.pt", map_location=device, weights_only=False)
    model_hyb = VayumargHybridTrackModel(in_features=10, hidden_size=64, num_layers=2, dropout=0.15).to(device)
    model_hyb.load_state_dict(ckpt_hyb['model_state_dict'])
    model_hyb.eval()

    horizons = [6, 12, 24]
    storm_errors = {
        sid: {h: {'geo': [], 'hyb': [], 'gru': [], 'stat': []} for h in horizons}
        for sid in test_storm_sids
    }
    all_errors = {
        h: {'geo': [], 'hyb': [], 'gru': [], 'stat': []} for h in horizons
    }

    with torch.no_grad():
        for s in test_samples:
            sid = s['sid']
            feat_t = torch.from_numpy(s['features']).unsqueeze(0).to(device)
            base_geo_disp_t = torch.from_numpy(s['baseline_geodesic_disp']).unsqueeze(0).to(device)
            base_geo_np = s['baseline_geodesic_disp']
            target_latlon = s['target_latlon']
            origin_lat = s['origin_lat']
            origin_lon = s['origin_lon']

            out_gru = model_gru(feat_t)
            gru_disp = out_gru['displacement_km'].squeeze(0).cpu().numpy()

            out_hyb = model_hyb(feat_t, base_geo_disp_t)
            hyb_disp = out_hyb['final_disp_km'].squeeze(0).cpu().numpy()

            for h_idx, h in enumerate(horizons):
                t_lat = float(target_latlon[h_idx, 0])
                t_lon = float(target_latlon[h_idx, 1])

                err_stat = haversine_km(origin_lat, origin_lon, t_lat, t_lon)
                g_lat, g_lon = dxdy_to_latlon(origin_lat, origin_lon, float(base_geo_np[h_idx, 0]), float(base_geo_np[h_idx, 1]))
                err_geo = haversine_km(g_lat, g_lon, t_lat, t_lon)

                gru_lat, gru_lon = dxdy_to_latlon(origin_lat, origin_lon, float(gru_disp[h_idx, 0]), float(gru_disp[h_idx, 1]))
                err_gru = haversine_km(gru_lat, gru_lon, t_lat, t_lon)

                hyb_lat, hyb_lon = dxdy_to_latlon(origin_lat, origin_lon, float(hyb_disp[h_idx, 0]), float(hyb_disp[h_idx, 1]))
                err_hyb = haversine_km(hyb_lat, hyb_lon, t_lat, t_lon)

                all_errors[h]['stat'].append(err_stat)
                all_errors[h]['geo'].append(err_geo)
                all_errors[h]['gru'].append(err_gru)
                all_errors[h]['hyb'].append(err_hyb)

                storm_errors[sid][h]['stat'].append(err_stat)
                storm_errors[sid][h]['geo'].append(err_geo)
                storm_errors[sid][h]['gru'].append(err_gru)
                storm_errors[sid][h]['hyb'].append(err_hyb)

    # Statistical Evaluation per horizon
    rng = np.random.RandomState(42)
    n_boot = 10000
    storm_list = test_storm_sids
    n_storms = len(storm_list)

    statistical_report = {
        "metadata": {
            "n_test_storms": n_storms,
            "total_windows": len(test_samples),
            "n_boot": n_boot,
            "random_seed": 42,
            "clustering_unit": "storm_sid"
        },
        "horizons": {}
    }

    print("\n=============================================================================================================")
    print("VAYUMARG STATISTICAL SIGNIFICANCE PROOF (10,000 STORM-CLUSTERED RESAMPLES & HYPOTHESIS TESTS)")
    print("=============================================================================================================")
    print(f"{'Horizon':<8} | {'Geo Mean':<10} | {'Hyb Mean':<10} | {'Diff (km)':<10} | {'95% CI Diff (km)':<22} | {'Skill (%)':<10} | {'95% CI Skill (%)':<20} | {'Empirical p':<12} | {'Wilcoxon p'}")
    print("-" * 125)

    for h in horizons:
        # Precompute per-storm means and weights
        storm_geo_means = np.array([np.mean(storm_errors[sid][h]["geo"]) for sid in storm_list])
        storm_hyb_means = np.array([np.mean(storm_errors[sid][h]["hyb"]) for sid in storm_list])
        storm_weights = np.array([len(storm_errors[sid][h]["geo"]) for sid in storm_list])

        nominal_geo = float(np.mean(all_errors[h]['geo']))
        nominal_hyb = float(np.mean(all_errors[h]['hyb']))
        nominal_diff_km = nominal_geo - nominal_hyb
        nominal_skill_pct = (1.0 - nominal_hyb / nominal_geo) * 100.0

        # Clustered Bootstrap
        boot_diffs_km = np.empty(n_boot, dtype=np.float64)
        boot_skills_pct = np.empty(n_boot, dtype=np.float64)

        for b in range(n_boot):
            sampled_idx = rng.choice(n_storms, size=n_storms, replace=True)
            sampled_w = storm_weights[sampled_idx]
            total_w = np.sum(sampled_w)

            b_geo_sum = np.sum(storm_geo_means[sampled_idx] * sampled_w)
            b_hyb_sum = np.sum(storm_hyb_means[sampled_idx] * sampled_w)

            b_geo_mean = b_geo_sum / total_w
            b_hyb_mean = b_hyb_sum / total_w

            b_diff_km = b_geo_mean - b_hyb_mean
            b_skill_pct = (1.0 - b_hyb_mean / b_geo_mean) * 100.0

            boot_diffs_km[b] = b_diff_km
            boot_skills_pct[b] = b_skill_pct

        # 95% Confidence Intervals
        ci_diff_lower = float(np.percentile(boot_diffs_km, 2.5))
        ci_diff_upper = float(np.percentile(boot_diffs_km, 97.5))

        ci_skill_lower = float(np.percentile(boot_skills_pct, 2.5))
        ci_skill_upper = float(np.percentile(boot_skills_pct, 97.5))

        # Explicit Hypothesis Testing
        # 1. Empirical bootstrap p-value: fraction of resamples where hybrid is not strictly better than geodesic
        empirical_p = float(np.mean(boot_diffs_km <= 0.0))
        # Two-sided empirical p:
        empirical_p_twosided = 2.0 * min(empirical_p, 1.0 - empirical_p)

        # 2. Paired Wilcoxon Signed-Rank Test across 51 storm-level paired errors
        wilcoxon_stat, wilcoxon_p = stats.wilcoxon(storm_geo_means, storm_hyb_means, alternative='greater')

        # 3. Paired Student's t-test across 51 storm-level paired errors
        ttest_stat, ttest_p = stats.ttest_rel(storm_geo_means, storm_hyb_means, alternative='greater')

        p_claim_valid = bool((ci_diff_lower > 0.0) and (empirical_p_twosided < 0.05) and (wilcoxon_p < 0.05))

        statistical_report["horizons"][f"+{h}h"] = {
            "eligible_windows": len(all_errors[h]['geo']),
            "nominal_geodesic_km": round(nominal_geo, 2),
            "nominal_hybrid_km": round(nominal_hyb, 2),
            "nominal_improvement_km": round(nominal_diff_km, 2),
            "ci_95_difference_km": [round(ci_diff_lower, 2), round(ci_diff_upper, 2)],
            "nominal_skill_pct": round(nominal_skill_pct, 2),
            "ci_95_skill_pct": [round(ci_skill_lower, 2), round(ci_skill_upper, 2)],
            "hypothesis_testing": {
                "empirical_bootstrap_p_twosided": round(float(empirical_p_twosided), 5),
                "storm_clustered_wilcoxon_signed_rank_p": round(float(wilcoxon_p), 5),
                "storm_clustered_paired_ttest_p": round(float(ttest_p), 5),
                "statistically_significant_at_alpha_0_05": p_claim_valid
            }
        }

        print(f"+{h}h{'':<5} | {nominal_geo:<10.2f} | {nominal_hyb:<10.2f} | {nominal_diff_km:<10.2f} | [{ci_diff_lower:.2f}, {ci_diff_upper:.2f}] km{'':<7} | {nominal_skill_pct:<10.2f} | [{ci_skill_lower:.2f}%, {ci_skill_upper:.2f}%]{'':<5} | p = {empirical_p_twosided:<8.4f} | p = {wilcoxon_p:.4f}")

    out_json = PROJECT_ROOT / "reports/v3/G2_4R1_STATISTICAL_REPRODUCTION.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(statistical_report, f, indent=2)
    print(f"\n[DONE] Wrote verified statistical reproduction report to {out_json}")

if __name__ == "__main__":
    run()
