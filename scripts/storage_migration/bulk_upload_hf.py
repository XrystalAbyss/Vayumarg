"""Vayumarg S1-R: Batched Resumable Hugging Face Private Bulk Uploader & Verifier.

- Sets HF_HUB_DISABLE_XET=1 BEFORE importing huggingface_hub.
- Uses saved huggingface_hub.get_token() (never prints or commits tokens).
- Verifies repo_info(...).private is True before every batch.
- Never uploads RESTRICTED_DO_NOT_UPLOAD, .sql/.db/.env/secret files.
- Uses resumable batched create_commit() without creating local staging copies.
"""

from __future__ import annotations

import os

os.environ["HF_HUB_DISABLE_XET"] = "1"

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from huggingface_hub import CommitOperationAdd, HfApi, get_token  # type: ignore

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/storage_migration/S1"
MANIFEST_PATH = OUT_DIR / "STORAGE_HASH_MANIFEST.json"
LOG_PATH = OUT_DIR / "BULK_UPLOAD_LOG.json"
REPO_ID = "XrystalAbyss/Vayumarg-Research-Archive"
FORBIDDEN_SUFFIXES = (".sql", ".db", ".sqlite", ".env", ".pem", ".key")


def _assert_private(api: HfApi, repo_id: str) -> Any:
    info = api.repo_info(repo_id=repo_id, repo_type="dataset", files_metadata=True)
    if not getattr(info, "private", False):
        raise RuntimeError(f"SAFETY ABORT: Repository '{repo_id}' is NOT private!")
    return info


def main() -> int:
    token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN") or get_token()
    if not token:
        raise RuntimeError("No Hugging Face token found. Run `hf auth login` first.")

    api = HfApi(token=token)
    info = _assert_private(api, REPO_ID)
    remote_sizes = {s.rfilename: getattr(s, "size", None) for s in (info.siblings or [])}

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest["remote_repo_id"] = REPO_ID

    pending: list[dict[str, Any]] = []
    already_remote = 0
    for entry in manifest.get("files", []):
        rel = entry["relative_path"]
        if entry.get("retention_category") == "RESTRICTED_DO_NOT_UPLOAD" or rel.lower().endswith(FORBIDDEN_SUFFIXES):
            continue
        if rel in remote_sizes and remote_sizes[rel] == entry["size_bytes"]:
            if not entry.get("remote_revision"):
                entry["remote_revision"] = info.sha
            entry["remote_repo_id"] = REPO_ID
            already_remote += 1
            continue
        pending.append(entry)

    # Sort small files first so quick batches finish cleanly, then large TCIR files one-by-one
    pending.sort(key=lambda e: e["size_bytes"])

    batches: list[list[dict[str, Any]]] = []
    cur_batch: list[dict[str, Any]] = []
    cur_bytes = 0
    for entry in pending:
        sz = entry["size_bytes"]
        if sz >= 400_000_000:
            if cur_batch:
                batches.append(cur_batch)
                cur_batch = []
                cur_bytes = 0
            batches.append([entry])
            continue
        if len(cur_batch) >= 250 or (cur_bytes + sz) >= 1_000_000_000:
            batches.append(cur_batch)
            cur_batch = []
            cur_bytes = 0
        cur_batch.append(entry)
        cur_bytes += sz
    if cur_batch:
        batches.append(cur_batch)

    log: dict[str, Any] = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "repo_id": REPO_ID,
        "already_remote_count": already_remote,
        "pending_count": len(pending),
        "pending_bytes": sum(e["size_bytes"] for e in pending),
        "total_batches": len(batches),
        "batches": [],
        "errors": [],
    }

    for idx, batch in enumerate(batches, start=1):
        _assert_private(api, REPO_ID)
        ops = []
        for entry in batch:
            local_path = (REPO / entry["relative_path"]).resolve()
            if not local_path.is_file():
                raise FileNotFoundError(f"Missing local file: {local_path}")
            ops.append(CommitOperationAdd(path_in_repo=entry["remote_path"], path_or_fileobj=str(local_path)))

        batch_bytes = sum(e["size_bytes"] for e in batch)
        last_err: str | None = None
        commit_oid: str | None = None
        for attempt in range(1, 4):
            try:
                commit = api.create_commit(
                    repo_id=REPO_ID,
                    repo_type="dataset",
                    operations=ops,
                    commit_message=f"S1-R batch {idx}/{len(batches)} ({len(batch)} files, {batch_bytes} bytes)",
                )
                commit_oid = getattr(commit, "oid", None)
                if not commit_oid and getattr(commit, "commit_url", None):
                    commit_oid = str(commit.commit_url).rsplit("/commit/", 1)[-1]
                break
            except Exception as exc:
                last_err = f"attempt {attempt}: {exc}"
                log["errors"].append({"batch": idx, "error": last_err})
                time.sleep(5 * attempt)

        if not commit_oid:
            LOG_PATH.write_text(json.dumps(log, indent=2), encoding="utf-8")
            raise RuntimeError(f"Batch {idx} failed after 3 attempts: {last_err}")

        for entry in batch:
            entry["remote_repo_id"] = REPO_ID
            entry["remote_revision"] = commit_oid

        MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        log["batches"].append(
            {
                "batch": idx,
                "file_count": len(batch),
                "bytes": batch_bytes,
                "commit_oid": commit_oid,
                "completed_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        LOG_PATH.write_text(json.dumps(log, indent=2), encoding="utf-8")
        print(f"[BATCH {idx}/{len(batches)}] {len(batch)} files ({batch_bytes/1e6:.2f} MB) -> {commit_oid}", flush=True)

    final_info = _assert_private(api, REPO_ID)
    manifest["final_pinned_revision"] = final_info.sha
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    log["finished_utc"] = datetime.now(timezone.utc).isoformat()
    log["final_pinned_revision"] = final_info.sha
    log["used_storage_bytes"] = getattr(final_info, "usedStorage", None)
    LOG_PATH.write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(f"BULK_UPLOAD_COMPLETE | final_pinned_revision={final_info.sha} | usedStorage={getattr(final_info, 'usedStorage', None)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
