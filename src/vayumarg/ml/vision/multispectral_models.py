"""Multispectral Deep Learning Models for Tropical Cyclone Intensity Estimation.

Supports:
- Ablation configurations:
  * A0: 1-channel baseline (TIR-1)
  * A1: 2-channel transferable representation (TIR-1 + WV)
  * A2: 3-channel split-window representation (TIR-1 + TIR-2 + WV)
  * A3: 4-channel full multispectral representation (TIR-1 + TIR-2 + WV + MIR)
- Modular modality-specific stems or monolithic multi-channel input convs.
- Dual-head intensity regression + 6-class operational categorization.
- Full gradient backpropagation and multi-task loss computation.
"""

from typing import Any, Sequence
import torch
import torch.nn as nn
import torchvision.models as models

from vayumarg.ml.vision.multispectral_dataset import ABLATION_CONFIGS, validate_channel_selection


class ModalitySpecificStem(nn.Module):
    """Individual lightweight convolutional stem for a single spectral modality."""

    def __init__(self, out_channels: int = 16):
        super().__init__()
        self.conv1 = nn.Conv2d(1, out_channels, kernel_size=3, stride=2, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_channels)
        self.relu = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_channels)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: (B, 1, H, W)
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.relu(self.bn2(self.conv2(out)))
        return out


class MultispectralCycloneCNN(nn.Module):
    """Multispectral Deep Learning Model for Satellite Tropical Cyclone Intensity Estimation."""

    def __init__(
        self,
        ablation_id: str = "A3",
        custom_channels: Sequence[str] | None = None,
        stem_type: str = "modular",  # 'modular' or 'monolithic'
        pretrained_backbone: bool = False,
        dropout_rate: float = 0.2,
    ):
        super().__init__()

        if custom_channels is not None:
            self.channels = validate_channel_selection(custom_channels)
            self.ablation_id = f"CUSTOM_{len(self.channels)}CH"
        else:
            ablation_key = ablation_id.upper()
            if ablation_key not in ABLATION_CONFIGS:
                raise ValueError(f"Unknown ablation ID '{ablation_id}'. Must be one of {list(ABLATION_CONFIGS.keys())}")
            self.ablation_id = ablation_key
            self.channels = ABLATION_CONFIGS[ablation_key]

        self.in_channels = len(self.channels)
        self.stem_type = stem_type.lower()
        self.dropout_rate = dropout_rate

        # Input stem definition
        if self.stem_type == "modular":
            self.stems = nn.ModuleList([
                ModalitySpecificStem(out_channels=16) for _ in range(self.in_channels)
            ])
            # Combined projection to ResNet-18 layer1 channels (64)
            self.stem_projector = nn.Sequential(
                nn.Conv2d(16 * self.in_channels, 64, kernel_size=3, stride=1, padding=1, bias=False),
                nn.BatchNorm2d(64),
                nn.ReLU(inplace=True),
                nn.MaxPool2d(kernel_size=3, stride=2, padding=1),
            )
        elif self.stem_type == "monolithic":
            self.stems = None
            self.stem_projector = nn.Sequential(
                nn.Conv2d(self.in_channels, 64, kernel_size=7, stride=2, padding=3, bias=False),
                nn.BatchNorm2d(64),
                nn.ReLU(inplace=True),
                nn.MaxPool2d(kernel_size=3, stride=2, padding=1),
            )
        else:
            raise ValueError(f"Invalid stem_type '{stem_type}'. Supported: 'modular', 'monolithic'")

        # ResNet-18 Backbone layers (starting from layer1)
        base_resnet = models.resnet18(weights=models.ResNet18_Weights.DEFAULT if pretrained_backbone else None)
        self.layer1 = base_resnet.layer1
        self.layer2 = base_resnet.layer2
        self.layer3 = base_resnet.layer3
        self.layer4 = base_resnet.layer4
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))

        feature_dim = 512

        # Dual prediction heads
        self.regressor_head = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(inplace=True),
            nn.Dropout(p=self.dropout_rate),
            nn.Linear(128, 1),
        )

        self.classifier_head = nn.Sequential(
            nn.Linear(feature_dim, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(inplace=True),
            nn.Dropout(p=self.dropout_rate),
            nn.Linear(128, 6),
        )

    def extract_features(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass through input stem and convolutional backbone to extract 512-dim embedding."""
        if x.shape[1] != self.in_channels:
            raise ValueError(
                f"Model configured for {self.in_channels} channels ({self.channels}), "
                f"but received tensor with {x.shape[1]} channels."
            )

        if self.stem_type == "modular":
            stem_outs = []
            for i in range(self.in_channels):
                ch_slice = x[:, i : i + 1, :, :]
                stem_outs.append(self.stems[i](ch_slice))
            concat_stem = torch.cat(stem_outs, dim=1)
            h = self.stem_projector(concat_stem)
        else:
            h = self.stem_projector(x)

        h = self.layer1(h)
        h = self.layer2(h)
        h = self.layer3(h)
        h = self.layer4(h)
        h = self.avgpool(h)
        features = torch.flatten(h, 1)
        return features

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Forward pass.

        Returns:
            Tuple of (wind_speed_regression, category_classification_logits)
            wind_speed_regression shape: (B, 1)
            category_classification_logits shape: (B, 6)
        """
        features = self.extract_features(x)
        wind_pred = self.regressor_head(features)
        cat_logits = self.classifier_head(features)
        return wind_pred, cat_logits

    def compute_loss(
        self,
        wind_pred: torch.Tensor,
        cat_logits: torch.Tensor,
        wind_target: torch.Tensor,
        cat_target: torch.Tensor,
        loss_weight_classification: float = 0.5,
    ) -> dict[str, torch.Tensor]:
        """Compute multi-task regression (SmoothL1) + classification (CrossEntropy) loss."""
        # Ensure correct shapes
        if wind_pred.ndim > 1 and wind_pred.shape[-1] == 1:
            wind_pred = wind_pred.squeeze(-1)
        if wind_target.ndim > 1 and wind_target.shape[-1] == 1:
            wind_target = wind_target.squeeze(-1)

        reg_loss = nn.functional.smooth_l1_loss(wind_pred, wind_target)
        cls_loss = nn.functional.cross_entropy(cat_logits, cat_target)
        total_loss = reg_loss + (loss_weight_classification * cls_loss)

        return {
            "loss": total_loss,
            "loss_regression": reg_loss,
            "loss_classification": cls_loss,
        }

    def get_metadata(self) -> dict[str, Any]:
        """Return architecture and training contract metadata."""
        return {
            "ablation_id": self.ablation_id,
            "in_channels": self.in_channels,
            "channels_used": self.channels,
            "stem_type": self.stem_type,
            "dropout_rate": self.dropout_rate,
            "parameter_count": sum(p.numel() for p in self.parameters()),
            "trainable_parameter_count": sum(p.numel() for p in self.parameters() if p.requires_grad),
        }
