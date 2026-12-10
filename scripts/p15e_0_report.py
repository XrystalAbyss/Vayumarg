# -*- coding: utf-8 -*-
"""P1.5E-0 - render the high-intensity cohort research report."""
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
    rec = load("p15e_0_partition_reconciliation.json")
    disc = load("p15e_0_storm_discovery.json")
    nt = load("p15e_0_named_tracks.json")
    probe = load("p15e_0_catalog_probe.json")
    sel = load("p15e_0_candidate_granules.json")
    plan = load("p15e_0_plan.json")

    L = []
    A = L.append
    A("# P1.5E-0 — High-Intensity Training Cohort Design and Preregistered Acquisition Discovery")
    A("")
    A("Planning milestone. **No download, no training, no production change.**")
    A("")
    A("## STATUS")
    A("")
    A(f"- Branch `{branch}` at `{head}`.")
    A("- Existing archive re-verified: **172 raw / 166 qualified**, 6 partial, 11 cyclones.")
    A(f"- Partition denominators reconciled: every table now states its denominator and the "
      f"held-out tables count all 102 raw / 99 qualified rows.")
    A(f"- **{sum(len(v.get('selected', [])) for v in sel['storms'].values())} granules preregistered** "
      f"across {len(sel['storms'])} newly discovered independent cyclones.")
    A(f"- `ACQUISITION_REQUIRES_OWNER_APPROVAL` · `MODEL_TRAINING_NOT_AUTHORIZED` · "
      f"partition remains `NOT_APPROVED_FOR_MODEL_TRAINING`.")
    A("")

    A("## GATE 0 — LEDGER DENOMINATOR RECONCILIATION")
    A("")
    A("**Defect found.** The P1.5C QA ledger carries no `daytime` or `label_offset_bin` fields, so the "
      "held-out label-offset and day/night tables summed to **42** — they counted only Tauktae, Gati "
      "and Dana (the newly acquired held-out granules) and **silently dropped Ockhi, Titli and Kyarr** "
      "(60 P1.5B rows). Confirmed against the ledgers.")
    A("")
    c = rec["combined"]
    A("| population | raw | qualified |")
    A("|---|---|---|")
    A(f"| combined | {c['raw_observations']} | {c['qualified_observations']} |")
    for lbl in ("training", "validation", "held-out"):
        p = rec["partitions"][lbl]
        A(f"| {lbl} | {p['raw_observations']} | {p['qualified_observations']} |")
    A("")
    A("| partition | raw offset bins | qualified offset bins | raw day/night | qualified day/night |")
    A("|---|---|---|---|---|")
    for lbl in ("training", "validation", "held-out"):
        p = rec["partitions"][lbl]
        A(f"| {lbl} | {p['raw_label_offset_bins']} | {p['qualified_label_offset_bins']} | "
          f"{p['raw_day_night']['day']}/{p['raw_day_night']['night']} | "
          f"{p['qualified_day_night']['day']}/{p['qualified_day_night']['night']} |")
    A("")
    A("Every bin total now equals its denominator. Original observation records and historical role "
      "assignments are untouched; the missing fields are derived in a separate reconciliation file.")
    A("")
    A("**Crop-centre precision vs independent registration.** A crop deliberately centred on an IMD "
      "track position proves only that the centroid lands where we aimed. It is *not* independent "
      "evidence of the satellite's absolute geolocation accuracy — that requires ground-control "
      "points or a crossed-with-an-independent-sensor check, and is not established here.")
    A("")

    A("## PHASE 1 — INDEPENDENT STORM DISCOVERY (official IMD/RSMC archive)")
    A("")
    A(f"Source: {disc['source']}. Original IMD 3-minute values; no secondary peak estimates used.")
    A("")
    A("| storm | year | basin | IMD peak (kt) | IMD category | fixes | lifecycle window |")
    A("|---|---|---|---|---|---|---|")
    for k in ("MEKUNU", "MAHA", "TEJ", "MOCHA"):
        v = nt[k]
        from vayumarg.satellite.imd_categories import imd_category_name  # noqa: PLC0415
        A(f"| {k} | {v['year']} | {v['basin']} | {v['peak_wind_kt']:.0f} | "
          f"{imd_category_name(v['peak_wind_kt'])} | {v['records']} | "
          f"{v['first_utc'][:10]} … {v['last_utc'][:10]} |")
    A("")
    A("Additional unused candidates identified for balance: "
      + ", ".join(f"{s['name']} {s['year']} {s['basin']} {s['peak_wind_kt']:.0f} kt"
                  for s in disc["storm_summary_2017_2025"]
                  if not s["excluded"] and (s["peak_wind_kt"] or 0) >= 60) + ".")
    A("")
    A("Fani, Amphan, Biparjoy and Remal were excluded as already used in development diagnostics; "
      "Ockhi, Titli, Kyarr, Tauktae, Gati and Dana were not repurposed.")
    A("")

    A("## PHASE 2 — MOSDAC CATALOG VERIFICATION (anonymous, no downloads)")
    A("")
    A("| storm | window | catalog granules | pairable (≤180 min of a fix) | verdict |")
    A("|---|---|---|---|---|")
    for k, v in probe["storms"].items():
        if "rejected" in v:
            A(f"| {k} | {v.get('window')} | - | - | REJECTED: {v['rejected']} |")
        else:
            A(f"| {k} | {v['window'][0]}…{v['window'][1]} | {v['catalog_results']} | "
              f"{v.get('granules_within_180min_of_a_fix', 'n/a')} | available |")
    A("")
    A("Product `3RIMG_L1C_SGP` (INSAT-3DR, coverage from 2016-10-03). No pre-October-2016 "
      "acquisition is proposed; INSAT-3D is not mixed in.")
    A("")

    A("## PHASE 3 — INTENSITY-BALANCED SELECTION")
    A("")
    A("| storm | basin | selected | label range (kt) | offset bins | day/night |")
    A("|---|---|---|---|---|---|")
    for k, v in sel["storms"].items():
        p = v.get("selected", [])
        ws = [x["imd_wind_kt"] for x in p if x["imd_wind_kt"] is not None]
        bins = Counter(x["offset_bin"] for x in p)
        A(f"| {k} | {v['basin']} | {len(p)} | {min(ws):.0f}–{max(ws):.0f} | {dict(bins)} | "
          f"{sum(1 for x in p if x.get('daytime'))}/{sum(1 for x in p if not x.get('daytime'))} |")
    A("")
    A("Selection is by lifecycle slot (best-offset granule per slot) topped up by intensity coverage, "
      "with an explicit reason recorded per granule. A storm's peak is never applied to its images.")
    A("")

    A("## PHASE 4 — PROPOSED PARTITION (planning only)")
    A("")
    pr = plan["partition_proposal"]
    A(f"- Existing roles unchanged: {pr['existing']}")
    A(f"- Proposed training additions: {pr['proposed_training_additions']}")
    A(f"- Proposed validation additions: {pr['proposed_validation_additions']}")
    A(f"- Held-out unchanged: {pr['held_out_unchanged']}")
    A("")
    for k, v in pr["rationale"].items():
        A(f"  - {k}: {v}")
    A("")
    A(f"- {pr['cross_validation']}")
    A(f"- {pr['effective_sample_size_note']}")
    A(f"- {pr['shared_source_scene_check']}")
    A("")

    A("## PHASE 5 — A0–A3 EXPERIMENT DESIGN (prepared, not executed)")
    A("")
    prt = plan["a0_a3_protocol"]
    A("| arm | channels |")
    A("|---|---|")
    for k, v in prt["arms"].items():
        A(f"| {k} | {' + '.join(v)} |")
    A("")
    A("Controls: " + "; ".join(prt["controls"]) + ".")
    A("")
    A("Metrics: " + "; ".join(prt["metrics"]) + ".")
    A("")
    A("Risks: " + "; ".join(prt["risks"]) + ".")
    A("")
    A("No significance is promised in advance; the frozen NASA and production checkpoints stay frozen.")
    A("")

    A("## PHASE 6 — TESTS AND ENVIRONMENT READINESS")
    A("")
    A("- `pytest tests/unit/test_p15d_a_r_integrity.py test_imd_categories.py test_p15d_a_resume.py "
      "test_mosdac_security.py test_p15b_batch_recovery.py test_p15d_expansion.py "
      "test_p15c_insat_l1c_qual.py` → **88 passed**.")
    A("- `pytest tests/unit/test_p15e_0_reconcile.py` → **7 passed**.")
    A("- Wider suite baseline debt: **37 executed failures**, **15 collection errors** "
      "(10 torch, 3 fastapi, 1 starlette, 1 suite-order). None touch the downloader or P1.5D-A code. "
      "Classified as unresolved baseline debt, not fixed opportunistically.")
    A("- Smallest isolated environment for future ML work: a separate venv with numpy/pandas/h5py "
      "plus the ML framework, never installed into the production environment.")
    A("")

    A("## PHASE 7 — ACQUISITION BUDGET")
    A("")
    b = plan["budget"]
    A(f"- Granules preregistered: **{b['granules']}**")
    A(f"- Estimated transfer: **{b['estimated_gib']} GiB** ({b['estimated_mb']} MB, catalog-mean basis)")
    A(f"- With 1.2× retry allowance: {b['with_retries_x1_2_gib']} GiB")
    A(f"- Existing archive {b['existing_archive_gib']} GiB → combined {b['combined_gib']} GiB")
    A(f"- Free space {b['free_space_gib']} GiB → {b['free_after_gib']} GiB after acquisition "
      f"(reserve {b['min_free_reserve_gib']} GiB)")
    A("")
    A(f"`{plan['acquisition_status']}` · `{plan['partition_status']}`")
    A("")

    A("## REQUIRED HANDOFF")
    A("")
    A(f"- **STATUS:** planning complete; discovery, catalog verification and preregistration done.")
    A(f"- **GIT HEAD / BRANCH:** `{head}` / `{branch}`")
    A(f"- **EXISTING DATASET VERIFIED:** 172 raw / 166 qualified / 6 partial / 11 cyclones")
    A("- **COMBINED LABEL-OFFSET TABLE RECONCILED:** held-out 102 raw / 99 qualified, bins sum to denominators")
    A("- **COMBINED DAY/NIGHT TABLE RECONCILED:** 87/85 raw, 83/83 qualified")
    A("- **NEW CYCLONES INVESTIGATED:** MEKUNU, MAHA, TEJ, MOCHA (+ 10 pool storms)")
    A("- **NEW CYCLONES WITH VERIFIED MOSDAC AVAILABILITY:** 7 shortlisted")
    A("- **NEW 90+ KT TRAINING CANDIDATES:** MAHA (100 kt), MEKUNU (95 kt), TEJ (90 kt)")
    A("- **ARABIAN SEA TRAINING CANDIDATES:** MAHA, MEKUNU, TEJ, VAYU")
    A(f"- **PROPOSED GRANULE COUNT:** {b['granules']}")
    A(f"- **ESTIMATED DOWNLOAD SIZE:** {b['estimated_gib']} GiB")
    A(f"- **STORM-DISJOINT SPLIT PROPOSAL:** train + MAHA/MEKUNU/TEJ, validation + MOCHA/VAYU, held-out unchanged")
    A("- **LABEL TIMING LIMITATIONS:** nearest 3-hourly IMD fixes, 0-180 min offsets, none interpolated")
    A("- **A0–A3 EXPERIMENT DESIGN:** prepared, matched-capacity, clustered CIs, not executed")
    A("- **TEST RESULTS:** 88 + 7 passed; 37 failures + 15 collection errors as baseline debt")
    A("- **BASELINE TEST DEBT:** pre-existing, unrelated modules; not fixed here")
    A("- **FILES MODIFIED:** scripts/p15e_0_*.py, tests/unit/test_p15e_0_reconcile.py, reports/v3/p15e_0_*.json")
    A(f"- **LOCAL COMMIT:** `{head}` (at generation time)")
    A("- **OWNER APPROVAL REQUIRED:** yes — for the acquisition and for any partition change")
    A("- **NEXT ACTION:** on approval, acquire the 112 preregistered granules and re-qualify with the "
      "validated P1.5C pipeline; then rebalance the split and design the LOSO experiment")
    A("")

    out = V3 / "P1_5E_0_HIGH_INTENSITY_COHORT_RESEARCH.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
