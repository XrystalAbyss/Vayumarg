# Contributing to VAYUMARG 4.0

Contributions to documentation, test coverage, and tooling improvements are welcome provided they preserve VAYUMARG's scientific contracts and data-governance boundaries.

---

## 1. Local Development Setup

```bash
# Python environment (locked CUDA 12.4 via uv, or CPU pip fallback — see docs/SETUP.md)
uv sync --locked --extra dev --extra wind
# OR CPU evaluation install:
# python -m venv .venv && source .venv/bin/activate
# pip install -e ".[dev,test]" --extra-index-url https://download.pytorch.org/whl/cpu

# Frontend
cd frontend
npm ci
npx oxlint src
npm run build
cd ..
```

---

## 2. Verification Commands Before Opening a Pull Request

1. **Public isolated unit & scientific-contract tests:**
   See the exact reproducible suite in [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md).
2. **Backend lint / diff hygiene:**
   ```bash
   ruff check src tests
   git diff --check
   ```
3. **Frontend lint & typecheck build:**
   ```bash
   cd frontend && npx oxlint src && npm run build
   ```
4. **Documentation link integrity:**
   ```bash
   python scripts/maintenance/docs_index.py verify
   ```

---

## 3. Non-Negotiable Repository Rules

- **Preserve Decoupling:** Module B (Track & Future Wind) must never depend on Module A (Satellite Vision).
- **Preserve Wind Standards:** Keep `1-min` sustained wind (`JTWC` / `USA_WIND`) strictly separated from `3-min` sustained wind (`IMD` / `NEWDELHI_WIND`). Never apply the `0.88` factor.
- **No Restricted Assets or Secrets:** Never commit `.env` files, credentials, `.h5`/`.pt`/`.pkl`/`.sql` binaries, raw MOSDAC granules, or rendered INSAT imagery previews.
- **No Unapproved Alterations to Frozen Evidence:** Do not mutate frozen M5A/M5B/M4B metrics, production checkpoint manifests, or `v4.0.0-research-demo-rc1` evidence.
