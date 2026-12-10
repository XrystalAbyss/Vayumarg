# VAYUMARG 3.0 — Architectural & Scientific Decision Records (ADR)

**Document ID:** `DOC-DEC-001`  
**Classification:** Architectural & Scientific Decision Ledger  
**Milestone:** P1.3I-R Authoritative Reconciliation & Safe Handoff  
**Last Updated:** 2026-11-15  
**Governing Branch:** `chore/v3-p13i-knowledge-consolidation` (base: `45406f8`)  

---

## ADR-001: Rejection of the 0.88 Wind Averaging Factor & Native Preservation

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3D)
- **Context:** Milestone P1.3C applied a constant scaling factor of $0.88$ to convert ConvLSTM native 1-minute sustained wind predictions to IMD 3-minute ground truth, reporting large intensity discrepancies.
- **Decision:** Permanently reject and remove the $0.88$ factor from all evaluation pipelines and documentation.
- **Scientific Rationale:** Forensic audit of WMO literature (WMO/TD-No. 1555; Harper, Kepert & Ginger 2010) revealed that $0.88$ (Atkinson-Holliday) is a conversion between 1-minute and **10-minute** sustained winds, not 3-minute. Applying it to 3-minute winds had artificially penalized the model's error by $\approx 4.5$–$5.2\text{ knots}$. WMO establishes that no universal open-ocean 1-min to 3-min conversion formula exists without explicit boundary-layer turbulence modeling.
- **Consequence:** Comparing native 1-minute model predictions to IMD 3-minute observations is officially classified as `NOT_DIRECTLY_COMPARABLE`. All model error metrics must be reported in native 1-minute space against JTWC/IBTrACS ground truth.

---

## ADR-002: Rejection of Suite A (Oracle-Centered) & Adoption of Suite B (Earth-Fixed)

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3D)
- **Context:** Milestone P1.3C evaluated ConvLSTM under both Suite A (re-centering evaluation crop around future eye position at $T_0+3\text{h}$) and Suite B (anchoring crop to stationary coordinates at issuance time $T_0$).
- **Decision:** Reject Suite A as an operational evaluation framework. Formally designate Suite B as the sole causally valid operational benchmark.
- **Scientific Rationale:** In an operational deployment, the cyclone's center at $T_0+3\text{h}$ is physically unknowable at $T_0$. Centering the evaluation crop on the future eye constitutes a target oracle leakage that masks translation errors. Suite B preserves strict causality: zero future information is accessible to the nowcaster.
- **Consequence:** All future spatial evaluations and public benchmarks must report Suite B numbers.

---

## ADR-003: Classification of Satellite Forecasts as Retrospective Benchmarks

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3D.1)
- **Context:** Earlier drafts claimed operational forecast issuance at $00:15\text{ UTC}$ with an exact operational lead time of $163.12\text{ minutes}$.
- **Decision:** Retract the pseudo-exact lead time and classify all current evaluations as `RETROSPECTIVE_BENCHMARK`.
- **Scientific Rationale:** Audit of authentic MOSDAC Level-1B HDF5 archive files revealed that batch processing timestamps in historical archives reflect post-event server batching (e.g. 05:36:23 UTC), rather than real-time downlink reception. Furthermore, input crop bounding boxes were positioned using post-season IBTrACS Best Track fixes, which undergo post-hoc smoothing.
- **Consequence:** Evaluated lead times are defined by the nominal satellite observation interval ($\Delta T_{nom} = 3.0\text{ hours}$). Real-time operational lead times will be benchmarked when live telemetry streams are integrated in Phase 2.

---

## ADR-004: Recognition of INSAT-3DR RAPID_SCAN Mode Dynamics

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3D.1)
- **Context:** Preliminary documentation assumed standard INSAT-3DR full-disk scanning times ($\approx 25$–$27\text{ minutes}$) across all acquired datasets.
- **Decision:** Formally document that during severe cyclone events, ISRO MOSDAC switches INSAT-3DR into sector `RAPID_SCAN` mode.
- **Scientific Rationale:** HDF5 internal metadata for Cyclone AMPHAN and BIPARJOY granules at $23:58\text{ UTC}$ and $02:58\text{ UTC}$ recorded exact scan durations of **4 minutes 17 seconds** (e.g. scan start 23:58:07 to scan end 00:02:24 UTC), rather than 27 minutes.
- **Consequence:** Temporal alignment precision is significantly higher than originally assumed, with image scan latency reducing from $\approx 27\text{ min}$ to $< 5\text{ min}$ for targeted cyclone tracks.

---

## ADR-005: Diagnosis of ConvLSTM L2 Oversmoothing and Intensity Compression

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3D)
- **Context:** Milestone P1.3C observed that ConvLSTM under-predicted peak cyclone wind speeds by $10$–$24\text{ knots}$ and produced visually blurred cloud nowcasts.
- **Decision:** Formally attribute these phenomena to mathematical properties of the architecture and training objective rather than data corruption.
- **Scientific Rationale:**
  1. *L2 Pixel Loss:* Minimizing Mean Squared Error ($\|y - \hat{y}\|_2^2$) causes the network to predict the conditional mean of possible cloud trajectories, penalizing sharp gradients and smoothing deep convective cold tops ($T_b < 210\text{ K}$).
  2. *Global Average Pooling (GAP):* The auxiliary intensity head applies `AdaptiveAvgPool2d((1,1))` to spatial feature maps, diluting localized peak convective bursts across the whole $64 \times 64$ patch.
- **Consequence:** Checkpoints remain frozen as valid scientific baselines illustrating L2 limits. Future architectures will replace GAP with spatial attention and adopt compound perceptual/gradient loss formulations.

---

## ADR-006: Advective Persistence as the Primary Physical Baseline

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3D)
- **Context:** Selecting the appropriate baseline against which to judge spatiotemporal nowcasters.
- **Decision:** Adopt Lagrangian Advective Persistence ($\vec{v} = (\vec{x}_{T_0} - \vec{x}_{T_{-3h}}) / 3\text{h}$) as the primary physical benchmark for Suite B.
- **Scientific Rationale:** Zero-order persistence (copying $T_0$ to $T_0+3\text{h}$) ignores cyclone forward translation. Linear pixel extrapolation rapidly diverges and introduces severe spatial artifacts ($SS < -0.76$). Advective persistence is 100% causally valid, uses exclusively pre-issue observations, and represents a robust physical benchmark.
- **Consequence:** ConvLSTM is evaluated against both Zero-Order and Advective Persistence. On the $N=2$ cohort, Advective Persistence achieved lower RMSE and MAE than ConvLSTM in Suite B, establishing a rigorous benchmark for future models to surpass.

---

## ADR-007: Freezing of Model Checkpoints Prior to NIO-20 Cohort

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3D)
- **Context:** Proposals to retrain or fine-tune ConvLSTM weights following the discovery of intensity underestimation.
- **Decision:** Strictly prohibit model retraining, fine-tuning, or weight replacement for the release candidate.
- **Scientific Rationale:** Retraining models against the small $N=2$ case study would inevitably cause hyperparameter tuning and model architecture to overfit to BIPARJOY and AMPHAN, compromising scientific validity. Sound scientific methodology requires freezing the benchmark models and deferring retraining until the full NIO-20 expanded dataset is cataloged, QC'd, and locked.
- **Consequence:** All 4 checkpoints (`satellite_convlstm_best.pt`, `satellite_cnn_best.pt`, `track_gru_best.pt`, `track_hybrid_residual_best.pt`) remain frozen and immutable.

---

## ADR-008: Module B Horizon Bounding (+6h, +12h, +24h) and Geodesic Anchoring

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3F)
- **Context:** Previous architectural summaries claimed unverified 48-hour and 72-hour forecasting support for Module B and mischaracterized the hybrid model as CLIPER plus MLP.
- **Decision:** Formally bound Module B supported horizons to **+6h, +12h, and +24h**. Characterize the hybrid model as Geodesic Constant Motion + Bounded Neural Residual.
- **Scientific Rationale:** Quantitative evaluation across 1,216 test sequence windows (P1.3F, `ddcfa30`) established that unconstrained GRUs drift severely, exhibiting negative skill vs constant motion (-14.7% to -32.6%). Anchoring to geodesic constant motion and applying a bounded neural residual ($\tanh(\cdot) \times M_h$) produces statistically significant improvement (+5.7% to +12.4% skill). The auxiliary intensity head is currently untrained; simple persistence is retained for wind forecasting.
- **Consequence:** `ForecastAdapter` exposes only +6h, +12h, and +24h horizons. Central pressure and uncertainty ellipses are not generated.

---

## ADR-009: Module A Present-State 6-Bin Native Classification & Transfer Gaps

- **Status:** `ACCEPTED & RATIFIED` (Milestone P1.3E)
- **Context:** Previous drafts claimed that Module A outputs 7 directly IMD-compatible intensity categories.
- **Decision:** Correct documentation to reflect that `satellite_cnn_best.pt` classifies into **6 experimental native 1-minute wind bins** (Bin 0 to Bin 5). Document zero-shot cross-sensor domain transfer limitations.
- **Scientific Rationale:** The ResNet-18 model was trained on NASA GOES Clean IR data and was never calibrated against the IMD 7-tier scale. Transfer testing across $N=10$ INSAT-3DR cases revealed significant saturation on severe storms (MAE $23.97\text{ kt}$, $r=0.1504$) and dual-head discrepancies on Category 4/5 storms.
- **Consequence:** Module A is documented as an academic research prototype demonstrating cross-sensor transfer gaps, not an operational Dvorak replacement.
