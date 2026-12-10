# VAYUMARG 3.0 — P1.3B AMPHAN CONTROLLED ACQUISITION LEDGER

## 1. Executive Summary & Authorization Compliance

Under explicit project owner authorization granted in Milestone P1.3B, the VAYUMARG scientific data pipeline executed the controlled acquisition of exactly three authentic ISRO MOSDAC INSAT-3DR Level 1B Standard Full-Disk granules (`3RIMG_L1B_STD`) for Super Cyclone AMPHAN (2020). Combined with the existing, verified local anchor granule (`3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5`), this completes the first authentic four-frame INSAT-3DR sequence for Cyclone AMPHAN.

All strict owner-specified budget boundaries, security constraints, and protocol invariants were fully maintained throughout execution:

| Protocol Constraint | Authorized Ceiling | Actual Recorded Metric | Compliance Status |
|---|---|---|---|
| **Maximum New Granules** | Exactly 3 granules | 3 granules | **STRICT COMPLIANCE** |
| **Combined Transfer Cap** | 1,300,000,000 bytes (1.30 GB) | 893,920,033 bytes (0.89 GB) | **STRICT COMPLIANCE** (31.2% headroom) |
| **Per-File Cap** | 450,000,000 bytes (450 MB) | Max file: 307,619,443 bytes | **STRICT COMPLIANCE** |
| **Existing Anchor Re-Download** | FORBIDDEN (`8353650`) | 0 bytes downloaded for anchor | **STRICT COMPLIANCE** |
| **Paid Acquisition Gate** | Open / Free Research Only | ₹0.00 / Zero Cost | **STRICT COMPLIANCE** |
| **Destination Isolation** | Staging to Raw (`insat_real/`) | Atomic rename from `.part` | **STRICT COMPLIANCE** |
| **Model Retraining / Tuning** | FORBIDDEN | 0 models trained; weights frozen | **STRICT COMPLIANCE** |
| **Primary Database Mutation** | FORBIDDEN (`vayumarg`) | 0 writes; 100% read-only parity | **STRICT COMPLIANCE** |

---

## 2. Granule Ledger & Cryptographic Provenance

The complete inventory of the four AMPHAN observations comprising the temporal evaluation sequence is detailed below:

| Sequence Role | Temporal Slot (UTC) | MOSDAC Record ID | Granule Filename | Acquisition Type | File Size (Bytes) | SHA-256 Digest |
|---|---|---|---|---|---|---|
| **Input $T_1$ ($T - 6\text{h}$)** | 2020-05-19 17:58 | `8352670` | `3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5` | Authenticated MOSDAC Download | `290,904,381` | `f4d3b197d6d2eedf4c8b4f4a56aae940bade7e1142ae177dba3a792578222b02` |
| **Input $T_2$ ($T - 3\text{h}$)** | 2020-05-19 20:58 | `8353049` | `3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5` | Authenticated MOSDAC Download | `295,396,209` | `d2b9166642b9a0d12fea3b859632a57f187ab3419fe2fe2832aa59f6de44883e` |
| **Input $T_3$ ($T_0$ Anchor)** | 2020-05-19 23:58 | `8353650` | `3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5` | Pre-existing Local Anchor | `302,500,294` | `032cde43fbd6741fd85e86e118144f63137c60f7ce023555cdf04ac38a3f0abb` |
| **Target $T_4$ ($T + 3\text{h}$)** | 2020-05-20 02:58 | `8354282` | `3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5` | Authenticated MOSDAC Download | `307,619,443` | `c415d2958fdf63f56bbffcc9f6ee50643fc84f629e9b5c95936b56005efe2283` |

### Transfer Accounting Breakdown
- **Prior Transferred Staging Bytes**: `227,278,848` bytes (staged from initial acquisition attempt and preserved via Range headers).
- **Additional Bytes Transferred (Wire)**:
  - Granule 1 (`8352670`): `63,625,533` bytes (resumed from `227,278,848` to `290,904,381`).
  - Granule 2 (`8353049`): `295,396,209` bytes.
  - Granule 3 (`8354282`): `307,619,443` bytes.
- **Total Cumulative Bytes Transferred**: **`893,920,033` bytes** ($852.51\text{ MB}$).
- **Budget Remaining**: **`406,079,967` bytes** ($387.27\text{ MB}$).

---

## 3. Network Transport & Protocol Hardening

The acquisition pipeline utilized `scripts/acquire_amphan_p13b.py` with the following architectural hardening measures:
1. **IPv4 Socket Forcing**: Overrode default socket address family resolution (`urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET`) to prevent Windows socket hangs on MOSDAC's unresponsive IPv6 endpoint (`2001:df0:4840::65`).
2. **Dynamic Token Refresh**: Implemented automatic detection and handling of HTTP 401/403 responses, transparently renewing OAuth bearer tokens without interrupting active byte counting.
3. **HTTP Range Stream Resumption**: Upon socket drops (`ChunkedEncodingError` or `ReadTimeout`), the pipeline inspected exact `.part` file sizes on disk and resumed via `Range: bytes={offset}-`, preventing re-transfer of already verified bytes.
4. **Pre-Promotion HDF5 Validation**: Each `.part` file was verified for uncompressed HDF5 root datasets and calibration LUT integrity before atomic rename into `data/raw/satellite/insat_real/`.

---

## 4. Machine-Readable Audit Manifest

The acquisition ledger is machine-auditable at:
`data/manifests/p13b_amphan_acquisition_ledger.json`
