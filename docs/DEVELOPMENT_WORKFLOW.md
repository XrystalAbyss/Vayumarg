# VAYUMARG 3.0 — DEVELOPMENT & VERIFICATION WORKFLOW

## 1. Environment Setup & Tooling

```bash
# Verify Python version (must be 3.12.10)
python --version

# Use uv for package and dependency management
uv pip install -r requirements.txt
uv pip install -e .

# Run test suite
pytest tests/unit -v
```

---

## 2. Pre-Commit Verification Checklist

Before creating any commit or submitting changes for review:
1. **Dependency Integrity:** Verify `pyproject.toml`, `requirements.txt`, and `uv.lock` are synchronized.
2. **Model Immutability:** Verify that no `.pt` files in `models/vayumarg/` have been modified or overwritten.
3. **Causality Guards:** Verify that all forecasting code honors anti-leakage invariants (`validate_operational_causality`).
4. **Automated Tests:** Ensure all unit tests in `tests/unit/` pass cleanly without errors.
5. **Path Portability:** Ensure all scripts and documentation use relative repository paths rather than hardcoded machine-specific absolute paths.
