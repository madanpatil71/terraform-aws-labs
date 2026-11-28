"""Train a flood segmentation model on Sen1Floods11.

Example:
    python train.py --mode fusion --epochs 50
"""
import argparse
import csv
import random
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from src.dataset import Sen1Floods11
from src.losses import CEDiceLoss
from src.metrics import SegMetrics
from src.model import MODES, FloodSegNet


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--data-root", default="data/sen1floods11")
    p.add_argument("--mode", choices=MODES, default="fusion")
    p.add_argument("--epochs", type=int, default=50)
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--crop", type=int, default=256, help="random crop size for training")
    p.add_argument("--water-weight", type=float, default=2.0)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="checkpoints")
    return p.parse_args()


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


@torch.no_grad()
def validate(model, loader, device):
    model.eval()
    metrics = SegMetrics()
    for s1, s2, y in loader:
        s1, s2, y = s1.to(device), s2.to(device), y.to(device)
        metrics.update(model(s1, s2), y)
    return metrics.compute()


def main():
    args = parse_args()
    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = device.type == "cuda"
    print(f"Device: {device} | mode: {args.mode}")

    train_ds = Sen1Floods11(args.data_root, "train", crop_size=args.crop, augment=True)
    val_ds = Sen1Floods11(args.data_root, "valid")
    train_dl = DataLoader(train_ds, args.batch_size, shuffle=True, drop_last=True,
                          num_workers=args.workers, pin_memory=use_amp)
    val_dl = DataLoader(val_ds, 4, num_workers=args.workers, pin_memory=use_amp)
    print(f"Train chips: {len(train_ds)} | Valid chips: {len(val_ds)}")

    model = FloodSegNet(args.mode).to(device)
    criterion = CEDiceLoss(water_weight=args.water_weight).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = out_dir / f"{args.mode}_best.pt"
    history_path = out_dir / f"{args.mode}_history.csv"
    best_iou = -1.0

    with open(history_path, "w", newline="") as hist_file:
        writer = csv.writer(hist_file)
        writer.writerow(["epoch", "train_loss", "val_iou_water", "val_f1", "val_miou"])

        for epoch in range(1, args.epochs + 1):
            model.train()
            running = 0.0
            for s1, s2, y in train_dl:
                s1, s2, y = s1.to(device), s2.to(device), y.to(device)
                optimizer.zero_grad(set_to_none=True)
                with torch.autocast(device_type=device.type, enabled=use_amp):
                    loss = criterion(model(s1, s2), y)
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
                running += loss.item()
            scheduler.step()

            train_loss = running / max(len(train_dl), 1)
            m = validate(model, val_dl, device)
            writer.writerow([epoch, f"{train_loss:.4f}", f"{m['iou_water']:.4f}",
                             f"{m['f1']:.4f}", f"{m['miou']:.4f}"])
            hist_file.flush()

            flag = ""
            if m["iou_water"] > best_iou:
                best_iou = m["iou_water"]
                torch.save({"model": model.state_dict(), "args": vars(args),
                            "epoch": epoch, "metrics": m}, ckpt_path)
                flag = "  <- best, saved"
            print(f"Epoch {epoch:3d} | loss {train_loss:.4f} | val IoU(water) "
                  f"{m['iou_water']:.4f} | F1 {m['f1']:.4f}{flag}")

    print(f"Best val IoU(water): {best_iou:.4f} -> {ckpt_path}")


if __name__ == "__main__":  # required on Windows for DataLoader workers
    main()
