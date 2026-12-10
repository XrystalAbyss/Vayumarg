# -*- coding: utf-8 -*-
"""Regression tests for date-range generation used by the batch driver.

Covers ordinary dates, month boundaries, year boundaries, leap days,
UTC acquisition timestamps, and ensures the generated interval is
non-empty (API rejection of empty intervals).
"""

import pytest

from vayumarg.ingestion.mosdac_date_utils import generate_date_range


@pytest.mark.parametrize(
    "utc_str, expected_start, expected_end",
    [
        # Ordinary dates
        ("2017-11-29T00:14:00Z", "2017-11-29", "2017-11-30"),
        ("2017-11-30T23:45:00Z", "2017-11-30", "2017-12-01"),
        # Month boundaries
        ("2017-11-30T23:45:00Z", "2017-11-30", "2017-12-01"),
        # Year boundaries
        ("2017-12-31T23:59:00Z", "2017-12-31", "2018-01-01"),
        # Leap day
        ("2020-02-29T12:00:00Z", "2020-02-29", "2020-03-01"),
        # UTC acquisition timestamp
        ("2019-10-28T22:19:00Z", "2019-10-28", "2019-10-29"),
    ],
)
def test_generate_date_range(utc_str, expected_start, expected_end):
    """The function must return the correct whole‑day boundaries."""
    start, end = generate_date_range(utc_str)
    assert start == expected_start
    assert end == expected_end

    # The interval must be non‑empty so that the official API accepts it.
    assert start < end


def test_generate_date_range_any_input_nonempty():
    """Every valid ISO‑8601 UTC timestamp yields a non‑empty interval."""
    test_inputs = [
        "2000-01-01T00:00:00Z",
        "2020-02-29T08:30:00Z",
        "2017-11-29T16:15:00Z",
        "2021-03-15T23:59:59Z",
        "2004-12-31T00:00:01Z",
    ]
    for utc in test_inputs:
        start, end = generate_date_range(utc)
        # The interval must be non‑empty so that the official API accepts it.
        assert start < end
