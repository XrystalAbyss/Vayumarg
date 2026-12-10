# VAYUMARG 3.0 — P1.5B Phase A Check-point (prep-only, no download)

## Worktree and commit
- Worktree: `C:\Users\astra\Desktop\Project\Vayumarg_p13e`
- Branch: `feat/v3-p15b-insat-expansion`
- HEAD: `6f6541e` `research(p15b): deduplicate approved INSAT pilot and budget first validation batch`
- Do not modify main checkout `C:\Users\astra\Desktop\Project\Vayumarg`.

## Repository status
- `git status --short --branch`: `## feat/v3-p15b-insat-expansion` (clean)
- Tracked `data/raw/.gitkeep` restored after local setup; `uv.lock` restored to HEAD after env probes.

## Python environment
- Python 3.12.10 under project `.venv` (created by `uv run`).
- Preflight test run in the project `.venv`: first `uv run python -m pytest ... -q` failed with `No module named pytest`; rerunning with `--with pytest` gave
  `uv run --with pytest python -m pytest tests/unit/test_p15b_discovery.py tests/unit/test_p15b_pilot_manifest.py tests/unit/test_mosdac_security.py -q` -> `18 passed, 1 warning`.
- Pre-flight imports: `vayumarg.core.config`, `mosdac_client`, `downloader`, `hashing`, `quality.validator` OK.
- `PIL` not installed in base env; not needed for Phase A.

## Manifest verification
- `data/manifests/p15b_download_manifest.json`
- Manifest status: `PLANNING_ONLY_NOT_AUTHORIZED_FOR_DOWNLOAD`
- Products: `3RIMG_L1C_SGP`, `platform: INSAT-3DR`
- First validation batch: 60 records; 20 Ockhi, 20 Titli, 20 Kyarr
- Unique granule identifiers: 60
- Unique provider `gId`: 60
- Sum provider size: `3167 MB` (`3.09 GB`)
- Missing enclosure links: 0
- All first-batch records: `download_authorized=False`, `downloaded=False`
- Approved storms: only Ockhi, Titli, Kyarr.

## Storage and disk space
- `df -h /c`: 149 GB available (148.6 GB); owner tolerance of ~150 GB is current.
- Required free reserve: 40 GB.
- Destination prepared (Git-ignored): `data/raw/satellite/insat/p15b/`.
- `data/raw` now a real directory in this worktree, not the protected main checkout.

## MOSDAC auth
- No credentials requested, stored or logged.
- Search-only path is ready: `MOSDAC_SEARCH_URL=https://mosdac.gov.in/apios/datasets.json`.
- Authenticated download path is the official `mdapi.py` client; requires owner authentication and remains outside this repository.
- No token, cookie or session content was captured.

## Next executable gate
- Pause for owner approval of the 60-file, 3.09 GB first validation batch.
- Do not begin network transfer until explicit owner approval is obtained.
