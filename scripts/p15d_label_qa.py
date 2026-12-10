# -*- coding: utf-8 -*-
"""P1.5D Phase 1 - explicit label timing-quality QA for the frozen P1.5C labels."""
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.insat_l1c import classify_label, label_timing_bin  # noqa: E402

OUT = REPO / "reports/v3"
labels = json.loads((OUT / "p15c_besttrack_labels.json").read_text(encoding="utf-8"))

enriched = []
for r in labels:
    imd = r["imd"]
    dt_min = imd["dt_seconds"] / 60.0
    cls = classify_label(imd["dt_seconds"], imd["method"], imd["wind_kt"])
    enriched.append(
        {
            "identifier": r["identifier"],
            "gId": r["gId"],
            "storm": r["storm"],
            "satellite_acquisition_utc": r["satellite_acquisition_utc"],
            "imd_valid_utc": imd["valid_utc"],
            "offset_minutes": round(dt_min, 2),
            "offset_bin": label_timing_bin(imd["dt_seconds"]),
            "label_class": cls,
            "method": imd["method"],
            "wind_kt_imd_3min": imd["wind_kt"],
            "directly_observed_record": imd["directly_observed"],
        }
    )

bins = Counter(r["offset_bin"] for r in enriched)
classes = Counter(r["label_class"] for r in enriched)
per_storm = {}
for r in enriched:
    per_storm.setdefault(r["storm"], Counter())[r["offset_bin"]] += 1

summary = {
    "records": len(enriched),
    "offset_minutes": {
        "min": min(r["offset_minutes"] for r in enriched),
        "median": sorted(r["offset_minutes"] for r in enriched)[len(enriched) // 2],
        "max": max(r["offset_minutes"] for r in enriched),
        "mean": round(sum(r["offset_minutes"] for r in enriched) / len(enriched), 2),
    },
    "exact_time_matches": sum(1 for r in enriched if r["label_class"] == "EXACT_TIME"),
    "offset_bin_counts": dict(bins),
    "label_class_counts": dict(classes),
    "per_storm_bin_counts": {k: dict(v) for k, v in per_storm.items()},
    "interpretation": (
        "No label is an exact-time observation: every P1.5C label is a nearby "
        "original IMD synoptic fix, not an interpolated value and not an exact "
        "match. The 3-hourly IMD cadence bounds the achievable offset to 1.5 h; "
        "rapid intensification between fixes is therefore not captured."
    ),
}

(OUT / "p15d_label_timing_qa.json").write_text(
    json.dumps({"summary": summary, "records": enriched}, indent=2), encoding="utf-8"
)
print(json.dumps(summary, indent=2))
