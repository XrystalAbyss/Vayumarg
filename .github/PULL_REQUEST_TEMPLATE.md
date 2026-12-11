## Summary

Describe the documentation, test, tooling, or code change concisely.

## Verification & Governance Checklist

- [ ] Isolated public unit/contract tests pass ([docs/REPRODUCIBILITY.md](../docs/REPRODUCIBILITY.md))
- [ ] Frontend `npx oxlint src` and `npm run build` succeed (`0` errors)
- [ ] `python scripts/maintenance/docs_index.py verify` passes (`0` broken active links)
- [ ] `git diff --check` is clean
- [ ] Confirmed zero credentials, tokens, `.env` files, database dumps, `.h5`/`.pt`/`.pkl` binaries, raw MOSDAC files, or INSAT imagery screenshots are staged
- [ ] Confirmed Module A / Module B decoupling, `1-min` vs `3-min` wind convention separation, and frozen scientific evidence remain unmodified
