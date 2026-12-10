import json
from pathlib import Path
from scipy import stats
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent.parent
reprod_file = BASE_DIR / "reports/v3/p14d_diagnostics/p14dr_tcir_test_reproduction.json"

with open(reprod_file) as f:
    d = json.load(f)

t0_storms = d["models"]["T0_CORRECTED"]["per_storm"]
t1_storms = d["models"]["T1_CORRECTED"]["per_storm"]

print(f"{'Storm SID':10s} | {'Frames':6s} | {'Truth Mean':10s} | {'T0 MAE':8s} | {'T1 MAE':8s} | {'Delta(T1-T0)':12s} | {'T0 Better?':10s}")
print("-" * 80)
deltas = []
t0_better_count = 0
for sid in sorted(t0_storms.keys()):
    n = t0_storms[sid]["n_frames"]
    tm = t0_storms[sid]["truth_mean"]
    m0 = t0_storms[sid]["mae"]
    m1 = t1_storms[sid]["mae"]
    delta = m1 - m0
    deltas.append(delta)
    better = m0 < m1
    if better:
        t0_better_count += 1
    print(f"{sid:10s} | {n:6d} | {tm:10.2f} | {m0:8.2f} | {m1:8.2f} | {delta:+12.2f} | {str(better):10s}")

print("-" * 80)
print(f"Total storms: {len(deltas)}")
print(f"Storms where single-channel T0 is better than dual-channel T1: {t0_better_count}/{len(deltas)}")
print(f"Mean per-storm delta (T1 - T0): {np.mean(deltas):+.2f} kt (std: {np.std(deltas):.2f} kt)")
t_stat, p_val = stats.ttest_1samp(deltas, 0.0)
print(f"Paired t-test: t = {t_stat:.3f}, p = {p_val:.4f}")
if p_val > 0.05:
    print("Conclusion: The difference between T0 and T1 is NOT statistically significant (p > 0.05).")
else:
    print("Conclusion: The difference between T0 and T1 is statistically significant.")
