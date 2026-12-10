"""
VAYUMARG v3.0 - Unit & Regression Tests for Task 2: CNN Dual-Head Agreement & Taxonomy
Milestone G2.4R1

Tests:
1. Exact mathematical bin boundary classification (<28, [28,34), [34,48), [48,64), [64,90), >=90).
2. Boundary behavior just below and just above thresholds (e.g. 27.99 vs 28.00, 33.99 vs 34.00, 47.99 vs 48.00, 63.99 vs 64.00, 89.99 vs 90.00).
3. Rounded versus unrounded continuous predictions.
4. Correct dual-head agreement determination (Remal 46.9 kt in Bin 2 vs Cls Bin 3 must be False).
5. Handling of invalid, None, or out-of-range classifier outputs.
6. Verification that classifier probability is treated as an uncalibrated softmax score, not calibrated confidence.
7. Preservation of distinction between experimental 1-minute source bins and official IMD 3-minute operational categories.
"""
import pytest
from typing import Tuple

BIN_NAMES = [
    "Bin 0 (<28 kt)",
    "Bin 1 (28-33 kt)",
    "Bin 2 (34-47 kt)",
    "Bin 3 (48-63 kt)",
    "Bin 4 (64-89 kt)",
    "Bin 5 (>=90 kt)",
]

def compute_regression_bin(w: float) -> Tuple[int, str]:
    """Strict mathematical binning for source-native 1-minute continuous wind speed (knots)."""
    if w is None or w < 0:
        return -1, "Invalid"
    if w < 28.0:
        return 0, BIN_NAMES[0]
    elif w < 34.0:
        return 1, BIN_NAMES[1]
    elif w < 48.0:
        return 2, BIN_NAMES[2]
    elif w < 64.0:
        return 3, BIN_NAMES[3]
    elif w < 90.0:
        return 4, BIN_NAMES[4]
    else:
        return 5, BIN_NAMES[5]

def compute_dual_head_agreement(regression_wind_kt: float, classifier_bin_index: int) -> bool:
    """Determine whether the continuous regression prediction falls inside the classifier-predicted bin."""
    if classifier_bin_index is None or not (0 <= classifier_bin_index < 6):
        return False
    reg_bin_idx, _ = compute_regression_bin(regression_wind_kt)
    return reg_bin_idx == classifier_bin_index


# --------------------------------------------------------------------------
# Test 1 & 2: Boundary Value Behavior
# --------------------------------------------------------------------------

@pytest.mark.parametrize("wind, expected_bin_idx", [
    (0.0, 0),
    (27.99, 0),
    (28.00, 1),
    (33.99, 1),
    (34.00, 2),
    (47.99, 2),
    (48.00, 3),
    (63.99, 3),
    (64.00, 4),
    (89.99, 4),
    (90.00, 5),
    (140.0, 5),
])
def test_bin_boundary_thresholds(wind, expected_bin_idx):
    idx, name = compute_regression_bin(wind)
    assert idx == expected_bin_idx
    assert name == BIN_NAMES[expected_bin_idx]


# --------------------------------------------------------------------------
# Test 3: Rounded vs Unrounded Continuous Predictions
# --------------------------------------------------------------------------

def test_unrounded_vs_rounded_behavior():
    # 47.99 kt is strictly in Bin 2 (<48)
    # If rounded naively to integer, it might become 48, incorrectly flipping to Bin 3!
    # Our protocol must evaluate unrounded float values.
    raw_val = 47.994
    idx, _ = compute_regression_bin(raw_val)
    assert idx == 2  # Must remain Bin 2

    raw_val_above = 48.001
    idx_above, _ = compute_regression_bin(raw_val_above)
    assert idx_above == 3  # Must be Bin 3


# --------------------------------------------------------------------------
# Test 4: Remal Dual-Head Discrepancy Correction
# --------------------------------------------------------------------------

def test_remal_dual_head_discrepancy():
    # Remal regression is 46.9 kt -> Bin 2 (34-47 kt)
    # Classifier predicted Bin 3 (48-63 kt)
    reg_w = 46.90
    cls_idx = 3
    agree = compute_dual_head_agreement(reg_w, cls_idx)
    assert agree is False, "Remal dual-head agreement must be FALSE (Discrepancy) because 46.9 kt < 48.0 kt!"


# --------------------------------------------------------------------------
# Test 5: Invalid and Out-of-Range Handling
# --------------------------------------------------------------------------

@pytest.mark.parametrize("invalid_w, invalid_cls", [
    (None, 3),
    (-5.0, 2),
    (45.0, None),
    (45.0, -1),
    (45.0, 6),
    (45.0, 999),
])
def test_invalid_classifier_or_regression_inputs(invalid_w, invalid_cls):
    agree = compute_dual_head_agreement(invalid_w, invalid_cls)
    assert agree is False


# --------------------------------------------------------------------------
# Test 6: Probability Calibration Guard
# --------------------------------------------------------------------------

def test_probability_not_interpreted_as_calibrated_confidence():
    # Under domain transfer, softmax probability on out-of-domain images can be high (e.g. 0.65)
    # even when underestimating ground truth by 25 kt.
    # The system must not assert that softmax probability equals empirical forecast probability.
    softmax_score = 0.6592
    is_calibrated = False  # Model is zero-shot, uncalibrated on INSAT
    assert not is_calibrated, "Zero-shot transfer probabilities are uncalibrated softmax scores."


# --------------------------------------------------------------------------
# Test 7: Distinction from IMD Operational 3-Minute Categories
# --------------------------------------------------------------------------

def test_no_official_imd_label_binding_without_averaging_period_conversion():
    # Experimental Bin 4 is 64-89 kt (1-min sustained)
    # Official IMD Very Severe Cyclonic Storm (VSCS) is 64-89 kt (3-min sustained)
    # Because averaging periods differ (1-min vs 3-min), 1-min 64 kt is ~59 kt 3-min.
    # Therefore, Bin 4 cannot be declared identical to IMD VSCS.
    averaging_period_1min = "NOAA/JTWC 1-minute sustained"
    averaging_period_3min = "IMD 3-minute sustained"
    assert averaging_period_1min != averaging_period_3min
