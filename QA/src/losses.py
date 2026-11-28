"""Cross-entropy + Dice loss. Water is a minority class, so CE is weighted and Dice
optimises overlap directly. No-data pixels (IGNORE_INDEX) are skipped."""
import torch
import torch.nn as nn
import torch.nn.functional as F

from .dataset import IGNORE_INDEX


class CEDiceLoss(nn.Module):
    def __init__(self, water_weight=2.0, dice_weight=1.0):
        super().__init__()
        self.ce = nn.CrossEntropyLoss(
            weight=torch.tensor([1.0, water_weight]), ignore_index=IGNORE_INDEX
        )
        self.dice_weight = dice_weight

    def forward(self, logits, target):
        valid = target != IGNORE_INDEX
        if valid.sum() == 0:  # whole batch is no-data: avoid NaN
            return logits.sum() * 0.0

        ce = self.ce(logits, target)

        prob = F.softmax(logits, dim=1)[:, 1][valid]
        tgt = (target[valid] == 1).float()
        inter = (prob * tgt).sum()
        dice = 1.0 - (2.0 * inter + 1.0) / (prob.sum() + tgt.sum() + 1.0)

        return ce + self.dice_weight * dice
