"""P1.5A closure tests: provenance coverage, superseded script, dry run, tradeoff wording.

These check the closure actions, not the model results. Model results are covered
by test_p15a_acceptance.py and test_p15a_provenance_and_balanced_cv.py.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parents[2]
PY = sys.executable

REPLACEMENT = BASE_DIR / "scripts/ml/run_p15a_balanced_regression.py"
CONFIG_SCRIPT = BASE_DIR / "scripts/ml/p15a_config.py"
CONFIG_JSON = BASE_DIR / "configs/p15a_experiments.json"
SUPERSEDED = BASE_DIR / "scripts/ml/execute_p15a_balanced_regression.py"


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([PY, *args], capture_output=True, text=True, cwd=str(BASE_DIR))


def test_superseded_script_is_marked_and_does_not_train():
    text = SUPERSEDED.read_text(encoding="utf-8")
    assert "SUPERSEDED" in text
    assert "NOT RE-RUNNABLE" in text
    assert REPLACEMENT.name in text
    assert "multichannel_cropper" in text  # documents the historical defect
    res = _run([str(SUPERSEDED)])
    assert res.returncode != 0
    assert "SUPERSEDED" in (res.stdout + res.stderr)


def test_versioned_config_preserves_historical_weights_and_marks_them(monkeypatch):
    cfg = json.loads(CONFIG_JSON.read_text(encoding="utf-8"))
    assert cfg["schema_version"]
    for exp in ("B1", "B2"):
        e = cfg["experiments"][exp]
        assert e["tier_weights"] == {"lt65": 1.0, "ge65_89": 3.0, "ge90_114": 5.0, "ge115": 6.0}
        sel = e["weight_selection"]
        assert sel["nested_validation"] is False
        assert "NOT selected" in sel["provenance_note"]
        assert "inner_validation" in e
    # dry-run must not need GPU or retrain
    res = _run([str(REPLACEMENT), "--dry-run"])
    assert res.returncode == 0, res.stdout + res.stderr
    out = res.stdout
    assert "3205 frames, 75 storms, 5 folds" in out
    assert "historical weights preserved; nested_validation=False" in out
    assert "no training performed" in out


def test_dry_run_rejects_missing_manifest(tmp_path):
    cfg = json.loads(CONFIG_JSON.read_text(encoding="utf-8"))
    cfg["manifest"] = "reports/v3/p14d_diagnostics/does_not_exist_manifest.json"
    bad = tmp_path / "bad_config.json"
    bad.write_text(json.dumps(cfg), encoding="utf-8")
    # The entrypoint loads the checked-in config path, so exercise the validator directly.
    script = (
        "import sys,json; sys.path.insert(0, r'%s'); sys.path.insert(0, r'%s');"
        "import run_p15a_balanced_regression as r;"
        "c=json.load(open(r'%s', encoding='utf-8'));"
        "r.validate_sources(c)"
    ) % (str(BASE_DIR / "src"), str(BASE_DIR / "scripts/ml"), str(bad))
    res = subprocess.run([PY, "-c", script], capture_output=True, text=True, cwd=str(BASE_DIR))
    assert res.returncode != 0
    assert "manifest missing" in (res.stdout + res.stderr)


def test_generator_refuses_incomplete_scope(tmp_path):
    """Pointing the generator at a nonexistent target must fail, not emit a partial ledger."""
    out_json = tmp_path / "prov.json"
    out_txt = tmp_path / "prov.txt"
    # Temporarily shadow BASE_DIR by copying the module is overkill; instead assert the
    # strict contract by invoking with a missing output dir is not enough. Use a direct call.
    script = (
        "import sys; sys.path.insert(0, r'%s');"
        "import generate_p15a_provenance as g;"
        "from pathlib import Path;"
        "t=g.target_manifest(); t[0]['path']=Path(r'%s');"
        "g.build_records(t, strict=True)"
    ) % (str(BASE_DIR / "scripts/ml"), str(tmp_path / "missing.pt"))
    res = subprocess.run([PY, "-c", script], capture_output=True, text=True, cwd=str(BASE_DIR))
    assert res.returncode != 0
    assert "REFUSED" in (res.stdout + res.stderr) or "missing" in (res.stdout + res.stderr)


def test_tradeoff_report_distinguishes_weak_and_overall_cost():
    txt = (BASE_DIR / "reports/v3/P1_5A_HIGH_INTENSITY_LEARNING_REPORT.md").read_text(encoding="utf-8")
    assert "B1 weak-storm penalty" in txt
    assert "B2 weak-storm penalty" in txt
    assert "overall-MAE penalty" in txt
    assert "Weak-storm cost and overall-MAE cost are distinct" in txt
    assert "12 distinct cyclones" in txt
    assert "does not clear significance" in txt
    assert "No promotion" in txt or "No model promoted" in txt or "promotion is refused" in txt
    assert "No model is approved for INSAT deployment" in txt
