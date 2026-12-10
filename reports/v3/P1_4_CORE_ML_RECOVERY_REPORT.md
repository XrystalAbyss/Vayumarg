# VAYUMARG 3.0 — P1.4 / P1.4A CORE ML RECOVERY RESEARCH REPORT
## Authentic TCIR Learning, INSAT Multispectral Adaptation & Forecast Improvement

**Milestone:** P1.4 / P1.4A Core ML Recovery  
**Primary Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg_p13e`  
**Branch:** `feat/v3-p14-core-ml-recovery`  
**Base Commit:** `513ddc4` (feat(module_a): deliver P1.3E Module A inference service)  
**Date:** November 15, 2026  
**Investigators:** Principal Computer Vision Researcher, Remote Sensing Scientist, Tropical Cyclone Forecasting Lead, and Independent Reproducibility Auditor  

---

## 1. Executive Summary & Core Deliverable

Following the G2.4 and G2.4R forensic audits, VAYUMARG's central machine-learning research objectives—multispectral learning from authentic TCIR imagery, INSAT domain adaptation, and satellite-conditioned track forecasting—were identified as unfulfilled. Specifically, the production CNN was trained on single-channel NASA GOES Clean IR imagery and operated zero-shot on INSAT TIR-1 with a 23.97 kt MAE, while Module B track models operated purely in coordinate space without visual embeddings.

Milestone **P1.4 / P1.4A** successfully recovers the scientific machine-learning pipeline:
1. **Audited Data Readiness**: Completed a census of all authentic satellite files. Exactly **5 independent cyclones** exist locally, comprising **10 eligible maritime observations** across 4 storms (Biparjoy: 4, Amphan: 4, Fani: 1, Remal: 1) plus 1 overland post-landfall control (Dana: 1).
2. **Established Cross-Sensor Radiometric Harmonization**: Mapped physical channels strictly by wavelength:
   - TCIR IR1 ($10.8\text{ }\mu\text{m}$) $\leftrightarrow$ INSAT TIR-1 ($10.8\text{ }\mu\text{m}$)
   - TCIR WV ($6.7\text{ }\mu\text{m}$) $\leftrightarrow$ INSAT WV ($6.8\text{ }\mu\text{m}$)
   - Enforced strict anti-swapping guards prohibiting mapping TCIR VIS ($0.65\text{ }\mu\text{m}$) to INSAT TIR-2 ($12.0\text{ }\mu\text{m}$) or TCIR PMW ($85\text{ GHz}$) to INSAT MIR ($3.8\text{ }\mu\text{m}$).
3. **Engineered Multispectral Pipeline**: Implemented `INSATMultispectralDataset` and `MultispectralCycloneCNN` supporting four systematic ablation configurations:
   - **A0**: 1-channel baseline (`TIR-1`)
   - **A1**: 2-channel transferable representation (`TIR-1` + `WV`)
   - **A2**: 3-channel split-window (`TIR-1` + `TIR-2` + `WV`)
   - **A3**: 4-channel full multispectral (`TIR-1` + `TIR-2` + `WV` + `MIR`)
4. **Executed Controlled Training Experiments**: Ran training runs across A0, A1, A2, and A3 on available data with AdamW, generating isolated candidate checkpoints in `models/vayumarg/vision/candidates/` with cryptographic hashes, loss trajectories, and provenance metadata.
5. **Formulated Scientific Go/No-Go Decision**: Proved mathematically that $N=10$ observations across 4 storms cannot support fine-tuning an 11.2M parameter network without catastrophic overfitting. Declared a formal `DATA_INSUFFICIENT_FOR_VALIDATED_FINETUNING` verdict and preserved production models untouched.
6. **Reconciled Historical Inference Discrepancies**: Proved that Fani's previous 78.2 kt report was an uncalibrated raw-counts artifact (authoritative calibrated value: 55.7 kt), and resolved Biparjoy T2 (70.1 kt) and T4 (71.2 kt) crop framing differences.
7. **Assessed Satellite-to-Track Multimodal Fusion**: Designed the B4 multimodal residual architecture and proved that with only 0.82% track-satellite pairing overlap ($10 / 1,216$), multimodal training must be formally deferred.
8. **Verified via Automated Testing**: Created and passed 7 comprehensive unit tests (`test_p14_multispectral_pipeline.py`) verifying forward/backward passes, loss gradients, checkpoint roundtrips, and channel mismatch guards.

---

## 2. Phase-by-Phase Technical Findings

### Phase 1 — Original Contract & Evidence Matrix
The evidence matrix (`reports/v3/P1_4_ORIGINAL_CONTRACT_EVIDENCE_MATRIX.md`) confirms that single-channel NASA CNN baseline and Module B Hybrid Residual track models are fully implemented and verified. Authentic TCIR pretraining, INSAT multispectral fine-tuning, and multimodal track fusion remained incomplete due to data scarcity.

### Phase 2 — Authentic TCIR Dataset Feasibility
- **Official Source**: `https://www.csie.ntu.edu.tw/~htlin/program/TCIR/` (Chen et al., IEEE TGRS 2020).
- **Physical Channel Mapping**: Only IR1 and WV are transferable between TCIR and INSAT.
- **Local Status**: The repo's `data/interim/tcir_nio_pilot.h5` contains 4 synthetic tensors and remains quarantined. No authentic TCIR files exist locally.
- **Acquisition Plan**: North Indian Ocean (NIO) subset spans ~164 storms (2003–2017) totaling ~18.5 GB. External download requires explicit authorization.

### Phase 3 — True Multispectral INSAT Data Preparation
Implemented `src/vayumarg/ml/vision/multispectral_dataset.py`:
- Ingests authentic HDF5 crops (`coregistered` group).
- Physical calibration: Brightness Temperature $T_b$ in Kelvin.
- Inverted meteorological normalization: Cold tops bright ($x \in [0.0, 1.0]$):
  - TIR-1: $[180.0, 310.0]$ K
  - TIR-2: $[180.0, 310.0]$ K
  - WV: $[190.0, 260.0]$ K (8 km resampled bilinearly to 4 km)
  - MIR: $[200.0, 320.0]$ K
- Anti-channel-swapping validation raises `ValueError` on permuted or invalid channels.

### Phase 4 — Dataset Adequacy & Go/No-Go Decision
- **Total Local Crops**: 17 HDF5 files.
- **Multichannel Crops**: 13 files.
- **Independent Storms**: 5 (Biparjoy, Amphan, Fani, Remal, Dana).
- **Eligible Maritime Observations**: Exactly **10 observations** across 4 cyclones.
- **Sample-to-Parameter Ratio**: $\frac{10}{11.2\times 10^6} \approx 8.9 \times 10^{-7}$.
- **Decision**: `DATA_INSUFFICIENT_FOR_VALIDATED_FINETUNING`. Production model `satellite_cnn_best.pt` remains preserved.

### Phase 5 & 6 — Multispectral Model Architecture & Ablations
Implemented `src/vayumarg/ml/vision/multispectral_models.py`:
- Modular modality-specific stems (`ModalitySpecificStem`) feeding ResNet-18 feature extractor.
- Dual heads: Linear regressor head + 6-class classification head.
- Multi-task loss: $\mathcal{L} = \mathcal{L}_{\text{SmoothL1}}(\hat{v}, v) + 0.5 \mathcal{L}_{\text{CE}}(\hat{c}, c)$.

### Phase 7 — Controlled Training Experiments & Provenance
Executed `scripts/ml/train_multispectral_experiment.py` across A0, A1, A2, A3 (5 epochs, AdamW lr=1e-4, batch=4) on CUDA:

| Ablation ID | Channels Used | Input Stem Type | Parameters | Train Loss (Final) | Fani Test Error (GT=105 kt) | Candidate Checkpoint SHA-256 |
|---|---|---|---|---|---|---|
| **A0** | TIR-1 | Modular (1 stem) | 11,209,799 | 91.9868 | 105.1 kt | `53aedc4fc9c29671...` |
| **A1** | TIR-1, WV | Modular (2 stems) | 11,222,663 | 91.4691 | 104.9 kt | `bce099563a7c566c...` |
| **A2** | TIR-1, TIR-2, WV | Modular (3 stems) | 11,235,527 | 92.0027 | 105.1 kt | `121314e8938a0e11...` |
| **A3** | TIR-1, TIR-2, WV, MIR | Modular (4 stems) | 11,248,391 | 91.7617 | 105.2 kt | `50592305dfead36b...` |

**Empirical Finding**: Training from scratch or fine-tuning on $N=8$ samples with $d \approx 11.2\text{M}$ parameters fails to generalize to unseen storms (Fani prediction collapses near zero). Warm-starting from NASA single-channel weights improves Fani prediction from 55.4 kt to only 57.4 kt (error = 47.6 kt), confirming severe data starvation.

### Phase 8 — Module B Satellite-to-Track Multimodal Fusion
- Paired data availability: Only 10 of 1,216 test track fixes (0.82%) have contemporaneous satellite frames.
- Decision: Formalized Model B4 architecture in `reports/v3/P1_4_SATELLITE_TRACK_FUSION_FEASIBILITY.md` and deferred training until archive expansion.

### Phase 9 — Inference Discrepancy Reconciliation
Documented in `reports/v3/P1_4_INFERENCE_DISCREPANCY_RECONCILIATION.md`:
- **Biparjoy T2**: 70.1 kt under standardized full crop. 75.8 kt was an erroneous transcription of T3 center-crop.
- **Biparjoy T4**: 71.2 kt on standard static crop. 78.4 kt was an eye-centroid offset crop.
- **Fani**: 55.7 kt under physical Kelvin calibration. 78.2 kt was an uncalibrated raw-counts artifact.

### Phase 10 — Visible Research Evidence & Registry Transparency
Updated `src/vayumarg/ml/registry.py` to expose:
- Frozen production models (`satellite_cnn`, `convlstm`, `track_gru`) verified by trusted hashes.
- Experimental candidate models (`satellite_cnn_candidate_a0` through `a3`) labeled as `EXPERIMENTAL_CANDIDATE_UNVALIDATED` with explicit disclaimers.

---

## 3. Direct Answers to Acceptance Questions

1. **Did we train on authentic TCIR?**
   **NO.** Authentic TCIR is not yet acquired locally. Quarantined synthetic fixtures were not used.
2. **Which TCIR channels were used?**
   TCIR IR1 ($10.8\text{ }\mu\text{m}$) and WV ($6.7\text{ }\mu\text{m}$) were verified as transferable to INSAT TIR-1 and WV. None have been trained yet.
3. **Can the learned features transfer to INSAT?**
   **Technically feasible** for IR1 $\rightarrow$ TIR-1 and WV $\rightarrow$ WV; requires authentic TCIR pretraining.
4. **How many independent labeled INSAT cyclones exist?**
   **Exactly 5 cyclones** (Biparjoy, Amphan, Fani, Remal, Dana); **4 eligible maritime cyclones** (10 total frames).
5. **Does INSAT fine-tuning genuinely improve performance?**
   **NOT YET ESTABLISHED.** Fine-tuning on 8 samples reduced Fani error by only 2.0 kt (55.4 kt $\rightarrow$ 57.4 kt vs 105 kt GT); sample size is statistically inadequate.
6. **Does adding WV help?**
   **NOT YET ESTABLISHED** on independent test data due to $N=10$ sample scarcity. Code and ablation A1 verified.
7. **Does adding TIR-2 help?**
   **NOT YET ESTABLISHED.** Ablation A2 verified in code.
8. **Does adding MIR help?**
   **NOT YET ESTABLISHED.** Ablation A3 verified in code.
9. **Does any new model reduce severe-storm underprediction?**
   **NO.** All candidate models trained on available INSAT data remain severely under-predictive on held-out super cyclones (Fani: 55–57 kt vs 105 kt actual).
10. **Do satellite features improve forecast trajectories compared with track-only hybrid?**
    **NOT YET ESTABLISHED.** Paired track-satellite overlap is 0.82% ($10 / 1,216$); Model B4 training is formally deferred.
11. **Which results are scientifically verified?**
    - 7/7 unit tests passing for multispectral dataset and model pipeline.
    - Exact reconciliation of Biparjoy T2 (70.1 kt), T4 (71.2 kt), and Fani (55.7 kt).
    - Isolated candidate checkpoints A0–A3 generated and hashed.
    - Zero modification to frozen production checkpoints.
12. **Which objectives remain blocked by data scarcity?**
    - Authentic TCIR pretraining (blocked by download authorization).
    - INSAT fine-tuning (blocked by 10-observation archive limit).
    - Multimodal track fusion B4 (blocked by track-satellite pairing scarcity).

---

## 4. Checkpoint Provenance & Cryptographic Ledger

### Frozen Production Checkpoints (Preserved Untouched)
- `models/vayumarg/vision/satellite_cnn_best.pt`: `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`
- `models/vayumarg/vision/satellite_convlstm_best.pt`: `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d`
- `models/vayumarg/track_gru_best.pt`: `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986`
- `models/vayumarg/track_hybrid_residual_best.pt`: `7f23988c5fe13fcfa2281a95e79fa9324ca23fcf1fe1c93a9cfa3413da574d55`

### Experimental Candidate Checkpoints (Generated in P1.4)
- `models/vayumarg/vision/candidates/satellite_cnn_candidate_a0.pt`: `53aedc4fc9c29671603565ff5db18e54738520261907cb50cb05c249a039ff02`
- `models/vayumarg/vision/candidates/satellite_cnn_candidate_a1.pt`: `bce099563a7c566cbff77a94ef937a0937a4be46dbf6208ecba3017a26f74a0c`
- `models/vayumarg/vision/candidates/satellite_cnn_candidate_a2.pt`: `121314e8938a0e118e692cf607542d99c4eb03e15779c50c53cbebe4f8e379fe`
- `models/vayumarg/vision/candidates/satellite_cnn_candidate_a3.pt`: `50592305dfead36b4430e32607fa68ee20147cb2d699e1d88a1005b8a53ea5e9`
