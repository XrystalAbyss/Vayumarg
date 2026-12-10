"""
Unit and regression tests for Vayumarg Documentation Index & Search System.
Verifies metadata schema adherence, deterministic status classification,
and precision search answering core project queries.
"""

import sys
import json
import pytest
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.maintenance.docs_index import (
    determine_metadata,
    search_index,
    verify_links,
    MANIFEST_PATH,
    ROOT_DIR
)

class TestDocumentationIndexSchema:
    @pytest.fixture(autouse=True)
    def load_manifest(self):
        assert MANIFEST_PATH.is_file(), f"Manifest missing at {MANIFEST_PATH}"
        with open(MANIFEST_PATH, "r", encoding="utf-8") as fp:
            self.data = json.load(fp)
        self.docs = {d["relative_path"]: d for d in self.data["documents"]}

    def test_manifest_top_level_schema(self):
        assert "schema_version" in self.data
        assert "generated_at" in self.data
        assert "total_documents" in self.data
        assert self.data["total_documents"] >= 310

    def test_required_metadata_fields(self):
        required_keys = [
            "document_id", "title", "relative_path", "filename", "milestone",
            "document_status", "scientific_authority", "source_commit",
            "supersedes", "source_paths", "description", "last_verified", "size_bytes"
        ]
        for doc in self.data["documents"]:
            for k in required_keys:
                assert k in doc, f"Doc {doc.get('relative_path')} missing key {k}"

    def test_agents_md_classification_not_rejected(self):
        """Regression test: AGENTS.md must NOT be classified as REJECTED due to text words."""
        agents_doc = self.docs.get("AGENTS.md")
        assert agents_doc is not None
        assert agents_doc["scientific_authority"] == "AUTHORITATIVE"
        assert agents_doc["document_status"] == "ACTIVE"
        assert agents_doc["document_id"] == "DOC-ROOT-AGENTS"

    def test_scientific_status_metadata(self):
        status_doc = self.docs.get("docs/active/SCIENTIFIC_STATUS.md")
        assert status_doc is not None
        assert status_doc["document_id"] == "DOC-ACT-001"
        assert status_doc["scientific_authority"] == "AUTHORITATIVE"
        assert len(status_doc["supersedes"]) > 0

    def test_active_links_resolution(self):
        """Active authoritative documents must have zero broken links."""
        success = verify_links()
        assert success is True


class TestKnowledgeRetrievalQueries:
    @pytest.fixture(autouse=True)
    def ensure_index(self):
        assert MANIFEST_PATH.is_file()

    def test_q1_module_b_horizons(self):
        """Query 1: What horizons does Module B support?"""
        results = search_index("Module B forecast horizons")
        assert len(results) > 0
        paths = [r["relative_path"] for r in results]
        assert any("MODULE_B.md" in p or "SCIENTIFIC_STATUS.md" in p or "SYSTEM_ARCHITECTURE.md" in p for p in paths)

    def test_q2_current_state_intensity_model(self):
        """Query 2: Which model produces current-state intensity?"""
        results = search_index("present state intensity CNN")
        assert len(results) > 0
        paths = [r["relative_path"] for r in results]
        assert any("MODULE_A.md" in p or "MODEL_REGISTRY.md" in p or "SCIENTIFIC_STATUS.md" in p for p in paths)

    def test_q3_dataset_trained_cnn(self):
        """Query 3: Which dataset trained the satellite CNN?"""
        results = search_index("NASA GOES Clean IR")
        assert len(results) > 0
        paths = [r["relative_path"] for r in results]
        assert any("DATA_CATALOG.md" in p or "MODEL_REGISTRY.md" in p or "MODULE_A.md" in p for p in paths)

    def test_q4_wind_convention(self):
        """Query 4: Which wind convention is used?"""
        results = search_index("wind convention sustained")
        assert len(results) > 0
        paths = [r["relative_path"] for r in results]
        assert any("SCIENTIFIC_STATUS.md" in p or "AGENTS.md" in p or "P1_3D_WIND_STANDARD_CORRECTION.md" in p for p in paths)

    def test_q5_convlstm_numerical_audit(self):
        """Query 5: Which numerical audit defines the ConvLSTM benchmark?"""
        results = search_index("p13d_numerical_audit")
        assert len(results) > 0
        paths = [r["relative_path"] for r in results]
        assert any("p13d_numerical_audit.json" in p or "SCIENTIFIC_STATUS.md" in p or "SCIENTIFIC_AUDIT.md" in p for p in paths)

    def test_q6_hybrid_model_prediction(self):
        """Query 6: What does the hybrid model actually predict?"""
        results = search_index("hybrid residual geodesic")
        assert len(results) > 0
        paths = [r["relative_path"] for r in results]
        assert any("MODULE_B.md" in p or "MODEL_REGISTRY.md" in p or "SYSTEM_ARCHITECTURE.md" in p for p in paths)

    def test_q7_amphan_biparjoy_evaluated_frames(self):
        """Query 7: Which Amphan and Biparjoy frames were evaluated?"""
        results = search_index("BIPARJOY AMPHAN RAPID_SCAN")
        assert len(results) > 0
        paths = [r["relative_path"] for r in results]
        assert any("DATA_CATALOG.md" in p or "SCIENTIFIC_STATUS.md" in p for p in paths)
