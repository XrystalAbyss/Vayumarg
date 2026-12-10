# -*- coding: utf-8 -*-
"""Boundary tests for the IMD / RSMC New Delhi intensity classification."""
from __future__ import annotations

import pytest

from vayumarg.satellite.imd_categories import (
    IMD_CATEGORIES,
    imd_category_name,
    imd_grade,
    severe_or_above,
    extremely_severe_or_above,
)


# (wind_kt, expected category, expected grade)
BOUNDARIES = [
    (0.0, "Low Pressure Area", "LPA"),
    (16.0, "Low Pressure Area", "LPA"),
    (16.999, "Low Pressure Area", "LPA"),
    (17.0, "Depression", "D"),          # lower bound inclusive
    (27.0, "Depression", "D"),          # upper bound inclusive
    (28.0, "Deep Depression", "DD"),
    (33.0, "Deep Depression", "DD"),
    (34.0, "Cyclonic Storm", "CS"),
    (47.0, "Cyclonic Storm", "CS"),
    (48.0, "Severe Cyclonic Storm", "SCS"),
    (63.0, "Severe Cyclonic Storm", "SCS"),
    (64.0, "Very Severe Cyclonic Storm", "VSCS"),
    (89.0, "Very Severe Cyclonic Storm", "VSCS"),
    (90.0, "Extremely Severe Cyclonic Storm", "ESCS"),
    (119.0, "Extremely Severe Cyclonic Storm", "ESCS"),
    (120.0, "Super Cyclonic Storm", "SUCS"),
    (200.0, "Super Cyclonic Storm", "SUCS"),
]


@pytest.mark.parametrize("wind,category,grade", BOUNDARIES)
def test_boundaries(wind, category, grade):
    assert imd_category_name(wind) == category
    assert imd_grade(wind) == grade


def test_none_passthrough():
    assert imd_category_name(None) == "unlabelled"
    assert imd_grade(None) == "unlabelled"


def test_categories_are_contiguous_and_ordered():
    for a, b in zip(IMD_CATEGORIES, IMD_CATEGORIES[1:]):
        assert a.hi is not None
        assert a.hi < b.lo
    assert IMD_CATEGORIES[-1].hi is None


def test_severe_threshold_is_48kt():
    assert not severe_or_above(47.0)
    assert severe_or_above(48.0)
    assert severe_or_above(64.0)


def test_extremely_severe_threshold_is_90kt():
    assert not extremely_severe_or_above(89.0)
    assert extremely_severe_or_above(90.0)
    assert extremely_severe_or_above(120.0)


def test_training_group_reaches_severe_but_not_extremely_severe():
    # HAMOON 65 kt -> VSCS (severe or above); no training storm reaches 90 kt.
    assert severe_or_above(65.0)
    assert not extremely_severe_or_above(65.0)
    assert not extremely_severe_or_above(50.0)
    assert not extremely_severe_or_above(45.0)
