# VAYUMARG 3.0 — P1.3A REPORT 5: STATISTICAL STUDY DESIGN & CLUSTERED INFERENCE BOUNDARIES

**Milestone:** P1.3A — Multi-Cyclone Validation Feasibility & Reproducible Scientific Evidence  
**Branch:** `feat/v3-p13a-multicyclone-validation-design`  
**Author:** Statistical Evaluation Lead & Independent Verification Scientist  
**Date:** November 2026  
**Status:** MATHEMATICAL BOUNDARIES PROVED & RIGOROUS INFERENCE ESTABLISHED  

---

## 1. Executive Summary & Core Statistical Directives

Milestone P1.3A formally defines the statistical evaluation boundaries for the upcoming multi-cyclone study. To ensure statistical integrity:
1. **No Claims of Generalizability or Significance from $N=5$:** The 5-storm pilot is mathematically incapable of demonstrating statistically significant skill at $\alpha = 0.05$ under non-parametric rank tests.
2. **Proper Separation of Observation Levels:** A clear hierarchy is enforced between independent cyclone events ($K=5$), temporal forecast windows, and spatial pixel evaluations.
3. **Formal Mathematical Proof of Small-Sample Rank Test Boundaries:** We prove that an exact two-sided Wilcoxon signed-rank test cannot achieve $p < 0.05$ when $N=5$.

---

## 2. Mathematical Proof: Exact Wilcoxon Signed-Rank Boundary for N=5

Consider a paired comparison between model forecast error $E_{\text{model}, k}$ and baseline error $E_{\text{pers}, k}$ across $N$ independent storm cases ($k = 1, \dots, N$).

Let $D_k = E_{\text{model}, k} - E_{\text{pers}, k}$ denote the paired error difference. Under the null hypothesis $H_0: \text{Median}(D) = 0$, the signs of the differences are independent Bernoulli trials with $P(\text{sgn}(D_k) = +1) = 0.5$.

The Wilcoxon signed-rank test ranks the absolute differences $|D_k|$ from $1$ to $N$. The test statistic is the sum of positive ranks:
$$T^+ = \sum_{k: D_k > 0} \text{rank}(|D_k|)$$
The total rank sum is:
$$\sum_{k=1}^N k = \frac{N(N + 1)}{2}$$
For $N=5$, the maximum rank sum is:
$$T_{\max}^+ = \frac{5 \cdot 6}{2} = 15$$
The total number of equally likely sign configurations is:
$$2^N = 2^5 = 32$$

### Exact Sampling Distribution of $T^+$ for $N=5$:

| Rank Sum $T^+$ | Possible Sign Configurations | Number of Configurations ($c$) | Probability $P(T^+ = t)$ | Cumulative One-Sided $P$ | Cumulative Two-Sided $P$ |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **0 or 15** | $\emptyset$ or $\{1, 2, 3, 4, 5\}$ | 1 | $1/32 = 0.03125$ | $0.03125$ | **$\mathbf{0.06250}$** |
| **1 or 14** | $\{1\}$ or $\{2, 3, 4, 5\}$ | 1 | $1/32 = 0.03125$ | $0.06250$ | $0.12500$ |
| **2 or 13** | $\{2\}$ or $\{1, 3, 4, 5\}$ | 1 | $1/32 = 0.03125$ | $0.09375$ | $0.18750$ |
| **3 or 12** | $\{3\}, \{1, 2\}$ or complements | 2 | $2/32 = 0.06250$ | $0.15625$ | $0.31250$ |

### Mathematical Conclusion:
The minimum possible two-sided p-value attainable for $N=5$ occurs when the model beats the baseline across **100% of the storms** ($T^+ = 15$ or $T^+ = 0$):
$$p_{\min} = 2 \cdot P(T^+ = 15) = 2 \cdot \frac{1}{32} = \mathbf{0.0625}$$
Because $0.0625 > 0.05$, **an exact two-sided Wilcoxon signed-rank test on $N=5$ cases CANNOT reject the null hypothesis at the standard $\alpha = 0.05$ significance level under any possible set of data.**

*Proof Validation:* Automated regression test [`tests/unit/test_p13a_manifest_reconciliation.py::test_exact_wilcoxon_signed_rank_n5_boundary`](file:///C:/Users/astra/Desktop/Project/Vayumarg/tests/unit/test_p13a_manifest_reconciliation.py) programmatically asserts this boundary.

---

## 3. Small-Cluster Limitations of Asymptotic GEE Modeling

Generalized Estimating Equations (GEE) with cluster-robust standard errors are frequently proposed for longitudinal data. However, the asymptotic sandwich covariance estimator:
$$V_{\text{sandwich}} = (X^T W X)^{-1} \left( \sum_{k=1}^K X_k^T W_k \hat{r}_k \hat{r}_k^T W_k X_k \right) (X^T W X)^{-1}$$
relies on asymptotic consistency as the number of clusters $K \to \infty$ (typically $K \ge 30\text{--}50$).

When $K = 5$:
1. The empirical sandwich variance is downward-biased by a factor of approximately $\frac{K - 1}{K} = \frac{4}{5} = 0.80$.
2. The effective Type I error rate under an unadjusted Wald test at $\alpha = 0.05$ exceeds $25\text{--}30\%$.
3. Standard GEE without finite-sample corrections (e.g. Mancl-DeRouen 2001 or Fay-Graubard 2001) produces severely anti-conservative inferences.

**Methodological Decision:** Asymptotic GEE will NOT be used as primary proof of skill for the Tier 1 pilot.

---

## 4. Tier 1 Pilot Reporting Standards (Descriptive Validation)

The Tier 1 Five-Storm Pilot will be formally classified as:
$$\mathbf{DESCRIPTIVE\_EXTERNAL\_VALIDATION}$$

### Mandatory Reporting Elements:
1. **Complete Case-Level Scorecards:** Report raw and unrounded RMSE (K), MAE (K), SSIM, and Skill ($SS$) for each of the 5 individual storms.
2. **Median Paired Difference:** Report $\text{Median}(\Delta \text{RMSE}) = \text{Median}(\text{RMSE}_{\text{ConvLSTM}} - \text{RMSE}_{\text{Pers}})$.
3. **Stratified Breakdown:** Report separate results for Arabian Sea ($K=2$) vs Bay of Bengal ($K=3$), and High Intensity (Cat 4-5, $K=3$) vs Moderate Intensity (Cat 1-3, $K=2$).
4. **Estimated Variance Components:** Calculate the between-storm variance $\tau^2$ and residual variance $\sigma^2$ to formally power the Tier 2 study.

---

## 5. Tier 2 Confirmatory Study Power Calculation

To design a definitive confirmatory study with $80\%$ power at $\alpha = 0.05$ to detect a target improvement of $\Delta \text{RMSE} = 1.0\text{ K}$ ($\sigma_D \approx 1.5\text{ K}$):

$$N = \left( \frac{(z_{\alpha/2} + z_\beta) \cdot \sigma_D}{\Delta} \right)^2 = \left( \frac{(1.96 + 0.84) \cdot 1.5}{1.0} \right)^2 \approx 17.6 \approx \mathbf{18\text{ storms}}$$

### Sensitivity Matrix for Tier 2 Confirmatory Sample Size:

| Target Effect Size ($\Delta \text{RMSE}$) | Error Std Dev ($\sigma_D$) | Required Independent Storms ($K$) for $80\%$ Power | Required Storms for $90\%$ Power | Feasibility in North Indian Ocean (2014-2024 Archive) |
| :---: | :---: | :---: | :---: | :---: |
| **0.75 K** | 1.5 K | **32 storms** | 42 storms | Requires multi-decade archive |
| **1.00 K** | 1.5 K | **18 storms** | 24 storms | **Feasible (10-year MOSDAC archive)** |
| **1.25 K** | 1.5 K | **12 storms** | 16 storms | Highly feasible |
| **1.50 K** | 1.5 K | **8 storms** | 11 storms | Readily accessible |

*Gate Status:* `FIVE_STORM_PILOT_DESIGNED`.
