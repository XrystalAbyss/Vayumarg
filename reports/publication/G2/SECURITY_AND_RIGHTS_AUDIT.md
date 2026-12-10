# VAYUMARG 4.0 — Security & Data Rights Audit (Gate 8 & Policy Compliance)

**Snapshot Branch:** `publish/v4-github-evaluation` (constructed directly on `origin/main` `51a0a8888aa30df02e070f3511ed27c0e6878919`)  
**Frozen Local Baseline:** `b843ed0c934433ab7e1f7d92715dec6d06d5c967` (`v4.0.0-research-demo-rc1`)

---

## 1. Newly Reachable Snapshot History Scan (`origin/main..80a0cdb`)

- **Reachable Objects:** `1,689` objects in `origin/main..publish/v4-github-evaluation` (`0` behind `origin/main`, `1` pre-report snapshot commit ahead).
- **Historical V4 Development Commits Excluded:** Commits `51a0a888..b843ed0` (including `ddcfa30` / `eb1d2c0` containing the literal 8-char DSN password in `inspect_p13f_audit.py` and commits carrying `34` restricted INSAT PNGs) were **NOT** merged or cherry-picked onto `publish/v4-github-evaluation`.
- **Newly Introduced Secrets / Disallowed Extensions:**
  - `Bad/binary extensions (.h5, .pt, .pkl, .sql, .env, .key, .pem, .sqlite)`: **`0`**
  - `Restricted INSAT imagery contact sheets / crop previews`: **`0`** (`34` untracked from Git index cleanly)
  - `New API keys, HF tokens, GitHub PATs, private keys, or hardcoded DB DSNs`: **`0`** (`9` hits in `security_scan_diff` were strictly CI ephemeral container fixture `ci_ephemeral_test_password`, unreachable test URI `bad:bad@127.0.0.1:59999`, and `os.getenv` `{pwd}` f-strings).

---

## 2. Explicit Disclosure: Unresolved Historical Database Credential Risk

- **Status:** **ACKNOWLEDGED UNRESOLVED RISK (Maintainer Deferred Rotation)**
- **Details:** A historical PostgreSQL development password was exposed in earlier V3 history (`ec2d6cb`, already on `origin/main`, documented in [P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md](../../v3/P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md)). By maintainer directive, local `.env` / PostgreSQL role rotation (`ALTER ROLE`) was **deferred** during G2 documentation and snapshot preparation.
- **Boundary Controls Retained:** PostgreSQL/PostGIS remains bound strictly to loopback `127.0.0.1:5433`, no secret was reproduced in code/docs/reports, zero newly introduced secrets exist in `publish/v4-github-evaluation`, and [SECURITY.md](../../../SECURITY.md) transparently documents the constraint without claiming credential remediation.

---

## 3. Intellectual Property & Licensing Status

- **Codebase:** [LICENSE](../../../LICENSE) (MIT License scoped solely to VAYUMARG code, scripts, and authored documentation).
- **Third-Party Exclusions:** Explicit exclusion notices prevent MIT terms from applying to ISRO/MOSDAC INSAT-3DR products, TCIR/NTU, NASA Competition data, IBTrACS/JTWC/IMD tracks, or trained model weights.
