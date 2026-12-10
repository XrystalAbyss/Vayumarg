import sys
from pathlib import Path
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from scripts.ml.train_multispectral_experiment import get_authentic_insat_samples

samples = get_authentic_insat_samples()
print("SAMPLES IN get_authentic_insat_samples():")
for s in samples:
    print(f"  {s['sample_id']}: Truth={s['ground_truth_wind_kt']}, Path={s['crop_path']}")
