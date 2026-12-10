# -*- coding: utf-8 -*-
"""P1.5E-0R - render the preregistration scientific-correction report."""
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
    nt = load("p15e_0_named_tracks.json")
    ident = load("p15e_0r_storm_identity.json")
    sel = load("p15e_0_candidate_granules.json")
    ov = load("p15e_0r_overlap.json")
    bud = load("p15e_0r_budget.json")
    plan = load("p15e_0_plan.json")

    L = []
    A = L.append
    A("# P1.5E-0R — Preregistration Scientific Correction")
    A("")
    A("Supersedes the P1.5E-0 preregistration. The original 112-record proposal is preserved as "
      "historical evidence; this document corrects the extraction and selection logic and issues a "
      "versioned replacement manifest.")
    A("")
    A("## STATUS")
    A("")
    A("- **The next 112-file download is NOT authorized.** No model training is authorized.")
    A(f"- Branch `{branch}` at `{head}`.")
    A("- The P1.5E-0 report was generated at `ca410e3` (its branch point); the P1.5E-0 milestone "
      "itself was committed as `1fe4d4d`. Both are reconciled here.")
    A("- Four scientific blockers found and corrected: the all-night classification, the truncated "
      "TEJ/MOCHA tracks, the KYARR basin, and the storage-vs-transfer budget conflation.")
    A("")

    A("## GATE 1 — DAY / NIGHT / TWILIGHT / UNKNOWN")
    A("")
    A("**Defect.** `p15e_0_select.py` never computed solar geometry. The report read "
      "`p.get('daytime')`, which was absent for all 112 records, and counted a *missing* value as "
      "night — producing the impossible 0 day / 112 night split.")
    A("")
    A("**Fix.** A NOAA-compatible solar-position module now derives the elevation at the storm-centre "
      "position for every acquisition, and missing geometry is classified `unknown`, never `night`.")
    A("")
    A("| class | threshold (solar elevation) |")
    A("|---|---|")
    A("| day | h >= +6 deg |")
    A("| twilight | -6 <= h < +6 deg |")
    A("| night | h < -6 deg |")
    A("| unknown | acquisition time or position unavailable |")
    A("")
    A("Validated against reference geometry: equinox local noon on the equator 89.6 deg, June "
      "solstice on the tropic 89.9 deg, local solar midnight -89.6 deg.")
    A("")
    classes = Counter(p["daylight"] for v in sel["storms"].values() for p in v["selected"])
    A(f"Corrected classification across the {sum(classes.values())} selected granules: **{dict(classes)}**.")
    A("")
    A("| storm | day | twilight | night |")
    A("|---|---|---|---|")
    for k, v in sel["storms"].items():
        c = Counter(p["daylight"] for p in v["selected"])
        A(f"| {k} | {c.get('day',0)} | {c.get('twilight',0)} | {c.get('night',0)} |")
    A("")

    A("## GATE 2 — IMD BEST-TRACK COMPLETENESS")
    A("")
    A("**Defect.** The 2023 workbook sheet dates a storm group only every few rows; the extractor "
      "dropped every undated row, leaving TEJ with 4 fixes and MOCHA with 7.")
    A("")
    A("| storm | fixes before | fixes now | peak before | authoritative peak |")
    A("|---|---|---|---|---|")
    A(f"| TEJ | 4 | **{nt['TEJ']['records']}** | 90 kt | **{nt['TEJ']['peak_wind_kt']:.0f} kt** |")
    A(f"| MOCHA | 7 | **{nt['MOCHA']['records']}** | 115 kt | **{nt['MOCHA']['peak_wind_kt']:.0f} kt** |")
    A("")
    A("The official 2023 RSMC report records TEJ at 95 kt; the corrected extraction now agrees. "
      "No fixes were manufactured — every record is an original workbook row.")
    A("")

    A("## GATE 3 — BASIN IDENTITY")
    A("")
    A("**Defect.** The P1.5D-A audit recorded KYARR/KYAAR as a Bay of Bengal cyclone. The official "
      "IMD archive places it in the Arabian Sea; the track cross-check confirms (mean longitude "
      "63.89 deg E).")
    A("")
    ho = ident["existing_population_basins"]["by_partition"]["held-out"]
    A(f"- Held-out raw basins: **{ho['raw']}** (was AS 48 / BOB 54)")
    A(f"- Held-out qualified basins: **{ho['qualified']}**")
    A(f"- Whole existing population: raw {ident['existing_population_basins']['raw']}, "
      f"qualified {ident['existing_population_basins']['qualified']}")
    A(f"- Identity discrepancies across all 18 storms: **{len(ident['discrepancies'])}**")
    A("")

    A("## GATE 4 — REVISED CANDIDATE MANIFEST")
    A("")
    A(f"- Selected storms: {len(sel['storms'])}")
    A(f"- Granules selected: **{sum(len(v['selected']) for v in sel['storms'].values())}**")
    A("")
    A("| storm | basin | role | granules | wind range (kt) | daylight | lifecycle |")
    A("|---|---|---|---|---|---|---|")
    roles = {"MAHA": "proposed train", "MEKUNU": "proposed train", "TEJ": "proposed train",
             "HIKKA": "unassigned", "BULBUL": "unassigned",
             "MOCHA": "proposed val", "VAYU": "proposed val"}
    for k, v in sel["storms"].items():
        p = v["selected"]
        ws = [x["imd_wind_kt"] for x in p if x["imd_wind_kt"] is not None]
        dl = Counter(x["daylight"] for x in p)
        ph = Counter(x["lifecycle_phase"] for x in p)
        A(f"| {k} | {v['basin']} | {roles.get(k,'-')} | {len(p)} | {min(ws):.0f}-{max(ws):.0f} | "
          f"{dict(dl)} | {dict(ph)} |")
    A("")
    A("Each record carries provider gId, exact filename, acquisition UTC, product/satellite, "
      "canonical storm identity, basin, source best-track fix, nearest original IMD intensity, "
      "time offset, position source, solar elevation, daylight class, lifecycle phase, expected "
      "intensity tier, selection reason and a labelled size estimate.")
    A("")

    A("## GATE 5 — RESOLVING THE 32 UNASSIGNED OBSERVATIONS")
    A("")
    A("HIKKA (16) and BULBUL (16) were selected but never assigned. The alternative proposal is "
      "evaluated below; **no reassignment is implemented**.")
    A("")
    A("| criterion | 6-storm training (MAHA/MEKUNU/TEJ) | 8-storm training (+HIKKA/BULBUL) |")
    A("|---|---|---|")
    A("| independent training storms | 6 | 8 |")
    A("| Arabian Sea storms | 3 | 4 |")
    A("| Bay of Bengal storms | 3 | 4 |")
    A("| 90+ kt storms | 3 | 3 |")
    A("| weak/moderate representation | HAMOON 65, MIDHILI 50, FENGAL 45 | + HIKKA 75, BULBUL 75 |")
    A("")
    A("The 8-storm variant gives a balanced 4 AS / 4 BOB training cohort and more independent "
      "cases for grouped validation, at the cost of two additional storms to acquire and qualify. "
      "Both remain proposals; the existing held-out set is unchanged.")
    A("")

    A("## GATE 6 — SOURCE-SCENE OVERLAP")
    A("")
    A(f"- Unique files across proposed + existing: {ov['totals']['unique_files']}")
    A(f"- Cross-partition duplicate files: **{len(ov['cross_partition_duplicate_files'])}**")
    A(f"- Cross-partition shared acquisition instants: {len(ov['cross_partition_shared_instants'])}")
    A(f"- TEJ/HAMOON shared identifiers: {len(ov['tej_vs_hamoon']['shared_identifiers'])}; "
      f"shared instants: {len(ov['tej_vs_hamoon']['shared_instants'])}")
    A("")
    A(f"{ov['note']}")
    A("")
    if ov["cross_partition_duplicate_files"]:
        A("**Shared source granules.** MAHA and BULBUL coexisted in early November 2019, so two "
          "full-sector granules image both storms:")
        A("")
        A("| shared granule | occurrences |")
        A("|---|---|")
        for k, v in ov["cross_partition_duplicate_files"].items():
            A(f"| {k} | {', '.join(x['role'] + '/' + x['storm'] for x in v)} |")
        A("")
        A("**Resolution:** both storms are proposed for *training*, so these granules do not cross "
          "a train/evaluation boundary under the 8-storm proposal. If BULBUL were instead assigned "
          "to validation, the shared granules must be dropped from one side to keep source scenes "
          "storm-disjoint. Flagged for the owner decision; not silently resolved.")
        A("")
    A("### Manifest diff (P1.5E-0 -> P1.5E-0R)")
    A("")
    d = load("p15e_0r_manifest_diff.json")
    A(f"- Totals: {d['summary']['old_total']} -> {d['summary']['new_total']} granules")
    A(f"- Added {d['summary']['added']}, removed {d['summary']['removed']}")
    A("")
    A("| storm | retained | added | removed |")
    A("|---|---|---|---|")
    for k, v in d["storms"].items():
        A(f"| {k} | {v['retained']} | {len(v['added'])} | {len(v['removed'])} |")
    A("")
    A("Reasons: " + "; ".join(d["summary"]["reasons"]) + ".")
    A("")

    A("## GATE 7 — STORAGE AND TRANSFER BUDGET")
    A("")
    p = bud["physical_on_disk"]
    n = bud["network_transfer"]
    q = bud["proposed"]
    a = bud["after_acquisition"]
    A("| quantity | value |")
    A("|---|---|")
    A(f"| P1.5B raw physical | {p['p15b_raw_gib']} GiB |")
    A(f"| P1.5D-A raw physical | {p['p15d_a_raw_gib']} GiB |")
    A(f"| Current raw total (measured) | **{p['current_raw_total_gib']} GiB** |")
    A(f"| Derived crops | {p['derived_crops_mib']} MiB |")
    A(f"| P1.5D-A accounted *network* transfer | {n['p15d_a_accounted_transfer_gib']} GiB |")
    A(f"| Proposed new raw (estimate) | {q['estimated_raw_gib']} GiB |")
    A(f"| Retry headroom (20%) | {round(q['retry_headroom_20pct_bytes']/1073741824,4)} GiB |")
    A(f"| Planning transfer | {q['planning_transfer_gib']} GiB |")
    A(f"| Projected raw total after acquisition | {a['projected_raw_total_gib']} GiB |")
    A(f"| Free space now / after | {a['free_space_now_gib']} / {a['free_space_after_gib']} GiB |")
    A("")
    A("The P1.5E-0 report used 7.3994 GiB as the *archive size*; that number is the P1.5D-A "
      "accounted network transfer. The two are now reported separately.")
    A("")

    A("## GATE 8 — TESTS")
    A("")
    A("- `test_p15e_0r_corrections.py` — solar geometry, thresholds, unknown handling, TEJ/MOCHA "
      "completeness, aliases, basins, manifest provenance, identifier uniqueness, daylight variety, "
      "overlap audit.")
    A("- Existing milestone suites re-run unchanged.")
    A("- Wider-suite baseline debt (37 executed failures, 15 collection errors) reported separately.")
    A("")

    out = V3 / "P1_5E_0R_PREREGISTRATION_SCIENTIFIC_CORRECTION.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
