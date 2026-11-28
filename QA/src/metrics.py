"""Confusion-matrix metrics for the water class, ignoring no-data pixels."""
import torch

from .dataset import IGNORE_INDEX


class SegMetrics:
    def __init__(self):
        self.tp = self.fp = self.fn = self.tn = 0

    @torch.no_grad()
    def update(self, logits, target):
        pred = logits.argmax(dim=1)
        valid = target != IGNORE_INDEX
        p = pred[valid] == 1
        t = target[valid] == 1
        self.tp += (p & t).sum().item()
        self.fp += (p & ~t).sum().item()
        self.fn += (~p & t).sum().item()
        self.tn += (~p & ~t).sum().item()

    def compute(self):
        eps = 1e-9
        tp, fp, fn, tn = self.tp, self.fp, self.fn, self.tn
        iou_water = tp / (tp + fp + fn + eps)
        iou_land = tn / (tn + fp + fn + eps)
        precision = tp / (tp + fp + eps)
        recall = tp / (tp + fn + eps)
        return {
            "iou_water": iou_water,
            "miou": (iou_water + iou_land) / 2,
            "f1": 2 * precision * recall / (precision + recall + eps),
            "precision": precision,
            "recall": recall,
            "accuracy": (tp + tn) / (tp + fp + fn + tn + eps),
        }
