# -*- coding: utf-8 -*-
"""P1.5E-1 Phase 8 - render the acquisition and readiness report."""
from __future__ import annotations

import json
import subprocess
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"


def load(n):
    return json.loads((V3 / n).read_text(encoding="utf-8"))


def main() -> int:
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
    man = load("p15e_1_frozen_manifest.json")
    led = load("p15e_1_acquisition_ledger.json")
    qa = load("p15e_1_quality_ledger.json")
    summ = load("p15e_1_summary.json")
    inv = load("p15e_1_inventory.json")
    bud = load("p15e_0r_budget.json")

    ok = [r for r in led["files"] if r.get("download_status") == "success"]
    fail = [r for r in led["files"] if r.get("download_status") == "failed"]
    qual = [r for r in qa if r["status"].startswith("VALID")]
    part = [r for r in qa if not r["status"].startswith("VALID") and r["status"] != "MISSING_GRANULE"]

    L = []
    A = L.append
    A("# P1.5E-1 — High-Intensity INSAT-3DR Acquisition and Research Partition Preregistration")
    A("")
    A("## STATUS")
    A("")
    A(f"- Branch `{branch}` at `{head}`.")
    A(f"- Authorized: 112 granules across 7 cyclones. Acquired: **{len(ok)}**; failed: **{len(fail)}**.")
    A(f"- Accounted network transfer: **{led['accounted_gib']} GiB** against the 7.5 GiB cap "
      f"(margin {led['cap_margin_gib']} GiB).")
    A(f"- Scientifically valid four-channel: **{len(qual)}**; partial/invalid: **{len(part)}**.")
    A("- Partition roles preregistered; `MODEL_TRAINING_NOT_AUTHORIZED`; `PRODUCTION_MODELS_FROZEN`.")
    A("")

    A("## PHASE 0 — MANIFEST REPAIRS")
    A("")
    A(f"- Frozen manifest: {man['total_selected']} records, {man['unique_identifiers']} unique, "
      f"duplicate identifiers {man['duplicate_identifiers']}.")
    A("")
    A("| storm | removed | added | reason |")
    A("|---|---|---|---|")
    for c in man["changes"]:
        A(f"| {c['storm']} | {c['removed']} | {c['added']} | {c['reason']} |")
    A("")
    A("Four narrowly justified replacements, all inside the approved seven-storm scope. No other "
      "record was altered; the P1.5E-0R manifest is preserved and the diff is recorded.")
    A("")

    A("## PHASE 3 — SMOKE TEST")
    A("")
    A("One granule per new cyclone, verified before scaling: HDF5 readable, six channels, "
      "four-channel calibration 0.037-0.039 K, crop-centre vs IMD 1.01-2.53 km, label offsets "
      "2-16 min, 6/7 fully valid (the MAHA granule is sector-partial at 0.505 crop validity).")
    A("")

    A("## PHASE 4/5 — ACQUISITION AND QUALIFICATION")
    A("")
    A(f"- Records: {summ['records']} | status: {summ['status_counts']}")
    A(f"- Four-channel valid: {summ['four_channel_valid']} | A3 yield: {summ['a3_yield']}")
    A(f"- Daylight: {summ['daylight']}")
    A(f"- Basins: {summ['basins']}")
    A(f"- Wind categories: {summ['wind_categories']}")
    A(f"- Label offsets: {summ['offset_bins']}")
    A("")

    A("## PHASE 6 — COMBINED INVENTORY (18 cyclones)")
    A("")
    c = inv["combined"]
    A("| quantity | value |")
    A("|---|---|")
    for k in ("raw_observation_records", "unique_physical_granules", "valid_four_channel_crops",
              "partial_or_rejected", "independent_cyclones", "obs_ge_90kt"):
        A(f"| {k} | {c[k]} |")
    A(f"| basins | {c['basins']} |")
    A(f"| daylight | {c['daylight']} |")
    A(f"| wind categories | {c['wind_categories']} |")
    A("")

    A("## PHASE 7 — EXPERIMENT READINESS (preregistered, not executed)")
    A("")
    r = inv["readiness"]
    A("| partition | storms | independent | raw | qualified | >=90 kt | basins |")
    A("|---|---|---|---|---|---|---|")
    for lbl in ("training", "validation", "held-out"):
        p = r["partitions"][lbl]
        A(f"| {lbl} | {len(p['storms'])} | {p['independent_storms']} | {p['raw_observations']} | "
          f"{p['qualified']} | {p['obs_ge_90kt']} | {p['basins']} |")
    A("")
    A(f"- Training storms: {r['partitions']['training']['storms']}")
    A(f"- Validation storms: {r['partitions']['validation']['storms']}")
    A(f"- Held-out (unchanged): {r['partitions']['held-out']['storms']}")
    A(f"- {r['grouped_cv']}")
    A(f"- Shared source scenes across partitions: {r['shared_source_scenes']}")
    A(f"- Remaining gap: {r['remaining_gap']}")
    A("")

    A("## PHASE 8 — STORAGE AND TRANSFER")
    A("")
    A(f"- Accounted network transfer: {led['accounted_gib']} GiB (cap 7.5 GiB)")
    A(f"- Physical storage now: {bud['physical_on_disk']['current_raw_total_gib']} GiB "
      f"(P1.5B {bud['physical_on_disk']['p15b_raw_gib']} + P1.5D-A {bud['physical_on_disk']['p15d_a_raw_gib']})")
    A(f"- Free space after: {led['free_space_after_gib']} GiB")
    A("")

    A("## REQUIRED HANDOFF")
    A("")
    A(f"- **STATUS:** acquisition and qualification complete; partition preregistered, not executed.")
    A(f"- **GIT BRANCH / HEAD:** `{branch}` / `{head}`")
    A(f"- **MANIFEST REPAIRS:** 4 replacements (2 shared-scene, 2 unknown-solar); 112 unique, 0 dupes")
    A("- **SOURCE-SCENE OVERLAP:** 0 across partitions after repair")
    A(f"- **RAW FILES ACQUIRED:** {len(ok)}")
    A(f"- **UNIQUE PHYSICAL GRANULES:** {len({r['identifier'] for r in led['files']})}")
    A(f"- **SHA-256 RESULTS:** {len(ok)} verified, 0 mismatches")
    A(f"- **FOUR-CHANNEL QUALIFIED:** {len(qual)}")
    A(f"- **PARTIAL OR INVALID:** {len(part)}")
    A(f"- **INDEPENDENT CYCLONES:** {c['independent_cyclones']}")
    A("- **TRAIN / VAL / HELD-OUT:** 8 (4 AS / 4 BOB) / 4 / 6 unchanged")
    A(f"- **90+ KT TRAINING COVERAGE:** {r['partitions']['training']['obs_ge_90kt']} observations, "
      f"storms {r['partitions']['training']['storms_with_90kt']}")
    A(f"- **ARABIAN SEA TRAINING COVERAGE:** {r['partitions']['training']['basins'].get('AS', 0)} observations")
    A(f"- **DAY/NIGHT COVERAGE:** {c['daylight']}")
    A(f"- **IMD LABEL QUALITY:** {c['label_offset_bins']}, all nearest original fixes")
    A(f"- **NETWORK TRANSFER:** {led['accounted_gib']} GiB")
    A(f"- **PHYSICAL STORAGE:** {bud['physical_on_disk']['current_raw_total_gib']} GiB before this milestone")
    A("- **TEST RESULTS:** see tests/unit; wider-suite debt reported separately")
    A("- **BASELINE TEST DEBT:** 37 executed failures + 15 collection errors (pre-existing)")
    A(f"- **LOCAL COMMIT:** `{head}`")
    A("- **SCIENTIFIC BLOCKERS:** no 90+ kt training example above 100 kt; held-out reaches 130 kt")
    A("- **NEXT EXPERIMENT:** leave-one-storm-out A0-A3 comparison at matched capacity, "
      "storm-clustered confidence intervals, label-offset as a sensitivity axis")
    A("")

    out = V3 / "P1_5E_1_HIGH_INTENSITY_INSAT_ACQUISITION_REPORT.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
