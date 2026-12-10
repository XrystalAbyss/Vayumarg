"""Local-first, SHA-256-verified, bounded-cache data resolver for Vayumarg S1."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator


class ResolverError(RuntimeError):
    """Base error for on-demand dataset resolution."""


class PathTraversalError(ResolverError, ValueError):
    """Raised when an asset path attempts to escape the repository or cache root."""


class HashMismatchError(ResolverError):
    """Raised when a local or downloaded asset fails SHA-256 verification."""


class OfflineAssetUnavailableError(ResolverError):
    """Raised when an archived asset is missing locally and cannot be fetched."""


DEFAULT_MANIFEST_REL = "reports/storage_migration/S1/STORAGE_HASH_MANIFEST.json"
DEFAULT_CACHE_REL = "data/.on_demand_cache"
RESTRICTED_MOSDAC_PREFIXES = (
    "data/raw/satellite/insat/",
    "data/raw/satellite/insat_real/",
    "data/staging/satellite/mosdac_",
    "data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5",
)


def _auto_detect_external_archive() -> Path | None:
    """Locate VAYUMARG_ARCHIVE across mounted drives using ARCHIVE_IDENTITY.json."""
    env_root = os.environ.get("VAYUMARG_EXTERNAL_ARCHIVE_ROOT")
    if env_root:
        p = Path(env_root)
        return p.resolve() if p.exists() else None
    for letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
        cand = Path(f"{letter}:/VAYUMARG_ARCHIVE")
        try:
            if (cand / "ARCHIVE_IDENTITY.json").is_file() or (
                (cand / "hf_research").is_dir() and (cand / "mosdac_raw").is_dir()
            ):
                return cand.resolve()
        except OSError:
            continue
    return None


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _normalize_rel_path(rel_path: str | Path) -> str:
    raw = str(rel_path).replace("\\", "/").strip()
    if not raw:
        raise PathTraversalError("Asset path must not be empty.")
    if raw.startswith("/") or (len(raw) >= 2 and raw[1] == ":"):
        raise PathTraversalError(f"Absolute paths are forbidden: {rel_path!r}")
    parts = [p for p in raw.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts):
        raise PathTraversalError(f"Path traversal ('..') is forbidden: {rel_path!r}")
    if not parts:
        raise PathTraversalError(f"Invalid asset path: {rel_path!r}")
    return "/".join(parts)


class DataResolver:
    """Resolve scientific assets locally first, falling back to a private HF dataset archive."""

    def __init__(
        self,
        repo_root: str | Path | None = None,
        cache_dir: str | Path | None = None,
        manifest_path: str | Path | None = None,
        hf_repo_id: str | None = None,
        hf_revision: str | None = None,
        external_root: str | Path | None = None,
        max_cache_bytes: int = 10 * 1024 * 1024 * 1024,  # 10 GB bounded default
        fetcher: Callable[[str, Path, str | None], Path] | None = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve() if repo_root else Path(__file__).resolve().parents[3]
        self.cache_dir = (Path(cache_dir) if cache_dir else (self.repo_root / DEFAULT_CACHE_REL)).resolve()
        self.manifest_path = (
            Path(manifest_path) if manifest_path else (self.repo_root / DEFAULT_MANIFEST_REL)
        ).resolve()
        self.hf_repo_id = hf_repo_id or os.environ.get("VAYUMARG_HF_ARCHIVE_REPO")
        self.hf_revision = hf_revision or os.environ.get("VAYUMARG_HF_ARCHIVE_REV")
        self._explicit_external_root = Path(external_root).resolve() if external_root else None
        self.max_cache_bytes = max(0, int(max_cache_bytes))
        self._fetcher = fetcher
        self._lock = threading.RLock()
        self._in_use_paths: dict[Path, int] = {}
        self._manifest_cache: dict[str, dict[str, Any]] | None = None

    @property
    def external_root(self) -> Path | None:
        if self._explicit_external_root is not None:
            return self._explicit_external_root if self._explicit_external_root.exists() else None
        return _auto_detect_external_archive()

    @staticmethod
    def _is_restricted_mosdac(rel_posix: str, manifest_entry: dict[str, Any]) -> bool:
        if manifest_entry.get("retention_category") == "RESTRICTED_DO_NOT_UPLOAD":
            return True
        return any(rel_posix == p or rel_posix.startswith(p) for p in RESTRICTED_MOSDAC_PREFIXES)

    def _load_manifest(self) -> dict[str, dict[str, Any]]:
        if self._manifest_cache is not None:
            return self._manifest_cache
        if not self.manifest_path.exists():
            self._manifest_cache = {}
            return self._manifest_cache
        data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        entries = data.get("files", []) if isinstance(data, dict) else []
        self._manifest_cache = {
            e["relative_path"].replace("\\", "/"): e
            for e in entries
            if isinstance(e, dict) and "relative_path" in e
        }
        return self._manifest_cache

    def _safe_join(self, root: Path, rel_posix: str) -> Path:
        candidate = (root / rel_posix).resolve()
        try:
            candidate.relative_to(root)
        except ValueError as exc:
            raise PathTraversalError(f"Resolved path {candidate} escapes root {root}") from exc
        return candidate

    @contextmanager
    def pin(self, path: Path) -> Iterator[Path]:
        """Mark a resolved path as actively in use so cache eviction will not delete it."""
        resolved = path.resolve()
        with self._lock:
            self._in_use_paths[resolved] = self._in_use_paths.get(resolved, 0) + 1
        try:
            yield resolved
        finally:
            with self._lock:
                cnt = self._in_use_paths.get(resolved, 1) - 1
                if cnt <= 0:
                    self._in_use_paths.pop(resolved, None)
                else:
                    self._in_use_paths[resolved] = cnt

    def _default_hf_fetch(self, rel_posix: str, part_dest: Path, revision: str | None) -> Path:
        manifest_entry = self._load_manifest().get(rel_posix, {})
        repo_id = self.hf_repo_id or manifest_entry.get("remote_repo_id")
        if not repo_id or "<authenticated-HF-username>" in str(repo_id):
            raise OfflineAssetUnavailableError(
                f"Asset '{rel_posix}' is not present locally and VAYUMARG_HF_ARCHIVE_REPO is not configured."
            )
        try:
            from huggingface_hub import get_token, hf_hub_url  # type: ignore
            import requests  # type: ignore
        except ImportError as exc:
            raise OfflineAssetUnavailableError(
                f"Asset '{rel_posix}' is archived in '{repo_id}', but 'huggingface_hub'/'requests' is not installed."
            ) from exc

        token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_HUB_TOKEN") or get_token()

        part_dest.parent.mkdir(parents=True, exist_ok=True)
        url = hf_hub_url(
            repo_id=repo_id,
            filename=rel_posix,
            repo_type="dataset",
            revision=revision or self.hf_revision,
        )
        headers: dict[str, str] = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        existing_bytes = part_dest.stat().st_size if part_dest.is_file() else 0
        mode = "ab" if existing_bytes > 0 else "wb"
        if existing_bytes > 0:
            headers["Range"] = f"bytes={existing_bytes}-"

        try:
            with requests.get(url, headers=headers, stream=True, timeout=(20, 60)) as resp:
                if resp.status_code == 416:
                    return part_dest
                if existing_bytes > 0 and resp.status_code == 200:
                    mode = "wb"
                resp.raise_for_status()
                with part_dest.open(mode) as out_fh:
                    for chunk in resp.iter_content(chunk_size=1 << 20):
                        if chunk:
                            out_fh.write(chunk)
        except Exception as exc:
            raise OfflineAssetUnavailableError(
                f"Failed to retrieve '{rel_posix}' from private HF dataset '{repo_id}': {exc}"
            ) from exc
        return part_dest

    def evict_cache(self, reserve_bytes: int = 0) -> list[str]:
        """Evict least-recently-used cached files until cache <= max_cache_bytes - reserve_bytes."""
        with self._lock:
            if not self.cache_dir.exists():
                return []
            target_limit = max(0, self.max_cache_bytes - max(0, reserve_bytes))
            entries: list[tuple[float, int, Path]] = []
            total = 0
            for f in self.cache_dir.rglob("*"):
                if not f.is_file() or f.name.endswith(".part") or ".hf_stage" in f.parts:
                    continue
                st = f.stat()
                total += st.st_size
                entries.append((st.st_mtime, st.st_size, f.resolve()))

            if total <= target_limit:
                return []

            entries.sort(key=lambda item: item[0])  # oldest mtime first (LRU)
            evicted: list[str] = []
            for _mtime, size, path in entries:
                if total <= target_limit:
                    break
                if path in self._in_use_paths:
                    continue
                path.unlink(missing_ok=True)
                total -= size
                evicted.append(path.relative_to(self.cache_dir).as_posix())
            return evicted

    def cache_usage(self) -> dict[str, Any]:
        if not self.cache_dir.exists():
            return {"cache_dir": str(self.cache_dir), "files": 0, "bytes": 0, "max_cache_bytes": self.max_cache_bytes}
        files = [f for f in self.cache_dir.rglob("*") if f.is_file() and not f.name.endswith(".part")]
        return {
            "cache_dir": str(self.cache_dir),
            "files": len(files),
            "bytes": sum(f.stat().st_size for f in files),
            "max_cache_bytes": self.max_cache_bytes,
        }

    def _validate_candidate(
        self,
        path: Path,
        rel_posix: str,
        *,
        target_sha: str | None,
        expected_size: int | None,
        expected_product: str | None,
        expected_sensor: str | None,
        verify_hash: bool,
        location_label: str,
    ) -> Path:
        if expected_size is not None and path.stat().st_size != expected_size:
            raise HashMismatchError(
                f"{location_label} asset '{rel_posix}' size mismatch: expected {expected_size}, got {path.stat().st_size}"
            )
        if expected_product and expected_product.upper() not in rel_posix.upper() and expected_product.upper() not in path.name.upper():
            raise ResolverError(
                f"{location_label} asset '{rel_posix}' does not match expected product '{expected_product}'."
            )
        if expected_sensor and expected_sensor.upper() not in rel_posix.upper() and expected_sensor.upper() not in path.name.upper():
            raise ResolverError(
                f"{location_label} asset '{rel_posix}' does not match expected sensor '{expected_sensor}'."
            )
        if verify_hash and target_sha:
            actual = _sha256_file(path)
            if actual.lower() != target_sha.lower():
                raise HashMismatchError(
                    f"{location_label} asset '{rel_posix}' failed SHA-256 check: expected {target_sha}, got {actual}"
                )
        return path

    def resolve(
        self,
        rel_path: str | Path,
        *,
        expected_sha256: str | None = None,
        expected_size: int | None = None,
        expected_product: str | None = None,
        expected_sensor: str | None = None,
        revision: str | None = None,
        verify_hash: bool = True,
        allow_remote: bool = True,
    ) -> Path:
        """Resolve an asset locally first, then external D: archive, then private HF cache."""
        rel_posix = _normalize_rel_path(rel_path)
        manifest_entry = self._load_manifest().get(rel_posix, {})
        target_sha = expected_sha256 or manifest_entry.get("sha256")
        target_size = expected_size if expected_size is not None else manifest_entry.get("size_bytes")
        pinned_rev = revision or manifest_entry.get("remote_revision") or self.hf_revision

        # 1. Check local canonical repository path (C:)
        local_path = self._safe_join(self.repo_root, rel_posix)
        if local_path.is_file():
            return self._validate_candidate(
                local_path,
                rel_posix,
                target_sha=target_sha,
                expected_size=target_size,
                expected_product=expected_product,
                expected_sensor=expected_sensor,
                verify_hash=verify_hash,
                location_label="Local",
            )

        # 2. Check verified external archive (D:\VAYUMARG_ARCHIVE) directly without copying to C:
        ext_root = self.external_root
        if ext_root is not None:
            for bucket in ("mosdac_raw", "hf_research"):
                ext_bucket = (ext_root / bucket).resolve()
                if not ext_bucket.is_dir():
                    continue
                ext_path = self._safe_join(ext_bucket, rel_posix)
                if ext_path.is_file():
                    return self._validate_candidate(
                        ext_path,
                        rel_posix,
                        target_sha=target_sha,
                        expected_size=target_size,
                        expected_product=expected_product,
                        expected_sensor=expected_sensor,
                        verify_hash=verify_hash,
                        location_label="External",
                    )

        # 3. Check bounded on-demand cache
        cached_path = self._safe_join(self.cache_dir, rel_posix)
        if cached_path.is_file():
            try:
                self._validate_candidate(
                    cached_path,
                    rel_posix,
                    target_sha=target_sha,
                    expected_size=target_size,
                    expected_product=expected_product,
                    expected_sensor=expected_sensor,
                    verify_hash=verify_hash,
                    location_label="Cached",
                )
            except HashMismatchError:
                cached_path.unlink(missing_ok=True)
                raise
            now = time.time()
            os.utime(cached_path, (now, now))
            return cached_path

        # 4. Never fetch restricted raw MOSDAC from Hugging Face
        if self._is_restricted_mosdac(rel_posix, manifest_entry):
            raise OfflineAssetUnavailableError(
                f"Restricted raw MOSDAC asset '{rel_posix}' is not on C: and external archive drive is unavailable."
            )

        # 5. Offline / remote disabled guard
        if not allow_remote:
            raise OfflineAssetUnavailableError(
                f"Asset '{rel_posix}' is not available locally or on external archive, and remote fetching is disabled (offline mode)."
            )

        # 4. Fetch into .part temporary file, verify SHA-256, and atomically move into cache
        part_path = cached_path.with_name(cached_path.name + ".part")
        part_path.parent.mkdir(parents=True, exist_ok=True)
        fetcher = self._fetcher or self._default_hf_fetch
        fetched = Path(fetcher(rel_posix, part_path, pinned_rev))
        if not fetched.is_file():
            raise OfflineAssetUnavailableError(f"Fetcher did not produce a file for '{rel_posix}'.")

        if target_sha:
            actual = _sha256_file(fetched)
            if actual.lower() != target_sha.lower():
                fetched.unlink(missing_ok=True)
                part_path.unlink(missing_ok=True)
                raise HashMismatchError(
                    f"Downloaded asset '{rel_posix}' failed SHA-256 check: expected {target_sha}, got {actual}"
                )

        if self.max_cache_bytes > 0:
            self.evict_cache(reserve_bytes=fetched.stat().st_size)

        os.replace(fetched, cached_path)
        return cached_path


def resolve_asset(rel_path: str | Path, **kwargs: Any) -> Path:
    """Convenience wrapper around a default DataResolver instance."""
    return DataResolver().resolve(rel_path, **kwargs)
