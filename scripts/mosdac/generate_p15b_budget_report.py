"""Generate the P1.5B pilot acquisition and storage budget report from the manifest."""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
MANIFEST = BASE / "data/manifests/p15b_download_manifest.json"
DEDUP = BASE / "reports/v3/p15b_evidence/pilot_dedup_analysis.json"
OUT = BASE / "reports/v3/P1_5B_PILOT_STORAGE_BUDGET.md"


def main() -> int:
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    d = json.loads(DEDUP.read_text(encoding="utf-8"))
    fb = m["first_validation_batch"]
    fp = m["full_three_storm_pilot"]
    sb = m["storage_budget"]

    L: list[str] = []
    a = L.append
    a("# VAYUMARG 3.0 — P1.5B Pilot Acquisition Manifest & Storage Budget")
    a("")
    a("**Approved scope:** Ockhi (2017), Titli (2018), Kyarr (2019), official MOSDAC `3RIMG_L1C_SGP`.")
    a("**Status:** planning and metadata preparation only. **Network download is not authorized yet.**")
    a("")
    a("---")
    a("")
    a("## AUTHORIZATION BOUNDARY")
    a("")
    a("The three-storm scope is approved for planning. The first validation batch and the full pilot")
    a("are pre-registered below. Downloading starts only after the owner separately authorizes the")
    a("final deduplicated manifest and transfer size. No credential is stored in this repository.")
    a("")
    a("## DEDUPLICATION RESULT")
    a("")
    a("| Storm | Window | Catalog hits | Unique granules | Unique acquisition UTC | Duplicates removed |")
    a("| :--- | :--- | ---: | ---: | ---: | ---: |")
    for storm, info in d["storms"].items():
        a(f"| {storm} | {info['window_start']} .. {info['window_end']} | {info['catalog_total_results']} | "
          f"{info['unique_granule_identities']} | {info['unique_acquisition_utc']} | 0 |")
    a(f"| **Total** | | **{m['deduplication']['catalog_total_results']}** | "
      f"**{m['deduplication']['unique_granule_identities']}** | "
      f"**{m['deduplication']['unique_acquisition_utc']}** | **0** |")
    a("")
    a("Deduplication keys: satellite/platform, product code, acquisition UTC, granule identity")
    a("(identifier + provider id) and footprint. Every catalog entry carries the same full-coverage")
    a("bounding box, so acquisition UTC plus granule identity is the effective key. No sector or")
    a("footprint collisions were found. Search hits equalled unique granules exactly.")
    a("")
    a("## FIRST VALIDATION BATCH")
    a("")
    a(f"**{fb['file_count']} files, {fb['actual_size_mb']} MB ({fb['actual_size_gb']} GB).** "
      f"Target was 2-5 GB. Per storm: "
      + ", ".join(f"{k} {v}" for k, v in fb["per_storm"].items()) + ".")
    a("")
    a("Selection is spread across each storm lifecycle and prefers fixes at least 50 km from land.")
    a("The nearest IBTracs peak time is explicitly represented. IBTracs is secondary evidence only.")
    a("")
    a("| Storm | Files | Time range | Secondary USA wind range | Per-granule size range |")
    a("| :--- | ---: | :--- | :--- | :--- |")
    for storm in m["approved_scope"]["storms"]:
        recs = [r for r in fb["records"] if r["storm_name"] == storm]
        winds = [r["nearest_ibtracs_usa_wind_kt"] for r in recs if r["nearest_ibtracs_usa_wind_kt"] is not None]
        sizes = [r["provider_size_mb"] for r in recs if r["provider_size_mb"] is not None]
        a(f"| {storm} | {len(recs)} | {recs[0]['acquisition_utc']} .. {recs[-1]['acquisition_utc']} | "
          f"{min(winds):.0f}-{max(winds):.0f} kt | {min(sizes)}-{max(sizes)} MB |")
    a("")
    a("Exact identifiers, provider granule ids, per-granule sizes and acquisition times are in")
    a("`data/manifests/p15b_download_manifest.json` under `first_validation_batch.records`.")
    a("")
    a("## FULL THREE-STORM PILOT")
    a("")
    a(f"**{fp['file_count']} files, {fp['provider_total_size_mb']} MB ({fp['provider_total_size_gb']} GB).**")
    a("This is the provider-reported total for the deduplicated catalog set. It is not an approved")
    a("download size. The full record list is in the same manifest under `full_three_storm_pilot.records`.")
    a("")
    a("## STORAGE BUDGET")
    a("")
    a(f"Owner-reported free space: **{sb['owner_reported_free_space_gb']} GB**. Required reserve: "
      f"**{sb['required_free_reserve_gb']} GB**.")
    a("")
    a("| Stage | Transfer | Processing buffer | Projected free after | Reserve headroom |")
    a("| :--- | ---: | ---: | ---: | ---: |")
    a(f"| First validation batch | {sb['first_batch_transfer_gb']} GB | "
      f"{sb['first_batch_processing_buffer_gb']} GB | {sb['projected_free_after_first_batch_gb']} GB | "
      f"{round(sb['projected_free_after_first_batch_gb'] - sb['required_free_reserve_gb'], 2)} GB |")
    a(f"| Full three-storm pilot | {sb['full_pilot_transfer_gb']} GB | "
      f"{sb['full_pilot_processing_buffer_gb']} GB | {sb['projected_free_after_full_pilot_gb']} GB | "
      f"{round(sb['projected_free_after_full_pilot_gb'] - sb['required_free_reserve_gb'], 2)} GB |")
    a("")
    a("The processing buffer covers extraction, crops, previews and temporary working files while")
    a("retaining the raw granules. Acquisition must stop if free space would fall below")
    a(f"{sb['stop_if_free_below_gb']} GB.")
    a("")
    a("## NOT VERIFIED YET")
    a("")
    a("- Four-channel completeness per granule (TIR-1, TIR-2, WV, MIR) requires opening the HDF5 files.")
    a("- IMD best-track valid-time labels. The RSMC host was unreachable; all intensity values are")
    a("  IBTracs secondary evidence and are not final labels.")
    a("- Native-resolution radiometric calibration and geolocation registration.")
    a("")
    a("## NEXT EXECUTABLE ACTION")
    a("")
    a("1. Owner authorizes the 60-file, 3.09 GB first validation batch specifically, or amends it.")
    a("2. Owner authenticates to MOSDAC through the official service, outside this repository.")
    a("3. Download the authorized batch into a Git-ignored staging path, then hash every file.")
    a("4. Verify four-channel coverage and geolocation on the batch before any full-pilot decision.")
    a("5. Extract IMD best-track labels by valid time. No training in this milestone.")
    a("")
    a("**The ten-storm archive is not part of this scope and must not be downloaded.**")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"[SAVE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
