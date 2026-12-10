"""Gate 1: Instrument a live MOSDAC download of ONE eligible granule without logging secrets."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO))

from scripts.d0.mosdac_batch_acquire import load_credentials_from_env_or_file  # noqa: E402

TOKEN_URL = "https://mosdac.gov.in/download_api/gettoken"
DOWNLOAD_URL = "https://mosdac.gov.in/download_api/download"
LOGOUT_URL = "https://mosdac.gov.in/download_api/logout"

GID = "7807766"
IDENT = "3RIMG_06NOV2019_1458_L1C_SGP_V01R00.h5"


def probe() -> dict:
    user, pwd = load_credentials_from_env_or_file()
    if not user or not pwd:
        return {"error": "missing_credentials"}

    r_tok = requests.post(TOKEN_URL, json={"username": user, "password": pwd}, timeout=30)
    tok_status = r_tok.status_code
    if tok_status != 200:
        return {"token_status": tok_status, "error": "token_failed"}
    access_token = r_tok.json().get("access_token", "")
    headers = {"Authorization": f"Bearer {access_token}"}

    # 1. Probe Range support with bytes=0-1023
    r_rng = requests.get(
        DOWNLOAD_URL,
        headers={**headers, "Range": "bytes=0-1023"},
        params={"id": GID},
        stream=True,
        timeout=(15, 60),
        allow_redirects=True,
    )
    rng_info = {
        "status_code": r_rng.status_code,
        "redirects": [h.status_code for h in r_rng.history],
        "final_url_host": requests.utils.urlparse(r_rng.url).netloc,
        "final_url_path": requests.utils.urlparse(r_rng.url).path,
        "content_length": r_rng.headers.get("Content-Length"),
        "content_range": r_rng.headers.get("Content-Range"),
        "accept_ranges": r_rng.headers.get("Accept-Ranges"),
        "transfer_encoding": r_rng.headers.get("Transfer-Encoding"),
        "etag": r_rng.headers.get("ETag"),
        "last_modified": r_rng.headers.get("Last-Modified"),
        "content_disposition_present": "Content-Disposition" in r_rng.headers,
    }
    r_rng.close()

    # 2. Stream full response and time interruption/completion
    t0 = time.time()
    bytes_rx = 0
    exc_str = None
    resp = requests.get(
        DOWNLOAD_URL,
        headers=headers,
        params={"id": GID},
        stream=True,
        timeout=(15, 120),
        allow_redirects=True,
    )
    full_headers = {
        "status_code": resp.status_code,
        "content_length": resp.headers.get("Content-Length"),
        "accept_ranges": resp.headers.get("Accept-Ranges"),
        "transfer_encoding": resp.headers.get("Transfer-Encoding"),
        "connection": resp.headers.get("Connection"),
    }
    part_path = REPO / "data/raw/satellite/insat/p15e_1" / (IDENT + ".probe.part")
    try:
        with part_path.open("wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
                    bytes_rx += len(chunk)
    except Exception as e:
        exc_str = f"{type(e).__name__}: {e}"
    elapsed = round(time.time() - t0, 2)
    resp.close()

    try:
        requests.post(LOGOUT_URL, json={"username": user}, timeout=15)
    except Exception:
        pass

    return {
        "granule_id": GID,
        "identifier": IDENT,
        "token_status": tok_status,
        "range_probe": rng_info,
        "full_stream_headers": full_headers,
        "bytes_received": bytes_rx,
        "elapsed_sec": elapsed,
        "exception": exc_str,
        "probe_part_path": str(part_path.relative_to(REPO)),
    }


if __name__ == "__main__":
    out = probe()
    print(json.dumps(out, indent=2))
