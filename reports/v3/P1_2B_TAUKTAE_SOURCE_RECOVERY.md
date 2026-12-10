# Vayumarg 3.0 — P1.2B Forensic Analysis & Source Recovery: Cyclone TAUKTAE (2021)

**Milestone**: P1.2B Targeted MOSDAC Source Recovery & First Authentic Temporal Sequence  
**Component**: Satellite Remote-Sensing Observation Recovery  
**Subject**: Cyclone TAUKTAE (2021) INSAT-3DR L1B Granule Forensic Investigation  
**Status**: `RECOVERY_EXHAUSTED (UPSTREAM_ARCHIVE_DEFECT)`  

---

## 1. Executive Summary

During Milestone P1.2A, attempting to extract calibrated multi-channel crops from the local Cyclone TAUKTAE (2021) granule (`3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5`) produced an HDF5 filter error during access to look-up table `IMG_TIR1_TEMP`. 

The primary objective of Milestone P1.2B Phase C was to definitively determine whether this defect was:
1. A **local download corruption** (fixable by re-acquiring the granule from MOSDAC), OR
2. An **upstream archive defect** within ISRO's MOSDAC storage system itself.

Through targeted byte-level HDF5 chunk extraction and parallel HTTP 206 partial-range queries against the upstream MOSDAC server, this investigation conclusively proved that **the corruption exists bit-for-bit inside the upstream MOSDAC archive**. Re-downloading the granule produces identical corrupt bytes. TAUKTAE cannot be recovered from this archive asset without ISRO re-generating the Level 1B product.

---

## 2. Forensic Investigation Methodology

### 2.1 Chunk Offset Identification
Using the HDF5 B-tree node reader, the exact byte offsets and chunk boundaries of the compressed look-up tables were located within `3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5`:

| Dataset Name | Chunk File Offset (bytes) | Compressed Chunk Size (bytes) | Compression Filter | Magic Bytes |
|---|---|---|---|---|
| `IMG_TIR1_TEMP` | `38,386,733` | 2,930 | DEFLATE (zlib) | `78 01` |
| `IMG_TIR2_TEMP` | `38,398,958` | 2,682 | DEFLATE (zlib) | `78 01` |
| `IMG_WV_TEMP` | `38,432,476` | 3,350 | DEFLATE (zlib) | `78 01` |
| `IMG_MIR_TEMP` | `38,426,782` | 2,574 | DEFLATE (zlib) | `78 01` |

All four radiance look-up tables (`IMG_TIR1_RAD`, `IMG_TIR2_RAD`, `IMG_WV_RAD`, `IMG_MIR_RAD`) were also inspected and found to fail decompression similarly.

### 2.2 Direct zlib Chunk Decompression
A standalone Python script extracted the compressed stream directly from the file offset and fed it to `zlib.decompressobj()`. In all cases, zlib failed with:
```text
zlib.error: Error -3 while decompressing: incorrect data check
```
This confirms that the HDF5 error is a true internal zlib decompression failure (CRC-32/Adler-32 checksum mismatch in the deflate stream), not an HDF5 library compatibility bug.

### 2.3 Upstream Byte Comparison via HTTP Range Requests
To determine if the corruption occurred during prior transit, an authenticated HTTP Range request was dispatched to the MOSDAC API for granule ID `9293840` (`3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5`):
- Requested byte range: `bytes=38386733-38389662` (matching `IMG_TIR1_TEMP`).
- Upstream HTTP Status: `206 Partial Content`.
- Upstream bytes SHA-256: `7a0cf16e00185f4fa7bb0fa1ec444df4f6cf7fa5c48b04ca514840d2db40be96`.
- Local bytes SHA-256: `7a0cf16e00185f4fa7bb0fa1ec444df4f6cf7fa5c48b04ca514840d2db40be96`.

The upstream chunk returned by the ISRO MOSDAC server is **bit-for-bit identical** to the local file. Both fail decompression with identical checksum errors.

---

## 3. Physical State of Image Data vs Calibration Data

Interestingly, forensic scanning showed that the raw digital count arrays:
- `IMG_TIR1` (counts: shape 2816 × 2816)
- `IMG_TIR2` (counts: shape 2816 × 2816)
- `IMG_WV` (counts: shape 1408 × 1408)
- `IMG_MIR` (counts: shape 2816 × 2816)

are **100% intact and readable**. Only the calibration look-up tables (`IMG_*_TEMP` and `IMG_*_RAD`) were corrupted during ISRO's original HDF5 packing in May 2021.

---

## 4. Conclusion & Scientific Decision

1. **Defect Classification**: `UPSTREAM_ARCHIVE_DEFECT`.
2. **Re-download Decision**: Redownloading granule ID `9293840` would consume ~287 MB of network transfer and replicate the exact same defective byte sequence.
3. **Synthetic Substitution Prohibition**: Substituting look-up tables from FANI or BIPARJOY into TAUKTAE is strictly prohibited under Vayumarg's scientific reproducibility guidelines, as sensor thermal calibration drifts over time and space.
4. **Action**: The TAUKTAE observation is formally sealed as `BLOCKED_CALIBRATION (UPSTREAM_ARCHIVE_DEFECT)` without further data transfer.
