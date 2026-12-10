import numpy as np

# Let's read the 10 displayed rows from P1_4D report
truth = np.array([85.0, 85.0, 85.0, 85.0, 125.0, 120.0, 98.0, 90.0, 60.0, 105.0])

# NASA Pred from the table:
nasa_pred = np.array([79.44, 80.20, 81.32, 81.44, 87.87, 89.28, 84.77, 82.61, 50.41, 55.41])
# P1.4C T0 Pred from the table:
t0_old_pred = np.array([3.72, 3.64, 3.70, 3.70, 3.66, 3.62, 3.62, 3.62, 3.67, 3.58])
# P1.4D T0 Corrected Pred from the table:
t0_corr_pred = np.array([47.28, 43.52, 45.41, 44.59, 44.02, 42.06, 44.05, 48.13, 43.37, 34.25])

nasa_mae = np.mean(np.abs(nasa_pred - truth))
t0_old_mae = np.mean(np.abs(t0_old_pred - truth))
t0_corr_mae = np.mean(np.abs(t0_corr_pred - truth))

print(f"Table 10-row NASA MAE: {nasa_mae:.4f}")
print(f"Table 10-row T0 Old MAE: {t0_old_mae:.4f}")
print(f"Table 10-row T0 Corr MAE: {t0_corr_mae:.4f}")
