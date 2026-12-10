# VAYUMARG 3.0 — Phase M1/M2 Model Selection Decision

1. **Module A (Satellite Intensity):**
   - **Primary Candidate:** `A1_resnet18_ir1` (lowest 3-seed test MAE `8.526 kt`, lowest val MAE `9.303 kt`, 72% error reduction vs `p14c` `30.19 kt`).
   - **Secondary Candidate:** `A3_resnet18_ir1_wv` (best RMSE `12.956 kt` and Pearson `r = 0.7871`).
   - **Status:** Kept in `models/vayumarg/candidates/evaluation/` (`EXPERIMENTAL_CANDIDATE_ONLY`; production `satellite_cnn_best.pt` unchanged).
2. **Module B (IMD 3-Minute Future Wind):**
   - **Best Overall:** Compare `LightGBM` (`5.857 kt`), `CompactGRU` (`6.243 kt`), and `CompactTCN` (`6.249 kt`) vs `B0_persistence` (`7.308 kt`).
3. **Module C (Track Forecasting):**
   - **Retained Champion:** `B3_Hybrid` (`track_hybrid_residual_best.pt`) retained without modification.
