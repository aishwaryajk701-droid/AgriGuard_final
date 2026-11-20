"""Shared EfficientNet-B0 model definition for seed training and inference."""
from __future__ import annotations


def build_seed_model(taxonomy_classes: int, pretrained: bool = False):
    import torch.nn as nn
    from torchvision import models

    weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
    backbone = models.efficientnet_b0(weights=weights)
    feature_count = backbone.classifier[-1].in_features
    backbone.classifier = nn.Identity()

    class SeedAuthenticityNetwork(nn.Module):
        def __init__(self):
            super().__init__()
            self.backbone = backbone
            self.authenticity_head = nn.Linear(feature_count, 2)
            self.taxonomy_head = nn.Linear(feature_count, taxonomy_classes)

        def forward(self, images):
            features = self.backbone(images)
            return {
                "authenticity": self.authenticity_head(features),
                "taxonomy": self.taxonomy_head(features),
            }

    return SeedAuthenticityNetwork()
