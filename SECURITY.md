# Security Policy

## Scope & Research Status

VAYUMARG 4.0 (`v4.0.0-research-demo-rc1`) is a local research and retrospective demonstration platform (`HUMAN_ACCEPTANCE_DEFERRED`), **not** a hosted multi-user SaaS product or operational cyclone-warning service.

- The FastAPI server binds to loopback (`127.0.0.1:8000`) by default.
- The Docker PostgreSQL/PostGIS database (`vayumarg-postgis`) binds strictly to loopback (`127.0.0.1:5433`).
- Restricted ISRO/MOSDAC raw granules (`350` files on external `D:` only) and binary checkpoints are excluded from public GitHub; on-demand `DataResolver` restoration from Hugging Face (`XrystalAbyss/Vayumarg-Research-Archive`) enforces restricted-prefix blocks for raw MOSDAC and never stores credentials in the repository.

---

## Known Unresolved Historical Risk

- A historical local PostgreSQL development credential was previously exposed in earlier development commit history (audit documented in [reports/v3/P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md](reports/v3/P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md), without reproducing any secret).
- Rotation of the host local database credential remains **explicitly deferred** by the repository maintainer and is tracked as an unresolved local risk rather than a closed remediation. Any deployment beyond a loopback workstation must assign fresh high-entropy credentials via untracked `.env` configuration before startup.

---

## Reporting a Vulnerability

If you discover a security issue, credential exposure, path-traversal defect, or data-governance leak in this repository:

1. **Do not open a public GitHub Issue** containing exploit payloads, credentials, or restricted satellite files.
2. Contact the repository maintainer privately via GitHub security advisories (`https://github.com/XrystalAbyss/Vayumarg/security/advisories/new`) or private maintainer contact channels.
3. Include affected file paths, reproduction steps, and impact scope.
