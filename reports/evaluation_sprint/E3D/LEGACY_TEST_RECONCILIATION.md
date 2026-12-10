# E3D Legacy Test Reconciliation

## 1. Reconciled Test (`test_e2_1_acceptance.py`)

- `test_biparjoy_2358_rejected_at_0000z_and_2058_selected` was updated to `test_biparjoy_2358_rejected_at_0000z_and_unverified_2058_not_promoted`.
- Instead of assuming `BIPARJOY_20230612_2058_MULTICHANNEL.h5` had a synthetic `+27 min` scan end, the test now verifies:
  - `2358` is rejected with `FUTURE_OR_INCOMPLETE_SCAN_AT_T0` at `00:00Z`
  - `2058` and `1758` are rejected with `SCAN_END_UNVERIFIED` in causal replay
  - `2058` remains usable in `RETROSPECTIVE_IMAGE_ANALYSIS` for `satellite_cnn` (`RETROSPECTIVE_ARCHIVAL_ANALYSIS`).

## 2. Classification of Full-Suite Legacy Failures (`19 / 739`)

1. **`seconds_ahead_of_t0` (`1` test: `test_v4_2c_causal_replay_and_contracts.py::test_gate1_test_a_...`):** Fixed in `replay_service.py` after the full-suite run by restoring `"seconds_ahead_of_t0"` in `rejected_future_crops`.
2. **Superseded by E3C-R2 `SCAN_END_UNVERIFIED` (`11` tests across `test_e2_2r`, `test_p13h`, `test_v4_2`, `test_v4_2c`):** Legacy tests assumed `BIPARJOY_2058`, `FANI`, `AMPHAN`, or `REMAL` at `18:02Z` were causally eligible via filename time or `+27 min` fallback.
3. **Superseded by E3C Opt-In Verification & V1 Contract (`5` tests in `test_p13h_replay_and_v1_api.py`):** Legacy tests expected `POST /v1/forecast` to include `retrospective_verification` without `include_verification=True`.
4. **M4A/M5A Raw Corpus Guard (`1` test: `test_p13a_manifest_reconciliation.py::test_zero_unauthorized_downloads_guard`):** Fails because M4A/M5A intentionally added `data/raw/satellite/insat/m4a_new_storms/` and `m5a_qualified/`.
5. **Built Frontend Static Bundle (`1` test: `test_satellite_api.py::test_root_and_health`):** `GET /` serves `frontend/dist/index.html` (HTML) rather than JSON when the frontend is built.
