"""Test fine-tuning single-channel CNN warm-started from satellite_cnn_best.pt."""

from pathlib import Path
import torch
from torch.utils.data import DataLoader
from vayumarg.ml.vision.models import CycloneCNNRegressor
from vayumarg.ml.vision.multispectral_dataset import INSATMultispectralDataset
from scripts.ml.train_multispectral_experiment import get_authentic_insat_samples

device = "cuda" if torch.cuda.is_available() else "cpu"
checkpoint_path = Path(__file__).resolve().parent.parent.parent / "models" / "vayumarg" / "vision" / "satellite_cnn_best.pt"

all_samples = get_authentic_insat_samples()
train_samples = [s for s in all_samples if s["partition"] == "TRAIN"]
test_samples = [s for s in all_samples if s["partition"] == "TEST"]

train_ds = INSATMultispectralDataset(train_samples, channels=["TIR-1"], augment=True)
test_ds = INSATMultispectralDataset(test_samples, channels=["TIR-1"], augment=False)
train_loader = DataLoader(train_ds, batch_size=4, shuffle=True)

# Load pretrained model
model = CycloneCNNRegressor(pretrained_backbone=False)
ckpt = torch.load(checkpoint_path, map_location=device)
model.load_state_dict(ckpt["model_state_dict"])
model.to(device)

# Zero-shot test on Fani
model.eval()
with torch.no_grad():
    tx = test_ds[0]["tensor"].unsqueeze(0).to(device)
    pred_w_zero, pred_c_zero = model(tx)
    zero_shot_err = abs(pred_w_zero.item() - 105.0)

print(f"Zero-shot Pretrained CNN on Fani (GT=105 kt): Pred={pred_w_zero.item():.1f} kt, Error={zero_shot_err:.1f} kt")

# Fine-tune with low lr for 5 epochs
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-5, weight_decay=1e-4)
model.train()
for ep in range(5):
    for batch in train_loader:
        x = batch["tensor"].to(device)
        target_w = batch["wind_kt"].to(device)
        optimizer.zero_grad()
        pred_w, _ = model(x)
        loss = torch.nn.functional.mse_loss(pred_w.squeeze(-1), target_w)
        loss.backward()
        optimizer.step()
    print(f"  FT Epoch {ep+1}/5 | MSE Loss: {loss.item():.4f}")

model.eval()
with torch.no_grad():
    pred_w_ft, _ = model(tx)
    ft_err = abs(pred_w_ft.item() - 105.0)

print(f"After Fine-tuning on 8 samples (Fani GT=105 kt): Pred={pred_w_ft.item():.1f} kt, Error={ft_err:.1f} kt")
