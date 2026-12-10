# VAYUMARG 4.0 — Phase M3 Final Decision

**Final Status:** `M3_MODELS_READY_FOR_INDEPENDENT_REVIEW`

## Key Recommendations & Limitations
1. **No Automatic Promotion:** All M3 checkpoints remain `EXPERIMENTAL_CANDIDATE` in `models/vayumarg/candidates/m3/`. Production checkpoints in `models/vayumarg/` remain untouched.
2. **Recommended Model A Candidate for Review:** `M3_A2_efficientnet_b0_ir1` (3-seed ensemble `7.572 kt` MAE on TCIR) and `M3_A5_insat_partial_layer4_fc` (`15.892 kt` on matched INSAT transfer, noting `n=3` previously exposed INSAT test storms).
3. **Recommended Model B Candidate for Review:** `M3_Blend_v2` at `+6h`/`+12h` (`3.027` / `5.535 kt`), while retaining `M2_LightGBM_seed42` (`8.863 kt`) as the `+24h` reference until larger IMD sample counts or synoptic NWP covariates are added.
4. **MOSDAC Acquisition Limitation:** Official MOSDAC server dropped 3 `p15e_1` streams mid-transfer (`.part` files quarantined); INSAT corpus remains at `207` verified L1C granules (`203` usable crops / `17` storms).
