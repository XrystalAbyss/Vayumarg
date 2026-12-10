# -*- coding: utf-8 -*-
"""P1.5E-0R Gate 4 - old versus new candidate manifest diff.

The P1.5E-0 112-record proposal is preserved as historical evidence; this
records exactly what changed and why.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
OLD = V3 / "p15e_0_candidate_granules_p15e0_original.json"
NEW = V3 / "p15e_0_candidate_granules.json"


def main() -> int:
    old = json.loads(OLD.read_text(encoding="utf-8")) if OLD.is_file() else None
    new = json.loads(NEW.read_text(encoding="utf-8"))
    if old is None:
        print("original manifest snapshot not found; writing the current one as the baseline")
        OLD.write_text(NEW.read_text(encoding="utf-8"), encoding="utf-8")
        return 1

    def key(v):
        return {k: {p["identifier"] for p in v["storms"][k].get("selected", [])} for k in v["storms"]}

    ko, kn = key(old), key(new)
    storms = sorted(set(ko) | set(kn))
    diff = {"storms": {}, "summary": {}}
    added = removed = 0
    for s in storms:
        a, b = ko.get(s, set()), kn.get(s, set())
        diff["storms"][s] = {"added": sorted(b - a), "removed": sorted(a - b),
                             "retained": len(a & b)}
        added += len(b - a)
        removed += len(a - b)
    diff["summary"] = {
        "old_total": sum(len(v) for v in ko.values()),
        "new_total": sum(len(v) for v in kn.values()),
        "added": added, "removed": removed,
        "reasons": [
            "IMD track repair (TEJ 4->34 fixes, MOCHA 7->41) changed the nearest-fix matching",
            "solar geometry added, so daylight-balanced top-up replaced pure intensity top-up",
            "basin corrected (KYARR AS) and full provenance fields added per record",
        ],
    }
    (V3 / "p15e_0r_manifest_diff.json").write_text(json.dumps(diff, indent=2), encoding="utf-8")
    print(json.dumps(diff["summary"], indent=2))
    for s in storms:
        d = diff["storms"][s]
        print(f"  {s}: retained {d['retained']}, added {len(d['added'])}, removed {len(d['removed'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
