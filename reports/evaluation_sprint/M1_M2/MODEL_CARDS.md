# VAYUMARG 3.0 — Experimental Candidate Model Cards (Phase M1/M2)

## Card 1: `A1_resnet18_ir1` (Satellite Intensity — Single-Channel IR1)
- **Architecture:** ResNet-18 (1-channel adapted conv1, 224×224, Dropout 0.2 + Linear)
- **Training Data:** `DATASET_A_TCIR` (2,310 train / 467 val / 427 test frames, 75 NIO storms, `JTWC_1min`)
- **Test Performance (3-seed):** MAE `8.526 ± 0.283 kt`, RMSE `13.315 kt`, Pearson `r = 0.7637`
- **Limitations:** Trained on JTWC 1-min labels; zero-shot INSAT transfer has 18.7 kt MAE without fine-tuning.

## Card 2: `A3_resnet18_ir1_wv` (Satellite Intensity — Dual-Channel IR1+WV)
- **Architecture:** ResNet-18 (2-channel adapted conv1, 224×224)
- **Test Performance (3-seed):** MAE `8.65 ± 0.507 kt`, RMSE `12.956 kt`, Pearson `r = 0.7871`
- **Strengths:** Highest Pearson correlation (`0.7871`) and lowest RMSE (`12.956 kt`) among all Model A candidates.

## Card 3: `Model B` IMD 3-Minute Future Wind (`LightGBM` / `CompactGRU` / `CompactTCN`)
- **Target:** `NEWDELHI_WIND` (`IMD_3min_ONLY`) at `+6h, +12h, +24h`
- **Performance (3-seed mean 3-horizon MAE):** LightGBM `5.857 kt`, CompactGRU `6.243 kt`, CompactTCN `6.249 kt` (vs Persistence `7.308 kt`).
- **Limitations:** High-intensity (`>=64 kt`) rapid intensification remains challenging due to sample sparsity in best-track records.
