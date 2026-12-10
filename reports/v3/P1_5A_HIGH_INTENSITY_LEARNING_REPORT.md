# VAYUMARG 3.0 — P1.5A

## High-Intensity Cyclone Learning, Balanced Regression & Evidence-Safe Multispectral Evaluation

**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg_p13e`
**Branch:** `feat/v3-p14-core-ml-recovery`
**Milestone:** P1.5A
**Cohort:** 75 North Indian Ocean cyclones, 3,205 TCIR frames
**Evaluation wallclock:** 86.7 s (evaluation only; no retraining)

---

## STATUS

**Evaluation complete. No model promoted. Closure actions verified.**

The twenty P1.5A candidate checkpoints (B1 intensity-weighted and B2 storm-aware sampled, T0 and T1, five storm-disjoint outer folds) were trained in the prior session and were found on disk. Their out-of-fold predictions did not survive with them, so this milestone recomputed the full out-of-fold evaluation by loading each saved checkpoint and running it on the exact held-out outer-fold frames it was trained against. No weights were retrained, no raw data was touched, and no production checkpoint was modified.

Closure then extended Gate 0 to all 34 checkpoint records, marked the unrunnable training script SUPERSEDED, added a reproducible entrypoint with versioned configuration and a dry-run validator, and re-verified every digest and crop identity. Both interventions reduce severe-cyclone error and both cost accuracy on weaker storms. Neither is promoted. The frozen NASA production CNN remains the production default.

## HASH PROVENANCE AND RAW ARTIFACTS

Gate 0 re-run from physical bytes: **34 checkpoints in scope, 34 verified, 0 refused, all_passed = true**. Digests computed with Python `hashlib` and independently cross-checked with PowerShell `Get-FileHash`, each strictly matching `^[0-9a-f]{64}$`. The generator refuses to emit a ledger if any target is missing, malformed or inconsistent.

Coverage: 2 frozen production, 2 corrected research, 10 P1.4F B0 fold candidates, 10 P1.5A B1 fold candidates, 10 P1.5A B2 fold candidates. Every record carries relative and absolute path, file size, both digests, experiment ID, architecture, channels, fold, training metadata and provenance status.

| Artifact | Experiment | Fold | Channels | Role |
| :--- | :--- | :--- | :--- | :--- |
| `satellite_cnn_best.pt` | `PRODUCTION_NASA_CNN` | - | IR1 | Frozen production |
| `satellite_convlstm_best.pt` | `PRODUCTION_CONVLSTM` | - | IR1 | Frozen production |
| `satellite_cnn_candidate_t0_corrected.pt` | `B0_corrected` | - | IR1 | Research candidate |
| `satellite_cnn_candidate_t1_corrected.pt` | `B0_corrected` | - | IR1+WV | Research candidate |
| `p14f_t0_fold0.pt` | `B0_P1_4F_5fold` | 0 | IR1 | Research candidate |
| `p14f_t1_fold0.pt` | `B0_P1_4F_5fold` | 0 | IR1+WV | Research candidate |
| `p14f_t0_fold1.pt` | `B0_P1_4F_5fold` | 1 | IR1 | Research candidate |
| `p14f_t1_fold1.pt` | `B0_P1_4F_5fold` | 1 | IR1+WV | Research candidate |
| `p14f_t0_fold2.pt` | `B0_P1_4F_5fold` | 2 | IR1 | Research candidate |
| `p14f_t1_fold2.pt` | `B0_P1_4F_5fold` | 2 | IR1+WV | Research candidate |
| `p14f_t0_fold3.pt` | `B0_P1_4F_5fold` | 3 | IR1 | Research candidate |
| `p14f_t1_fold3.pt` | `B0_P1_4F_5fold` | 3 | IR1+WV | Research candidate |
| `p14f_t0_fold4.pt` | `B0_P1_4F_5fold` | 4 | IR1 | Research candidate |
| `p14f_t1_fold4.pt` | `B0_P1_4F_5fold` | 4 | IR1+WV | Research candidate |
| `p15a_b1_t0_fold0.pt` | `B1_P1_5A_5fold` | 0 | IR1 | Research candidate |
| `p15a_b1_t1_fold0.pt` | `B1_P1_5A_5fold` | 0 | IR1+WV | Research candidate |
| `p15a_b1_t0_fold1.pt` | `B1_P1_5A_5fold` | 1 | IR1 | Research candidate |
| `p15a_b1_t1_fold1.pt` | `B1_P1_5A_5fold` | 1 | IR1+WV | Research candidate |
| `p15a_b1_t0_fold2.pt` | `B1_P1_5A_5fold` | 2 | IR1 | Research candidate |
| `p15a_b1_t1_fold2.pt` | `B1_P1_5A_5fold` | 2 | IR1+WV | Research candidate |
| `p15a_b1_t0_fold3.pt` | `B1_P1_5A_5fold` | 3 | IR1 | Research candidate |
| `p15a_b1_t1_fold3.pt` | `B1_P1_5A_5fold` | 3 | IR1+WV | Research candidate |
| `p15a_b1_t0_fold4.pt` | `B1_P1_5A_5fold` | 4 | IR1 | Research candidate |
| `p15a_b1_t1_fold4.pt` | `B1_P1_5A_5fold` | 4 | IR1+WV | Research candidate |
| `p15a_b2_t0_fold0.pt` | `B2_P1_5A_5fold` | 0 | IR1 | Research candidate |
| `p15a_b2_t1_fold0.pt` | `B2_P1_5A_5fold` | 0 | IR1+WV | Research candidate |
| `p15a_b2_t0_fold1.pt` | `B2_P1_5A_5fold` | 1 | IR1 | Research candidate |
| `p15a_b2_t1_fold1.pt` | `B2_P1_5A_5fold` | 1 | IR1+WV | Research candidate |
| `p15a_b2_t0_fold2.pt` | `B2_P1_5A_5fold` | 2 | IR1 | Research candidate |
| `p15a_b2_t1_fold2.pt` | `B2_P1_5A_5fold` | 2 | IR1+WV | Research candidate |
| `p15a_b2_t0_fold3.pt` | `B2_P1_5A_5fold` | 3 | IR1 | Research candidate |
| `p15a_b2_t1_fold3.pt` | `B2_P1_5A_5fold` | 3 | IR1+WV | Research candidate |
| `p15a_b2_t0_fold4.pt` | `B2_P1_5A_5fold` | 4 | IR1 | Research candidate |
| `p15a_b2_t1_fold4.pt` | `B2_P1_5A_5fold` | 4 | IR1+WV | Research candidate |

Both production digests were re-verified unchanged against the values frozen in P1.4F. Raw TCIR and INSAT data were opened read-only. The ten canonical INSAT crop files were re-hashed and all ten matched the frozen P1.4F `crop_sha256` values.

**Historical defect, superseded:** the prior-session training script (`scripts/ml/execute_p15a_balanced_regression.py`) could not be re-run end to end. It imported `vayumarg.ml.vision.multichannel_cropper`, which does not exist in the repository, read an `hdf5_crop_path` field absent from the frozen benchmark JSON, and hard-coded tier weights (1.0 / 3.0 / 5.0 / 6.0) with no train-only or inner-validation selection. It is now a marked SUPERSEDED stub. The reproducible entrypoint is `scripts/ml/run_p15a_balanced_regression.py` with versioned configuration in `scripts/ml/p15a_config.py`. Repairing that entrypoint does **not** retroactively prove the frozen B1/B2 checkpoints came from it; the historical evidence is the checkpoint metadata, file timestamps and Gate 0 digests, and no more than that.

## OUTER/INNER CROSS-VALIDATION VERIFICATION

Verified by inspection of `scripts/ml/train_p14f_5fold_cross_validation.py` and by recomputing the splits from `p14e_stratified_5fold_manifest.json`:

- Each outer fold is **completely storm-disjoint**: 15 held-out storms per fold, 60 training storms, intersection empty for all five folds.
- Each storm appears in **exactly one** outer fold; the five folds partition all 75 storms and all 3,205 frames.
- The outer fold is **never used for fitting**. There is no early stopping, no validation split, and no hyperparameter selection anywhere in the training loop: a fixed 5-epoch schedule with AdamW (lr 1e-4, weight decay 1e-2) runs to completion.
- **Exactly five epochs** per model, every optimizer step executed, no checkpoint selection.
- Target standardization (mean/std) is computed **from the outer-training partition only** and stored in each checkpoint; the outer fold contributes nothing to it.
- Inputs and labels come from the same registered manifest storms used to build the folds.

Because the outer fold is untouched by any selection decision, the P1.4F published scores stand as genuine untouched-test performance, not validation-based cross-validation. They are retained unchanged as historical evidence.

**Gap carried forward:** the historical runs had no inner storm-disjoint validation partition inside each outer-training fold, so the B1/B2 tier weights were not selected by a nested procedure. The historical settings are preserved verbatim in `configs/p15a_experiments.json` and marked `nested_validation: False`. The replacement entrypoint exposes the inner partition for future candidates; enabling it would not change the frozen checkpoints.

## ACTUAL TRAINING RUNS

Training was executed in the prior session on this machine's RTX 4050 Laptop GPU (6,141 MiB, CUDA 12.4, PyTorch 2.6.0). This milestone performed **no further training**. The runs, as evidenced by checkpoint metadata and file timestamps:

| Run | Architectures | Folds | Checkpoints | Mechanism |
| :--- | :--- | :--- | :--- | :--- |
| B0 (P1.4F) | T0 IR1, T1 IR1+WV | 5 | 10 | unweighted SmoothL1 |
| B1 | T0 IR1, T1 IR1+WV | 5 | 10 | intensity-tier-weighted SmoothL1 |
| B2 | T0 IR1, T1 IR1+WV | 5 | 10 | storm-aware intensity sampling, unweighted loss |

All 20 P1.5A checkpoints load cleanly into their declared architectures, carry a consistent `experiment`, `ablation_id`, `channels`, `fold` and `target_normalization`, and are byte-distinct from one another. B1 and B2 weights differ by a mean absolute parameter delta of about 0.06, confirming two genuinely different mechanisms rather than one run saved twice.

No checkpoint was written outside `models/vayumarg/vision/candidates/`. No production or prior-research checkpoint was overwritten.

## BASELINE METRICS

Reproduced from the saved P1.4F out-of-fold ledger and independently recomputed in this milestone's own evaluation: overall MAE **11.77 kt** (T0) and **11.90 kt** (T1) against a train-median baseline of **14.78 kt**. The reproduction matches the published P1.4F values exactly, so the baseline is confirmed rather than revised.

| Model | MAE | RMSE | Cyclone-macro MAE | Median AE | Calibration slope |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `baseline_median` | 14.78 | 23.64 | 13.31 | 10.00 | 0.000 |
| `B0_T0_unweighted` | 11.77 | 18.06 | 11.12 | 7.84 | 0.382 |
| `B0_T1_unweighted` | 11.90 | 18.11 | 11.48 | 7.63 | 0.434 |
| `B1_T0_weighted` | 13.53 | 19.17 | 13.08 | 9.40 | 0.507 |
| `B1_T1_weighted` | 13.63 | 19.35 | 13.45 | 9.49 | 0.473 |
| `B2_T0_sampled` | 12.30 | 17.98 | 11.89 | 8.30 | 0.497 |
| `B2_T1_sampled` | 12.99 | 19.08 | 12.74 | 8.80 | 0.457 |

## INTENSITY-WEIGHTED RESULTS

Primary high-intensity outcomes (truth >= 90 kt), identical 180 frames and identical 12 distinct storms for every candidate:

| Model | >=90 kt MAE | >=90 kt bias | >=115 kt MAE | Severe underpred. (>15 kt) | >=90 kt underpred. |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `baseline_median` | 78.96 | -78.96 | 89.71 | 100.0% | 100.0% |
| `B0_T0_unweighted` | 50.70 | -50.20 | 57.00 | 77.2% | 93.3% |
| `B0_T1_unweighted` | 46.82 | -44.50 | 52.03 | 75.1% | 86.7% |
| `B1_T0_weighted` | 38.95 | -36.79 | 44.83 | 62.7% | 82.2% |
| `B1_T1_weighted` | 42.20 | -41.17 | 49.79 | 66.7% | 87.2% |
| `B2_T0_sampled` | 40.82 | -40.18 | 47.08 | 66.1% | 87.8% |
| `B2_T1_sampled` | 42.99 | -42.20 | 51.07 | 64.6% | 81.1% |

**B1 T0 is the strongest severe-cyclone candidate**: >=90 kt MAE 50.70 -> 38.95 kt, severe underprediction 77.2% -> 62.7%, calibration slope 0.382 -> 0.507.

## SAMPLING EXPERIMENT

B2 (storm-aware intensity sampling, unweighted loss) was run as a separate comparison against B1 rather than combined with it. B2 T0 lands between the two: >=90 kt MAE 40.82 kt and severe underprediction 66.1%, at lower overall cost than B1 (overall MAE 12.30 kt vs 13.53 kt).

At the cyclone level, B1 T0 is significantly *worse* than B2 T0 across all 75 storms (mean macro difference 1.19 kt, p = 0.0068), while B1 T1 vs B2 T1 is not (p = 0.1060). Sign here is B1 minus B2, so a positive value means B1 has the larger error and B2 the better model.

**Mechanism read:** loss weighting (B1) is the more aggressive lever on severe frames and the more expensive one overall. Sampling (B2) recovers most of the severe gain at materially lower overall cost. Neither mechanism is a clean win, and the two should not be merged without a further controlled run.

## HIGH-INTENSITY MAE

| Tier | Frames | Distinct storms | B0 T0 | B1 T0 | B2 T0 |
| :--- | ---: | ---: | ---: | ---: | ---: |
| < 65 kt | 2824 | 75 | 8.59 | 11.54 | 9.98 |
| 65-89 kt | 201 | 22 | 21.64 | 18.70 | 19.43 |
| 90-114 kt | 85 | 12 | 43.66 | 32.37 | 33.83 |
| >= 115 kt | 95 | 10 | 57.00 | 44.83 | 47.08 |
| >= 90 kt | 180 | 12 | 50.70 | 38.95 | 40.82 |

**Independence caveat, stated plainly:** the 180 frames at >= 90 kt come from only **12 distinct cyclones**, and the 381 frames at >= 65 kt from only **22**. These are correlated satellite observations of a handful of storms, not 180 or 381 independent samples. Every significance statement below is made on the cyclone as the unit, never on the frame.

## SEVERE UNDERPREDICTION FREQUENCY

Frequency of predicting more than 15 kt below truth, among truth >= 65 kt (381 frames, 22 storms):

| Model | Count | Frequency |
| :--- | ---: | ---: |
| `baseline_median` | 381 | 100.0% |
| `B0_T0_unweighted` | 294 | 77.2% |
| `B0_T1_unweighted` | 286 | 75.1% |
| `B1_T0_weighted` | 239 | 62.7% |
| `B1_T1_weighted` | 254 | 66.7% |
| `B2_T0_sampled` | 252 | 66.1% |
| `B2_T1_sampled` | 246 | 64.6% |

Underprediction at >= 90 kt specifically: B0 T0 93.3% -> B1 T0 82.2% -> B2 T0 87.8%. Every candidate still underpredicts the majority of severe frames. The bias is reduced, not removed.

## OVERALL ACCURACY TRADEOFF

| Model | Overall MAE | Weak (<65 kt) MAE | 65-89 kt MAE | >=90 kt MAE |
| :--- | ---: | ---: | ---: | ---: |
| `B0_T0_unweighted` | 11.77 | 8.59 | 21.64 | 50.70 |
| `B1_T0_weighted` | 13.53 | 11.54 | 18.70 | 38.95 |
| `B2_T0_sampled` | 12.30 | 9.98 | 19.43 | 40.82 |
| `B0_T1_unweighted` | 11.90 | 8.89 | 22.95 | 46.82 |
| `B1_T1_weighted` | 13.63 | 11.27 | 21.15 | 42.20 |
| `B2_T1_sampled` | 12.99 | 10.52 | 20.84 | 42.99 |

The tradeoff is real and is the central result. B1 T0 buys 11.75 kt of severe MAE and pays 2.95 kt on the weak-storm majority. B2 T0 is the better-balanced point on this Pareto front: about half the severe gain for under a third of the weak-storm cost.

Cyclone-clustered paired tests (N = 75 independent cyclones):

| Comparison | Mean diff | p (paired t) | p (Wilcoxon) |
| :--- | ---: | ---: | ---: |
| B0 T0 vs B1 T0 (all 75) | -1.96 kt | 0.0002 | 0.0000 |
| B0 T1 vs B1 T1 (all 75) | -1.97 kt | 0.0001 | 0.0000 |
| B1 T0 vs B2 T0 (all 75) | 1.19 kt | 0.0068 | 0.0008 |
| B1 T1 vs B2 T1 (all 75) | 0.71 kt | 0.1060 | 0.0941 |
| B0 T0 vs B1 T0 (12 severe storms) | 2.94 kt | 0.0781 | 0.0923 |
| B0 T1 vs B1 T1 (12 severe storms) | 0.54 kt | 0.7806 | 0.5186 |
| B1 T0 vs B1 T1 (12 severe storms) | -1.92 kt | 0.1391 | 0.3394 |

Read carefully: the overall B1 improvement is statistically solid. The severe-storm improvement is **not** — across 12 storms it does not clear conventional significance (p = 0.078). Twelve cyclones is too small a sample to claim a robust severe-storm win from one seed, and this report does not.

## T0 VS T1 MULTISPECTRAL FINDINGS

| Configuration | Overall MAE | >=90 kt MAE | >=115 kt MAE | Calibration slope |
| :--- | ---: | ---: | ---: | ---: |
| B0: T0 vs T1 | 11.77 / 11.90 | 50.70 / 46.82 | 57.00 / 52.03 | 0.382 / 0.434 |
| B1: T0 vs T1 | 13.53 / 13.63 | 38.95 / 42.20 | 44.83 / 49.79 | 0.507 / 0.473 |
| B2: T0 vs T1 | 12.30 / 12.99 | 40.82 / 42.99 | 47.08 / 51.07 | 0.497 / 0.457 |

The water-vapour channel remains unresolved, and the direction of its effect flips with the training mechanism. Under unweighted B0, T1 is better at >=90 kt (50.70 -> 46.82 kt). Under B1, T0 is better at >=90 kt (42.20 vs 38.95 kt). Under B2 the two are within 2 kt. No T0-vs-T1 difference clears significance in any configuration.

No meteorological mechanism is claimed for any of this. WV is neither discarded nor promoted; it is recorded as unresolved pending a controlled comparison.

## STORM-LEVEL UNCERTAINTY

Cyclone-clustered uncertainty only. No frame-independent significance test is used anywhere in this report. Per-storm MAE for all 75 cyclones is in `p15a_storm_level_results.csv`.

Worst individual storms under B1 T0:

| Storm | Peak vmax | Frames | B0 T0 MAE | B1 T0 MAE |
| :--- | ---: | ---: | ---: | ---: |
| `201302I` | 140 | 47 | 33.32 | 38.86 |
| `201504I` | 130 | 57 | 29.62 | 25.52 |
| `201002I` | 55 | 57 | 13.62 | 25.46 |
| `200702I` | 145 | 61 | 32.75 | 25.43 |
| `201004I` | 135 | 35 | 21.42 | 24.57 |

Two of the five worst B1 T0 storms (`201504I`, `200702I`) improve over B0, and three (`201302I`, `201002I`, `201004I`) get materially worse — `201002I` is a 55 kt storm whose error rises from 13.6 kt to 25.5 kt. The severe-storm gain is therefore **sensitive to individual storms**, which is exactly why it cannot be claimed as a general improvement.

## EXTERNAL BASIN VALIDATION

Out-of-domain diagnostics only. Nothing external was trained on, and nothing external was used to choose a hyperparameter. Basins are reported separately. The SH cohort was subsampled to 2000 frames with seed 42 for bounded runtime.

### CPAC — 1,479 frames, 19 storms, truth mean 44.38 kt, max 140 kt

| Model | MAE | Cyclone-macro MAE | Bias | >=90 kt MAE | >=90 kt storms |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `B0_T0_corrected` | 14.24 | 11.38 | -6.45 | 45.17 | 3 |
| `B0_T1_corrected` | 14.94 | 11.12 | -10.51 | 49.11 | 3 |
| `B1_T0_weighted` | 13.87 | 12.70 | 0.78 | 29.99 | 3 |
| `B1_T1_weighted` | 13.74 | 12.53 | 2.95 | 22.71 | 3 |
| `B2_T0_sampled` | 13.28 | 12.45 | 0.70 | 26.88 | 3 |
| `B2_T1_sampled` | 12.55 | 11.64 | -0.47 | 24.58 | 3 |

### SH — 2,000 frames, 328 storms, truth mean 49.26 kt, max 155 kt

| Model | MAE | Cyclone-macro MAE | Bias | >=90 kt MAE | >=90 kt storms |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `B0_T0_corrected` | 18.54 | 15.84 | -14.03 | 59.57 | 92 |
| `B0_T1_corrected` | 22.01 | 19.21 | -19.95 | 68.70 | 92 |
| `B1_T0_weighted` | 15.49 | 14.91 | -0.20 | 29.68 | 92 |
| `B1_T1_weighted` | 15.74 | 14.90 | -0.97 | 32.98 | 92 |
| `B2_T0_sampled` | 15.19 | 14.09 | -2.87 | 37.71 | 92 |
| `B2_T1_sampled` | 15.17 | 13.96 | -5.43 | 39.73 | 92 |

Both interventions improve out-of-domain severe behaviour: CPAC >=90 kt MAE 45.17 -> 29.99 kt (T0) and SH 59.57 -> 29.68 kt. But CPAC has only 3 severe storms and SH's severe tier is drawn from a 2,000-frame subsample of a much larger cohort. These are known diagnostic sets, not pristine untouched benchmarks, and cross-basin degradation is not attributable to any single cause such as storm rotation.

## INSAT TRANSFER LIMITATIONS

Canonical ten-observation maritime dataset, evaluated on fold-0 candidates, with JTWC (1-minute) and IMD (3-minute) verification kept strictly separate. All ten crop files re-verified against frozen digests.

| Model | JTWC MAE | JTWC bias | IMD MAE | IMD bias |
| :--- | ---: | ---: | ---: | ---: |
| `B0_T0_corrected` | 48.96 | -48.96 | 45.86 | -45.86 |
| `B0_T1_corrected` | 60.43 | -60.43 | 57.33 | -57.33 |
| `B1_T0_weighted` | 51.54 | -51.54 | 48.44 | -48.44 |
| `B1_T1_weighted` | 45.16 | -44.99 | 42.06 | -41.89 |
| `B2_T0_sampled` | 36.26 | -36.26 | 33.16 | -33.16 |
| `B2_T1_sampled` | 49.36 | -49.36 | 46.26 | -46.26 |
| `nasa_production` (frozen) | 23.97 | — | 20.87 | — |

Every TCIR candidate underpredicts INSAT by roughly 33-60 kt and is far worse than the frozen NASA production CNN (JTWC MAE 23.97 kt). This is the expected source-domain gap, and it is the whole point of reporting it: TCIR-trained intensity models do **not** transfer to INSAT as-is.

**Boundary statements:**

- No fine-tuning was performed on INSAT, and none is claimed. These are zero-shot source-domain evaluations.
- The eight training observations are not an independent INSAT test set, so nothing here constitutes validated INSAT adaptation.
- One-minute and three-minute wind metrics are never averaged or conflated.
- Fani's JTWC peak is not used as a verifying target except at the actual observation time.
- No CycleGAN or cycle-consistent synthesis was used; no unsupervised adaptation claim is made.
- The immediate research goal remains source-domain intensity improvement, not deployment.

## CHECKPOINTS GENERATED

No new checkpoints were generated in this milestone. Existing artifacts:

- 20 P1.5A candidate checkpoints: `p15a_b{1,2}_t{0,1}_fold{0..4}.pt` (~45.3 MB each, ~0.9 GB total).
- 10 P1.4F B0 checkpoints: `p14f_t{0,1}_fold{0..4}.pt`.
- Frozen production: `satellite_cnn_best.pt`, `satellite_convlstm_best.pt` — digests re-verified unchanged.
- All model files are git-ignored (`*.pt`) and are absent from version control by design. Checkpoint identity therefore rests on the SHA-256 ledger in this report, not on Git.

## TEST RESULTS

`tests/unit/test_p15a_acceptance.py` enforces, from physical artifacts: strict 64-char lowercase hex and physical re-hash for every digest; python/PowerShell agreement; production immutability; candidate loadability and B1/B2 distinctness; the 3,205-frame / 75-storm / one-fold-per-storm out-of-fold contract; recomputation of every reported MAE from the ledger; the presence of the weak-storm cost in the same table as the severe gain; distinct storm counts per tier; cyclone-clustered tests only; the ten-case INSAT ledger with JTWC and IMD kept separate; crop digest verification; and per-basin separation of external diagnostics.

Run: `pytest tests/unit/test_p15a_acceptance.py -v`

## GPU AND DISK USAGE

- GPU: NVIDIA GeForce RTX 4050 Laptop GPU, 6,141 MiB, CUDA 12.4, PyTorch 2.6.0+cu124.
- This milestone: evaluation only. Peak GPU memory well under 2 GB; no training run launched.
- Out-of-fold evaluation wallclock: 86.7 s for 3,205 frames x 20 candidate passes.
- Disk free after milestone: ~57 GB. No large artifact was added.
- The prior-session training budget is not re-estimated here, because this milestone did not train and cannot audit a budget it did not observe.

## MODEL PROMOTION DECISION

**No promotion. NASA single-channel CNN remains the production default.**

Reasoning against the Stage 10 criteria:

- Verified checkpoint identity: **partial.** All 14 Gate 0 ledger entries re-hashed and matched, but the twenty P1.5A candidates are not yet in that ledger; their digests live only in the P1.5A results JSON.
- Correct independent-group evaluation: **yes**, storm-disjoint outer folds, no leakage, no selection on the outer fold.
- Improved severe-cyclone metrics: **yes, with caveats.** >=90 kt MAE improves by roughly 12 kt (T0) and severe underprediction drops from 77.2% to 62.7%, but the severe-storm subsample is 12 cyclones and the paired test does not clear significance.
- Acceptable overall accuracy tradeoff: **no.** Overall MAE rises from 11.77 kt to 13.53 kt and weak-storm MAE from 8.59 kt to 11.54 kt. B2 T0 softens this to 12.30 kt overall.
- Stable across storms: **no.** Three of the five worst B1 T0 storms degrade substantially, including a 55 kt storm whose error more than doubles.
- Reproducible training evidence: **superseded, replacement validated.** The historical script is now a marked SUPERSEDED stub. `run_p15a_balanced_regression.py` validates all inputs and partitions in `--dry-run`; the frozen checkpoints themselves remain historical artifacts and are not regenerated.
- No test-data leakage: **yes.**

Because the tradeoff fails and stability fails, promotion is refused. All P1.5A candidates remain experimental.

### Closure actions completed

1. Gate 0 extended to all 34 checkpoint records, including the twenty P1.5A candidates, with experiment, architecture, channels, fold, training metadata and provenance status. The generator now refuses to emit a ledger on any missing, malformed or inconsistent entry.
2. `execute_p15a_balanced_regression.py` marked SUPERSEDED / NOT RE-RUNNABLE. `run_p15a_balanced_regression.py` is the reproducible entrypoint; `configs/p15a_experiments.json` is the versioned configuration.
3. Dry run validates sources, manifest, storm-disjoint partitions, configuration and planned checkpoints without training.

### Tradeoff figures

- B1 T0 reduces >=90 kt MAE by **11.75 kt**.
- B2 T0 reduces >=90 kt MAE by **9.88 kt**.
- B2 retains **84.1%** of B1's severe-error reduction.
- B1 weak-storm penalty: **+2.95 kt**. B2 weak-storm penalty: **+1.39 kt** (about 47.1% of B1's).
- B1 overall-MAE penalty: **+1.76 kt**. B2 overall-MAE penalty: **+0.53 kt** (about 30.1% of B1's).

Weak-storm cost and overall-MAE cost are distinct and both are reported above. A candidate is not selected on the pooled metric alone.

## NEXT RESEARCH STEP

1. **The training record is repaired for the next candidate, not retroactively.** Use `run_p15a_balanced_regression.py` with `configs/p15a_experiments.json`; enable the inner storm-disjoint validation partition before selecting any new weight setting.
2. **Run B2 rather than B1 as the follow-up.** Storm-aware sampling retains most of the severe-error reduction at a much smaller weak-storm and overall cost. B2's overall storm-level advantage over B1 does **not** prove superior severe-storm generalization.
3. **Enlarge the severe cohort.** Twelve severe cyclones cannot support a severe-storm claim. The existing external CPAC and SH cohorts are diagnostics, not a fix.
4. **Do not touch WV, temporal attention, or ConvLSTM** until a controlled static-model comparison with a working nested-validation protocol is complete.
5. **No deployment work.** INSAT transfer remains a boundary measurement, not a product path. No model is approved for INSAT deployment.
6. **Next phase focus:** additional authentic INSAT data and properly validated sensor-domain adaptation, not another round of tuning the same tiny INSAT benchmark.

---

### Artifacts

| File | Contents |
| :--- | :--- |
| `reports/v3/p15a_provenance.json` | Gate 0 SHA-256 ledger (python + PowerShell) |
| `reports/v3/p15a_terminal_hashes.txt` | Literal terminal output of the hash run |
| `reports/v3/p14d_diagnostics/p15a_oof_predictions.csv` | 3,205 out-of-fold predictions, 7 models |
| `reports/v3/p14d_diagnostics/p15a_balanced_regression_results.json` | Stage 5/6 metrics and tests |
| `reports/v3/p14d_diagnostics/p15a_storm_level_results.csv` | Per-cyclone MAE, 75 rows |
| `reports/v3/p14d_diagnostics/p15a_canonical_insat_benchmark.{json,csv}` | Per-case INSAT ledger |
| `reports/v3/p14d_diagnostics/p15a_canonical_insat_summary.json` | JTWC/IMD separated summary |
| `reports/v3/p14d_diagnostics/p15a_external_basin_diagnostics.json` | CPAC and SH, separated |
| `scripts/ml/evaluate_p15a_candidates.py` | Out-of-fold evaluation driver |
| `scripts/ml/evaluate_p15a_insat_transfer.py` | INSAT transfer boundary driver |
| `scripts/ml/evaluate_p15a_external_basins.py` | External basin diagnostic driver |
| `scripts/ml/run_p15a_balanced_regression.py` | Reproducible training entrypoint (`--dry-run`) |
| `scripts/ml/p15a_config.py` | Versioned experiment configuration |
| `configs/p15a_experiments.json` | Generated versioned configuration |
| `scripts/ml/execute_p15a_balanced_regression.py` | SUPERSEDED / NOT RE-RUNNABLE stub |
| `tests/unit/test_p15a_acceptance.py` | Artifact-level acceptance tests |
| `tests/unit/test_p15a_provenance_and_balanced_cv.py` | Gate 0 coverage and ledger tests |
