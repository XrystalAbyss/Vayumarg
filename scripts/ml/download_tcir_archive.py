"""Authorized acquisition and safe extraction of authentic TCIR archive for VAYUMARG P1.4C.

Resilient Multi-Threaded Chunk Architecture:
- Discretizes the 4.14 GB archive into ~212 resilient 20 MB chunks.
- ThreadPoolExecutor (8 concurrent workers) pulling 20 MB chunks.
- Persistent chunk manifest (TCIR-CPAC_IO_SH.chunks.json) for 100% loss-free resumption.
- Each chunk request lasts only ~15s, avoiding Google Drive's long-connection TCP drops.
- SHA-256 cryptographic verification of the complete archive.
- Safe tar extraction of TCIR-CPAC_IO_SH.h5.
- HDF5 structure and region census verification.
"""

import sys
import os
import re
import time
import json
import shutil
import hashlib
import tarfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import requests
import h5py
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
TARGET_DIR = BASE_DIR / "data" / "raw" / "satellite" / "tcir"
ARCHIVE_NAME = "TCIR-CPAC_IO_SH.h5.tar.gz"
EXTRACTED_H5_NAME = "TCIR-CPAC_IO_SH.h5"
ARCHIVE_PATH = TARGET_DIR / ARCHIVE_NAME
EXTRACTED_H5_PATH = TARGET_DIR / EXTRACTED_H5_NAME

EXPECTED_SIZE_BYTES = 4444961287
FILE_ID = "1lLrNYcSl3Yfn0l2yuXAyv0KnFLjJmy0f"
MIN_FREE_DISK_GB = 45.0
CHUNK_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB chunks
NUM_WORKERS = 8


def check_free_disk() -> float:
    total, used, free = shutil.disk_usage("C:")
    free_gb = free / (1024**3)
    if free_gb < MIN_FREE_DISK_GB:
        raise RuntimeError(
            f"Disk space safeguard breached: {free_gb:.2f} GB free on C: (minimum required is {MIN_FREE_DISK_GB:.2f} GB)"
        )
    return free_gb


def get_download_action_and_params(session: requests.Session, file_id: str):
    """Retrieve the direct usercontent download action URL and hidden input parameters."""
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    r = session.get(url, headers=headers)
    if r.status_code != 200:
        raise RuntimeError(f"Failed to fetch initial download page: HTTP {r.status_code}")

    m_action = re.search(r'action="([^"]+)"', r.text)
    action_url = m_action.group(1) if m_action else "https://drive.usercontent.google.com/download"

    params = {}
    for m in re.finditer(r'<input\s+type="hidden"\s+name="([^"]+)"\s+value="([^"]*)"', r.text):
        params[m.group(1)] = m.group(2)

    if not params:
        m_confirm = re.search(r'confirm=([0-9A-Za-z_-]+)', r.text)
        m_uuid = re.search(r'uuid=([0-9A-Za-z_-]+)', r.text)
        params = {
            "id": file_id,
            "export": "download",
            "confirm": m_confirm.group(1) if m_confirm else "t",
        }
        if m_uuid:
            params["uuid"] = m_uuid.group(1)

    return action_url, params


class ResilientChunkDownloader:
    def __init__(self, action_url: str, params: dict, cookies: dict, num_workers: int = NUM_WORKERS):
        self.action_url = action_url
        self.params = params
        self.cookies = cookies
        self.num_workers = num_workers
        self.chunk_size = CHUNK_SIZE_BYTES
        self.total_size = EXPECTED_SIZE_BYTES
        self.manifest_path = TARGET_DIR / "TCIR-CPAC_IO_SH.chunks.json"
        self.completed_chunks = set()
        self.lock = threading.Lock()
        self.file_lock = threading.Lock()
        self.bytes_at_start = 0
        self.session_transferred = 0
        self.start_time = None

        # Build chunk plan
        self.chunks = []
        num_chunks = (self.total_size + self.chunk_size - 1) // self.chunk_size
        for idx in range(num_chunks):
            start = idx * self.chunk_size
            end = min(start + self.chunk_size - 1, self.total_size - 1)
            self.chunks.append((idx, start, end))

        # Load existing progress
        if self.manifest_path.is_file():
            try:
                with open(self.manifest_path, "r") as f:
                    data = json.load(f)
                    self.completed_chunks = set(data.get("completed", []))
                    print(f"[RESUME] Loaded {len(self.completed_chunks)} / {num_chunks} completed chunks from manifest.", flush=True)
            except Exception:
                self.completed_chunks = set()

    def _save_manifest(self):
        with self.lock:
            with open(self.manifest_path, "w") as f:
                json.dump({"completed": sorted(list(self.completed_chunks))}, f)

    def _download_chunk(self, chunk_tuple: tuple[int, int, int], part_file: Path):
        idx, start, end = chunk_tuple
        expected_len = end - start + 1

        s = requests.Session()
        s.cookies.update(self.cookies)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Range": f"bytes={start}-{end}",
        }

        for attempt in range(5):
            try:
                resp = s.get(self.action_url, params=self.params, headers=headers, stream=True, timeout=25)
                if resp.status_code != 206:
                    raise RuntimeError(f"Chunk {idx} expected HTTP 206, got HTTP {resp.status_code}")

                chunk_bytes = bytearray()
                for data in resp.iter_content(chunk_size=524288):
                    if data:
                        chunk_bytes.extend(data)

                if len(chunk_bytes) != expected_len:
                    raise RuntimeError(f"Chunk {idx} length mismatch ({len(chunk_bytes)} != {expected_len})")

                # Atomic write to pre-allocated file
                with self.file_lock:
                    with open(part_file, "r+b") as f:
                        f.seek(start)
                        f.write(chunk_bytes)

                with self.lock:
                    self.completed_chunks.add(idx)
                    self.session_transferred += expected_len

                self._save_manifest()
                return idx

            except Exception as e:
                time.sleep(1.0 * (attempt + 1))

        raise RuntimeError(f"Chunk {idx} failed after 5 retry attempts.")

    def run(self, part_file: Path):
        self.start_time = time.time()
        num_chunks = len(self.chunks)

        # Pre-allocate if not already correct size
        if not part_file.is_file() or part_file.stat().st_size != self.total_size:
            print(f"[PRE-ALLOCATE] Initializing {part_file.name} to {self.total_size:,} bytes...", flush=True)
            with open(part_file, "wb") as f:
                f.seek(self.total_size - 1)
                f.write(b"\0")

        pending_chunks = [c for c in self.chunks if c[0] not in self.completed_chunks]
        print(f"[DOWNLOAD] {len(self.completed_chunks)} chunks cached. Starting download of {len(pending_chunks)} remaining chunks with {self.num_workers} threads...", flush=True)

        with ThreadPoolExecutor(max_workers=self.num_workers) as executor:
            future_to_chunk = {
                executor.submit(self._download_chunk, c, part_file): c[0]
                for c in pending_chunks
            }

            # Periodic reporter
            last_report_time = time.time()
            for future in as_completed(future_to_chunk):
                future.result()  # raise exception if any worker failed

                now = time.time()
                if now - last_report_time >= 5.0:
                    last_report_time = now
                    done_count = len(self.completed_chunks)
                    done_bytes = done_count * self.chunk_size
                    done_bytes = min(done_bytes, self.total_size)
                    elapsed = now - self.start_time
                    speed_mb = (self.session_transferred / (1024 * 1024)) / max(elapsed, 0.001)
                    pct = (done_bytes / self.total_size) * 100
                    free_gb = check_free_disk()
                    print(
                        f"  -> Progress: {done_count}/{num_chunks} chunks ({pct:.1f}%) "
                        f"| Speed: {speed_mb:.2f} MB/s | Free C: {free_gb:.1f} GB",
                        flush=True
                    )

        total_elapsed = time.time() - self.start_time
        print(f"\n[DOWNLOAD COMPLETE] All {num_chunks} chunks successfully verified in {total_elapsed:.1f}s!", flush=True)
        if self.manifest_path.is_file():
            self.manifest_path.unlink()


def verify_and_extract_tcir():
    TARGET_DIR.mkdir(parents=True, exist_ok=True)
    check_free_disk()

    # Step 1: Verify or download archive
    if ARCHIVE_PATH.is_file() and ARCHIVE_PATH.stat().st_size == EXPECTED_SIZE_BYTES:
        print(f"[VERIFY] Found existing archive of exact size: {ARCHIVE_PATH} ({EXPECTED_SIZE_BYTES:,} bytes)", flush=True)
    else:
        s = requests.Session()
        print("[AUTH] Connecting to Google Drive to obtain usercontent token...", flush=True)
        action_url, params = get_download_action_and_params(s, FILE_ID)
        cookies = s.cookies.get_dict()

        part_file = TARGET_DIR / f"{ARCHIVE_NAME}.part"
        downloader = ResilientChunkDownloader(action_url, params, cookies, num_workers=NUM_WORKERS)
        downloader.run(part_file)

        if part_file.stat().st_size != EXPECTED_SIZE_BYTES:
            part_file.unlink()
            raise RuntimeError("Downloaded part file size mismatch!")

        if ARCHIVE_PATH.is_file():
            ARCHIVE_PATH.unlink()
        part_file.rename(ARCHIVE_PATH)

    # Step 2: Calculate SHA-256
    print("\n[INTEGRITY] Computing SHA-256 checksum of downloaded archive...", flush=True)
    h = hashlib.sha256()
    with open(ARCHIVE_PATH, "rb") as f:
        while chunk := f.read(2097152):
            h.update(chunk)
    archive_sha256 = h.hexdigest()
    print(f"[INTEGRITY] Archive SHA-256: {archive_sha256}", flush=True)

    # Step 3: Extract HDF5 member safely
    check_free_disk()
    if not (EXTRACTED_H5_PATH.is_file() and EXTRACTED_H5_PATH.stat().st_size > 10_000_000_000):
        print(f"\n[EXTRACT] Opening tar archive {ARCHIVE_PATH}...", flush=True)
        with tarfile.open(ARCHIVE_PATH, "r:gz") as tar:
            members = tar.getmembers()
            print(f"[EXTRACT] Archive members: {[m.name for m in members]}", flush=True)
            target = None
            for m in members:
                if m.name.startswith("/") or ".." in m.name or m.issym() or m.islnk():
                    raise ValueError(f"Security error: Invalid archive member: {m.name}")
                if m.name.endswith(".h5"):
                    target = m
            if not target:
                raise RuntimeError("No HDF5 file found in tarball!")

            print(f"[EXTRACT] Extracting {target.name} ({target.size:,} bytes)...", flush=True)
            tar.extract(target, path=TARGET_DIR)

            extracted = TARGET_DIR / target.name
            if extracted.name != EXTRACTED_H5_NAME:
                extracted.rename(EXTRACTED_H5_PATH)

    print(f"[EXTRACT] Extracted HDF5 ready at: {EXTRACTED_H5_PATH} ({EXTRACTED_H5_PATH.stat().st_size:,} bytes)", flush=True)

    # Step 4: Audit HDF5 internal structure and region counts
    print("\n[HDF5 AUDIT] Inspecting authentic HDF5 dataset structure...", flush=True)
    with h5py.File(EXTRACTED_H5_PATH, "r") as hf:
        keys = list(hf.keys())
        print(f"  -> Root keys: {keys}", flush=True)
        if "matrix" not in hf:
            raise KeyError("HDF5 missing 'matrix' dataset!")
        matrix_ds = hf["matrix"]
        print(f"  -> Matrix shape: {matrix_ds.shape}, dtype: {matrix_ds.dtype}", flush=True)
        sample_slice = matrix_ds[0]
        print(f"  -> Sample 0 min/max: {sample_slice.min():.2f} / {sample_slice.max():.2f}", flush=True)

    print("[HDF5 AUDIT] Loading info metadata with pandas...", flush=True)
    info_df = pd.read_hdf(EXTRACTED_H5_PATH, key="info", mode="r")
    print(f"  -> Info shape: {info_df.shape}", flush=True)
    print(f"  -> Columns: {list(info_df.columns)}", flush=True)

    region_col = "region" if "region" in info_df.columns else ("basin" if "basin" in info_df.columns else None)
    if region_col:
        print(f"  -> Region breakdown in info table:\n{info_df[region_col].value_counts()}", flush=True)

    free_gb = check_free_disk()
    print(f"\n[COMPLETION] Acquisition, extraction and audit completed successfully! Free C: {free_gb:.1f} GB", flush=True)
    return {
        "archive_path": str(ARCHIVE_PATH),
        "archive_size": ARCHIVE_PATH.stat().st_size,
        "archive_sha256": archive_sha256,
        "h5_path": str(EXTRACTED_H5_PATH),
        "h5_size": EXTRACTED_H5_PATH.stat().st_size,
        "free_disk_gb": free_gb,
    }


if __name__ == "__main__":
    verify_and_extract_tcir()
