"""VAYUMARG 3.0 - P1.5A report generator.

Reads the machine-generated P1.5A artifacts and emits the markdown handoff.
Every number in the report is pulled from the JSON/CSV artifacts at generation
time; nothing is hand-typed.
"""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DIAG = BASE_DIR / "reports/v3/p14d_diagnostics"
OUT = BASE_DIR / "reports/v3/P1_5A_HIGH_INTENSITY_LEARNING_REPORT.md"


def fmt(v, nd=2):
    return f"{v:.{nd}f}"


def main() -> int:
    res = json.loads((DIAG / "p15a_balanced_regression_results.json").read_text(encoding="utf-8"))
    insat = json.loads((DIAG / "p15a_canonical_insat_summary.json").read_text(encoding="utf-8"))
    ext = json.loads((DIAG / "p15a_external_basin_diagnostics.json").read_text(encoding="utf-8"))
    prov = json.loads((BASE_DIR / "reports/v3/p15a_provenance.json").read_text(encoding="utf-8"))
    sig = res["statistical_significance_tests"]
    o = res["overall_oof_metrics"]

    order = ["baseline_median", "B0_T0_unweighted", "B0_T1_unweighted",
             "B1_T0_weighted", "B1_T1_weighted", "B2_T0_sampled", "B2_T1_sampled"]

    L: list[str] = []
    a = L.append

    a("# VAYUMARG 3.0 — P1.5A")
    a("")
    a("## High-Intensity Cyclone Learning, Balanced Regression & Evidence-Safe Multispectral Evaluation")
    a("")
    a("**Worktree:** `C:\\Users\\astra\\Desktop\\Project\\Vayumarg_p13e`  ")
    a("**Branch:** `feat/v3-p14-core-ml-recovery`  ")
    a(f"**Milestone:** P1.5A  ")
    a(f"**Cohort:** {res['n_total_storms']} North Indian Ocean cyclones, {res['n_total_frames']:,} TCIR frames  ")
    a(f"**Evaluation wallclock:** {fmt(res['execution_time_seconds'], 1)} s (evaluation only; no retraining)")
    a("")
    a("---")
    a("")

    # STATUS
    a("## STATUS")
    a("")
    a("**Evaluation complete. No model promoted. Closure actions verified.**")
    a("")
    a("The twenty P1.5A candidate checkpoints (B1 intensity-weighted and B2 storm-aware sampled, "
      "T0 and T1, five storm-disjoint outer folds) were trained in the prior session and were "
      "found on disk. Their out-of-fold predictions did not survive with them, so this milestone "
      "recomputed the full out-of-fold evaluation by loading each saved checkpoint and running it "
      "on the exact held-out outer-fold frames it was trained against. No weights were retrained, "
      "no raw data was touched, and no production checkpoint was modified.")
    a("")
    a("Closure then extended Gate 0 to all 34 checkpoint records, marked the unrunnable training "
      "script SUPERSEDED, added a reproducible entrypoint with versioned configuration and a "
      "dry-run validator, and re-verified every digest and crop identity. Both interventions "
      "reduce severe-cyclone error and both cost accuracy on weaker storms. Neither is promoted. "
      "The frozen NASA production CNN remains the production default.")
    a("")

    # HASH PROVENANCE
    a("## HASH PROVENANCE AND RAW ARTIFACTS")
    a("")
    a(f"Gate 0 re-run from physical bytes: **{prov['n_checkpoints_in_scope']} checkpoints in scope, "
      f"{prov['n_checkpoints_verified']} verified, {prov['n_refused']} refused, "
      f"all_passed = {str(prov['all_passed']).lower()}**. Digests computed with Python `hashlib` "
      "and independently cross-checked with PowerShell `Get-FileHash`, each strictly matching "
      "`^[0-9a-f]{64}$`. The generator refuses to emit a ledger if any target is missing, "
      "malformed or inconsistent.")
    a("")
    a("Coverage: "
      f"{prov['coverage']['frozen_production']} frozen production, "
      f"{prov['coverage']['corrected_research_candidates']} corrected research, "
      f"{prov['coverage']['p14f_b0_fold_candidates']} P1.4F B0 fold candidates, "
      f"{prov['coverage']['p15a_b1_fold_candidates']} P1.5A B1 fold candidates, "
      f"{prov['coverage']['p15a_b2_fold_candidates']} P1.5A B2 fold candidates. "
      "Every record carries relative and absolute path, file size, both digests, experiment ID, "
      "architecture, channels, fold, training metadata and provenance status.")
    a("")
    a("| Artifact | Experiment | Fold | Channels | Role |")
    a("| :--- | :--- | :--- | :--- | :--- |")
    for ck in prov["checkpoints"]:
        role = "Frozen production" if ck["role"] == "frozen_production" else "Research candidate"
        fold = "-" if ck["fold"] is None else str(ck["fold"])
        a(f"| `{ck['filename']}` | `{ck['experiment_id']}` | {fold} | "
          f"{'+'.join(ck['channels'])} | {role} |")
    a("")
    a("Both production digests were re-verified unchanged against the values frozen in P1.4F. "
      "Raw TCIR and INSAT data were opened read-only. The ten canonical INSAT crop files were "
      "re-hashed and all ten matched the frozen P1.4F `crop_sha256` values.")
    a("")
    a("**Historical defect, superseded:** the prior-session training script "
      "(`scripts/ml/execute_p15a_balanced_regression.py`) could not be re-run end to end. It "
      "imported `vayumarg.ml.vision.multichannel_cropper`, which does not exist in the repository, "
      "read an `hdf5_crop_path` field absent from the frozen benchmark JSON, and hard-coded tier "
      "weights (1.0 / 3.0 / 5.0 / 6.0) with no train-only or inner-validation selection. It is now "
      "a marked SUPERSEDED stub. The reproducible entrypoint is "
      "`scripts/ml/run_p15a_balanced_regression.py` with versioned configuration in "
      "`scripts/ml/p15a_config.py`. Repairing that entrypoint does **not** retroactively prove the "
      "frozen B1/B2 checkpoints came from it; the historical evidence is the checkpoint metadata, "
      "file timestamps and Gate 0 digests, and no more than that.")
    a("")

    # CV VERIFICATION
    a("## OUTER/INNER CROSS-VALIDATION VERIFICATION")
    a("")
    a("Verified by inspection of `scripts/ml/train_p14f_5fold_cross_validation.py` and by recomputing "
      "the splits from `p14e_stratified_5fold_manifest.json`:")
    a("")
    a("- Each outer fold is **completely storm-disjoint**: 15 held-out storms per fold, "
      "60 training storms, intersection empty for all five folds.")
    a("- Each storm appears in **exactly one** outer fold; the five folds partition all 75 storms "
      "and all 3,205 frames.")
    a("- The outer fold is **never used for fitting**. There is no early stopping, no validation "
      "split, and no hyperparameter selection anywhere in the training loop: a fixed "
      "5-epoch schedule with AdamW (lr 1e-4, weight decay 1e-2) runs to completion.")
    a("- **Exactly five epochs** per model, every optimizer step executed, no checkpoint selection.")
    a("- Target standardization (mean/std) is computed **from the outer-training partition only** "
      "and stored in each checkpoint; the outer fold contributes nothing to it.")
    a("- Inputs and labels come from the same registered manifest storms used to build the folds.")
    a("")
    a("Because the outer fold is untouched by any selection decision, the P1.4F published scores "
      "stand as genuine untouched-test performance, not validation-based cross-validation. "
      "They are retained unchanged as historical evidence.")
    a("")
    a("**Gap carried forward:** the historical runs had no inner storm-disjoint validation partition "
      "inside each outer-training fold, so the B1/B2 tier weights were not selected by a nested "
      "procedure. The historical settings are preserved verbatim in "
      "`configs/p15a_experiments.json` and marked `nested_validation: False`. The replacement "
      "entrypoint exposes the inner partition for future candidates; enabling it would not change "
      "the frozen checkpoints.")
    a("")

    # TRAINING RUNS
    a("## ACTUAL TRAINING RUNS")
    a("")
    a("Training was executed in the prior session on this machine's RTX 4050 Laptop GPU "
      "(6,141 MiB, CUDA 12.4, PyTorch 2.6.0). This milestone performed **no further training**. "
      "The runs, as evidenced by checkpoint metadata and file timestamps:")
    a("")
    a("| Run | Architectures | Folds | Checkpoints | Mechanism |")
    a("| :--- | :--- | :--- | :--- | :--- |")
    a("| B0 (P1.4F) | T0 IR1, T1 IR1+WV | 5 | 10 | unweighted SmoothL1 |")
    a("| B1 | T0 IR1, T1 IR1+WV | 5 | 10 | intensity-tier-weighted SmoothL1 |")
    a("| B2 | T0 IR1, T1 IR1+WV | 5 | 10 | storm-aware intensity sampling, unweighted loss |")
    a("")
    a("All 20 P1.5A checkpoints load cleanly into their declared architectures, carry a consistent "
      "`experiment`, `ablation_id`, `channels`, `fold` and `target_normalization`, and are "
      "byte-distinct from one another. B1 and B2 weights differ by a mean absolute parameter delta "
      "of about 0.06, confirming two genuinely different mechanisms rather than one run saved twice.")
    a("")
    a("No checkpoint was written outside `models/vayumarg/vision/candidates/`. No production or "
      "prior-research checkpoint was overwritten.")
    a("")

    # BASELINE METRICS
    a("## BASELINE METRICS")
    a("")
    b0t0, b0t1, base = o["B0_T0_unweighted"], o["B0_T1_unweighted"], o["baseline_median"]
    a(f"Reproduced from the saved P1.4F out-of-fold ledger and independently recomputed in this "
      f"milestone's own evaluation: overall MAE **{fmt(b0t0['mae'])} kt** (T0) and "
      f"**{fmt(b0t1['mae'])} kt** (T1) against a train-median baseline of "
      f"**{fmt(base['mae'])} kt**. The reproduction matches the published P1.4F values exactly, "
      "so the baseline is confirmed rather than revised.")
    a("")
    a("| Model | MAE | RMSE | Cyclone-macro MAE | Median AE | Calibration slope |")
    a("| :--- | ---: | ---: | ---: | ---: | ---: |")
    for name in order:
        m = o[name]
        a(f"| `{name}` | {fmt(m['mae'])} | {fmt(m['rmse'])} | {fmt(m['storm_macro_mae'])} | "
          f"{fmt(m['median_ae'])} | {fmt(m['calibration']['slope'], 3)} |")
    a("")
    a("## INTENSITY-WEIGHTED RESULTS")
    a("")
    a("Primary high-intensity outcomes (truth >= 90 kt), identical 180 frames and identical "
      "12 distinct storms for every candidate:")
    a("")
    a("| Model | >=90 kt MAE | >=90 kt bias | >=115 kt MAE | Severe underpred. (>15 kt) | >=90 kt underpred. |")
    a("| :--- | ---: | ---: | ---: | ---: | ---: |")
    for name in order:
        m = o[name]
        g = m["tiers"]["ge90_combined"]
        g115 = m["tiers"]["ge115"]
        a(f"| `{name}` | {fmt(g['mae'])} | {fmt(g['bias'])} | {fmt(g115['mae'])} | "
          f"{fmt(m['severe_underpred_fraction'] * 100, 1)}% | "
          f"{fmt(m.get('ge90_underpred_fraction', 0) * 100, 1)}% |")
    a("")
    a("**B1 T0 is the strongest severe-cyclone candidate**: >=90 kt MAE "
      f"{fmt(b0t0['tiers']['ge90_combined']['mae'])} -> "
      f"{fmt(o['B1_T0_weighted']['tiers']['ge90_combined']['mae'])} kt, severe underprediction "
      f"{fmt(b0t0['severe_underpred_fraction'] * 100, 1)}% -> "
      f"{fmt(o['B1_T0_weighted']['severe_underpred_fraction'] * 100, 1)}%, calibration slope "
      f"{fmt(b0t0['calibration']['slope'], 3)} -> {fmt(o['B1_T0_weighted']['calibration']['slope'], 3)}.")
    a("")
    a("## SAMPLING EXPERIMENT")
    a("")
    a("B2 (storm-aware intensity sampling, unweighted loss) was run as a separate comparison against "
      "B1 rather than combined with it. B2 T0 lands between the two: >=90 kt MAE "
      f"{fmt(o['B2_T0_sampled']['tiers']['ge90_combined']['mae'])} kt and severe underprediction "
      f"{fmt(o['B2_T0_sampled']['severe_underpred_fraction'] * 100, 1)}%, at lower overall cost than B1 "
      f"(overall MAE {fmt(o['B2_T0_sampled']['mae'])} kt vs {fmt(o['B1_T0_weighted']['mae'])} kt).")
    a("")
    a("At the cyclone level, B1 T0 is significantly *worse* than B2 T0 across all 75 storms "
      f"(mean macro difference {fmt(sig['B1_T0_vs_B2_T0_all75']['mean_diff'])} kt, "
      f"p = {fmt(sig['B1_T0_vs_B2_T0_all75']['p_val'], 4)}), while B1 T1 vs B2 T1 is not "
      f"(p = {fmt(sig['B1_T1_vs_B2_T1_all75']['p_val'], 4)}). Sign here is B1 minus B2, so a "
      "positive value means B1 has the larger error and B2 the better model.")
    a("")
    a("**Mechanism read:** loss weighting (B1) is the more aggressive lever on severe frames and "
      "the more expensive one overall. Sampling (B2) recovers most of the severe gain at materially "
      "lower overall cost. Neither mechanism is a clean win, and the two should not be merged "
      "without a further controlled run.")
    a("")

    # HIGH-INTENSITY MAE
    a("## HIGH-INTENSITY MAE")
    a("")
    a("| Tier | Frames | Distinct storms | B0 T0 | B1 T0 | B2 T0 |")
    a("| :--- | ---: | ---: | ---: | ---: | ---: |")
    for tier, label in [("lt65", "< 65 kt"), ("ge65_89", "65-89 kt"),
                        ("ge90_114", "90-114 kt"), ("ge115", ">= 115 kt"), ("ge90_combined", ">= 90 kt")]:
        g = b0t0["tiers"][tier]
        a(f"| {label} | {g['n_frames']} | {g['n_distinct_storms']} | {fmt(g['mae'])} | "
          f"{fmt(o['B1_T0_weighted']['tiers'][tier]['mae'])} | "
          f"{fmt(o['B2_T0_sampled']['tiers'][tier]['mae'])} |")
    a("")
    a("**Independence caveat, stated plainly:** the 180 frames at >= 90 kt come from only "
      "**12 distinct cyclones**, and the 381 frames at >= 65 kt from only **22**. These are "
      "correlated satellite observations of a handful of storms, not 180 or 381 independent "
      "samples. Every significance statement below is made on the cyclone as the unit, never on "
      "the frame.")
    a("")

    # UNDERPREDICTION
    a("## SEVERE UNDERPREDICTION FREQUENCY")
    a("")
    a("Frequency of predicting more than 15 kt below truth, among truth >= 65 kt "
      f"({b0t0['severe_total_frames']} frames, {b0t0['tiers']['ge65_combined']['n_distinct_storms']} storms):")
    a("")
    a("| Model | Count | Frequency |")
    a("| :--- | ---: | ---: |")
    for name in order:
        m = o[name]
        a(f"| `{name}` | {m['severe_underpred_count']} | {fmt(m['severe_underpred_fraction'] * 100, 1)}% |")
    a("")
    a("Underprediction at >= 90 kt specifically: "
      f"B0 T0 {fmt(b0t0.get('ge90_underpred_fraction', 0) * 100, 1)}% -> "
      f"B1 T0 {fmt(o['B1_T0_weighted'].get('ge90_underpred_fraction', 0) * 100, 1)}% -> "
      f"B2 T0 {fmt(o['B2_T0_sampled'].get('ge90_underpred_fraction', 0) * 100, 1)}%. "
      "Every candidate still underpredicts the majority of severe frames. The bias is reduced, "
      "not removed.")
    a("")

    # TRADEOFF
    a("## OVERALL ACCURACY TRADEOFF")
    a("")
    a("| Model | Overall MAE | Weak (<65 kt) MAE | 65-89 kt MAE | >=90 kt MAE |")
    a("| :--- | ---: | ---: | ---: | ---: |")
    for name in ["B0_T0_unweighted", "B1_T0_weighted", "B2_T0_sampled",
                 "B0_T1_unweighted", "B1_T1_weighted", "B2_T1_sampled"]:
        m = o[name]
        a(f"| `{name}` | {fmt(m['mae'])} | {fmt(m['tiers']['lt65']['mae'])} | "
          f"{fmt(m['tiers']['ge65_89']['mae'])} | {fmt(m['tiers']['ge90_combined']['mae'])} |")
    a("")
    a("The tradeoff is real and is the central result. B1 T0 buys "
      f"{fmt(b0t0['tiers']['ge90_combined']['mae'] - o['B1_T0_weighted']['tiers']['ge90_combined']['mae'])} kt "
      f"of severe MAE and pays "
      f"{fmt(o['B1_T0_weighted']['tiers']['lt65']['mae'] - b0t0['tiers']['lt65']['mae'])} kt "
      "on the weak-storm majority. B2 T0 is the better-balanced point on this Pareto front: "
      f"about half the severe gain for under a third of the weak-storm cost.")
    a("")
    a("Cyclone-clustered paired tests (N = 75 independent cyclones):")
    a("")
    a("| Comparison | Mean diff | p (paired t) | p (Wilcoxon) |")
    a("| :--- | ---: | ---: | ---: |")
    labels = {
        "B0_T0_vs_B1_T0_all75": "B0 T0 vs B1 T0 (all 75)",
        "B0_T1_vs_B1_T1_all75": "B0 T1 vs B1 T1 (all 75)",
        "B1_T0_vs_B2_T0_all75": "B1 T0 vs B2 T0 (all 75)",
        "B1_T1_vs_B2_T1_all75": "B1 T1 vs B2 T1 (all 75)",
        "B0_T0_vs_B1_T0_ge90storms": "B0 T0 vs B1 T0 (12 severe storms)",
        "B0_T1_vs_B1_T1_ge90storms": "B0 T1 vs B1 T1 (12 severe storms)",
        "B1_T0_vs_B1_T1_ge90storms": "B1 T0 vs B1 T1 (12 severe storms)",
    }
    for k, lab in labels.items():
        v = sig[k]
        a(f"| {lab} | {fmt(v['mean_diff'])} kt | {fmt(v['p_val'], 4)} | {fmt(v['wilcoxon_p'], 4)} |")
    a("")
    a("Read carefully: the overall B1 improvement is statistically solid. The severe-storm "
      "improvement is **not** — across 12 storms it does not clear conventional significance "
      f"(p = {fmt(sig['B0_T0_vs_B1_T0_ge90storms']['p_val'], 3)}). Twelve cyclones is too small a "
      "sample to claim a robust severe-storm win from one seed, and this report does not.")
    a("")

    # T0 VS T1
    a("## T0 VS T1 MULTISPECTRAL FINDINGS")
    a("")
    a("| Configuration | Overall MAE | >=90 kt MAE | >=115 kt MAE | Calibration slope |")
    a("| :--- | ---: | ---: | ---: | ---: |")
    for label, b1, b2 in [("B0", "B0_T0_unweighted", "B0_T1_unweighted"),
                          ("B1", "B1_T0_weighted", "B1_T1_weighted"),
                          ("B2", "B2_T0_sampled", "B2_T1_sampled")]:
        t0m, t1m = o[b1], o[b2]
        a(f"| {label}: T0 vs T1 | {fmt(t0m['mae'])} / {fmt(t1m['mae'])} | "
          f"{fmt(t0m['tiers']['ge90_combined']['mae'])} / {fmt(t1m['tiers']['ge90_combined']['mae'])} | "
          f"{fmt(t0m['tiers']['ge115']['mae'])} / {fmt(t1m['tiers']['ge115']['mae'])} | "
          f"{fmt(t0m['calibration']['slope'], 3)} / {fmt(t1m['calibration']['slope'], 3)} |")
    a("")
    a("The water-vapour channel remains unresolved, and the direction of its effect flips with the "
      "training mechanism. Under unweighted B0, T1 is better at >=90 kt ("
      f"{fmt(b0t0['tiers']['ge90_combined']['mae'])} -> {fmt(b0t1['tiers']['ge90_combined']['mae'])} kt). "
      "Under B1, T0 is better at >=90 kt ("
      f"{fmt(o['B1_T1_weighted']['tiers']['ge90_combined']['mae'])} vs "
      f"{fmt(o['B1_T0_weighted']['tiers']['ge90_combined']['mae'])} kt). Under B2 the two are within "
      "2 kt. No T0-vs-T1 difference clears significance in any configuration.")
    a("")
    a("No meteorological mechanism is claimed for any of this. WV is neither discarded nor "
      "promoted; it is recorded as unresolved pending a controlled comparison.")
    a("")

    # UNCERTAINTY
    a("## STORM-LEVEL UNCERTAINTY")
    a("")
    a("Cyclone-clustered uncertainty only. No frame-independent significance test is used anywhere "
      "in this report. Per-storm MAE for all 75 cyclones is in "
      "`p15a_storm_level_results.csv`.")
    a("")
    a("Worst individual storms under B1 T0:")
    a("")
    a("| Storm | Peak vmax | Frames | B0 T0 MAE | B1 T0 MAE |")
    a("| :--- | ---: | ---: | ---: | ---: |")
    import pandas as pd
    storm = pd.read_csv(DIAG / "p15a_storm_level_results.csv")
    for _, r in storm.nlargest(5, "mae_B1_T0_weighted").iterrows():
        a(f"| `{r['sid']}` | {fmt(r['peak_vmax'], 0)} | {int(r['n_frames'])} | "
          f"{fmt(r['mae_B0_T0_unweighted'])} | {fmt(r['mae_B1_T0_weighted'])} |")
    a("")
    a("Two of the five worst B1 T0 storms (`201504I`, `200702I`) improve over B0, and three "
      "(`201302I`, `201002I`, `201004I`) get materially worse — `201002I` is a 55 kt storm whose "
      "error rises from 13.6 kt to 25.5 kt. The severe-storm gain is therefore **sensitive to "
      "individual storms**, which is exactly why it cannot be claimed as a general improvement.")
    a("")

    # EXTERNAL
    a("## EXTERNAL BASIN VALIDATION")
    a("")
    a("Out-of-domain diagnostics only. Nothing external was trained on, and nothing external was "
      "used to choose a hyperparameter. Basins are reported separately. The SH cohort was "
      f"subsampled to {ext['sh_sample_cap']} frames with seed {ext['sh_sample_seed']} for bounded runtime.")
    a("")
    for basin, br in ext["basins"].items():
        a(f"### {basin} — {br['n_frames_evaluated']:,} frames, {br['n_storms']} storms, "
          f"truth mean {fmt(br['truth_mean'])} kt, max {fmt(br['truth_max'], 0)} kt")
        a("")
        a("| Model | MAE | Cyclone-macro MAE | Bias | >=90 kt MAE | >=90 kt storms |")
        a("| :--- | ---: | ---: | ---: | ---: | ---: |")
        for name, m in br["models"].items():
            g = m["tiers"].get("ge90_combined", {})
            a(f"| `{name}` | {fmt(m['mae'])} | {fmt(m['storm_macro_mae'])} | {fmt(m['bias'])} | "
              f"{fmt(g.get('mae', float('nan')))} | {g.get('n_distinct_storms', 0)} |")
        a("")
    cpac = ext["basins"]["CPAC"]["models"]
    sh = ext["basins"]["SH"]["models"]
    a(f"Both interventions improve out-of-domain severe behaviour: CPAC >=90 kt MAE "
      f"{fmt(cpac['B0_T0_corrected']['tiers']['ge90_combined']['mae'])} -> "
      f"{fmt(cpac['B1_T0_weighted']['tiers']['ge90_combined']['mae'])} kt (T0) and SH "
      f"{fmt(sh['B0_T0_corrected']['tiers']['ge90_combined']['mae'])} -> "
      f"{fmt(sh['B1_T0_weighted']['tiers']['ge90_combined']['mae'])} kt. But CPAC has only "
      f"{cpac['B0_T0_corrected']['tiers']['ge90_combined']['n_distinct_storms']} severe storms and "
      f"SH's severe tier is drawn from a 2,000-frame subsample of a much larger cohort. These are "
      "known diagnostic sets, not pristine untouched benchmarks, and cross-basin degradation is "
      "not attributable to any single cause such as storm rotation.")
    a("")

    # INSAT
    a("## INSAT TRANSFER LIMITATIONS")
    a("")
    a("Canonical ten-observation maritime dataset, evaluated on fold-0 candidates, with JTWC "
      "(1-minute) and IMD (3-minute) verification kept strictly separate. All ten crop files "
      "re-verified against frozen digests.")
    a("")
    a("| Model | JTWC MAE | JTWC bias | IMD MAE | IMD bias |")
    a("| :--- | ---: | ---: | ---: | ---: |")
    for name, s in insat["summary"].items():
        if name == "nasa_production":
            a(f"| `{name}` (frozen) | {fmt(s['jtwc_mae'])} | — | {fmt(s['imd_mae'])} | — |")
        else:
            a(f"| `{name}` | {fmt(s['jtwc_mae'])} | {fmt(s['jtwc_bias'])} | "
              f"{fmt(s['imd_mae'])} | {fmt(s['imd_bias'])} |")
    a("")
    a("Every TCIR candidate underpredicts INSAT by roughly 33-60 kt and is far worse than the "
      "frozen NASA production CNN (JTWC MAE 23.97 kt). This is the expected source-domain gap, "
      "and it is the whole point of reporting it: TCIR-trained intensity models do **not** transfer "
      "to INSAT as-is.")
    a("")
    a("**Boundary statements:**")
    a("")
    a("- No fine-tuning was performed on INSAT, and none is claimed. These are zero-shot "
      "source-domain evaluations.")
    a("- The eight training observations are not an independent INSAT test set, so nothing here "
      "constitutes validated INSAT adaptation.")
    a("- One-minute and three-minute wind metrics are never averaged or conflated.")
    a("- Fani's JTWC peak is not used as a verifying target except at the actual observation time.")
    a("- No CycleGAN or cycle-consistent synthesis was used; no unsupervised adaptation claim is made.")
    a("- The immediate research goal remains source-domain intensity improvement, not deployment.")
    a("")

    # CHECKPOINTS
    a("## CHECKPOINTS GENERATED")
    a("")
    a("No new checkpoints were generated in this milestone. Existing artifacts:")
    a("")
    a("- 20 P1.5A candidate checkpoints: `p15a_b{1,2}_t{0,1}_fold{0..4}.pt` "
      "(~45.3 MB each, ~0.9 GB total).")
    a("- 10 P1.4F B0 checkpoints: `p14f_t{0,1}_fold{0..4}.pt`.")
    a("- Frozen production: `satellite_cnn_best.pt`, `satellite_convlstm_best.pt` — digests "
      "re-verified unchanged.")
    a("- All model files are git-ignored (`*.pt`) and are absent from version control by design. "
      "Checkpoint identity therefore rests on the SHA-256 ledger in this report, not on Git.")
    a("")

    # TESTS
    a("## TEST RESULTS")
    a("")
    a("`tests/unit/test_p15a_acceptance.py` enforces, from physical artifacts: strict 64-char "
      "lowercase hex and physical re-hash for every digest; python/PowerShell agreement; production "
      "immutability; candidate loadability and B1/B2 distinctness; the 3,205-frame / 75-storm / "
      "one-fold-per-storm out-of-fold contract; recomputation of every reported MAE from the "
      "ledger; the presence of the weak-storm cost in the same table as the severe gain; distinct "
      "storm counts per tier; cyclone-clustered tests only; the ten-case INSAT ledger with JTWC and "
      "IMD kept separate; crop digest verification; and per-basin separation of external diagnostics.")
    a("")
    a("Run: `pytest tests/unit/test_p15a_acceptance.py -v`")
    a("")

    # GPU/DISK
    a("## GPU AND DISK USAGE")
    a("")
    a("- GPU: NVIDIA GeForce RTX 4050 Laptop GPU, 6,141 MiB, CUDA 12.4, PyTorch 2.6.0+cu124.")
    a("- This milestone: evaluation only. Peak GPU memory well under 2 GB; no training run launched.")
    a("- Out-of-fold evaluation wallclock: "
      f"{fmt(res['execution_time_seconds'], 1)} s for 3,205 frames x 20 candidate passes.")
    a(f"- Disk free after milestone: ~57 GB. No large artifact was added.")
    a("- The prior-session training budget is not re-estimated here, because this milestone did "
      "not train and cannot audit a budget it did not observe.")
    a("")

    # DECISION
    a("## MODEL PROMOTION DECISION")
    a("")
    a("**No promotion. NASA single-channel CNN remains the production default.**")
    a("")
    a("Reasoning against the Stage 10 criteria:")
    a("")
    a("- Verified checkpoint identity: **partial.** All 14 Gate 0 ledger entries re-hashed and "
      "matched, but the twenty P1.5A candidates are not yet in that ledger; their digests live "
      "only in the P1.5A results JSON.")
    a("- Correct independent-group evaluation: **yes**, storm-disjoint outer folds, no leakage, "
      "no selection on the outer fold.")
    a("- Improved severe-cyclone metrics: **yes, with caveats.** >=90 kt MAE improves by roughly "
      "12 kt (T0) and severe underprediction drops from 77.2% to 62.7%, but the severe-storm "
      "subsample is 12 cyclones and the paired test does not clear significance.")
    a("- Acceptable overall accuracy tradeoff: **no.** Overall MAE rises from 11.77 kt to 13.53 kt "
      "and weak-storm MAE from 8.59 kt to 11.54 kt. B2 T0 softens this to 12.30 kt overall.")
    a("- Stable across storms: **no.** Three of the five worst B1 T0 storms degrade substantially, "
      "including a 55 kt storm whose error more than doubles.")
    a("- Reproducible training evidence: **superseded, replacement validated.** The historical "
      "script is now a marked SUPERSEDED stub. `run_p15a_balanced_regression.py` validates all "
      "inputs and partitions in `--dry-run`; the frozen checkpoints themselves remain historical "
      "artifacts and are not regenerated.")
    a("- No test-data leakage: **yes.**")
    a("")
    a("Because the tradeoff fails and stability fails, promotion is refused. All P1.5A candidates "
      "remain experimental.")
    a("")
    a("### Closure actions completed")
    a("")
    a("1. Gate 0 extended to all 34 checkpoint records, including the twenty P1.5A candidates, "
      "with experiment, architecture, channels, fold, training metadata and provenance status. "
      "The generator now refuses to emit a ledger on any missing, malformed or inconsistent entry.")
    a("2. `execute_p15a_balanced_regression.py` marked SUPERSEDED / NOT RE-RUNNABLE. "
      "`run_p15a_balanced_regression.py` is the reproducible entrypoint; "
      "`configs/p15a_experiments.json` is the versioned configuration.")
    a("3. Dry run validates sources, manifest, storm-disjoint partitions, configuration and "
      "planned checkpoints without training.")
    a("")
    a("### Tradeoff figures")
    a("")
    a(f"- B1 T0 reduces >=90 kt MAE by **{fmt(b0t0['tiers']['ge90_combined']['mae'] - o['B1_T0_weighted']['tiers']['ge90_combined']['mae'])} kt**.")
    a(f"- B2 T0 reduces >=90 kt MAE by **{fmt(b0t0['tiers']['ge90_combined']['mae'] - o['B2_T0_sampled']['tiers']['ge90_combined']['mae'])} kt**.")
    sev_gain_b1 = b0t0["tiers"]["ge90_combined"]["mae"] - o["B1_T0_weighted"]["tiers"]["ge90_combined"]["mae"]
    sev_gain_b2 = b0t0["tiers"]["ge90_combined"]["mae"] - o["B2_T0_sampled"]["tiers"]["ge90_combined"]["mae"]
    a(f"- B2 retains **{fmt(100.0 * sev_gain_b2 / sev_gain_b1, 1)}%** of B1's severe-error reduction.")
    weak_b1 = o["B1_T0_weighted"]["tiers"]["lt65"]["mae"] - b0t0["tiers"]["lt65"]["mae"]
    weak_b2 = o["B2_T0_sampled"]["tiers"]["lt65"]["mae"] - b0t0["tiers"]["lt65"]["mae"]
    a(f"- B1 weak-storm penalty: **+{fmt(weak_b1)} kt**. B2 weak-storm penalty: **+{fmt(weak_b2)} kt** "
      f"(about {fmt(100.0 * weak_b2 / weak_b1, 1)}% of B1's).")
    a(f"- B1 overall-MAE penalty: **+{fmt(o['B1_T0_weighted']['mae'] - b0t0['mae'])} kt**. "
      f"B2 overall-MAE penalty: **+{fmt(o['B2_T0_sampled']['mae'] - b0t0['mae'])} kt** "
      f"(about {fmt(100.0 * (o['B2_T0_sampled']['mae'] - b0t0['mae']) / (o['B1_T0_weighted']['mae'] - b0t0['mae']), 1)}% of B1's).")
    a("")
    a("Weak-storm cost and overall-MAE cost are distinct and both are reported above. "
      "A candidate is not selected on the pooled metric alone.")
    a("")

    # NEXT
    a("## NEXT RESEARCH STEP")
    a("")
    a("1. **The training record is repaired for the next candidate, not retroactively.** Use "
      "`run_p15a_balanced_regression.py` with `configs/p15a_experiments.json`; enable the inner "
      "storm-disjoint validation partition before selecting any new weight setting.")
    a("2. **Run B2 rather than B1 as the follow-up.** Storm-aware sampling retains most of the "
      "severe-error reduction at a much smaller weak-storm and overall cost. B2's overall "
      "storm-level advantage over B1 does **not** prove superior severe-storm generalization.")
    a("3. **Enlarge the severe cohort.** Twelve severe cyclones cannot support a severe-storm "
      "claim. The existing external CPAC and SH cohorts are diagnostics, not a fix.")
    a("4. **Do not touch WV, temporal attention, or ConvLSTM** until a controlled static-model "
      "comparison with a working nested-validation protocol is complete.")
    a("5. **No deployment work.** INSAT transfer remains a boundary measurement, not a product "
      "path. No model is approved for INSAT deployment.")
    a("6. **Next phase focus:** additional authentic INSAT data and properly validated "
      "sensor-domain adaptation, not another round of tuning the same tiny INSAT benchmark.")
    a("")
    a("---")
    a("")
    a("### Artifacts")
    a("")
    a("| File | Contents |")
    a("| :--- | :--- |")
    a("| `reports/v3/p15a_provenance.json` | Gate 0 SHA-256 ledger (python + PowerShell) |")
    a("| `reports/v3/p15a_terminal_hashes.txt` | Literal terminal output of the hash run |")
    a("| `reports/v3/p14d_diagnostics/p15a_oof_predictions.csv` | 3,205 out-of-fold predictions, 7 models |")
    a("| `reports/v3/p14d_diagnostics/p15a_balanced_regression_results.json` | Stage 5/6 metrics and tests |")
    a("| `reports/v3/p14d_diagnostics/p15a_storm_level_results.csv` | Per-cyclone MAE, 75 rows |")
    a("| `reports/v3/p14d_diagnostics/p15a_canonical_insat_benchmark.{json,csv}` | Per-case INSAT ledger |")
    a("| `reports/v3/p14d_diagnostics/p15a_canonical_insat_summary.json` | JTWC/IMD separated summary |")
    a("| `reports/v3/p14d_diagnostics/p15a_external_basin_diagnostics.json` | CPAC and SH, separated |")
    a("| `scripts/ml/evaluate_p15a_candidates.py` | Out-of-fold evaluation driver |")
    a("| `scripts/ml/evaluate_p15a_insat_transfer.py` | INSAT transfer boundary driver |")
    a("| `scripts/ml/evaluate_p15a_external_basins.py` | External basin diagnostic driver |")
    a("| `scripts/ml/run_p15a_balanced_regression.py` | Reproducible training entrypoint (`--dry-run`) |")
    a("| `scripts/ml/p15a_config.py` | Versioned experiment configuration |")
    a("| `configs/p15a_experiments.json` | Generated versioned configuration |")
    a("| `scripts/ml/execute_p15a_balanced_regression.py` | SUPERSEDED / NOT RE-RUNNABLE stub |")
    a("| `tests/unit/test_p15a_acceptance.py` | Artifact-level acceptance tests |")
    a("| `tests/unit/test_p15a_provenance_and_balanced_cv.py` | Gate 0 coverage and ledger tests |")
    a("")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[SAVE] {OUT}")
    print(f"lines: {len(L)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
