# VAYUMARG 4.0 — History & Publication Security Audit (Gate 1 & Gate 2)

**Candidate Branch:** `release/v4-github-evaluation` (at `eeb662beaa0e85ddf33f6dfadaad28c1bf219094`)  
**Frozen Local Baseline:** `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967`, preserved untouched)  
**Remote Default Branch:** `origin/main` (`51a0a8888aa30df02e070f3511ed27c0e6878919`)

---

## 1. Branch Ancestry & History Assessment

- `origin/main` (`51a0a8888aa30df02e070f3511ed27c0e6878919`) is the direct merge-base of `b843ed0c934433ab7e1f7d92715dec6d06d5c967` (`0` commits behind, `97` commits ahead at `rc1`, `98+` commits on `release/v4-github-evaluation`).
- `git -c http.sslBackend=openssl ls-remote origin heads/main` and GitHub REST API verified `51a0a8888aa30df02e070f3511ed27c0e6878919` on `main`. Default Windows Schannel failed `git fetch` (`SEC_E_UNTRUSTED_ROOT`), so no remote mutations were performed.
- Neither force-push nor silent history rewrite was performed.

---

## 2. Historical Exposures vs. Current Candidate Working Tree

### A. Reachable History Findings (CRITICAL BLOCKERS if raw 97-commit history is pushed)
1. **Unrotated Local PostgreSQL Password (`UNROTATED_COMPROMISED_CREDENTIAL` — BLOCKER 1):**
   - Non-printing byte checks against `.env` confirmed that the active `POSTGRES_PASSWORD` on `127.0.0.1:5433` matches the literal 8-character password previously committed in `ddcfa30` and `eb1d2c0` (`scripts/verification/inspect_p13f_audit.py` line 7).
   - Historical rotation recommended in [P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md](../../v3/P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md) has **not** yet been executed by the host database administrator.
2. **Literal Password in Reachable `origin/main..rc1` History (`eb1d2c03` — BLOCKER 2):**
   - Running `security_scan_diff.py` logic commit-by-commit across `51a0a888..rc1` detected `Commit eb1d2c03: Credential detected (Database URL with Password) with length 8 chars` (`scripts/verification/inspect_p13f_audit.py`).
   - Additionally, `ec2d6cb`..`51a0a888` on `origin/main` already carries historical V3 PostgreSQL exposure history (documented in `P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md`).
3. **Restricted INSAT Imagery & Large Blobs in Reachable History (`51a0a888..rc1`):**
   - Reachable history (`51a0a888..b843ed0`) contains `34` tracked PNG previews/contact sheets of ISRO/MOSDAC INSAT-3DR imagery (`reports/v3/p15c_derived/p15c_channel_gallery.png` 2.39 MB, `reports/scientific/v4_3b/insat_multichannel_contact_sheet.png` 1.24 MB, and 32 INSAT UI crop screenshots), plus `16` blobs $\ge 1\text{ MB}$ across history.

### B. Current Candidate Tree (`release/v4-github-evaluation` `eeb662b`) Remediation Status
- **Credentials & Tokens:**
  - `scripts/verification/inspect_p13f_audit.py` fixed in `eeb662b` to read `os.getenv("DATABASE_URL") or settings.DATABASE_URL` (zero hardcoded credentials in tracked `HEAD` text files).
  - Net diff vs `origin/main` contains zero HF (`hf_*`), GitHub (`ghp_*`/`gho_*`), AWS (`AKIA*`), or private-key literals (`0` token matches across `1,924` tracked files in CI scan). Note: `.github/workflows/ci.yml` uses ephemeral container string `ci_ephemeral_test_password`, `scripts/e2_1/run_e2_1_verification.py` uses unreachable `bad:bad@127.0.0.1:59999`, and 5 legacy P1.3 scripts use safe f-string `{pwd}` interpolation (`os.getenv`).
  - `scripts/backup/secret_scan.py` reported `13` false-positive matches on negative test fixtures (`wrong_password`, `test_password`, `definitely_wrong`) and `password: ` prompt text; it previously missed the DSN format fixed by `security_scan_diff.py`.
- **Restricted Data, Weights, Dumps & Imagery:**
  - Zero `.h5`, `.hdf5`, `.nc`, `.pt`, `.pth`, `.pkl`, `.ckpt`, `.sql`, `.sqlite`, `.env`, or `.part` files are tracked on `release/v4-github-evaluation`.
  - All `34` restricted INSAT imagery galleries/screenshots were untracked via `git rm --cached` in `eeb662b` and added to `.gitignore`, while remaining preserved on local storage.
- **Residual Metadata & Path References (Non-Secret Provenance Notes):**
  - Historical audit reports/manifests contain Windows workstation paths (`C:\Users\astra`, `420` hits) and maintainer email `goyalishaan@gmail.com` (`reports/v3/P1_DRIVE_3_*`, `P1_GIT_1_*`, `checkpoint_cloud_registry*.json`) plus public MOSDAC OpenSearch API contact `admin@mosdac.gov.in` (`17` `reports/v3/p15b_evidence/catalog_pages/*.json` files). No API tokens, session cookies, or active passwords exist in tracked files on `release/v4-github-evaluation` `eeb662b`.
