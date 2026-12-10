"""Vayumarg S1 Gate 5: Idempotent Hugging Face Private Dataset Migration & Cache CLI.

PREFLIGHT-SAFE:
- Never prints or commits tokens.
- Never creates a public repository (private=True enforced & verified via API).
- Never uploads RESTRICTED_DO_NOT_UPLOAD assets.
- Upload requires explicit --authorize-upload.
- Local deletion is dry-run by default and requires --authorize-delete + --confirm-backup-verified.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from vayumarg.data.resolver import DataResolver, HashMismatchError  # noqa: E402

MANIFEST_PATH = REPO / "reports/storage_migration/S1/STORAGE_HASH_MANIFEST.json"
DEFAULT_REPO_NAME = "Vayumarg-Research-Archive"


def _get_token() -> str | None:
    env_tok = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN")
    if env_tok:
        return env_tok
    try:
        from huggingface_hub import get_token  # type: ignore

        return get_token()
    except ImportError:
        return None


def _require_hf_api() -> tuple[Any, str]:
    token = _get_token()
    if not token:
        raise RuntimeError(
            "No Hugging Face authentication found. Run `hf auth login` or set HF_TOKEN (never commit tokens)."
        )
    try:
        from huggingface_hub import HfApi  # type: ignore
    except ImportError as exc:
        raise RuntimeError("huggingface_hub is not installed in the active Python environment.") from exc
    return HfApi(token=token), token


def cmd_preflight(args: argparse.Namespace) -> int:
    api, _token = _require_hf_api()
    user = api.whoami()
    username = user.get("name") or user.get("username")
    if not username:
        raise RuntimeError("Could not determine authenticated Hugging Face username.")
    repo_id = args.repo_id or f"{username}/{DEFAULT_REPO_NAME}"

    if args.create_repo:
        api.create_repo(repo_id=repo_id, repo_type="dataset", private=True, exist_ok=True)

    info = api.repo_info(repo_id=repo_id, repo_type="dataset")
    if not getattr(info, "private", False):
        raise RuntimeError(f"SAFETY ABORT: Repository '{repo_id}' is NOT private!")

    print(
        json.dumps(
            {
                "authenticated_user": username,
                "repo_id": repo_id,
                "repo_url": f"https://huggingface.co/datasets/{repo_id}",
                "private_verified": bool(getattr(info, "private", False)),
                "gated": getattr(info, "gated", None),
                "disabled": getattr(info, "disabled", None),
                "sha": getattr(info, "sha", None),
            },
            indent=2,
        )
    )
    return 0


def cmd_upload(args: argparse.Namespace) -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    selected_paths = set(args.paths or [])

    if args.dry_run_summary:
        eligible = [
            e
            for e in manifest.get("files", [])
            if e.get("retention_category") != "RESTRICTED_DO_NOT_UPLOAD"
            and (not selected_paths or e["relative_path"] in selected_paths)
        ]
        print(
            json.dumps(
                {
                    "mode": "BULK_UPLOAD_READINESS_SUMMARY",
                    "repo_id": args.repo_id or manifest.get("remote_repo_id"),
                    "visibility": "PRIVATE",
                    "approved_file_count": len(eligible),
                    "approved_total_bytes": sum(e["size_bytes"] for e in eligible),
                    "excluded_restricted_count": manifest.get("excluded_restricted_count", 0),
                    "excluded_restricted_bytes": manifest.get("excluded_restricted_bytes", 0),
                    "excluded_restricted_dirs": [
                        "data/raw/satellite/insat/",
                        "data/raw/satellite/insat_real/",
                        "data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5",
                        "data/staging/satellite/mosdac_p12b/",
                        "data/staging/satellite/mosdac_p13b/",
                    ],
                },
                indent=2,
            )
        )
        return 0

    if not args.authorize_upload:
        print("ABORTED: Upload requires explicit --authorize-upload flag (preflight-only by default).")
        return 2

    api, _token = _require_hf_api()
    user = api.whoami()
    username = user.get("name")
    repo_id = args.repo_id or f"{username}/{DEFAULT_REPO_NAME}"

    info = api.repo_info(repo_id=repo_id, repo_type="dataset")
    if not getattr(info, "private", False):
        raise RuntimeError(f"SAFETY ABORT: Repository '{repo_id}' is NOT private!")

    manifest["remote_repo_id"] = repo_id
    uploaded = 0
    skipped = 0
    uploaded_entries = []
    for entry in manifest.get("files", []):
        if entry.get("retention_category") == "RESTRICTED_DO_NOT_UPLOAD":
            continue
        rel = entry["relative_path"]
        if selected_paths and rel not in selected_paths:
            continue
        local_file = (REPO / rel).resolve()
        if not local_file.is_file():
            skipped += 1
            continue
        if entry.get("remote_revision") and not args.force:
            skipped += 1
            continue
        commit = api.upload_file(
            path_or_fileobj=str(local_file),
            path_in_repo=entry["remote_path"],
            repo_id=repo_id,
            repo_type="dataset",
            commit_message=f"S1 archive: {rel}",
        )
        entry["remote_repo_id"] = repo_id
        rev = getattr(commit, "oid", None) or getattr(commit, "commit_url", "uploaded")
        if isinstance(rev, str) and "/commit/" in rev:
            rev = rev.rsplit("/commit/", 1)[-1]
        entry["remote_revision"] = rev
        uploaded += 1
        uploaded_entries.append({"relative_path": rel, "size_bytes": entry["size_bytes"], "sha256": entry["sha256"], "remote_revision": rev})
        MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(json.dumps({"repo_id": repo_id, "uploaded": uploaded, "skipped": skipped, "uploaded_entries": uploaded_entries}, indent=2))
    return 0


def cmd_verify_remote(args: argparse.Namespace) -> int:
    api, _token = _require_hf_api()
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    repo_id = args.repo_id or manifest.get("remote_repo_id")
    info = api.repo_info(repo_id=repo_id, repo_type="dataset", files_metadata=True)
    if not getattr(info, "private", False):
        raise RuntimeError(f"SAFETY ABORT: Repository '{repo_id}' is NOT private!")
    remote_files = {s.rfilename: getattr(s, "size", None) for s in (info.siblings or [])}
    missing = []
    size_mismatch = []
    for entry in manifest.get("files", []):
        rp = entry["remote_path"]
        if rp not in remote_files:
            missing.append(rp)
        elif remote_files[rp] is not None and remote_files[rp] != entry["size_bytes"]:
            size_mismatch.append(rp)
    print(json.dumps({"repo_id": repo_id, "missing": len(missing), "size_mismatch": len(size_mismatch)}, indent=2))
    return 0 if not missing and not size_mismatch else 1


def cmd_restore(args: argparse.Namespace) -> int:
    resolver = DataResolver(repo_root=REPO, hf_repo_id=args.repo_id, hf_revision=args.revision)
    restored = []
    for rel in args.paths:
        p = resolver.resolve(rel, allow_remote=not args.offline)
        restored.append({"relative_path": rel, "resolved_path": str(p)})
    print(json.dumps({"restored": restored}, indent=2))
    return 0


def cmd_cache_status(_args: argparse.Namespace) -> int:
    resolver = DataResolver(repo_root=REPO)
    print(json.dumps(resolver.cache_usage(), indent=2))
    return 0


def cmd_cache_evict(args: argparse.Namespace) -> int:
    resolver = DataResolver(repo_root=REPO, max_cache_bytes=args.max_bytes)
    evicted = resolver.evict_cache()
    print(json.dumps({"evicted": evicted, "usage": resolver.cache_usage()}, indent=2))
    return 0


def cmd_cleanup_local(args: argparse.Namespace) -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    candidates = []
    for entry in manifest.get("files", []):
        if entry.get("retention_category") not in {"RESEARCH_ON_DEMAND", "COLD_ARCHIVE"}:
            continue
        rel = entry["relative_path"]
        local_file = (REPO / rel).resolve()
        if local_file.is_file():
            candidates.append((rel, local_file, entry["size_bytes"], bool(entry.get("remote_revision"))))

    if not args.authorize_delete or not args.confirm_backup_verified:
        print(
            json.dumps(
                {
                    "mode": "DRY_RUN",
                    "eligible_local_files": len(candidates),
                    "reclaimable_bytes": sum(c[2] for c in candidates),
                    "note": "Pass --authorize-delete AND --confirm-backup-verified after remote verification to delete.",
                },
                indent=2,
            )
        )
        return 0

    deleted = 0
    freed = 0
    for _rel, local_file, sz, has_remote in candidates:
        if not has_remote:
            continue
        local_file.unlink()
        deleted += 1
        freed += sz
    print(json.dumps({"mode": "DELETED", "deleted_files": deleted, "freed_bytes": freed}, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Vayumarg S1 Hugging Face Private Archive Manager")
    sub = parser.add_subparsers(dest="command", required=True)

    p_pre = sub.add_parser("preflight")
    p_pre.add_argument("--repo-id", default=None)
    p_pre.add_argument("--create-repo", action="store_true")

    p_up = sub.add_parser("upload")
    p_up.add_argument("--repo-id", default=None)
    p_up.add_argument("--authorize-upload", action="store_true")
    p_up.add_argument("--force", action="store_true")
    p_up.add_argument("--paths", nargs="*", default=None)
    p_up.add_argument("--dry-run-summary", action="store_true")

    p_ver = sub.add_parser("verify-remote")
    p_ver.add_argument("--repo-id", default=None)

    p_res = sub.add_parser("restore")
    p_res.add_argument("paths", nargs="+")
    p_res.add_argument("--repo-id", default=None)
    p_res.add_argument("--revision", default=None)
    p_res.add_argument("--offline", action="store_true")

    sub.add_parser("cache-status")

    p_ev = sub.add_parser("cache-evict")
    p_ev.add_argument("--max-bytes", type=int, default=10 * 1024 * 1024 * 1024)

    p_cl = sub.add_parser("cleanup-local")
    p_cl.add_argument("--authorize-delete", action="store_true")
    p_cl.add_argument("--confirm-backup-verified", action="store_true")

    args = parser.parse_args()
    dispatch = {
        "preflight": cmd_preflight,
        "upload": cmd_upload,
        "verify-remote": cmd_verify_remote,
        "restore": cmd_restore,
        "cache-status": cmd_cache_status,
        "cache-evict": cmd_cache_evict,
        "cleanup-local": cmd_cleanup_local,
    }
    return dispatch[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
