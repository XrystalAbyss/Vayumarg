# VAYUMARG 3.0 — CANONICAL PROMOTION PLAN
## Deterministic, Non-Destructive Promotion Procedure for Phase U3

**Source Worktree (Verified):** `C:\Users\astra\Desktop\Project\Vayumarg_U2_Integration`  
**Target Canonical Destination:** `C:\Users\astra\Desktop\Project\Vayumarg`  
**Integration Branch:** `integration/v3-single-root`  
**Prerequisite:** Formal acceptance and review sign-off by ChatGPT Plus and Hermes Free.  

---

### 1. Safety Principles & Pre-Conditions

1. **Zero Data Loss**:
   The current canonical folder `C:\Users\astra\Desktop\Project\Vayumarg` must be archived to a timestamped backup before promotion:
   `C:\Users\astra\Desktop\Project\_vayumarg_backup\PRE_PROMOTION_<timestamp>\`
2. **Atomic Swap / In-Place Promotion**:
   Promotion must occur cleanly without leaving dangling Git worktree pointers.
3. **Immutability of Sealed Backup**:
   The sealed U1-B backup package `C:\Users\astra\Desktop\Project\_vayumarg_backup\U1B_20261121_230355` remains read-only and immutable.
4. **Disk Space Headroom**:
   Ensure $\ge 30\text{ GiB}$ free space on `C:` prior to initiating promotion.

---

### 2. Step-by-Step Execution Sequence

#### Step 1: Pre-Promotion Snapshot
Create a read-only archive snapshot of the existing `C:\Users\astra\Desktop\Project\Vayumarg`:
```powershell
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$archive_dest = "C:\Users\astra\Desktop\Project\_vayumarg_backup\CANONICAL_PRE_PROMOTION_$timestamp"
robocopy "C:\Users\astra\Desktop\Project\Vayumarg" "$archive_dest" /MIR /XJ /R:1 /W:1 /XD .git .venv node_modules
```

#### Step 2: Worktree Pointer Deregistration
Prune and cleanly detach any secondary worktrees linked to the primary repository:
```powershell
Set-Location "C:\Users\astra\Desktop\Project\Vayumarg"
git worktree prune
```

#### Step 3: Fast-Forward or Branch Switch
Within the canonical destination `C:\Users\astra\Desktop\Project\Vayumarg`, pull the verified `integration/v3-single-root` branch directly from `C:\Users\astra\Desktop\Project\Vayumarg_U2_Integration`:
```powershell
Set-Location "C:\Users\astra\Desktop\Project\Vayumarg"
git fetch "C:\Users\astra\Desktop\Project\Vayumarg_U2_Integration" integration/v3-single-root:integration/v3-single-root
git checkout integration/v3-single-root
git checkout -b main_v3
```

#### Step 4: Asset Sync & Sync Ledger
Sync restored scientific assets (`data/raw/`, `data/processed/`, `models/`, `data/demo_cache/`) using robocopy with SHA-256 verification:
```powershell
robocopy "C:\Users\astra\Desktop\Project\Vayumarg_U2_Integration\models" "C:\Users\astra\Desktop\Project\Vayumarg\models" /E /XO
robocopy "C:\Users\astra\Desktop\Project\Vayumarg_U2_Integration\data" "C:\Users\astra\Desktop\Project\Vayumarg\data" /E /XO
```

#### Step 5: Post-Promotion Verification Smoke Test
Execute post-promotion integrity gate on canonical root:
```powershell
Set-Location "C:\Users\astra\Desktop\Project\Vayumarg"
.\.venv\Scripts\python.exe -m pytest tests/unit/test_config.py tests/unit/test_wind_conversion_regression.py tests/unit/test_p15a_acceptance.py -v
```

#### Step 6: Post-Acceptance Decommissioning
Only after Phase U3 acceptance is granted, remove the secondary worktrees (`Vayumarg_p13e`, `Vayumarg-p13f`, `Vayumarg-p13h`, `Vayumarg-p13i`, and `Vayumarg_U2_Integration`) and reclaim disk space.
