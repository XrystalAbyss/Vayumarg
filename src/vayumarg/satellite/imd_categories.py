# -*- coding: utf-8 -*-
"""IMD / RSMC New Delhi intensity classification (3-minute maximum sustained wind).

Authoritative reference: https://rsmcnewdelhi.imd.gov.in/images/pdf/faq.pdf

    < 17 kt    Low Pressure Area
    17 - 27    Depression (D)
    28 - 33    Deep Depression (DD)
    34 - 47    Cyclonic Storm (CS)
    48 - 63    Severe Cyclonic Storm (SCS)
    64 - 89    Very Severe Cyclonic Storm (VSCS)
    90 - 119   Extremely Severe Cyclonic Storm (ESCS)
    >= 120     Super Cyclonic Storm (SUCS)

Upper bounds are inclusive, so the boundary values 17, 27, 28, 33, 34, 47, 48,
63, 64, 89, 90, 119 and 120 kt each fall in the higher category.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ImdCategory:
    name: str
    grade: str
    lo: float
    hi: Optional[float]  # None = unbounded above

    def contains(self, wind_kt: float) -> bool:
        if wind_kt < self.lo:
            return False
        return self.hi is None or wind_kt <= self.hi


IMD_CATEGORIES: tuple[ImdCategory, ...] = (
    ImdCategory("Low Pressure Area", "LPA", float("-inf"), 16.999),
    ImdCategory("Depression", "D", 17.0, 27.0),
    ImdCategory("Deep Depression", "DD", 28.0, 33.0),
    ImdCategory("Cyclonic Storm", "CS", 34.0, 47.0),
    ImdCategory("Severe Cyclonic Storm", "SCS", 48.0, 63.0),
    ImdCategory("Very Severe Cyclonic Storm", "VSCS", 64.0, 89.0),
    ImdCategory("Extremely Severe Cyclonic Storm", "ESCS", 90.0, 119.0),
    ImdCategory("Super Cyclonic Storm", "SUCS", 120.0, None),
)


def imd_category(wind_kt: Optional[float]) -> Optional[ImdCategory]:
    """Classify a 3-minute sustained wind in knots; None passes through."""
    if wind_kt is None:
        return None
    for cat in IMD_CATEGORIES:
        if cat.contains(wind_kt):
            return cat
    return None


def imd_category_name(wind_kt: Optional[float]) -> str:
    cat = imd_category(wind_kt)
    return "unlabelled" if cat is None else cat.name


def imd_grade(wind_kt: Optional[float]) -> str:
    cat = imd_category(wind_kt)
    return "unlabelled" if cat is None else cat.grade


def severe_or_above(wind_kt: Optional[float]) -> bool:
    """True at Severe Cyclonic Storm (48 kt) and above."""
    cat = imd_category(wind_kt)
    return cat is not None and cat.lo >= 48.0


def extremely_severe_or_above(wind_kt: Optional[float]) -> bool:
    """True at Extremely Severe Cyclonic Storm (90 kt) and above."""
    cat = imd_category(wind_kt)
    return cat is not None and cat.lo >= 90.0
