# VAYUMARG 3.0 — P1.3A REPORT 4: SCIENTIFIC CASE SELECTION PROTOCOL & PRE-REGISTRATION

**Milestone:** P1.3A — Multi-Cyclone Validation Feasibility & Reproducible Scientific Evidence  
**Branch:** `feat/v3-p13a-multicyclone-validation-design`  
**Author:** Principal Tropical Cyclone Research Scientist & Scientific ML Evaluation Lead  
**Date:** November 2026  
**Status:** PRE-REGISTERED EVALUATION ALGORITHM FROZEN  

---

## 1. Objective & Non-Negotiable Governance Principles

To ensure complete scientific integrity and prevent selection bias (cherry-picking cases where ML models perform favorably):
1. **Pre-Registered Selection:** The case selection algorithm is defined, documented, and cryptographically committed **before** acquiring any new satellite files or computing any forward passes.
2. **Outcome-Blind Ingestion:** Evaluation eligibility is based strictly on observational completeness, sensor health, and meteorological representativeness.
3. **No Per-Storm Hyperparameter Tuning:** Preprocessing, spatial downsampling, affine coordinate transformations, and model weights remain strictly frozen across all selected storms.

---

## 2. Formal Case Eligibility Algorithm

A historical cyclone observation window is declared **ELIGIBLE** for validation if and only if it satisfies all seven gating criteria:

```
[Candidate Observation Window]
       │
       ├── G-1: Temporal Cadence? ──── (Four 3-hourly frames: T1, T2, T3 -> T4, delta_t in [165m, 195m]) ──> Pass
       │
       ├── G-2: Radiometric Health? ── (All 4 temperature LUTs readable, monotonic, non-degenerate) ──────> Pass
       │
       ├── G-3: Sensor Uniformity? ─── (INSAT-3DR Imager L1B STD; no cross-platform mixing in Tier 1) ────> Pass
       │
       ├── G-4: Spatial Validity? ──── (100% valid pixels in 800x800 km storm-centered domain; 0 NaNs) ────> Pass
       │
       ├── G-5: Synoptic Stage? ────── (Storm over open ocean; T4 at least 6h prior to center landfall) ──> Pass
       │
       ├── G-6: Track Provenance? ──── (Synchronized IMD/JTWC best-track fix available at T1, T2, T3, T4) ─> Pass
       │
       └── G-7: Basin & Intensity? ─── (Representation across Bay of Bengal / Arabian Sea; Cat 1 to 5) ───> ELIGIBLE
```

### Detailed Gate Specifications:
1. **Gate 1 (Temporal Completeness):** Three consecutive 3-hourly input observations ($T_1, T_2, T_3$) and exactly one target observation ($T_4$) spaced at $\Delta t = 180 \pm 15\text{ minutes}$.
2. **Gate 2 (Calibration Integrity):** Sensor look-up table must demonstrate monotonic decreasing Kelvin conversion with valid high-count clamping ($\ge 920$). Granules exhibiting filter read errors (e.g. TAUKTAE local copy) are disqualified.
3. **Gate 3 (Platform Uniformity):** Tier 1 pilot restricts evaluation to **INSAT-3DR** to eliminate instrumental calibration artifacts. INSAT-3DS (e.g. DANA) is quarantined to Tier 2.
4. **Gate 4 (Crop Completeness):** Calibrated $201 \times 201$ coregistered crop must be entirely within sensor sector bounds ($100\%$ valid pixels, 0 NaNs).
5. **Gate 5 (Meteorological Integrity):** Evaluates intense, coherent tropical cyclones during active maritime tracking. Post-landfall surface dissipation stages (where topography dominates advection) are excluded.

---

## 3. Tier 1: Five-Storm Feasibility Pilot Portfolio

The five storms selected strictly under this pre-registered protocol are:

| Cyclone Name | Season | Basin | Canonical SID | Peak Intensity Class | Target Forecast Window | Primary Evaluation Value |
| :--- | :---: | :---: | :---: | :--- | :---: | :--- |
| **BIPARJOY** | 2023 | Arabian Sea | `2023156N10067` | Very Severe (Cat 3 eq.) | 2023-06-12 18:00 to 03:00 UTC | **Completed Benchmark Anchor** |
| **FANI** | 2019 | Bay of Bengal | `2019116N02090` | Super Cyclonic (Cat 5 eq.) | 2019-05-02 18:00 to 03:00 UTC | Extreme intensity / mature eye BoB |
| **AMPHAN** | 2020 | Bay of Bengal | `2020136N10088` | Super Cyclonic (Cat 5 eq.) | 2020-05-19 18:00 to 03:00 UTC | High-latitude recurvature BoB |
| **TAUKTAE\*** | 2021 | Arabian Sea | `2021133N10071` | Extremely Severe (Cat 4 eq.) | 2021-05-16 18:00 to 03:00 UTC | Fast northward translation AS |
| **MICHAUNG** | 2023 | Bay of Bengal | `2023334N08088` | Severe Cyclonic (Cat 1 eq.) | 2023-12-04 00:00 to 09:00 UTC | Moderate intensity / asymmetrical BoB |

*\*Contingency Rule:* If re-acquired MOSDAC TAUKTAE granules fail Gate 2 (calibration filter failure), **Cyclone REMAL (2024, BoB, Severe Cyclonic Storm)** will automatically substitute as the 5th pilot cyclone.

---

## 4. Tier 2: Confirmatory Independent Validation (Design Scope)

- **Purpose:** Provide a statistically powered inferential trial testing whether ML nowcasting achieves non-zero skill over persistence across the North Indian Ocean.
- **Required Diversity:** Expansion to $K \ge 16\text{--}20$ distinct cyclone events across 2017–2024.
- **Cross-Sensor Sub-Study:** Inclusion of INSAT-3D (historical) and INSAT-3DS (contemporary) with explicit inter-calibration bias corrections.

*Gate Status:* `CASE_SELECTION_READY`.
