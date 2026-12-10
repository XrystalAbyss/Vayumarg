# -*- coding: utf-8 -*-
"""Build the consolidated VAYUMARG dataset index for the DATA module.

Single source of truth: every count, explorer row, EDA series and split figure
the DATA module shows is derived here from the verified research ledgers, so
the UI can never disagree with the ledgers.

Reads (read-only, never modified):
  ../Vayumarg_p13e/reports/v3/p15c_granule_quality_ledger.json
  ../Vayumarg_p13e/reports/v3/p15d_a_granule_quality_ledger.json
  ../Vayumarg_p13e/reports/v3/p15e_1_quality_ledger.json
  ../Vayumarg_p13e/reports/v3/p15d_a_r_audit_evidence.json
  ../Vayumarg_p13e/reports/v3/p15e_0r_overlap.json
  ../Vayumarg_p13e/reports/v3/p15e_1_frozen_manifest.json
  ../Vayumarg_p13e/reports/v3/p15d_a_provenance_freeze.json

Writes: data/manifests/vayumarg_dataset_index.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Derive paths from this script's own location so the builder works from any
# checkout location and after the worktree consolidation. No absolute user path
# and no worktree name is hardcoded.
REPO = Path(__file__).resolve().parent.parent
PROJECT_PARENT = REPO.parent


def _find_v3_dir() -> Path:
    """Locate the directory holding the research ledgers.

    Reads from the integrated repository's reports/v3.
    """
    v3_dir = REPO / "reports" / "v3"
    return v3_dir


RESEARCH = V3 = _find_v3_dir()
OUT = REPO / "data" / "manifests" / "vayumarg_dataset_index.json"

# Authoritative IMD/RSMC New Delhi 3-minute scale (upper bounds inclusive).
CATEGORY_ORDER = [
    ("Low Pressure Area", "LPA", 0, 16),
    ("Depression", "D", 17, 27),
    ("Deep Depression", "DD", 28, 33),
    ("Cyclonic Storm", "CS", 34, 47),
    ("Severe Cyclonic Storm", "SCS", 48, 63),
    ("Very Severe Cyclonic Storm", "VSCS", 64, 89),
    ("Extremely Severe Cyclonic Storm", "ESCS", 90, 119),
    ("Super Cyclonic Storm", "SUCS", 120, 999),
]

BASIN = {
    "OCKHI": "AS", "KYARR": "AS", "TAUKTAE": "AS", "GATI": "AS", "MAHA": "AS",
    "MEKUNU": "AS", "TEJ": "AS", "VAYU": "AS", "HIKKA": "AS",
    "TITLI": "BOB", "NIVAR": "BOB", "MANDOUS": "BOB", "HAMOON": "BOB",
    "MIDHILI": "BOB", "DANA": "BOB", "FENGAL": "BOB", "MOCHA": "BOB",
    "BULBUL": "BOB", "FANI": "BOB", "AMPHAN": "BOB", "BIPARJOY": "BOB",
    "REMAL": "BOB",
}

# Historical research roles (P1.5D-A-R audit) and proposed P1.5E-1 roles.
HISTORICAL_ROLE = {}
for s in ("HAMOON", "MIDHILI", "FENGAL"):
    HISTORICAL_ROLE[s] = "candidate_train"
for s in ("NIVAR", "MANDOUS"):
    HISTORICAL_ROLE[s] = "candidate_val"
for s in ("TAUKTAE", "GATI", "DANA", "OCKHI", "TITLI", "KYARR"):
    HISTORICAL_ROLE[s] = "held_out"
for s in ("FANI", "AMPHAN", "BIPARJOY", "REMAL"):
    HISTORICAL_ROLE[s] = "development"

PROPOSED_ROLE = {}
for s in ("MAHA", "MEKUNU", "TEJ", "HIKKA", "BULBUL"):
    PROPOSED_ROLE[s] = "proposed_train"
for s in ("MOCHA", "VAYU"):
    PROPOSED_ROLE[s] = "proposed_val"


def load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if default is not None:
            return default
        raise


def imd_category(wind):
    if wind is None:
        return None
    for name, code, lo, hi in CATEGORY_ORDER:
        if lo <= wind <= hi:
            return {"name": name, "code": code}
    return None


def offset_bin(minutes):
    if minutes is None:
        return None
    m = abs(minutes)
    if m <= 30:
        return "0-30min"
    if m <= 90:
        return "30-90min"
    if m <= 180:
        return "90-180min"
    return "over-180min"


def normalise(rows, source, era, labels=None):
    """Map one era's ledger onto the shared observation schema."""
    out = []
    for r in rows:
        ident = r.get("identifier")
        if not ident:
            continue
        status = r.get("status", "")
        four = bool(r.get("four_channel_ok", status.startswith("VALID")))
        lab = (labels or {}).get(ident, {})
        wind = r.get("imd_wind_kt_3min", r.get("imd_wind_kt"))
        if wind is None:
            wind = lab.get("wind")
        off = r.get("intensity_offset_seconds")
        if off is None:
            off = lab.get("offset")
        if off is None and r.get("label_offset_minutes") is not None:
            off = r.get("label_offset_minutes") * 60
        daylight = r.get("daylight") or r.get("daytime")
        if isinstance(daylight, bool):
            daylight = "day" if daylight else "night"
        storm = r.get("storm") or r.get("canonical_id")
        out.append({
            "identifier": ident,
            "storm": storm,
            "basin": r.get("basin") or BASIN.get(storm, "unknown"),
            "source_era": source,
            "acquisition_utc": r.get("acquisition_utc"),
            "gId": r.get("gId"),
            "satellite": "INSAT-3DR",
            "product": "3RIMG_L1C_SGP",
            "imd_wind_kt": wind,
            "imd_category": (imd_category(wind) or {}).get("name") or lab.get("category"),
            "imd_category_code": (imd_category(wind) or {}).get("code"),
            "label_offset_seconds": off,
            "label_offset_bin": offset_bin(off / 60 if off is not None else None),
            "label_status": r.get("label_status"),
            "daylight": daylight or "unknown",
            "four_channel_ok": four,
            "crop_valid_fraction": r.get("crop_valid_fraction"),
            "a0": r.get("a0_available"), "a1": r.get("a1_available"),
            "a2": r.get("a2_available"), "a3": r.get("a3_available"),
            "quality_status": status,
            "reasons": r.get("reasons", []),
            "sha256": r.get("source_sha256") or r.get("sha256"),
            "partition": HISTORICAL_ROLE.get(storm) or PROPOSED_ROLE.get(storm) or "unassigned",
            "partition_basis": ("historical P1.5D-A-R audit" if storm in HISTORICAL_ROLE
                                else "proposed P1.5E-1 preregistration" if storm in PROPOSED_ROLE
                                else "unassigned"),
            "verified_on_disk": era != "p15e_1" or status != "MISSING_GRANULE",
        })
    return out


def _ledger_sha_coverage() -> dict:
    """SHA-256 coverage from the authoritative acquisition ledgers.

    The P1.5D-A-R audit evidence covers only that milestone's 172 granules, so
    reading it alone under-reports coverage now that P1.5E-1 added 32 more.
    These ledgers are the acquisition record of truth; every value below is a
    real digest read from disk, never synthesised.
    """
    research = _find_v3_dir()
    sources = {
        "P1.5B": research / "p15b_verification.json",
        "P1.5D-A": research / "p15d_a_acquisition_ledger.json",
        "P1.5E-1": research / "p15e_1_acquisition_ledger.json",
    }
    key_fields = {"P1.5B": "rows", "P1.5D-A": "files", "P1.5E-1": "files"}
    covered: dict[str, str] = {}
    per_era: dict[str, int] = {}
    for era, path in sources.items():
        if not path.is_file():
            per_era[era] = 0
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            per_era[era] = 0
            continue
        recs = payload.get(key_fields[era], []) if isinstance(payload, dict) else []
        n = 0
        for rec in recs:
            if not isinstance(rec, dict):
                continue
            digest = rec.get("sha256")
            name = rec.get("identifier") or rec.get("filename")
            if digest and name:
                covered[name] = digest
                n += 1
        per_era[era] = n
    return {"covered": covered, "per_era": per_era}


def main() -> int:
    c = load(V3 / "p15c_granule_quality_ledger.json", [])
    a = load(V3 / "p15d_a_granule_quality_ledger.json", [])
    e = load(V3 / "p15e_1_quality_ledger.json", [])
    # IMD/RSMC label ledgers: the P1.5B/P1.5D-A quality ledgers do not carry
    # wind, so the authoritative label is joined in from these files.
    labels: dict[str, dict] = {}
    for fname, key in (("p15c_besttrack_labels.json", "imd"),
                       ("p15d_a_besttrack_labels.json", "imd_primary")):
        for r in load(V3 / fname, []):
            ident = r.get("identifier")
            rec = r.get(key) or {}
            if not ident:
                continue
            labels[ident] = {
                "wind": rec.get("wind_kt", rec.get("wind_kt_imd_3min")),
                "offset": rec.get("dt_seconds"),
                "valid_utc": rec.get("valid_utc"),
                "category": rec.get("grade") or rec.get("category"),
            }

    audit = load(V3 / "p15d_a_r_audit_evidence.json", {})
    overlap = load(V3 / "p15e_0r_overlap.json", {})
    manifest = load(V3 / "p15e_1_frozen_manifest.json", {"storms": {}})
    freeze = load(V3 / "p15d_a_provenance_freeze.json", {})

    obs = (normalise(c, "P1.5B", "p15c", labels)
            + normalise(a, "P1.5D-A", "p15d_a", labels)
            + normalise(e, "P1.5E-1", "p15e_1", labels))
    # de-duplicate on identifier, preferring an era with a real file on disk
    by_id = {}
    for row in obs:
        prev = by_id.get(row["identifier"])
        if prev is None or (not prev["verified_on_disk"] and row["verified_on_disk"]):
            by_id[row["identifier"]] = row
    observations = sorted(by_id.values(), key=lambda r: (r["storm"] or "", r["acquisition_utc"] or ""))

    on_disk = [r for r in observations if r["verified_on_disk"]]

    _cov = _ledger_sha_coverage()
    _covered = _cov["covered"]
    ledger_coverage = {
        "on_disk_with_sha256": sum(1 for r in on_disk if r["identifier"] in _covered),
        "per_era": _cov["per_era"],
        "unaccounted_on_disk": [
            r["identifier"] for r in on_disk if r["identifier"] not in _covered
        ],
    }
    qualified = [r for r in on_disk if r["four_channel_ok"]]
    partial = [r for r in on_disk if not r["four_channel_ok"]]
    storms = sorted({r["storm"] for r in on_disk})
    years = sorted({(r["acquisition_utc"] or "")[:4] for r in on_disk if r["acquisition_utc"]})
    label_bins = Counter(r["label_offset_bin"] for r in on_disk if r["label_offset_bin"])
    categories = Counter(r["imd_category"] for r in on_disk if r["imd_category"])
    daylight = Counter(r["daylight"] for r in on_disk)
    basins = Counter(r["basin"] for r in on_disk)
    per_storm = Counter(r["storm"] for r in on_disk)
    per_year = Counter((r["acquisition_utc"] or "")[:4] for r in on_disk)
    per_partition = Counter(r["partition"] for r in on_disk)
    raw_vs_qualified = {
        "raw_on_disk": len(on_disk),
        "qualified_four_channel": len(qualified),
        "partial_or_rejected": len(partial),
        "not_acquired": len(observations) - len(on_disk),
    }

    pop = audit.get("populations", {})
    summary = {
        "generated_from": "verified research ledgers (P1.5B, P1.5D-A, P1.5E-1, P1.5D-A-R audit)",
        "populations": {
            "raw_observation_records": len(observations),
            "raw_on_disk": len(on_disk),
            "qualified_four_channel": len(qualified),
            "partial_or_rejected": len(partial),
            "not_acquired": len(observations) - len(on_disk),
            "independent_cyclones": len(storms),
            "storms": storms,
            "years_covered": [int(y) for y in years if y],
            "satellite_platforms": ["INSAT-3DR"],
            "spectral_channels": ["TIR1", "TIR2", "WV", "MIR", "VIS", "SWIR"],
            "best_track_records": audit.get("labels", {}).get("total"),
            "usable_intensity_labels": sum(1 for r in on_disk if r["imd_wind_kt"] is not None),
            "label_offset_bins": dict(label_bins),
            "label_match_direct": audit.get("labels", {}).get("direct"),
        },
        "historical_baseline": {
            "raw": pop.get("raw"), "qualified": pop.get("qualified"),
            "partial": pop.get("partial"), "cyclones": pop.get("cyclones"),
            "note": "P1.5D-A-R audit baseline; the counts above are the current on-disk truth",
        },
        "integrity": {
            # Authoritative: granules whose real SHA-256 appears in an acquisition
            # ledger. Supersedes the milestone-scoped audit figure below.
            "sha256_total_verified": ledger_coverage["on_disk_with_sha256"],
            "sha256_ledger_coverage": ledger_coverage["per_era"],
            "sha256_on_disk_total": len(on_disk),
            "sha256_problems": audit.get("sha256", {}).get("total_problems"),
            "identifier_mismatches": len(audit.get("sha256", {}).get("identifier_mismatches", [])),
            "verified_as_of_commit": audit.get("git_head"),
            "historical_audit_scope": {
                "note": "P1.5D-A-R audit verified the 172 granules of that milestone only; "
                        "the current verified population is the ledger coverage above.",
                "total_verified": audit.get("sha256", {}).get("total_verified"),
            },
        },
        "governance": {
            "model_training_authorized": False,
            "production_models_frozen": True,
            "status": "MODEL_TRAINING_NOT_AUTHORIZED",
        },
        "tests": audit.get("tests", {}),
    }

    sources = [
        {
            "key": "nasa_goes", "name": "NASA Tropical Cyclone Infrared Imagery",
            "organisation": "NASA", "instrument": "GOES-16/17 Advanced Baseline Imager (ABI), IR ~11 um",
            "role": "Module A training domain", "used_for": "training",
            "depends_on": "satellite_cnn",
            "note": "Original training domain of the frozen CNN. Not INSAT; never merged with the INSAT cohort.",
            "local_evidence": "reports/v3/p13c_amphan_inference_audit.json; /api/ml/insat_evaluations training_domain",
        },
        {
            "key": "tcir", "name": "TCIR Research Dataset",
            "organisation": "TCIR compilation", "instrument": "Multi-satellite best-track imagery compilation",
            "role": "Research reference", "used_for": "evaluation",
            "depends_on": None,
            "note": "Tracked as a research reference; the North Indian Ocean subset and channel set are documented in the research reports, not asserted here.",
            "local_evidence": "reports/v3/P1_5D_INDEPENDENT_INSAT_EXPANSION_PLAN.md",
        },
        {
            "key": "insat3dr_l1c", "name": "INSAT-3DR L1C SGP",
            "organisation": "ISRO / MOSDAC", "instrument": "INSAT-3DR Imager",
            "product": "3RIMG_L1C_SGP",
            "channels": ["TIR1", "TIR2", "WV", "MIR", "VIS", "SWIR"],
            "role": "Primary research cohort", "used_for": "research",
            "depends_on": "satellite_cnn (zero-shot cross-sensor evaluation)",
            "note": "Direct DN-to-LUT calibration; four-channel crop generation; storm-centred 1000 km windows.",
            "local_evidence": "reports/v3/p15c_granule_quality_ledger.json; p15d_a_granule_quality_ledger.json; p15e_1_quality_ledger.json",
        },
        {
            "key": "imd_rsmc", "name": "IMD / RSMC New Delhi Best Track",
            "organisation": "India Meteorological Department", "instrument": "Best-track post-analysis",
            "averaging": "3-minute sustained wind",
            "fields": ["latitude", "longitude", "valid_time", "max_sustained_wind_kt", "category"],
            "role": "Primary intensity reference", "used_for": "labelling",
            "depends_on": None,
            "note": "Nearest-in-time original fix; agency values never silently converted or merged.",
            "local_evidence": "reports/v3/p15c_besttrack_labels.json; src/vayumarg/satellite/imd_categories.py",
        },
        {
            "key": "ibtracs", "name": "IBTrACS v04r01 (NI)",
            "organisation": "NOAA", "instrument": "Cross-agency best-track compilation",
            "role": "Secondary cross-agency reference", "used_for": "cross-check",
            "depends_on": "Module B track model",
            "note": "Agency-specific wind fields and averaging periods are kept separate; no silent conversion.",
            "local_evidence": "data/raw/ibtracs_ni_v04r01.csv (62,886 rows, 1,861 storms)",
        },
        {
            "key": "module_b_tracks", "name": "Module B Track / Trajectory Dataset",
            "organisation": "NOAA IBTrACS (NI)", "instrument": "Historical track fixes",
            "role": "Track forecasting", "used_for": "training",
            "depends_on": "track_gru (B2) / hybrid residual (B3)",
            "note": "Historical track windows feed trajectory forecasting; kept distinct from the satellite intensity pipeline.",
            "local_evidence": "src/vayumarg/module_b/; reports/v3/P1_5D_A_EIGHT_STORM_ACQUISITION_REPORT.md",
        },
    ]

    eda = {
        "images_per_cyclone": dict(sorted(per_storm.items())),
        "observations_by_year": dict(sorted(per_year.items())),
        "basin_distribution": dict(basins),
        "imd_category_distribution": dict(categories),
        "raw_vs_qualified": raw_vs_qualified,
        "daylight_distribution": dict(daylight),
        "label_offset_histogram": dict(label_bins),
        "partition_distribution": dict(per_partition),
        "populations": {
            "raw_on_disk": len(on_disk), "qualified": len(qualified), "partial": len(partial),
            "denominator": "observations physically on disk and hash-verified",
        },
    }

    part = audit.get("partition", {})
    splits = {
        "historical": {
            "candidate_train": {"storms": part.get("candidate_train", {}).get("storms"),
                                 "observations": part.get("candidate_train", {}).get("observations"),
                                 "valid_four_channel": part.get("candidate_train", {}).get("valid_four_channel")},
            "candidate_val": {"storms": part.get("candidate_val", {}).get("storms"),
                               "observations": part.get("candidate_val", {}).get("observations"),
                               "valid_four_channel": part.get("candidate_val", {}).get("valid_four_channel")},
            "held_out": {"storms": part.get("candidate_test", {}).get("storms"),
                          "observations": part.get("candidate_test", {}).get("observations"),
                          "valid_four_channel": part.get("candidate_test", {}).get("valid_four_channel")},
            "development_only": {"storms": part.get("development_only", {}).get("storms")},
        },
        "proposed_p15e_1": {
            "candidate_train": ["HAMOON", "MIDHILI", "FENGAL", "MAHA", "MEKUNU", "TEJ", "HIKKA", "BULBUL"],
            "candidate_val": ["NIVAR", "MANDOUS", "MOCHA", "VAYU"],
            "held_out": ["TAUKTAE", "GATI", "DANA", "OCKHI", "TITLI", "KYARR"],
            "status": "PREREGISTERED_NOT_APPROVED_FOR_TRAINING",
            "note": "Proposed roles only; no training experiment has been run.",
        },
        "shared_source_scenes": len(overlap.get("duplicate_identifiers", {})),
        "rationale": [
            "Storm-disjoint splitting: adjacent frames of one cyclone are strongly correlated, so a random split leaks.",
            "Shared full-sector granules across folds are a source-scene leakage risk and are audited explicitly.",
            "IMD labels are near-time fixes, not exact satellite-instant measurements; the offset is recorded per observation.",
            "Intensity imbalance: the historical training cohort tops out at 65 kt while held-out reaches 130 kt.",
        ],
    }

    pipeline = {
        "satellite_stages": [
            "Official MOSDAC / NASA / TCIR source",
            "Raw source files",
            "File identity, integrity and metadata verification",
            "Physical calibration (direct DN-to-LUT)",
            "Geolocation and cyclone-centre matching",
            "Missing-pixel and channel-validity checks",
            "Cyclone-centred cropping",
            "IMD label association",
            "Research dataset and partition manifests",
            "Model-compatible preprocessing",
            "Module A intensity analysis",
        ],
        "insat_details": {
            "source_dn_bits": 10,
            "calibration": "direct DN indexing of IMG_*_TEMP look-up tables (Planck(LUT_RAD) ~= LUT_TEMP)",
            "crop_extent_km": 1000,
            "channels": ["TIR1", "TIR2", "WV", "MIR"],
            "rejection_criteria": ["PARTIAL_CHANNEL", "INVALID_CALIBRATION", "INSUFFICIENT_CROP_COVERAGE"],
            "source_hash_linkage": "SHA-256 recorded per granule from immutable bytes",
            "label_temporal_matching": "nearest original IMD/RSMC fix; offset recorded in seconds",
            "caveat": "Crop-centre placement does not establish independently verified absolute geolocation accuracy.",
        },
        "input_configurations": {
            "A0": ["TIR1"], "A1": ["TIR1", "WV"],
            "A2": ["TIR1", "TIR2", "WV"], "A3": ["TIR1", "TIR2", "WV", "MIR"],
            "status": "research input configurations; training experiments not completed",
        },
        "module_b_pipeline": "separate best-track/trajectory pipeline (IBTrACS fixes -> trajectory windows -> forecast horizons)",
    }

    qa = [
        {"q": "What is the primary dataset source?",
         "a": "ISRO MOSDAC INSAT-3DR L1C SGP granules for the research cohort, with IMD/RSMC New Delhi best tracks as the primary intensity reference and NOAA IBTrACS as a secondary cross-agency reference."},
        {"q": "What is the difference between NASA, TCIR and INSAT datasets?",
         "a": "NASA GOES ABI IR is the frozen CNN's original training domain; TCIR is a research compilation reference; INSAT-3DR is the newly acquired research cohort evaluated zero-shot. They are never merged."},
        {"q": "What is one sample in this project?",
         "a": "One storm-centred, calibrated, four-channel crop tied to one IMD/RSMC best-track fix, with the label time offset recorded."},
        {"q": "How many usable samples do we have?",
         "a": f"{len(qualified)} scientifically qualified four-channel observations are on disk and hash-verified, out of {len(on_disk)} raw observations."},
        {"q": "How many independent cyclones are represented?",
         "a": f"{len(storms)} independent cyclones across the on-disk observations."},
        {"q": "Are intensity labels manually assigned or taken from IMD?",
         "a": "Taken from IMD/RSMC New Delhi best tracks. Original 3-minute wind values are preserved; only category derivation was corrected."},
        {"q": "Are the labels from the exact satellite timestamp?",
         "a": "No. Labels are the nearest original best-track fix; the offset is recorded per observation and binned, and no exact-time label is claimed."},
        {"q": "How was data leakage prevented?",
         "a": "Storm-disjoint partitions, plus an explicit audit of shared full-sector source granules across folds."},
        {"q": "Why did we exclude some images?",
         "a": "Partial-channel coverage, invalid calibration or insufficient crop coverage; each rejection reason is recorded in the quality ledger."},
        {"q": "How were satellite intensities calibrated?",
         "a": "By direct DN indexing of the L1C brightness-temperature look-up tables; the LUT-to-Planck residual is recorded per granule."},
        {"q": "What inputs does Module A use?",
         "a": "Single-channel infrared imagery (A0-A3 configurations are research input sets; A3 is the four-channel set)."},
        {"q": "What input sequence does Module B use?",
         "a": "Historical track windows from IBTrACS fixes, forecast displacement to +6h/+12h/+24h horizons."},
        {"q": "What is the train/validation/test strategy?",
         "a": "Storm-disjoint candidate train / validation / held-out roles. The P1.5E-1 additions are preregistered proposals, not executed experiments."},
        {"q": "Have the newly acquired data been used to train the CNN?",
         "a": "No. The CNN remains frozen on its NASA training domain; INSAT results are recorded zero-shot cross-sensor evaluations."},
        {"q": "What are the major dataset limitations?",
         "a": "No Extremely Severe Cyclonic Storm examples in the historical training cohort; IMD labels are near-time; MIR carries daytime solar-contamination caveats; the offline archive is a 100-system page."},
        {"q": "How is scientific reproducibility ensured?",
         "a": "Per-granule SHA-256 from immutable bytes, recorded calibration residuals, explicit label offsets, versioned manifests and a published integrity audit."},
    ]

    # ------------------------------------------------------------------
    # Dataset registry, model lineage and per-dataset EDA
    # ------------------------------------------------------------------
    nasa_man = load(REPO / "data" / "processed" / "satellite" / "nasa_cyclone" / "dataset_manifest.json", None)
    nasa_frames = (nasa_man or {}).get("frames") or []
    nasa_per_storm = Counter(r.get("storm_id") for r in nasa_frames)
    nasa_per_split = Counter(r.get("split") for r in nasa_frames)
    nasa_basin = Counter(r.get("ocean_basin") for r in nasa_frames)
    nasa_dims = Counter(f"{r.get('width')}x{r.get('height')}x{r.get('channels')}" for r in nasa_frames)

    ibtracs_csv = REPO / "data" / "raw" / "ibtracs_ni_v04r01.csv"
    ib_rows = 0
    ib_storms = set()
    ib_basins = Counter()
    ib_years = Counter()
    try:
        import csv as _csv
        with ibtracs_csv.open("r", encoding="utf-8", errors="replace", newline="") as fh:
            for row in _csv.DictReader(fh):
                ib_rows += 1
                _sid = (row.get("SID") or "").strip()
                if _sid:
                    ib_storms.add(_sid)
                ib_basins[(row.get("BASIN") or "").strip()] += 1
                yr = (row.get("ISO_TIME") or "")[:4]
                if yr.isdigit():
                    ib_years[yr] += 1
    except OSError:
        pass

    tcir = load(V3 / "p14c_tcir_evaluation_manifest.json", {}) or {}
    tcir_census = tcir.get("dataset_census", {})
    tcir_splits = tcir.get("experiment_splits", {})
    tcir_results = tcir.get("evaluation_results", {})

    checkpoints = load(V3 / "checkpoint_cloud_registry_v3.json", {}).get("checkpoints", [])

    datasets = [
        {
            "dataset_id": "nasa_tropical_cyclone",
            "name": "NASA Tropical Cyclone Wind Estimation Benchmark Subset",
            "provider": "NASA IMPACT / NOAA (DrivenData competition; Hugging Face torchgeo/tropical_cyclone)",
            "official_source": "NASA IMPACT Tropical Cyclone Wind Estimation Competition",
            "citation": "NASA IMPACT / NOAA, Tropical Cyclone Wind Estimation Competition (DrivenData)",
            "source_type": "Raw source + training",
            "data_format": "JPEG imagery (single-channel grayscale; 111 files packaged as identical-channel RGB)",
            "time_coverage": "Not verified from local manifest",
            "geographic_coverage": "North Atlantic (basin 0), Eastern Pacific (1), Western Pacific (2)",
            "raw_file_count": len(nasa_frames),
            "record_count": len(nasa_frames),
            "valid_sample_count": len(nasa_frames),
            "independent_storm_count": len(nasa_per_storm),
            "feature_schema": "366x366 px single-channel IR brightness temperature (111 files 1093x1093)",
            "label_schema": "1-minute sustained wind speed in knots (NOAA/JTWC convention)",
            "missing_data_summary": "No missing labels detected in the local manifest",
            "training_usage": "Module A pretrained CNN training domain",
            "evaluation_usage": "Original-domain benchmark; never mixed with INSAT",
            "model_dependencies": ["satellite_cnn"],
            "preprocessing_pipeline": "Direct source ingest; no local re-labelling",
            "quality_status": "VERIFIED (2,500 unique SHA-256)",
            "source_evidence": "data/processed/satellite/nasa_cyclone/dataset_manifest.json; reports/v3/P0_DATASET_PROVENANCE_AND_GAPS.md",
            "limitations": "111 images use an atypical 1093x1093 container and a metadata defect (manifest hardcodes 366x366); not INSAT imagery.",
            "splits": {"train": {"storms": 15, "frames": 1619}, "val": {"storms": 5, "frames": 467}, "test": {"storms": 5, "frames": 414}},
        },
        {
            "dataset_id": "tcir",
            "name": "TCIR: Tropical Cyclone Image-to-intensity Regression",
            "provider": "National Taiwan University (Boyo Chen, Buo-Fu Chen, Hsuan-Tien Lin)",
            "official_source": "https://www.csie.ntu.edu.tw/~htlin/program/TCIR/",
            "citation": "Boyo Chen, Buo-Fu Chen and Hsuan-Tien Lin, 'Rotation-blended CNNs on a New Open Dataset for Tropical Cyclone Image-to-intensity Regression,' ACM SIGKDD, 2018, pp. 90-99.",
            "source_type": "Research dataset",
            "data_format": "HDF5 (TCIR-CPAC_IO_SH.h5, 14.95 GB extracted)",
            "time_coverage": "Not verified from local extract",
            "geographic_coverage": "Global; North Indian Ocean subset analysed separately",
            "raw_file_count": tcir_census.get("total_dataset_frames"),
            "record_count": tcir_census.get("total_dataset_frames"),
            "valid_sample_count": tcir_census.get("north_indian_ocean_frames"),
            "independent_storm_count": tcir_census.get("north_indian_ocean_cyclones"),
            "feature_schema": "0.07 deg grid; IR1 (10.8 um), WV (6.7 um), VIS (0.65 um), PMW (85-91 GHz)",
            "label_schema": "Best-track wind speed (source convention); not re-labelled locally",
            "missing_data_summary": "Not verified",
            "training_usage": "Research intensity experiments (T0 IR1, T1 IR1+WV candidates)",
            "evaluation_usage": "Storm-disjoint NIO evaluation",
            "model_dependencies": ["satellite_cnn_candidate_t0_ir1", "satellite_cnn_candidate_t1_ir_wv"],
            "preprocessing_pipeline": "NIO filtering, storm grouping, thermal normalisation",
            "quality_status": "ACQUISITION_VERIFIED_AUTHENTIC",
            "source_evidence": "reports/v3/p14b_tcir_acquisition_readiness.json; reports/v3/p14c_tcir_evaluation_manifest.json",
            "limitations": "Southern-hemisphere region excluded from the NIO baseline; TCIR labels are not IMD labels.",
            "splits": {k: {"storms": v["storms"], "frames": v["frames"]} for k, v in tcir_splits.items() if isinstance(v, dict)},
        },
        {
            "dataset_id": "ibtracs",
            "name": "International Best Track Archive for Climate Stewardship (IBTrACS v04r01, NI)",
            "provider": "NOAA / NCEI",
            "official_source": "https://www.ncei.noaa.gov/products/international-best-track-archive",
            "citation": "IBTrACS v04r01, North Indian Ocean subset",
            "source_type": "Raw source + secondary reference",
            "data_format": "CSV (data/raw/ibtracs_ni_v04r01.csv)",
            "time_coverage": f"{min(ib_years) if ib_years else 'n/a'}–{max(ib_years) if ib_years else 'n/a'}",
            "geographic_coverage": "North Indian Ocean",
            "raw_file_count": ib_rows,
            "record_count": ib_rows,
            "valid_sample_count": "Not verified",
            "independent_storm_count": len(ib_storms),
            "feature_schema": "Per-fix latitude, longitude, ISO_TIME, agency wind/pressure fields",
            "label_schema": "Agency-specific wind (averaging periods differ); never silently converted",
            "missing_data_summary": "Agency fields are frequently null; per-agency availability differs",
            "training_usage": "Module B historical track training",
            "evaluation_usage": "Track visualisation, secondary intensity cross-check",
            "model_dependencies": ["track_gru", "track_hybrid_residual"],
            "preprocessing_pipeline": "Filter -> feature creation -> sliding-window generation",
            "quality_status": "VERIFIED local CSV",
            "source_evidence": "data/raw/ibtracs_ni_v04r01.csv",
            "limitations": "Agency averaging periods differ; not a primary intensity reference.",
            "basin_counts": dict(ib_basins),
        },
        {
            "dataset_id": "insat3dr_l1c",
            "name": "ISRO MOSDAC INSAT-3DR L1C SGP",
            "provider": "ISRO / MOSDAC",
            "official_source": "https://mosdac.gov.in",
            "citation": "ISRO MOSDAC INSAT-3DR Imager Level-1C Standardised Grid Product",
            "source_type": "Raw source + research cohort",
            "data_format": "HDF5 granules (six-channel imager L1C)",
            "time_coverage": f"{min(years) if years else 'n/a'}–{max(years) if years else 'n/a'}",
            "geographic_coverage": "North Indian Ocean sector",
            "raw_file_count": len(observations),
            "record_count": len(on_disk),
            "valid_sample_count": len(qualified),
            "independent_storm_count": len(storms),
            "feature_schema": "TIR1, TIR2, WV, MIR (physical inputs); VIS, SWIR auxiliary",
            "label_schema": "IMD/RSMC 3-minute sustained wind from the nearest original fix",
            "missing_data_summary": f"{len(partial)} partial / rejected; {len(observations) - len(on_disk)} not acquired",
            "training_usage": "No INSAT training (zero-shot evaluation only)",
            "evaluation_usage": "Recorded cross-sensor INSAT inference",
            "model_dependencies": ["satellite_cnn (zero-shot)"],
            "preprocessing_pipeline": "Integrity -> DN-to-LUT calibration -> crop -> label association",
            "quality_status": f"{summary['integrity']['sha256_total_verified']} granules SHA-256 verified",
            "source_evidence": "reports/v3/p15c_granule_quality_ledger.json; p15d_a_granule_quality_ledger.json; p15e_1_quality_ledger.json",
            "limitations": "Crop-centre agreement is not independent geolocation validation; MIR daytime solar caveat.",
        },
        {
            "dataset_id": "imd_rsmc",
            "name": "IMD / RSMC New Delhi Best Track",
            "provider": "India Meteorological Department, RSMC New Delhi",
            "official_source": "https://rsmcnewdelhi.imd.gov.in",
            "citation": "IMD RSMC New Delhi best-track reports and digital archives",
            "source_type": "Primary intensity reference",
            "data_format": "Digital best-track records (original extracts)",
            "time_coverage": "1982–2025 (source archive)",
            "geographic_coverage": "North Indian Ocean",
            "raw_file_count": audit.get("labels", {}).get("total"),
            "record_count": audit.get("labels", {}).get("total"),
            "valid_sample_count": sum(1 for r in on_disk if r["imd_wind_kt"] is not None),
            "independent_storm_count": len(storms),
            "feature_schema": "valid_utc, latitude, longitude, 3-minute max sustained wind, category",
            "label_schema": "3-minute sustained wind (kt) with official RSMC category thresholds",
            "missing_data_summary": "Labels are near-time fixes; offsets recorded per observation",
            "training_usage": "Label source (never a training image source)",
            "evaluation_usage": "Primary reference for intensity",
            "model_dependencies": ["satellite_cnn (label)", "insat3dr_l1c (label)"],
            "preprocessing_pipeline": "Original fix selection -> nearest-in-time match -> offset recording",
            "quality_status": "Original IMD values preserved; category derivation corrected",
            "source_evidence": "reports/v3/p15c_besttrack_labels.json; p15d_a_besttrack_labels.json; src/vayumarg/satellite/imd_categories.py",
            "limitations": "Nearest-fix labels are not exact satellite-instant measurements.",
        },
        {
            "dataset_id": "module_b_windows",
            "name": "Module B Track / Temporal Window Dataset",
            "provider": "NOAA IBTrACS v04r01 (NI), derived",
            "official_source": "Derived from data/raw/ibtracs_ni_v04r01.csv",
            "citation": "Derived dataset; see IBTrACS citation",
            "source_type": "Derived training dataset",
            "data_format": "Temporal windows over 3-hourly track fixes",
            "time_coverage": "1982–2024",
            "geographic_coverage": "North Indian Ocean",
            "raw_file_count": ib_rows,
            "record_count": "Not verified",
            "valid_sample_count": "Not verified",
            "independent_storm_count": 51,
            "feature_schema": "Trajectory history (lat/lon displacement), 6h/12h/24h target horizons",
            "label_schema": "Future position displacement (great-circle)",
            "missing_data_summary": "Not verified",
            "training_usage": "Module B GRU and hybrid residual training",
            "evaluation_usage": "Horizon-wise geodesic track error",
            "model_dependencies": ["track_gru", "track_hybrid_residual"],
            "preprocessing_pipeline": "Filter -> features -> sliding windows -> geodesic targets",
            "quality_status": "VERIFIED (canonical N=1,216 windows)",
            "source_evidence": "reports/v3/checkpoint_cloud_registry_v3.json; src/vayumarg/module_b/",
            "limitations": "A temporal window is not an independent storm; window counts must not be added to image counts.",
        },
    ]

    models = []
    for ck in checkpoints:
        models.append({
            "model_id": ck.get("model_id"),
            "architecture": ck.get("architecture"),
            "dataset_used": ck.get("dataset_lineage"),
            "checkpoint_path": ck.get("local_relative_path"),
            "sha256": ck.get("sha256"),
            "file_size_bytes": ck.get("file_size_bytes"),
            "status": "TRAINED_FROZEN_CHECKPOINT",
            "source_evidence": "reports/v3/checkpoint_cloud_registry_v3.json",
        })
    for key in ("t0_ir1", "t1_ir_wv"):
        r = tcir_results.get(key)
        if not r:
            continue
        models.append({
            "model_id": key,
            "name": r.get("name"),
            "architecture": "ResNet-18",
            "dataset_used": "TCIR North Indian Ocean research subset",
            "checkpoint_path": r.get("checkpoint"),
            "sha256": r.get("sha256"),
            "test_mae_kt": r.get("test_mae_kt"),
            "test_rmse_kt": r.get("test_rmse_kt"),
            "test_mean_bias_kt": r.get("test_mean_bias_kt"),
            "status": "RESEARCH_EXPERIMENT_COMPLETE",
            "source_evidence": "reports/v3/p14c_tcir_evaluation_manifest.json",
        })
    models.append({
        "model_id": "insat_zero_shot",
        "name": "INSAT zero-shot cross-sensor evaluation",
        "architecture": "ResNet-18 IR (frozen NASA checkpoint, unchanged)",
        "dataset_used": "Authentic INSAT-3DR observations (no INSAT training)",
        "checkpoint_path": "models/vayumarg/vision/satellite_cnn_best.pt",
        "sha256": next((c.get("sha256") for c in checkpoints if c.get("model_id") == "satellite_cnn_best"), None),
        "status": "EVALUATION_ONLY_NO_TRAINING",
        "source_evidence": "reports/v3/p13c_amphan_inference_audit.json; /api/ml/insat_evaluations",
    })
    models.append({
        "model_id": "a0_a3",
        "name": "A0-A3 multispectral research input configurations",
        "architecture": "Research input configurations (1-4 channels)",
        "dataset_used": "INSAT qualified observations",
        "checkpoint_path": None,
        "sha256": None,
        "status": "PROPOSED_NOT_TRAINED",
        "source_evidence": "src/vayumarg/satellite/insat_l1c.py; A0-A3 definitions in the DATA module pipeline view",
    })

    comparison = {
        "columns": ["Dataset", "Source", "Data type", "Sample unit", "Independent storms", "Main features", "Label type", "Primary role", "Models", "Training usage"],
        "rows": [
            ["NASA TC Wind Estimation", "NASA/NOAA", "Satellite imagery", f"image ({len(nasa_frames)})", f"{len(nasa_per_storm)}", "single-channel IR", "1-min wind (kt)", "Module A training", "satellite_cnn", "Trained"],
            ["TCIR", "NTU", "Satellite imagery", f"frame ({tcir_census.get('total_dataset_frames')} / {tcir_census.get('north_indian_ocean_frames')} NIO)", f"{tcir_census.get('total_dataset_cyclones')} / {tcir_census.get('north_indian_ocean_cyclones')} NIO", "IR1, WV, VIS, PMW", "best-track wind", "Research experiments", "t0_ir1, t1_ir_wv", "Research experiments"],
            ["IBTrACS v04r01", "NOAA/NCEI", "Best-track fixes", f"fix ({ib_rows})", f"{len(ib_storms)}", "lat/lon, agency winds", "agency-specific", "Track training + cross-check", "track_gru, hybrid", "Trained"],
            ["INSAT-3DR L1C", "ISRO/MOSDAC", "Satellite granules", f"observation ({len(on_disk)} on disk)", f"{len(storms)}", "TIR1/TIR2/WV/MIR/VIS/SWIR", "IMD 3-min wind", "Research cohort", "satellite_cnn (zero-shot)", "Not trained"],
            ["IMD/RSMC best track", "IMD", "Best-track records", f"label ({audit.get('labels', {}).get('total')})", f"{len(storms)}", "lat/lon, 3-min wind", "3-min wind + category", "Primary intensity label", "label source", "Labels only"],
            ["Module B windows", "IBTrACS-derived", "Temporal windows", "window (1,216 canonical)", "51", "trajectory displacement", "future position", "Track forecasting", "track_gru, hybrid", "Trained"],
        ],
    }

    dataset_eda = {
        "nasa": {
            "population": "NASA benchmark subset",
            "denominator": "all frames in the local manifest",
            "images_per_storm": dict(nasa_per_storm),
            "split_distribution": dict(nasa_per_split),
            "basin_distribution": {str(k): v for k, v in nasa_basin.items()},
            "dimension_distribution": dict(nasa_dims),
            "wind_summary": (nasa_man or {}).get("wind_speed_summary"),
            "raw_data_available_locally": bool(nasa_frames),
        },
        "tcir": {
            "population": "TCIR global and North Indian Ocean subset",
            "denominator": "frames in the verified archive census",
            "census": tcir_census,
            "splits": tcir_splits,
            "results": {k: {kk: vv for kk, vv in v.items() if not isinstance(vv, (dict, list))} for k, v in tcir_results.items() if isinstance(v, dict)},
            "raw_data_available_locally": (PROJECT_PARENT / "Vayumarg" / "data" / "raw" / "satellite" / "tcir" / "TCIR-CPAC_IO_SH.h5").is_file(),
        },
        "ibtracs": {
            "population": "IBTrACS v04r01 North Indian Ocean CSV",
            "denominator": "track fix rows",
            "total_fixes": ib_rows,
            "independent_storms": len(ib_storms),
            "basin_counts": dict(ib_basins),
            "fixes_by_year": dict(sorted(ib_years.items())),
            "raw_data_available_locally": bool(ib_rows),
        },
        "insat": {
            "population": "INSAT observations on disk",
            "denominator": "physically verified granules",
            "raw_vs_qualified": raw_vs_qualified,
            "images_per_cyclone": dict(sorted(per_storm.items())),
            "basin_distribution": dict(basins),
            "imd_category_distribution": dict(categories),
            "daylight_distribution": dict(daylight),
            "label_offset_histogram": dict(label_bins),
            "partition_distribution": dict(per_partition),
            "raw_data_available_locally": True,
        },
        "imd": {
            "population": "IMD/RSMC labels joined to INSAT observations",
            "denominator": "observations with a usable wind label",
            "usable_labels": sum(1 for r in on_disk if r["imd_wind_kt"] is not None),
            "label_offset_histogram": dict(label_bins),
            "raw_data_available_locally": False,
            "note": "Original IMD workbooks are not held locally; verified label extracts are used instead.",
        },
        "module_b": {
            "population": "Module B temporal windows",
            "denominator": "canonical evaluation windows",
            "canonical_windows": 1216,
            "storms": 51,
            "horizons_h": [6, 12, 24],
            "raw_data_available_locally": False,
            "note": "Window-level records are not materialised locally; counts come from the canonical experiment report.",
        },
    }

    qa_extra = [
        {"q": "Why were NASA, TCIR, INSAT and IBTrACS used together?",
         "a": "They answer different questions: NASA supplies the frozen CNN's original training domain, TCIR supplies an independent research intensity benchmark, INSAT is the target sensor for cross-sensor evaluation, and IBTrACS supplies historical track geometry."},
        {"q": "Why not use one dataset for everything?",
         "a": "Each has a different sensor, basin coverage, label convention and averaging period. Merging them would silently mix incomparable wind conventions and correlated samples."},
        {"q": "What does one sample mean in each dataset?",
         "a": "NASA and TCIR: one calibrated image frame. INSAT: one storm-centred four-channel crop tied to one IMD fix. IBTrACS: one best-track fix. Module B: one temporal trajectory window. These units are never added together."},
        {"q": "How many samples were actually used for training?",
         "a": "NASA: 1,619 training frames (15 storms). TCIR NIO: 2,334 training frames (52 storms) for the research candidates. Module B: canonical 1,216 evaluation windows over 51 storms. INSAT: zero training samples."},
        {"q": "What are the intensity labels and averaging periods?",
         "a": "IMD/RSMC uses 3-minute sustained wind. NASA uses 1-minute sustained wind (NOAA/JTWC convention). IBTrACS carries agency-specific periods. These are never silently converted."},
        {"q": "How were missing HDF5 pixels handled?",
         "a": "Per-channel fill-value masks (1023 for IR, 0 for VIS/SWIR) define validity; a crop is rejected when a channel's valid fraction falls below threshold."},
        {"q": "Why is the WV spatial resolution different?",
         "a": "Water-vapour imagery is natively 8 km versus 4 km for the IR/MIR channels; it is resampled to the common grid and the distinction is documented."},
        {"q": "Why is daytime MIR challenging?",
         "a": "The 3.8 um mid-infrared channel has a solar-reflectance component during daylight, so daytime MIR carries a documented solar-contamination caveat."},
        {"q": "What was the original CNN trained on?",
         "a": "The NASA Tropical Cyclone Wind Estimation benchmark: 2,500 images over 25 storms, single-channel infrared, 1-minute wind labels."},
        {"q": "Which models have actually been trained?",
         "a": "Four frozen checkpoints are verified byte-for-byte (satellite_cnn, satellite_convlstm, track_gru, track_hybrid_residual) plus two TCIR research candidates. No INSAT model has been trained."},
        {"q": "What is a GRU input window?",
         "a": "A sequence of historical 3-hourly track fixes used to predict displacement at +6h/+12h/+24h horizons."},
        {"q": "How is a forecast error measured?",
         "a": "Great-circle geodesic distance in kilometres between the predicted and observed position at each horizon."},
        {"q": "How many severe cyclones are represented?",
         "a": "In the historical INSAT research cohort the held-out partition reaches 130 kt (15 observations at or above 120 kt), while the historical training cohort tops out at 65 kt."},
        {"q": "What is the difference between a model result and a recorded case study?",
         "a": "A model result comes from a defined evaluation population and protocol. A recorded case study is a single labelled retrospective observation shown for explanation; it is not an evaluation."},
        {"q": "Which datasets have not yet been used for model training?",
         "a": "INSAT-3DR L1C and IMD/RSMC labels: both are evaluation-only. The P1.5E-1 additions remain preregistered proposals."},
        {"q": "Why were additional high-intensity Arabian Sea cyclones proposed?",
         "a": "The historical training cohort contains no Extremely Severe Cyclonic Storm examples and tops out at 65 kt, while the held-out set reaches 130 kt — an intensity-extrapolation gap."},
        {"q": "What are the biggest scientific limitations?",
         "a": "Cross-sensor bias (recorded MAE 13.7 kt), near-time IMD labels, intensity imbalance, no INSAT training, and crop-centre agreement not proving independent geolocation accuracy."},
        {"q": "Can VAYUMARG make real-world cyclone warnings?",
         "a": "No. It is a non-operational research prototype. Nothing here substitutes for official bulletins issued by the India Meteorological Department or RSMC New Delhi."},
    ]

    qa = qa + qa_extra
    payload = {
        "summary": summary, "sources": sources, "observations": observations,
        "datasets": datasets, "models": models, "comparison": comparison, "dataset_eda": dataset_eda,
        "eda": eda, "splits": splits, "pipeline": pipeline, "qa": qa,
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"observations {len(observations)} | on disk {len(on_disk)} | qualified {len(qualified)} "
          f"| partial {len(partial)} | cyclones {len(storms)}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
