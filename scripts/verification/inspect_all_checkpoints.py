import hashlib
import os
from pathlib import Path

def compute_sha256(path: Path) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

roots = [
    Path("C:/Users/astra/Desktop/Project/Vayumarg"),
    Path(__file__).resolve().parent.parent.parent
]

print("=== CHECKPOINT SEARCH ACROSS WORKTREES ===")
found = []
for base in roots:
    if not base.exists():
        continue
    for root, dirs, files in os.walk(base):
        if any(x in root for x in [".git", "node_modules", ".venv", "__pycache__"]):
            continue
        for f in files:
            if f.endswith(".pt"):
                p = Path(root) / f
                h = compute_sha256(p)
                size = p.stat().st_size
                print(f"PATH: {p}")
                print(f"SIZE: {size:,} bytes")
                print(f"SHA-256: {h}\n")
                found.append((str(p), size, h))

# Search for the hashes in codebase
hash_a_cnn = "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"
hash_b_cnn = "2613a63c63860bb4a9d701d418721c56ea8ce4d59f7aaae56df530a6e0c0d12e"

hash_a_lstm = "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"
hash_b_lstm = "007aa523aa786c5f7247cae2501a52044fe457b0d062821213fba729aa9c351f"

print("=== SEARCHING OCCURRENCES OF HASHES IN REPO ===")
for root, dirs, files in os.walk(str(Path(__file__).resolve().parent.parent.parent)):
    if any(x in root for x in [".git", "node_modules", ".venv", "__pycache__"]):
        continue
    for f in files:
        if f.endswith((".py", ".json", ".md", ".ts", ".tsx")):
            path = Path(root) / f
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
                for name, target in [("G2.4 CNN", hash_a_cnn), ("G2.4R CNN", hash_b_cnn),
                                     ("G2.4 ConvLSTM", hash_a_lstm), ("G2.4R ConvLSTM", hash_b_lstm)]:
                    if target in content:
                        print(f"[{name}] found in {path}")
            except Exception:
                pass
