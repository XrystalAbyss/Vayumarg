# VAYUMARG 4.0 — S1 Selective Restoration & Cache Runbook

## 1. Prerequisites
1. Install Hugging Face client if not already installed:
   ```powershell
   .venv\Scripts\pip.exe install huggingface_hub
   ```
2. Set your restricted Hugging Face token and archive repo ID (never commit tokens):
   ```powershell
   $env:HF_TOKEN = "<your-restricted-hf-token>"
   $env:VAYUMARG_HF_ARCHIVE_REPO = "<your-hf-username>/Vayumarg-Research-Archive"
   ```

## 2. Verify Private Repository & Remote Integrity (Before Any Cleanup)
```powershell
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py preflight --create-repo
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py upload --authorize-upload
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py verify-remote
```

## 3. Selective On-Demand Restoration
Restore one or more archived files with automatic SHA-256 verification and atomic move into `data/.on_demand_cache/`:
```powershell
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py restore data/processed/satellite/tcir_io_clean.h5
```
Or from Python code:
```python
from vayumarg.data import DataResolver
resolver = DataResolver()
local_path = resolver.resolve("data/processed/satellite/tcir_io_clean.h5")
```

## 4. Cache Inspection & Bounded Eviction
```powershell
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py cache-status
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py cache-evict --max-bytes 10737418240
```

## 5. Safe Local Cleanup (Only After Remote + Independent Backup Verification)
Dry-run (default, deletes nothing):
```powershell
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py cleanup-local
```
Authorized cleanup (only after `verify-remote` passes and independent backup is confirmed):
```powershell
.venv\Scripts\python.exe scripts\storage_migration\hf_private_archive.py cleanup-local --authorize-delete --confirm-backup-verified
```
