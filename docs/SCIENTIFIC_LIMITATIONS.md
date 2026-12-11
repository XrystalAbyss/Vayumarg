# VAYUMARG 4.0 — Scientific & Operational Limitations

See [final_submission/F1/SCIENTIFIC_LIMITATIONS.md](../final_submission/F1/SCIENTIFIC_LIMITATIONS.md) for the complete evidenced limitations register. Key constraints:

1. **Non-Operational Research Candidate:** `v4.0.0-research-demo-rc1` (`HUMAN_ACCEPTANCE_DEFERRED`) is not certified for operational cyclone warning or disaster management.
2. **Retrospective Evaluation Only:** Evaluations use historical archives (`RETROSPECTIVE_HINDCAST`); operational real-time feed availability and forward chronological generalization remain unverified.
3. **Wind Averaging Separation:** JTWC (`1-min`) and IMD (`3-min`) winds are `NOT_DIRECTLY_COMPARABLE`. Applying the `0.88` (1-to-10 min) conversion factor is prohibited ([SCIENTIFIC_CONTRACTS.md](SCIENTIFIC_CONTRACTS.md)).
4. **Product-Level Compatibility:** Experimental INSAT L1C intensity runners (`ExpB`, `ExpC`, `M3_A3`) require Mercator `3RIMG_L1C_SGP` inputs and reject curvilinear `3RIMG_L1B_STD` products (`HTTP 422`). Native INSAT `WV` resolution is `8 km` resampled to `4 km`, and `TIR1` LUTs clamp cold cores at `179.86 K`.
5. **High-Intensity Underprediction (`ExpC`):** On M5B (`5` unseen storms, `50` crops), `ExpC` reaches `16.1828 kt` MAE overall (`-12.7984 kt` bias) and **`23.2822 kt` MAE** (`-19.5037 kt` bias) on `>= 64 kt` samples (`n=21`). Production promotion of `ExpB`/`ExpC` was explicitly rejected in [M5B_FINAL_REPORT.md](../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md).
6. **Small-$N$ Sample Limits:** M5B has `5` storm clusters (`4` final-track + `1` provisional `ARNAB`); exact two-sided Wilcoxon signed-rank tests at $N=5$ cannot reach $p < 0.05$ ($p_{\min} = 0.0625$).
7. **Supported Horizons Only:** Module B supports `+6h`, `+12h`, and `+24h` (`+48h`/`+72h` unsupported).
8. **External Archive Dependency:** Full-corpus historical tests require `D:\VAYUMARG_ARCHIVE\` (especially for restricted raw MOSDAC files never hosted on GitHub or Hugging Face).
