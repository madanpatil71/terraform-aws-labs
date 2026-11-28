"""Evaluate a checkpoint on test splits, with a sensor-ablation study.

Sensor ablation (XAI at dataset level): blank one sensor's input and measure the
IoU drop. A large drop means the model depends heavily on that sensor.

Example:
    python evaluate.py --checkpoint checkpoints/fusion_best.pt
"""
import argparse

import torch
from torch.utils.data import DataLoader

from src.dataset import Sen1Floods11
from src.metrics import SegMetrics
from src.model import FloodSegNet


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--data-root", default="data/sen1floods11")
    p.add_argument("--splits", nargs="+", default=["test", "bolivia"])
    p.add_argument("--workers", type=int, default=2)
    return p.parse_args()


def load_model(path, device):
    ckpt = torch.load(path, map_location=device)
    model = FloodSegNet(ckpt["args"]["mode"]).to(device)
    model.load_state_dict(ckpt["model"])
    model.eval()
    return model


@torch.no_grad()
def run(model, loader, device, drop=None):
    metrics = SegMetrics()
    for s1, s2, y in loader:
        s1, s2, y = s1.to(device), s2.to(device), y.to(device)
        if drop == "s1":
            s1 = torch.zeros_like(s1)
        elif drop == "s2":
            s2 = torch.zeros_like(s2)
        metrics.update(model(s1, s2), y)
    return metrics.compute()


def main():
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_model(args.checkpoint, device)
    ablations = [None, "s1", "s2"] if model.mode in ("fusion", "early") else [None]

    print(f"Model mode: {model.mode}\n")
    print(f"{'split':<9} {'input':<14} {'IoU water':>9} {'mIoU':>7} {'F1':>7} {'Prec':>7} {'Recall':>7}")
    for split in args.splits:
        loader = DataLoader(Sen1Floods11(args.data_root, split), 4, num_workers=args.workers)
        for drop in ablations:
            m = run(model, loader, device, drop)
            label = "both sensors" if drop is None else f"{drop.upper()} blanked"
            print(f"{split:<9} {label:<14} {m['iou_water']:9.4f} {m['miou']:7.4f} "
                  f"{m['f1']:7.4f} {m['precision']:7.4f} {m['recall']:7.4f}")


if __name__ == "__main__":
    main()
