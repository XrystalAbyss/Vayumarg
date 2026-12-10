# VAYUMARG 4.0 — Hugging Face Data Access Validation (Gate 3)

**HF Dataset URL:** `https://huggingface.co/datasets/XrystalAbyss/Vayumarg-Research-Archive`  
**Repository Type & Visibility:** `dataset`, **`private=True`**  
**Published HF Dataset Card Commit:** `a857cf0d5265fe77abb6dc50661322e8a2a3a752` (`pretty_name: "VAYUMARG 4.0 — Private Research Archive"`)  
**Pinned Research Snapshot Revision:** `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`

---

## 1. Live Authenticated Verification Executed in G2

1. Checked `HfApi().dataset_info("XrystalAbyss/Vayumarg-Research-Archive", files_metadata=True)`:
   - Confirmed `private=True` (unauthenticated browsers receive `404` / access denied as intended).
   - Confirmed card `HEAD` `a857cf0d5265fe77abb6dc50661322e8a2a3a752` and `DatasetCard.load(...)` title `"VAYUMARG 4.0 — Private Research Archive"`.
2. Verified the concrete sample file used in `DATA_AVAILABILITY.md` from pinned revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24`:
   - Path: `data/processed/satellite/insat_l1c_crops_d0_metadata.csv`
   - Size: `69,899` bytes
   - `hf_hub_download(..., repo_type="dataset", revision="d53be691a4fffbaaf4a75f4d336162b1dbfa2a24")` SHA-256: `0d8a319dd3d70b89c04f6e56c7dc73bdfefe5c40df7e0d7b6fa7bf0149b4375a`.
3. Confirmed zero re-uploads, zero permission changes, and zero raw MOSDAC (`350` files, `26,909,034,061` bytes) presence on Hugging Face.

---

## 2. Offline / Unauthenticated `DataResolver` Behavior Verified in Clean Clone

Inside `g2_isolated_clone` (with `VAYUMARG_EXTERNAL_ARCHIVE_ROOT` unset/missing, zero local checkpoints, and zero remote fetch auth):
- `tests/unit/test_storage_resolver_and_migration.py` (`12/12` selected tests passed): verified path-traversal rejection, hash-mismatch rejection, `OfflineAssetUnavailableError`, and permanent exclusion of `RESTRICTED_MOSDAC_PREFIXES` from Hugging Face fallback.
