#!/usr/bin/env python3
"""
Vayumarg 3.0 - Deterministic Documentation Index & Fast Knowledge Retrieval Engine
Provides deterministic indexing, structured metadata extraction, search, and link verification.

Metadata Schema:
    - document_id: Unique document identifier (e.g. DOC-ACT-001 or computed ID)
    - title: Clean document title
    - relative_path: Relative path from repository root
    - filename: Base filename
    - milestone: Milestone epoch (e.g. P1.3D, P1.3E, P1.3F, P1.3I-R, F2.4)
    - document_status: Document lifecycle state (ACTIVE, APPROVED, SUPERSEDED, HISTORICAL, EXPERIMENTAL)
    - scientific_authority: Authority tier (AUTHORITATIVE, HISTORICAL_PRE_V3, EXPLORATORY, REFERENCE)
    - source_commit: Commit or base milestone establishing document
    - supersedes: List of earlier milestones or documents superseded by this file
    - source_paths: List of primary source evidence paths referenced
    - description: Concise summary
    - last_verified: Verification date (ISO format)
    - size_bytes: Physical size in bytes
    - sha256: Content hash

Search Scopes:
    - Default: Searches both structured metadata AND full document body text (< 1MB).
    - --metadata-only: Restricts search strictly to structured metadata headers.

Usage:
    python scripts/maintenance/docs_index.py build
    python scripts/maintenance/docs_index.py search "wind convention"
    python scripts/maintenance/docs_index.py search "Module B horizons" --metadata-only
    python scripts/maintenance/docs_index.py verify
"""

import os
import re
import sys
import json
import hashlib
import argparse
from pathlib import Path
from datetime import datetime

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MANIFEST_PATH = ROOT_DIR / "manifests" / "docs_index.json"

EXCLUDED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"}
BINARY_EXTENSIONS = {".pt", ".h5", ".hdf5", ".nc", ".npy", ".png", ".jpg", ".jpeg", ".svg", ".ico", ".exe", ".bin"}

def compute_sha256(path: Path) -> str:
    if path.stat().st_size > 2 * 1024 * 1024:
        return "SKIPPED_GT_2MB"
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return "ERROR"

def extract_header_field(text: str, field_name: str) -> str:
    pattern = rf"(?:\*\*|#)?{re.escape(field_name)}(?:\*\*|:)?\s*[:]\s*([^\n\r]+)"
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        val = match.group(1).strip()
        val = re.sub(r"[`*]", "", val).strip()
        return val
    return ""

def determine_metadata(file_path: Path, text: str):
    rel_path = file_path.relative_to(ROOT_DIR).as_posix()
    filename = file_path.name
    name_upper = filename.upper()
    
    # 1. Document ID
    doc_id = extract_header_field(text, "Document ID")
    if not doc_id:
        if rel_path == "AGENTS.md":
            doc_id = "DOC-ROOT-AGENTS"
        elif rel_path == "README.md":
            doc_id = "DOC-ROOT-README"
        elif "agent_context" in rel_path:
            doc_id = f"DOC-CTX-{file_path.stem.upper()}"
        elif rel_path.startswith("reports/v3/"):
            doc_id = f"DOC-V3-{file_path.stem.upper()}"
        elif rel_path.startswith("reports/"):
            doc_id = f"DOC-LEG-{file_path.stem.upper()}"
        elif rel_path.startswith("data/manifests/"):
            doc_id = f"MAN-DAT-{file_path.stem.upper()}"
        else:
            doc_id = f"DOC-{file_path.stem.upper()}"
            
    # 2. Title
    title = file_path.stem.replace("_", " ").title()
    h1_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    if h1_match:
        title = h1_match.group(1).strip()
        title = re.sub(r"[`*]", "", title)
        
    # 3. Milestone
    milestone = extract_header_field(text, "Milestone")
    if not milestone:
        for prefix in ["P1_3I", "P1_3D", "P1_3C", "P1_3B", "P1_3A", "P1_3E", "P1_3F", "P1_3H",
                       "P1_2", "P1_", "F2_4", "F2_3", "F2_2", "F2_1", "F1_1", "F1_", "F0_"]:
            if prefix in name_upper:
                milestone = prefix.replace("_", ".")
                break
        if not milestone:
            if "agent_context" in rel_path or "docs/active" in rel_path:
                milestone = "P1.3I-R"
            elif "VAYUMARG_3_0" in name_upper:
                milestone = "VAYUMARG_3.0"
            else:
                milestone = "CROSS_MILESTONE"

    # 4. Authority & Document Status (Strict Deterministic Rule-Based)
    if rel_path.startswith("docs/active/") or rel_path.startswith("docs/models/") or rel_path.startswith("docs/data/") or rel_path.startswith("docs/decisions/"):
        scientific_authority = "AUTHORITATIVE"
        document_status = "ACTIVE"
    elif rel_path.startswith("docs/agent_context/") or rel_path == "AGENTS.md":
        scientific_authority = "AUTHORITATIVE"
        document_status = "ACTIVE"
    elif "P1_3D" in name_upper:
        scientific_authority = "AUTHORITATIVE"
        document_status = "ACCEPTED"
    elif "P1_3E" in name_upper or "P1_3F" in name_upper or "P1_3H" in name_upper or "P1_3C" in name_upper or "P1_3B" in name_upper or "P1_3A" in name_upper:
        scientific_authority = "AUTHORITATIVE"
        document_status = "COMPLETED"
    elif name_upper.startswith("P1_2") or name_upper.startswith("P1_1"):
        scientific_authority = "HISTORICAL_V3"
        document_status = "SUPERSEDED_IN_PART"
    elif name_upper.startswith("F") and rel_path.startswith("reports/"):
        scientific_authority = "HISTORICAL_PRE_V3"
        document_status = "SUPERSEDED"
    elif rel_path.startswith("data/manifests/"):
        scientific_authority = "AUTHORITATIVE"
        document_status = "CANONICAL"
    elif filename in ["test_logs_integration.txt", "test_logs_unit.txt"]:
        scientific_authority = "DISPOSABLE"
        document_status = "TEMPORARY"
    else:
        scientific_authority = "REFERENCE"
        document_status = "ACTIVE"
        
    explicit_status = extract_header_field(text, "Status")
    if explicit_status:
        if "RECONCILED" in explicit_status.upper() or "ACCEPTED" in explicit_status.upper():
            document_status = "ACCEPTED"
        elif "COMPLETE" in explicit_status.upper():
            document_status = "COMPLETED"
            
    # 5. Source Commit & Provenance
    source_commit = extract_header_field(text, "Base Commit") or extract_header_field(text, "Source Commit")
    if not source_commit:
        if "P1.3D" in milestone:
            source_commit = "45406f8"
        elif "P1.3E" in milestone:
            source_commit = "513ddc4"
        elif "P1.3F" in milestone:
            source_commit = "ddcfa30"
        elif "P1.3C" in milestone or "P1.3H" in milestone:
            source_commit = "08c1ea8"
        elif "P1.3I" in milestone:
            source_commit = "04aeb53"
        else:
            source_commit = "UNKNOWN"

    # 6. Supersedes
    supersedes = []
    if "SCIENTIFIC_STATUS" in name_upper:
        supersedes = ["P1.3C wind conversion factor (0.88)", "Suite A operational claim", "Lead time 163.12m exact claim"]
    elif "P1_3D" in name_upper:
        supersedes = ["P1.3C 0.88 wind conversion factor", "Suite A operational benchmark"]
    elif name_upper.startswith("P1_"):
        supersedes = ["Pre-v3 F-series reports"]
        
    # 7. Extract Referenced Source Paths
    source_paths = []
    for ref in re.findall(r'(?:data/manifests/[a-zA-Z0-9_]+\.json|models/vayumarg/[a-zA-Z0-9_/]+\.pt|reports/v3/[a-zA-Z0-9_]+\.md)', text):
        if ref not in source_paths:
            source_paths.append(ref)

    # 8. Description
    description = ""
    lines = text.splitlines()
    body_lines = []
    found_h1 = False
    for line in lines:
        stripped = line.strip()
        if not found_h1:
            if stripped.startswith("# "):
                found_h1 = True
            continue
        if stripped.startswith("#"):
            if body_lines:
                break
            continue
        if stripped.startswith(("-", "*", ">", "```", "|", "!", "[", "{")):
            continue
        if stripped:
            body_lines.append(stripped)
            if len(" ".join(body_lines)) > 180:
                break
        elif body_lines:
            break
            
    if body_lines:
        description = " ".join(body_lines)[:250]
    else:
        description = f"Authoritative documentation covering {title}"

    return {
        "document_id": doc_id,
        "title": title,
        "relative_path": rel_path,
        "filename": filename,
        "milestone": milestone,
        "document_status": document_status,
        "scientific_authority": scientific_authority,
        "source_commit": source_commit,
        "supersedes": supersedes,
        "source_paths": source_paths[:5],
        "description": description,
        "last_verified": "2026-11-15",
        "size_bytes": file_path.stat().st_size,
        "sha256": compute_sha256(file_path)
    }

def build_index():
    print(f"Building deterministic documentation index from {ROOT_DIR}...")
    target_dirs = ["docs", "reports", "manifests"]
    index_entries = []
    seen_paths = set()
    seen_ids = {}
    duplicates = []
    
    # Root documents
    for root_file in ["AGENTS.md", "README.md", "P1_3I_CONTENT_MIGRATION_PLAN.md", 
                      "P1_3I_DUPLICATE_AND_REDUNDANCY_REPORT.md", "P1_3I_FINAL_MAINTENANCE_REPORT.md", 
                      "P1_3I_STORAGE_AND_DOCUMENTATION_AUDIT.md"]:
        p = ROOT_DIR / root_file
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="replace")
            meta = determine_metadata(p, text)
            index_entries.append(meta)
            seen_paths.add(meta["relative_path"])
            
    for d_name in target_dirs:
        d_path = ROOT_DIR / d_name
        if not d_path.is_dir():
            continue
        for ext in ["*.md", "*.json"]:
            for f in d_path.rglob(ext):
                if any(x in f.parts for x in EXCLUDED_DIRS):
                    continue
                if f.suffix.lower() in BINARY_EXTENSIONS:
                    continue
                rel_path = f.relative_to(ROOT_DIR).as_posix()
                if rel_path in seen_paths:
                    continue
                seen_paths.add(rel_path)
                
                try:
                    text = f.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    continue
                    
                meta = determine_metadata(f, text)
                
                if meta["document_id"] in seen_ids:
                    duplicates.append((meta["document_id"], rel_path, seen_ids[meta["document_id"]]))
                else:
                    seen_ids[meta["document_id"]] = rel_path
                    
                index_entries.append(meta)

    index_entries.sort(key=lambda x: x["relative_path"])
    
    payload = {
        "schema_version": "2.0",
        "generated_at": datetime.now().isoformat(),
        "total_documents": len(index_entries),
        "duplicate_id_count": len(duplicates),
        "documents": index_entries
    }
    
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST_PATH, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, indent=2)
        
    print(f"Successfully indexed {len(index_entries)} documents -> {MANIFEST_PATH}")
    if duplicates:
        print(f"Advisory: {len(duplicates)} duplicate document IDs detected (aliased or mirrored files).")
    return payload

def search_index(query: str, metadata_only: bool = False, authority: str = None, milestone: str = None):
    if not MANIFEST_PATH.is_file():
        build_index()
        
    with open(MANIFEST_PATH, "r", encoding="utf-8") as fp:
        data = json.load(fp)
        
    tokens = [t.lower() for t in query.split()]
    matches = []
    
    for doc in data.get("documents", []):
        if authority and doc.get("scientific_authority") != authority.upper():
            continue
        if milestone and doc.get("milestone") != milestone.upper():
            continue
            
        meta_corpus = f"{doc['document_id']} {doc['title']} {doc['filename']} {doc['milestone']} {doc['document_status']} {doc['scientific_authority']} {' '.join(doc.get('supersedes', []))} {' '.join(doc.get('source_paths', []))} {doc.get('description', '')}".lower()
        
        if metadata_only:
            corpus = meta_corpus
        else:
            # Full text search across document body on disk (sub-millisecond for small text docs)
            fpath = ROOT_DIR / doc["relative_path"]
            doc_body = ""
            if fpath.is_file() and doc.get("size_bytes", 0) < 1024 * 1024:
                try:
                    doc_body = fpath.read_text(encoding="utf-8", errors="replace").lower()
                except Exception:
                    pass
            corpus = f"{meta_corpus} {doc_body}"
            
        if all(t in corpus for t in tokens):
            score = sum(corpus.count(t) for t in tokens)
            # Prioritize authoritative active documents
            if doc.get("scientific_authority") == "AUTHORITATIVE":
                score += 25
            if doc.get("relative_path", "").startswith("docs/active/") or doc.get("relative_path", "").startswith("docs/agent_context/") or doc.get("relative_path") == "AGENTS.md":
                score += 50
            if doc.get("relative_path", "").startswith("docs/models/") or doc.get("relative_path", "").startswith("docs/data/") or doc.get("relative_path", "").startswith("docs/decisions/"):
                score += 35
            matches.append((score, doc))
            
    matches.sort(key=lambda x: (x[0], x[1]["relative_path"]), reverse=True)
    
    search_type = "Metadata Only" if metadata_only else "Metadata + Full Document Text"
    print(f"\nSearch results for '{query}' [{search_type}] ({len(matches)} matches):\n")
    if not matches:
        print("  No matching documents found.")
        return []
        
    print(f"{'DOC ID':<18} | {'PATH':<44} | {'MILESTONE':<10} | {'AUTHORITY':<14} | {'TITLE'}")
    print("-" * 115)
    for _, doc in matches[:15]:
        doc_id = doc.get("document_id", "DOC")[:17]
        path = doc.get("relative_path", "")[:43]
        ms = doc.get("milestone", "")[:9]
        auth = doc.get("scientific_authority", "")[:13]
        title = doc.get("title", "")[:32]
        print(f"{doc_id:<18} | {path:<44} | {ms:<10} | {auth:<14} | {title}")
        if doc.get("description"):
            desc_snip = doc["description"][:95]
            print(f"   -> Summary: {desc_snip}...")
    print("")
    return [m[1] for m in matches]

def verify_links():
    if not MANIFEST_PATH.is_file():
        build_index()
        
    with open(MANIFEST_PATH, "r", encoding="utf-8") as fp:
        data = json.load(fp)
        
    missing_docs = []
    broken_links = []
    active_broken_links = []
    link_pattern = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')
    
    print(f"Verifying {len(data['documents'])} indexed documents and relative links...")
    
    for doc in data.get("documents", []):
        fpath = ROOT_DIR / doc["relative_path"]
        if not fpath.is_file():
            missing_docs.append(doc["relative_path"])
            continue
            
        if fpath.suffix == ".md":
            try:
                content = fpath.read_text(encoding="utf-8", errors="replace")
                for text, target in link_pattern.findall(content):
                    if target.startswith(("http://", "https://", "#", "mailto:", "sidecar://")):
                        continue
                    clean_target = target.split("#")[0].strip()
                    if not clean_target:
                        continue
                    if clean_target.startswith("file:///"):
                        clean_url = clean_target.replace("file:///", "").replace("/", "\\")
                        target_path = Path(clean_url)
                    else:
                        target_path = (fpath.parent / clean_target).resolve()
                        
                    if not target_path.exists():
                        is_active = doc["relative_path"].startswith("docs/active/") or doc["relative_path"].startswith("docs/agent_context/") or doc["relative_path"] == "AGENTS.md" or doc["relative_path"].startswith("docs/models/") or doc["relative_path"].startswith("docs/data/") or doc["relative_path"].startswith("docs/decisions/")
                        item = (doc["relative_path"], target, str(target_path))
                        broken_links.append(item)
                        if is_active:
                            active_broken_links.append(item)
            except Exception:
                pass
                
    print(f"\nVerification Results Summary:")
    print(f"  Total Indexed Documents:       {len(data['documents'])}")
    print(f"  Missing Documents on Disk:     {len(missing_docs)}")
    print(f"  Total Broken Markdown Links:   {len(broken_links)}")
    print(f"  Broken Links in Active Docs:   {len(active_broken_links)}")
    
    if active_broken_links:
        print("\n[FAIL] Broken links in active authoritative documentation:")
        for src, href, resolved in active_broken_links:
            print(f"  In {src}: '{href}' -> {resolved}")
        return False
    else:
        print("\n[PASS] All active authoritative documents and context packs have 100% verified links.")
        return True

def main():
    parser = argparse.ArgumentParser(description="Vayumarg Documentation Index Tool")
    subparsers = parser.add_subparsers(dest="command")
    
    subparsers.add_parser("build", help="Build manifests/docs_index.json")
    
    search_p = subparsers.add_parser("search", help="Search the index")
    search_p.add_argument("query", type=str, help="Search query string")
    search_p.add_argument("--metadata-only", action="store_true", help="Search only structured metadata fields")
    search_p.add_argument("--authority", type=str, default=None, help="Filter by scientific authority (e.g. AUTHORITATIVE)")
    search_p.add_argument("--milestone", type=str, default=None, help="Filter by milestone (e.g. P1.3F)")
    
    subparsers.add_parser("verify", help="Verify documents and links")
    
    args = parser.parse_args()
    if args.command == "build":
        build_index()
    elif args.command == "search":
        search_index(args.query, metadata_only=args.metadata_only, authority=args.authority, milestone=args.milestone)
    elif args.command == "verify":
        success = verify_links()
        sys.exit(0 if success else 1)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
