"""P1.5B discovery guards: anonymous search only, no credential handling."""

from __future__ import annotations

import ast
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
SCRIPT = BASE / "scripts/mosdac/p15b_discover.py"
MANIFEST = BASE / "data/manifests/p15b_insat_acquisition_manifest.json"


def test_discovery_script_has_no_credential_logic():
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    src = SCRIPT.read_text(encoding="utf-8").lower()
    for banned in ("password", "username", "gettoken", "access_token", "config.json"):
        assert banned not in src, f"discovery script must not reference {banned!r}"
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef,))}
    assert "search" in funcs
    assert not any("download" in f for f in funcs), "discovery script must not download"


def test_discovery_script_uses_official_anonymous_endpoint():
    src = SCRIPT.read_text(encoding="utf-8")
    assert "https://mosdac.gov.in/apios/datasets.json" in src


def test_manifest_is_pregistered_and_downloads_not_authorized():
    import json

    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert m["status"] == "PRE_REGISTERED_NOT_AUTHORIZED"
    assert m["policy"]["no_download_without_owner_approval"] is True
    assert m["policy"]["no_credentials_in_repo"] is True
    assert m["policy"]["no_training_in_this_milestone"] is True
    assert all(r["download_authorized"] is False for r in m["records"])
    assert all(r["downloaded"] is False for r in m["records"])
    assert m["search_method"]["authenticated"] is False


def test_manifest_uses_storm_level_partitions_and_separates_label_standards():
    import json

    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert m["policy"]["storm_level_partitioning"] is True
    assert m["policy"]["label_standards_kept_separate"] == ["IMD_3min", "JTWC_1min"]
    roles = {r["proposed_research_partition"] for r in m["records"]}
    assert "development_only" in roles
    dev = [r["storm_name"] for r in m["records"] if r["proposed_research_partition"] == "development_only"]
    assert {"FANI", "AMPHAN", "BIPARJOY", "REMAL"} <= set(dev)


def test_manifest_records_distinguish_desired_from_located():
    import json

    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert m["desired_vs_located"]["located_and_acquired_now"] == 0
    assert "desired_independent_storms" in m["desired_vs_located"]
