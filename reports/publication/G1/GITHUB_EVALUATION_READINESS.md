# VAYUMARG 4.0 — GitHub Evaluation Readiness Report (Gate 9)

**Final Status:** **`G1_PUBLICATION_BLOCKED`**  
**Frozen Application Baseline:** `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967` on `research/v4-scientific-baselines` — untouched)  
**Candidate Branch:** `release/v4-github-evaluation` (`eeb662beaa0e85ddf33f6dfadaad28c1bf219094` + G1 reports commit)  
**Remote Target:** `https://github.com/XrystalAbyss/Vayumarg` (`origin/main` = `51a0a8888aa30df02e070f3511ed27c0e6878919`)

---

## 1. Exact Remaining Blockers (Why Status Is `G1_PUBLICATION_BLOCKED`)

1. **CRITICAL — Unrotated Local PostgreSQL Password (`127.0.0.1:5433`):**
   - Verification without secret logging proved that local `.env` still holds the same 8-character password previously committed in `ddcfa30` / `eb1d2c0` (`scripts/verification/inspect_p13f_audit.py`). Per project security rules, `ALTER ROLE vayumarg_user` must be executed by the maintainer locally before pushing V4 commits.
2. **CRITICAL — Secrets & Restricted INSAT Previews in Reachable 97-Commit History (`51a0a888..b843ed0`):**
   - Although `release/v4-github-evaluation` (`eeb662b`) fixed `scripts/verification/inspect_p13f_audit.py` and untracked all `34` restricted INSAT imagery PNGs/galleries in `HEAD`, a standard fast-forward push/PR from `release/v4-github-evaluation` against `origin/main` (`51a0a888`) would still upload commit `eb1d2c03` (containing the literal DB password) and the historical INSAT contact-sheet/crop PNGs into public GitHub history.
   - Note: `origin/main` (`51a0a888`) itself already contains historical V3 exposure `ec2d6cb` on GitHub.

---

## 2. Pre-Push Audit Scorecard

| Gate / Check | Result | Evidence |
|---|---|---|
| Gate 1 — Source History & Ancestry | **VERIFIED (`BLOCKED` on fast-forward)** | `origin/main` `51a0a888` is merge-base (`0` behind, `97` ahead to `rc1`). Schannel fetch error bypassed safely via OpenSSL/API read-only check. |
| Gate 2 — Publication Security | **`HEAD` CLEAN / HISTORY BLOCKED** | `HEAD` (`eeb662b`) has `0` secret tokens, `0` hardcoded DB passwords, `0` `.h5`/`.pt`/`.pkl`/`.sql`/`.env` files, and `0` tracked INSAT imagery PNGs. History `51a0a888..rc1` retains `eb1d2c03` + old INSAT PNGs; host DB password unrotated. |
| Gate 3 — README Modernization | **PASSED** | V4 architecture, decoupled Module A/B, Data Module, frozen metrics, Access Levels A/B/C, tested commands, non-INSAT screenshots, no Drive boilerplate. |
| Gate 4 — Install & Isolated Tests | **PASSED** | Isolated public-clone export: `153` tests passed (`0` failed); `uv sync --locked --dry-run` `90` pkgs; `npm ci` + `oxlint src` (`0` errors) + `vite build`; `start_vayumarg.ps1 -NoBrowser -Detach` + `/v1/health` + `stop_vayumarg.ps1`; PostGIS synthetic CI suite `23/23` passed. |
| Gate 5 — Dependency Hygiene | **PASSED** | Added missing `pillow`, `rich`, `huggingface-hub`, `httpx` (`dev`/`test`), optional `wind` (`lightgbm`, `scikit-learn`); portable CPU/CUDA `torch`/`torchvision` spec; `uv lock --no-upgrade`. |
| Gate 6 — CI Modernization | **PASSED** | 5-job least-privilege workflow in `.github/workflows/ci.yml` requiring zero private data/`D:`/HF creds. |
| Gate 7 — Evaluator Experience | **PASSED** | Root `LICENSE` (MIT code-only + 3rd-party exclusion), `SETUP.md`, `REPRODUCIBILITY.md`, `DATA_AVAILABILITY.md`, `SCIENTIFIC_LIMITATIONS.md`, `frontend/README.md`. |
| Gate 8 — Release Provenance | **PASSED** | Preserved `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967`, `752` collected / `731` passed / `21` skipped / `0` failed local suite) distinct from candidate `eeb662b`. |
| Gate 9 — Pre-Push Audit & Size | **PASSED** | Tracked repo trimmed from `78.55 MB` (`1,941` files) by untracking `34` INSAT PNGs (`68.38 MB` pre-G1 docs, max file `3.38 MB`). `173` checked Markdown links: `0` broken. |

---

## 3. Recommended Publication Plan (Requires Owner Action Only)

1. **Step 1 (Owner — Security Prerequisite):** Rotate the local PostgreSQL password for `vayumarg_user` on `127.0.0.1:5433` per [P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md](../../v3/P1_1R_S_CREDENTIAL_EXPOSURE_ASSESSMENT.md) §4 (`ALTER ROLE vayumarg_user WITH PASSWORD ...`) and update local `.env`.
2. **Step 2 (Owner — Clean Public Snapshot PR without Secret History):** To prevent `eb1d2c03` and historical INSAT PNG blobs from entering public GitHub while preserving `research/v4-scientific-baselines` (`b843ed0`) locally, create a single-commit squashed branch on top of `origin/main` (`51a0a888`) using the sanitized `release/v4-github-evaluation` tree:
   ```powershell
   git checkout -b publish/v4-clean-snapshot 51a0a8888aa30df02e070f3511ed27c0e6878919
   git checkout release/v4-github-evaluation -- .
   git commit -m "feat(v4): publish sanitized VAYUMARG 4.0 research evaluation release (from rc1 b843ed0)"
   # Verify security_scan_diff (net diff = commit diff) passes with 0 alerts, then open PR to main.
   ```
3. **Step 3 (Optional History Purge on GitHub):** If removing pre-V4 V3 commit `ec2d6cb` from public `origin/main` is also desired, coordinate `git filter-repo` + force-push with collaborators.
4. **No remote push, no force-push, and no tag modification were executed in Phase G1.**
