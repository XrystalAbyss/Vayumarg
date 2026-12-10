# VAYUMARG 3.0 — P1.5B Authentic INSAT-3DR L1C Acquisition Report

**Repository:** `C:\Users\astra\Desktop\Project\Vayumarg_p13e`  
**Branch:** `feat/v3-p15b-insat-expansion`  
**Product:** `3RIMG_L1C_SGP` (INSAT-3DR L1C, SGP)  
**Authorization:** owner-approved 60-granule first validation batch (OCKHI / TITLI / KYARR)

## 1. Authorization scope

- Manifest records authorized: **60** (20 OCKHI, 20 TITLI, 20 KYARR)
- Unique granule IDs: **60**; unique identifiers: **60**
- No granule outside `first_validation_batch.records` was requested or fetched.

## 2. Acquisition outcome

| Metric | Value |
|---|---|
| Files physically present | **60 / 60** |
| Files independently verified (SHA-256 + HDF5) | **60 / 60** |
| Files downloaded in the recovery run | 52 |
| Files recovered individually after transient failures | 2 |
| Files already valid before the recovery run | 6 |
| Files recovered from alternative directories | 0 |
| Missing or failed records | **0** |

## 3. Verification

- SHA-256 computed for every file (see ledger below).
- Every file opens as HDF5 and exposes all six L1C channels: `IMG_TIR1`, `IMG_TIR2`, `IMG_WV`, `IMG_MIR`, `IMG_VIS`, `IMG_SWIR`.
- Channel completeness: **60 / 60 files with 6 / 6 channels**.
- Radiometric calibration datasets present per channel (`*_RADIANCE`, `*_TEMP`, `*_ALBEDO`).
- Geolocation present: `Projection_Information`, `X`, `Y`, `proj_dim`, `Sat_Azimuth`, `Sat_Elevation`, `Sun_Azimuth`, `Sun_Elevation`.
- Verification problems detected: **0**.

## 4. Network transfer and storage

- Bytes transferred in the recovery run (verified files only): **2,873,975,824** (2.677 GiB)
- Bytes for the 6 files already valid before that run: **426,266,698** (0.397 GiB)
- **Accounted total: 3,300,242,522 bytes (3.074 GiB)** — within the 3.5 GiB allowance.
- On-disk size of the 60 verified files: **3,355,415,886** bytes (3.125 GiB).
- Free space remaining on `C:`: **~149 GB** (reserve requirement 40 GB).

> **Transfer-accounting caveat.** Earlier attempts that ran before the batch-driver
> fix (the `dest.unlink()`-before-rename defect) downloaded files that were subsequently
> destroyed; those bytes were never credited by the driver and cannot be reconstructed
> from the logs. The figure above is the accounted, verified transfer only.

## 5. Root cause of the earlier failures

The official `mdapi.py` client and `SecureMOSDACDownloader` were functioning correctly. The batch driver's post-download block unlinked the destination path and then renamed the source onto it. Because the client writes **directly into** the destination directory, `src == dest`, so the driver deleted the file it had just downloaded and `os.rename` then failed with `WinError 2`. Every record therefore reported `exit code 0` yet left no file.

Fix: guard the move with `if src != dest:` (already present in `scripts/p15b_complete_batch.py`). Two residual failures in the recovery run were transient client/network events (DNS resolution loss and a token-refresh `401`), not systematic faults; both granules were recovered by single-granule re-runs and verified.

## 6. Regression tests

- `tests/unit/test_p15b_batch_recovery.py` — 13 tests
- `tests/unit/test_mosdac_date_utils.py` — 7 tests
- **Total: 20 passed**, 1 non-blocking config warning (`asyncio_default_fixture_loop_scope`).

## 7. Security verification

- No credentials, passwords, bearer tokens or session cookies in the repository or logs.
- Credentials supplied only via `MOSDAC_USERNAME` / `MOSDAC_PASSWORD` environment variables.
- Ephemeral `config.json` written outside Git in a DACL-restricted temp directory and securely wiped.
- Two orphaned temp directories containing a `config.json` from interrupted runs were found and securely overwritten and removed.
- Subprocess diagnostics are captured in memory, redacted (credentials/tokens/usernames) and written only as allowlisted summaries under `reports/v3/diagnostics/`.
- No HDF5 data, credentials or tokens are tracked by Git.

## 8. Per-file ledger

| # | gId | storm | filename | bytes | sha256 | channels |
|---|---|---|---|---|---|---|
| 1 | 5613062 | OCKHI | `3RIMG_29NOV2017_0014_L1C_SGP_V01R00.h5` | 80927946 | `945b14261d803c87a55c44eefca09ff6a4cf3e94c3d70edf5621cc5644a6fb57` | 6/6 |
| 2 | 5614708 | OCKHI | `3RIMG_29NOV2017_1615_L1C_SGP_V01R00.h5` | 74102851 | `5f82dd00ef8ccb7eed184ae6293e0ff8ae686dab32df949c5a04361c7a080f82` | 6/6 |
| 3 | 5615072 | OCKHI | `3RIMG_29NOV2017_2015_L1C_SGP_V01R00.h5` | 73437531 | `8ed5e99f2bb898f9c1d931814ea61e3d0b45881411dbd13439f05f04e2aed24c` | 6/6 |
| 4 | 5615623 | OCKHI | `3RIMG_30NOV2017_0015_L1C_SGP_V01R00.h5` | 80508002 | `b2e60d79120acb37875b81d116c499a6988a5b9ccae8d0943d095fd13e24943c` | 6/6 |
| 5 | 5616057 | OCKHI | `3RIMG_30NOV2017_0345_L1C_SGP_V01R00.h5` | 88480402 | `887ae836e00e51a65838d76c60d3c137e18205ca8d58bc3a3abaa21077e9ce2e` | 6/6 |
| 6 | 5616417 | OCKHI | `3RIMG_30NOV2017_0745_L1C_SGP_V01R00.h5` | 90567744 | `126494d5047bebb779615815f380d71e2601db0305eb48597938c2ca62b4989f` | 6/6 |
| 7 | 5616916 | OCKHI | `3RIMG_30NOV2017_1215_L1C_SGP_V01R00.h5` | 82700540 | `3418c72ac7952d4ec108e312ee523e58e8857e97e0c137d02de5608c675aa295` | 6/6 |
| 8 | 5617458 | OCKHI | `3RIMG_30NOV2017_1615_L1C_SGP_V01R00.h5` | 73696095 | `9a498c4447f21f34aa45b97d34c922274aa515b5aa607a4ea8d04d54ff0f18c9` | 6/6 |
| 9 | 5618157 | OCKHI | `3RIMG_01DEC2017_0245_L1C_SGP_V01R00.h5` | 85909047 | `c0e7597fbedeb077db89680d0fb01a853e11eda1611220c79a2435def4581ea8` | 6/6 |
| 10 | 5618614 | OCKHI | `3RIMG_01DEC2017_0715_L1C_SGP_V01R00.h5` | 90342496 | `ec6b67b5dfc7e82fe680ef82a7a8a6cce67cf4a135f55978ef396877cedad013` | 6/6 |
| 11 | 5618987 | OCKHI | `3RIMG_01DEC2017_1045_L1C_SGP_V01R00.h5` | 85746008 | `ee77f5574e4ad1b49003dc990d92202916472d61b9a514d84b98d2e987405779` | 6/6 |
| 12 | 5619307 | OCKHI | `3RIMG_01DEC2017_1445_L1C_SGP_V01R00.h5` | 76330950 | `66855394f49f9b9d09b02ded30c827bbaf2045f736d064b6149e668fd4771c5d` | 6/6 |
| 13 | 5619767 | OCKHI | `3RIMG_01DEC2017_1845_L1C_SGP_V01R00.h5` | 72539188 | `4f367781ccd46dbac4f05f0025011a383147d1ae34ea6ed9662c543fa74c2a0b` | 6/6 |
| 14 | 5620200 | OCKHI | `3RIMG_01DEC2017_2245_L1C_SGP_V01R00.h5` | 76739702 | `54ab971d368cbda27df14ff7e45d076a88325952f5360fd04fb6950a778b7718` | 6/6 |
| 15 | 5620574 | OCKHI | `3RIMG_02DEC2017_0245_L1C_SGP_V01R00.h5` | 85921524 | `792e142a1d9dde6d5f41f8936feb27ae9077367ba910c036a0714a8f14811949` | 6/6 |
| 16 | 5620877 | OCKHI | `3RIMG_02DEC2017_0645_L1C_SGP_V01R00.h5` | 90015716 | `8241d12c2fcaeb2dbc506e674c2cc07e94af93c97f2ae89a21eb070ca8396428` | 6/6 |
| 17 | 5621425 | OCKHI | `3RIMG_02DEC2017_1145_L1C_SGP_V01R00.h5` | 83124991 | `840a02c76aa56b7cb506c7310b5dd70d089c41cd001e8a0e2ae36b50e949808a` | 6/6 |
| 18 | 5621648 | OCKHI | `3RIMG_02DEC2017_1415_L1C_SGP_V01R00.h5` | 77761636 | `240ffc109895b82dd30959e32a690fde8e1d3357ff877470739c809dde1063e5` | 6/6 |
| 19 | 5622012 | OCKHI | `3RIMG_02DEC2017_1815_L1C_SGP_V01R00.h5` | 72871322 | `d103a501de3b3f95ecf4be5fb9525528eb89ee0d4137d27da168192cc29c00a4` | 6/6 |
| 20 | 5622221 | OCKHI | `3RIMG_02DEC2017_2345_L1C_SGP_V01R00.h5` | 79543849 | `9fb103e69ef4be896099b53da09bd99b86370e50755efb7cf3793d80ddba6ae0` | 6/6 |
| 21 | 6588841 | TITLI | `3RIMG_08OCT2018_0015_L1C_SGP_V01R00.h5` | 36942053 | `274d6b1f658996ecac7a23e31d843be0eccf8640d024d4ac1e113d6c50768825` | 6/6 |
| 22 | 6590050 | TITLI | `3RIMG_08OCT2018_0319_L1C_SGP_V01R00.h5` | 41948119 | `4014c2cdd9339d7bbcc70e87771d2b21bc1c2c1894c4c199bb4296aabc56c1bc` | 6/6 |
| 23 | 6590938 | TITLI | `3RIMG_08OCT2018_0619_L1C_SGP_V01R00.h5` | 44622041 | `21c135de3d8355b51361272279bfea8b6b3c9d2d14ff9be5c5b970f6a7327e6b` | 6/6 |
| 24 | 6591988 | TITLI | `3RIMG_08OCT2018_0923_L1C_SGP_V01R00.h5` | 43508102 | `62817bb59cfc9851d6f8ed378c564f200c43b6c9bfdefc97361980579c626093` | 6/6 |
| 25 | 6592803 | TITLI | `3RIMG_08OCT2018_1223_L1C_SGP_V01R00.h5` | 37479742 | `1f103af4db4ff1063844aa2e16c19a755ccc02f3967aff4ec979db8e8b828e23` | 6/6 |
| 26 | 6593708 | TITLI | `3RIMG_08OCT2018_1528_L1C_SGP_V01R00.h5` | 34383366 | `9b9e275298c18f43ca701c788e389365faa695c158d1927307bc2b7230e97f75` | 6/6 |
| 27 | 6594580 | TITLI | `3RIMG_08OCT2018_2158_L1C_SGP_V01R00.h5` | 34620688 | `0951ec191c94ca59764078655f2f0f3713672038e403fe911526d10948f9bc43` | 6/6 |
| 28 | 6595414 | TITLI | `3RIMG_09OCT2018_0102_L1C_SGP_V01R00.h5` | 38408403 | `51d586ce3702ad7f4907dc7db02299a2e1c38876295b0f62634f7cc5752bb0e2` | 6/6 |
| 29 | 6596274 | TITLI | `3RIMG_09OCT2018_0402_L1C_SGP_V01R00.h5` | 43216556 | `0758677f8f2d4d28ae4245bb2662c40d38e8844833058d00225fc8462e89e585` | 6/6 |
| 30 | 6597216 | TITLI | `3RIMG_09OCT2018_0706_L1C_SGP_V01R00.h5` | 11222146 | `4dae5ae1a46f5fef0d7f26d106d27d293993f373cda67dca4e139bae5c038dfa` | 6/6 |
| 31 | 6598129 | TITLI | `3RIMG_09OCT2018_1006_L1C_SGP_V01R00.h5` | 10765195 | `f469d283439b338b6e9cd6145098a73b2ea1297a43c493074432b09ae7efa7e2` | 6/6 |
| 32 | 6598981 | TITLI | `3RIMG_09OCT2018_1315_L1C_SGP_V01R00.h5` | 36533955 | `df6b5cb1e27fa382a7617bdcb8675f9e4b2a38031bf6bad107cf39726da3be3d` | 6/6 |
| 33 | 6599849 | TITLI | `3RIMG_09OCT2018_1615_L1C_SGP_V01R00.h5` | 33837296 | `86d97cf99cd9c52fdd335924a0373165e9ca5296d6a5b9db6f552c12ca8bccdf` | 6/6 |
| 34 | 6600844 | TITLI | `3RIMG_09OCT2018_2249_L1C_SGP_V01R00.h5` | 35495987 | `a00d9aaae590590b48bc07ee15854318aab0e0d4c25e801059110dcd97a21d33` | 6/6 |
| 35 | 6601867 | TITLI | `3RIMG_10OCT2018_0149_L1C_SGP_V01R00.h5` | 39370602 | `afd911a7a8d4fa5ab9b4b974ad03d42c0ee66102ae10bc3a01c6c4748e867d4d` | 6/6 |
| 36 | 6603072 | TITLI | `3RIMG_10OCT2018_0453_L1C_SGP_V01R00.h5` | 43985407 | `dbe3de3153eae41724c8ea48e4e0ed185c32ee8efeb1d73950b37c5dbce8e906` | 6/6 |
| 37 | 6604287 | TITLI | `3RIMG_10OCT2018_0753_L1C_SGP_V01R00.h5` | 44582617 | `19d7ded4b3226e8682bccaf3d8108bea2005db82d58490fa3e9c970ab7aa81af` | 6/6 |
| 38 | 6605628 | TITLI | `3RIMG_10OCT2018_1058_L1C_SGP_V01R00.h5` | 40723275 | `9d2d33828bfd20c10a1681da791e4465430f63a794364c94d5bfc48da39ef769` | 6/6 |
| 39 | 6606472 | TITLI | `3RIMG_10OCT2018_1358_L1C_SGP_V01R00.h5` | 36088618 | `68fe56611e93cf42a6c4f00cbe9a5d47e67a2cb4429be172942a6da8e0174dbd` | 6/6 |
| 40 | 6607338 | TITLI | `3RIMG_10OCT2018_1706_L1C_SGP_V01R00.h5` | 8825892 | `fbcba36f5c2e3fdb5d57bf2cc46f52a775324f90465e84d2cb04126234795826` | 6/6 |
| 41 | 7745354 | KYARR | `3RIMG_24OCT2019_0015_L1C_SGP_V01R00.h5` | 80348315 | `101cc6ba1d1ea62e30c0da2386bcb151177152af7f148c7e545a6d1a1c791712` | 6/6 |
| 42 | 7746867 | KYARR | `3RIMG_24OCT2019_1245_L1C_SGP_V01R00.h5` | 81663578 | `c368436ce5a63c431120ac3dfc00a947056fb2f9efead0608702f25659c14405` | 6/6 |
| 43 | 7748197 | KYARR | `3RIMG_25OCT2019_0445_L1C_SGP_V01R00.h5` | 91669871 | `e38e0c9b278a8298e0e500be1a5ec5ba942ceb6107fa584701f09eaa03d1383d` | 6/6 |
| 44 | 7749536 | KYARR | `3RIMG_25OCT2019_1645_L1C_SGP_V01R00.h5` | 71206041 | `b541b9cc5b14fb279544ea35a1a3423ca2aa6ef2c0d6460dbba04db6f4e421b1` | 6/6 |
| 45 | 7750814 | KYARR | `3RIMG_26OCT2019_0945_L1C_SGP_V01R00.h5` | 89950369 | `f955c70d7a7a3b071ca4656114621e787cf182df7dcfe503224377d35689d1ea` | 6/6 |
| 46 | 7751911 | KYARR | `3RIMG_26OCT2019_2345_L1C_SGP_V01R00.h5` | 78490510 | `d23bc6999481fe87b4c2cf69f11872702fb1ac5ce70e0308cac6d725427a1296` | 6/6 |
| 47 | 7752832 | KYARR | `3RIMG_27OCT2019_0815_L1C_SGP_V01R00.h5` | 44534692 | `3e211285b1bb094529b2eeb94fa158079c3399292d857027d7f205ddd253ef02` | 6/6 |
| 48 | 7753429 | KYARR | `3RIMG_27OCT2019_1015_L1C_SGP_V01R00.h5` | 42025087 | `d03ce23b8955e5ef10a6c7f378ccfb44905aa565784de2d4da931d5ec67fd1b1` | 6/6 |
| 49 | 7753966 | KYARR | `3RIMG_27OCT2019_1219_L1C_SGP_V01R00.h5` | 38624811 | `33b8866e770c880078207140943d22e9d9fec92d8f7e7d5b6051dd8f6bba0d4e` | 6/6 |
| 50 | 7754504 | KYARR | `3RIMG_27OCT2019_1432_L1C_SGP_V01R00.h5` | 35507818 | `0088be04298c82e794c312caefc2e5d3bb2a62295e62f191428e7c26d7599306` | 6/6 |
| 51 | 7755095 | KYARR | `3RIMG_27OCT2019_1649_L1C_SGP_V01R00.h5` | 34029189 | `e38c6ea0cf1db916a64886d6a6276987407f65bfe467a6b47909053e0d92c148` | 6/6 |
| 52 | 7755714 | KYARR | `3RIMG_27OCT2019_2236_L1C_SGP_V01R00.h5` | 35476343 | `283d56fa6a7c6e7d8b19069b83b24d0ca39de3e02fc74a6677390420f07db4ae` | 6/6 |
| 53 | 7756225 | KYARR | `3RIMG_28OCT2019_0045_L1C_SGP_V01R00.h5` | 38365479 | `eb3743f1ffa8501ad5de72f0d396993087f6e4bc37ccb489967e0daf780ee008` | 6/6 |
| 54 | 7756850 | KYARR | `3RIMG_28OCT2019_0523_L1C_SGP_V01R00.h5` | 44408169 | `46430c8adf9183af03cfd87cf4e56d6e5bae49d2d8fd0b54a932519ad791a51e` | 6/6 |
| 55 | 7757480 | KYARR | `3RIMG_28OCT2019_0745_L1C_SGP_V01R00.h5` | 44737503 | `0c1da0db06a0896b8c40eb4be9b550d58194165c8e332cc24b45651b41f06043` | 6/6 |
| 56 | 7758140 | KYARR | `3RIMG_28OCT2019_0949_L1C_SGP_V01R00.h5` | 42826490 | `6d02ec846692c20edd685d7cf37be15b437882087b377d3378cc1675aa9b66bf` | 6/6 |
| 57 | 7758692 | KYARR | `3RIMG_28OCT2019_1206_L1C_SGP_V01R00.h5` | 38897801 | `5077342e160f415e9ce78ef0f5347e764cd4cbe5e5f5301c873bc91422f25a9a` | 6/6 |
| 58 | 7759280 | KYARR | `3RIMG_28OCT2019_1428_L1C_SGP_V01R00.h5` | 35612116 | `a75c7cb0ba146729da9f184a0ce01487873291e960f8421b43546070ce6f7867` | 6/6 |
| 59 | 7759789 | KYARR | `3RIMG_28OCT2019_1628_L1C_SGP_V01R00.h5` | 33875954 | `c6661c0f3f5bdbd54e88c7ca1b2bf6159fed43fd87efe50e48551173c443ef5d` | 6/6 |
| 60 | 7762220 | KYARR | `3RIMG_28OCT2019_2219_L1C_SGP_V01R00.h5` | 35338150 | `db6141b323fb05d62307dc5404815bd4fa87414978cc7dbcddec5aeb7f894c63` | 6/6 |

## 9. Constraints honoured

- 60-granule cap: respected (no full 1,599-file pilot).
- 3.5 GiB transfer allowance: respected on accounted, verified transfer.
- 40 GB free-space reserve: respected (~149 GB free).
- No push, merge, tag, deploy, production model change or new ML training.
- Main checkout `C:\Users\astra\Desktop\Project\Vayumarg` untouched; only the worktree modified.
