# -*- coding: utf-8 -*-
"""P1.5D-A Phase 6 + 7 - combined research inventory and training-readiness analysis.

Combines the frozen 60-granule P1.5B/P1.5C archive with the new 112-granule
cohort into one scientific index, then evaluates the *historical* partition
without training anything.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))

C_QA = V3 / "p15c_granule_quality_ledger.json"
C_LABELS = V3 / "p15c_besttrack_labels.json"
A_QA = V3 / "p15d_a_granule_quality_ledger.json"
A_LABELS = V3 / "p15d_a_besttrack_labels.json"
PROV = V3 / "p15d_a_provenance_freeze.json"
SELECTION = V3 / "p15d_storm_selection_ledger.json"

from vayumarg.satellite.imd_categories import (  # noqa: E402
    IMD_CATEGORIES,
    extremely_severe_or_above,
    imd_category_name,
    severe_or_above,
)

WIND_TIERS = [(f"{c.name} [{c.grade}]", c) for c in IMD_CATEGORIES]


def tier(w):
    return imd_category_name(w)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main() -> int:
    c_qa, c_labels = load(C_QA), load(C_LABELS)
    a_qa, a_labels = load(A_QA), load(A_LABELS)
    prov, selection = load(PROV), load(SELECTION)

    c_lab = {r["identifier"]: r for r in c_labels}
    a_lab = {r["identifier"]: r for r in a_labels}

    rows = []
    for source, qa, lab in (("P1.5B", c_qa, c_lab), ("P1.5D-A", a_qa, a_lab)):
        for q in qa:
            l = lab.get(q["identifier"], {})
            imd = l.get("imd", l.get("imd_primary", {}))
            wind = imd.get("wind_kt", imd.get("wind_kt_imd_3min"))
            rows.append({
                "identifier": q["identifier"],
                "storm": q["storm"],
                "source": source,
                "status": q["status"],
                "four_channel_ok": q.get("four_channel_ok"),
                "crop_valid_fraction": q.get("crop_valid_fraction"),
                "label_offset_minutes": q.get("label_offset_minutes", (imd or {}).get("offset_minutes")),
                "label_offset_bin": q.get("label_offset_bin", (imd or {}).get("offset_bin")),
                "wind_kt_imd_3min": wind,
                "wind_tier": tier(wind),
                "daytime": q.get("daytime"),
                "a3_available": q.get("a3_available"),
            })

    storms = sorted({r["storm"] for r in rows})
    by_storm = Counter(r["storm"] for r in rows)
    by_tier = Counter(r["wind_tier"] for r in rows)
    by_status = Counter(r["status"] for r in rows)
    by_offset = Counter(r["label_offset_bin"] for r in rows if r["label_offset_bin"])
    by_source = Counter(r["source"] for r in rows)

    role = {s["storm"]: s["historical_role"] for s in prov["storms"]}
    # basin for the P1.5B storms is not in the P1.5D selection ledger
    basin_fallback = {"OCKHI": "AS", "TITLI": "BOB", "KYARR": "AS"}

    # Storm peak intensity: the P1.5D selection ledger covers only the 8 new
    # storms, so peaks for the 3 P1.5B storms come from the provenance freeze.
    peak_by_storm = {s["storm"]: s.get("peak_wind_kt_imd_3min") for s in prov["storms"]}
    for s, v in selection.items():
        if v.get("peak_wind_kt") is not None:
            peak_by_storm[s] = v["peak_wind_kt"]

    def basin_of(storm, _sel=selection, _fb=basin_fallback):
        return (_sel.get(storm, {}).get("basin") or [_fb.get(storm, "unknown")])[0]

    severe_by_group = {}
    for grp in ("candidate_train", "candidate_val", "candidate_test", "development_only"):
        members = [s for s, r in role.items() if r == grp]
        sub = [r for r in rows if r["storm"] in members]
        winds = [r["wind_kt_imd_3min"] for r in sub if r["wind_kt_imd_3min"] is not None]

        def n_at_least(t, _w=winds):
            return sum(1 for w in _w if w >= t)

        def storms_at_least(t, _sub=sub):
            return sorted({r["storm"] for r in _sub if (r["wind_kt_imd_3min"] or 0) >= t})

        severe_by_group[grp] = {
            "storms": members,
            "storm_peaks_kt": {s: peak_by_storm.get(s) for s in members},
            "observations": len(sub),
            "valid_four_channel": sum(1 for r in sub if r["four_channel_ok"]),
            "partial_channel": sum(1 for r in sub if not r["four_channel_ok"]),
            "wind_min_kt": min(winds) if winds else None,
            "wind_max_kt": max(winds) if winds else None,
            "wind_median_kt": sorted(winds)[len(winds) // 2] if winds else None,
            # official IMD / RSMC categories, thresholds inclusive
            "obs_ge_48kt_severe_cs": n_at_least(48),
            "obs_ge_64kt_very_severe_cs": n_at_least(64),
            "obs_ge_90kt_extremely_severe_cs": n_at_least(90),
            "obs_ge_120kt_super_cs": n_at_least(120),
            "storms_ge_48kt": storms_at_least(48),
            "storms_ge_64kt": storms_at_least(64),
            "storms_ge_90kt": storms_at_least(90),
            "storms_ge_120kt": storms_at_least(120),
            "storms_by_peak_category": dict(Counter(
                imd_category_name(peak_by_storm.get(s)) for s in members
                if peak_by_storm.get(s) is not None
            )),
            "label_offset_bins": dict(Counter(
                r["label_offset_bin"] for r in sub if r.get("label_offset_bin")
            )),
            "daytime": sum(1 for r in sub if r.get("daytime")),
            "nighttime": sum(1 for r in sub if r.get("daytime") is False),
            "basins": dict(Counter(basin_of(r["storm"]) for r in sub)),
        }

    train = severe_by_group["candidate_train"]
    test = severe_by_group["candidate_test"]

    def peaks_of(members):
        return sorted({peak_by_storm[m] for m in members if peak_by_storm.get(m) is not None})

    train_peaks = peaks_of(train["storms"])
    test_peaks = peaks_of(test["storms"])
    all_peaks = sorted({w for w in peak_by_storm.values() if w is not None})

    assessment = {
        "partition_status": prov["partition_status"],
        "train_group": {
            "storms": train["storms"],
            "train_peak_winds_kt": train_peaks,
            "train_max_peak_kt": max(train_peaks) if train_peaks else None,
            "per_image_wind_min_kt": train["wind_min_kt"],
            "per_image_wind_max_kt": train["wind_max_kt"],
            "per_image_wind_median_kt": train["wind_median_kt"],
            "obs_ge_48kt_severe_cs": train["obs_ge_48kt_severe_cs"],
            "obs_ge_64kt_very_severe_cs": train["obs_ge_64kt_very_severe_cs"],
            "obs_ge_90kt_extremely_severe_cs": train["obs_ge_90kt_extremely_severe_cs"],
            "storms_ge_48kt_severe_cs": train["storms_ge_48kt"],
            "storms_ge_64kt_very_severe_cs": train["storms_ge_64kt"],
            "storms_ge_90kt_extremely_severe_cs": train["storms_ge_90kt"],
        },
        "held_out_group": {
            "storms": test["storms"],
            "test_peak_winds_kt": test_peaks,
            "test_max_peak_kt": max(test_peaks) if test_peaks else None,
            "per_image_wind_min_kt": test["wind_min_kt"],
            "per_image_wind_max_kt": test["wind_max_kt"],
            "per_image_wind_median_kt": test["wind_median_kt"],
            "obs_ge_48kt_severe_cs": test["obs_ge_48kt_severe_cs"],
            "obs_ge_64kt_very_severe_cs": test["obs_ge_64kt_very_severe_cs"],
            "obs_ge_90kt_extremely_severe_cs": test["obs_ge_90kt_extremely_severe_cs"],
            "obs_ge_120kt_super_cs": test["obs_ge_120kt_super_cs"],
            "storms_ge_48kt_severe_cs": test["storms_ge_48kt"],
            "storms_ge_64kt_very_severe_cs": test["storms_ge_64kt"],
            "storms_ge_90kt_extremely_severe_cs": test["storms_ge_90kt"],
            "storms_ge_120kt_super_cs": test["storms_ge_120kt"],
        },
        "peak_vs_per_image_reconciliation": (
            f"Held-out storm peaks reach {max(test_peaks):.0f} kt (KYARR) and the held-out "
            f"per-image labels reach {test['wind_max_kt']:.0f} kt, with "
            f"{test['obs_ge_120kt_super_cs']} observations at Super Cyclonic Storm intensity. "
            "The earlier 'held-out reaches only 100 kt' statement was drawn from a peak list "
            "built only from the P1.5D selection ledger, which excludes the three P1.5B storms; "
            "it is superseded by this reconciliation."
        ),
        "intensity_coverage_concern": (
            "The proposed training cohort contains no Extremely Severe Cyclonic Storm (90 kt+) "
            "examples: its per-image labels top out at "
            f"{train['wind_max_kt']} kt and no training storm reaches 90 kt. "
            "It does include Severe (48 kt+) and Very Severe (64 kt+) Cyclonic Storm cases."
        ),
        "interpolation_or_extrapolation": (
            "EXTRAPOLATION in intensity: the held-out group reaches "
            f"{max(test_peaks) if test_peaks else 'n/a'} kt while the training group peaks at "
            f"{max(train_peaks) if train_peaks else 'n/a'} kt."
        ),
        "storm_diversity": {
            "independent_cyclones_total": len(storms),
            "basins": dict(Counter(
                (selection.get(s, {}).get("basin") or [basin_fallback.get(s, "unknown")])[0]
                for s in storms
            )),
            "years": dict(Counter(str(selection[s]["year"]) for s in storms if s in selection)),
        },
        "recommended_additional_high_intensity_training_storms": [
            "KYARR (130 kt, 2019, already acquired - could be re-designated only with owner approval)",
            "TAUKTAE (100 kt, 2021, already acquired - currently held out)",
            "OCKHI (85 kt, 2017, already acquired - currently held out)",
            "TITLI (80 kt, 2018, already acquired - currently held out)",
            "Further NIO severe cyclones (e.g. 2013-2016 and 2025 seasons) would be needed "
            "to give the training group genuine high-intensity coverage.",
        ],
    }

    payload = {
        "partition_status": prov["partition_status"],
        "combined": {
            "total_observations": len(rows),
            "by_source": dict(by_source),
            "independent_cyclones": len(storms),
            "storms": storms,
            "observations_per_storm": dict(by_storm),
            "four_channel_valid": sum(1 for r in rows if r["four_channel_ok"]),
            "a3_yield": sum(1 for r in rows if r["a3_available"]),
            "status_counts": dict(by_status),
            "wind_tier_counts": dict(by_tier),
            "label_offset_bins": dict(by_offset),
            "daytime": sum(1 for r in rows if r["daytime"]),
            "nighttime": sum(1 for r in rows if r["daytime"] is False),
        },
        "severe_intensity_by_historical_group": severe_by_group,
        "training_readiness": assessment,
        "rows": rows,
    }
    (V3 / "p15d_a_combined_inventory.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("combined", "training_readiness")}, indent=2)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
