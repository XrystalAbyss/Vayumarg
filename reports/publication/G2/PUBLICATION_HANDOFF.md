# VAYUMARG 4.0 — GitHub Publication Handoff & Safe PR Plan (Gate 10)

**Final Status:** **`G2_EVALUATION_SNAPSHOT_READY`**  
**Public GitHub Repository:** `https://github.com/XrystalAbyss/Vayumarg`  
**Remote Default Branch (`main`):** `51a0a8888aa30df02e070f3511ed27c0e6878919`  
**Safe Snapshot Branch:** `publish/v4-github-evaluation` (direct descendant of `origin/main` `51a0a888`)  
**Source Baseline Reference (Untouched Locally):** `v4.0.0-research-demo-rc1` at `b843ed0c934433ab7e1f7d92715dec6d06d5c967` (`research/v4-scientific-baselines`)  
**Private Hugging Face Archive:** `https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive` (`private=True`, data rev `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`, README card `a857cf0d5265fe77abb6dc50661322e8a2a3a752`)

---

## 1. Recommended GitHub Repository Metadata (Gate 7)

Configure manually in GitHub Repository Settings (`About`) once ready:
- **Description:** `AI-powered tropical cyclone analysis, intensity estimation and short-range forecasting for the North Indian Ocean.`
- **Topics:** `tropical-cyclones`, `machine-learning`, `deep-learning`, `satellite-imagery`, `computer-vision`, `meteorology`, `forecasting`, `remote-sensing`, `fastapi`, `pytorch`
- **Website / Data Card Link:** Do not point unauthenticated users to broken endpoints; link repository documentation tabs cleanly.
- **License Display:** `MIT` (scoped cleanly to source code/docs via root `LICENSE`).
- **PR Template & Security Policy:** Enabled automatically via `.github/PULL_REQUEST_TEMPLATE.md` and `SECURITY.md`.

---

## 2. Exact Safe Publication & Pull Request Plan (Zero History Leakage, Zero Force Push)

**IMPORTANT:** Never push `research/v4-scientific-baselines` (`b843ed0`), tag `v4.0.0-research-demo-rc1`, or branch `release/v4-github-evaluation` (`e2fd179`) to GitHub—their history contains commit `eb1d2c03` and historical INSAT PNGs. Push **ONLY** `publish/v4-github-evaluation`:

```powershell
# 1. Verify ancestry and cleanly inspect commit count ahead of origin/main
git rev-list --left-right --count origin/main...publish/v4-github-evaluation
# Expected: 0   2 (pre-report snapshot 80a0cdb + G2 final audit commit)

# 2. Push ONLY the sanitized snapshot branch (never force-push, never push rc1 tag/branch)
git -c http.sslBackend=openssl push -u origin publish/v4-github-evaluation
```

3. Open a **Pull Request** on GitHub from `publish/v4-github-evaluation` -> `main` (verify all 5 GitHub Actions workflows in `.github/workflows/ci.yml` pass remotely).
4. Merge via standard fast-forward or squash merge on GitHub UI (**never force-push `main`**), and optionally create a GitHub Release after CI goes green noting that model weights and datasets reside separately in external/private archives.
5. **Post-Publish Security Action (Maintainer Responsibility):** Rotate the local PostgreSQL password for `vayumarg_user` on `127.0.0.1:5433` when scheduling host maintenance, and consider purging historical pre-V4 commit `ec2d6cb` on `origin/main` if public repository history cleanup is desired later.
