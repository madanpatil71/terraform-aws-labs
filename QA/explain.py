"""Explain one prediction with three XAI methods and save a figure + JSON summary.

1. Sensor-reliance map  - fusion gate weights: where the model trusts SAR vs optical
2. Grad-CAM             - which regions drive the 'water' decision
3. Integrated Gradients - how much each band (S1 VV/VH, S2 B1..B12) contributes

Example:
    python explain.py --checkpoint checkpoints/fusion_best.pt --split bolivia --index 3
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # save figures without a display
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F
from matplotlib.colors import ListedColormap

from evaluate import load_model
from src.dataset import ALL_BANDS, IGNORE_INDEX, Sen1Floods11


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--data-root", default="data/sen1floods11")
    p.add_argument("--split", default="test")
    p.add_argument("--index", type=int, default=0)
    p.add_argument("--cam-layer", default="decoder.blocks.1",
                   help="module name for Grad-CAM (see model.named_modules())")
    p.add_argument("--ig-steps", type=int, default=32)
    p.add_argument("--ig-chunk", type=int, default=8, help="IG steps per forward pass")
    p.add_argument("--out", default="outputs/explain")
    return p.parse_args()


def sensor_reliance(model, size):
    """Average SAR gate weight over all scales, upsampled to image size. 1 = all SAR."""
    weights = model.modality_weights()
    if not weights:
        return None
    maps = [F.interpolate(w[:, 0:1], size=size, mode="bilinear", align_corners=False)
            for w in weights]
    return torch.stack(maps).mean(0)[0, 0].cpu().numpy()


def grad_cam(model, s1, s2, layer_name, mask):
    modules = dict(model.named_modules())
    if layer_name not in modules:
        raise KeyError(f"Layer '{layer_name}' not found in model")
    store = {}

    def hook(_module, _inp, out):
        store["act"] = out
        out.register_hook(lambda g: store.__setitem__("grad", g))

    handle = modules[layer_name].register_forward_hook(hook)
    try:
        model.zero_grad()
        logits = model(s1, s2)
        score = (logits[:, 1] * mask).sum() / mask.sum().clamp(min=1)
        score.backward()
    finally:
        handle.remove()

    weights = store["grad"].mean(dim=(2, 3), keepdim=True)
    cam = F.relu((weights * store["act"]).sum(dim=1, keepdim=True))
    cam = F.interpolate(cam, size=s1.shape[-2:], mode="bilinear", align_corners=False)[0, 0]
    return (cam / (cam.max() + 1e-8)).detach().cpu().numpy()


def integrated_gradients(model, s1, s2, mask, steps, chunk):
    """IG with a zero baseline for both sensors. Returns (1,C,H,W) attributions each."""
    alphas = torch.linspace(1.0 / steps, 1.0, steps, device=s1.device)
    g1_sum, g2_sum = torch.zeros_like(s1), torch.zeros_like(s2)
    for i in range(0, steps, chunk):
        a = alphas[i:i + chunk].view(-1, 1, 1, 1)
        x1 = (a * s1).requires_grad_(True)
        x2 = (a * s2).requires_grad_(True)
        score = (model(x1, x2)[:, 1] * mask).sum()
        g1, g2 = torch.autograd.grad(score, [x1, x2], allow_unused=True)
        if g1 is not None:
            g1_sum += g1.sum(0, keepdim=True)
        if g2 is not None:
            g2_sum += g2.sum(0, keepdim=True)
    return s1 * g1_sum / steps, s2 * g2_sum / steps


def band_importance(attr1, attr2):
    per_band = torch.cat([attr1, attr2], dim=1).abs().sum(dim=(0, 2, 3))
    share = per_band / per_band.sum().clamp(min=1e-12)
    return {b: float(v) for b, v in zip(ALL_BANDS, share.cpu())}


def plot(out_path, name, s1, s2, y, pred, reliance, cam, importance):
    rgb = np.clip(s2[[3, 2, 1]].transpose(1, 2, 0) * 3.5, 0, 1)  # B4,B3,B2 brightened
    label = np.ma.masked_where(y == IGNORE_INDEX, y)
    water_cmap = ListedColormap(["#d9c9a3", "#1f5fbf"])

    fig, axes = plt.subplots(2, 4, figsize=(20, 10))
    ax = axes.ravel()
    ax[0].imshow(rgb); ax[0].set_title("Sentinel-2 RGB")
    ax[1].imshow(s1[0], cmap="gray"); ax[1].set_title("Sentinel-1 VV")
    ax[2].imshow(label, cmap=water_cmap, vmin=0, vmax=1); ax[2].set_title("Ground truth (grey = no data)")
    ax[2].set_facecolor("#888888")
    ax[3].imshow(pred, cmap=water_cmap, vmin=0, vmax=1); ax[3].set_title("Prediction")

    if reliance is not None:
        im = ax[4].imshow(reliance, cmap="coolwarm", vmin=0, vmax=1)
        ax[4].set_title("Sensor reliance (red = SAR, blue = optical)")
        fig.colorbar(im, ax=ax[4], fraction=0.046)
    else:
        ax[4].text(0.5, 0.5, "No fusion gates\n(non-fusion mode)", ha="center", va="center")

    ax[5].imshow(rgb); ax[5].imshow(cam, cmap="jet", alpha=0.45)
    ax[5].set_title("Grad-CAM (water class)")

    err = np.zeros((*pred.shape, 3))
    valid = y != IGNORE_INDEX
    err[valid & (pred == 1) & (y == 1)] = [1, 1, 1]      # correct water
    err[valid & (pred == 1) & (y == 0)] = [1, 0.2, 0.2]  # false alarm
    err[valid & (pred == 0) & (y == 1)] = [1, 0.8, 0]    # missed water
    ax[6].imshow(err); ax[6].set_title("Errors: white=TP, red=FP, yellow=FN")

    names, vals = list(importance), list(importance.values())
    colors = ["#c0392b" if n.startswith("S1") else "#2e86c1" for n in names]
    ax[7].barh(names[::-1], vals[::-1], color=colors[::-1])
    ax[7].set_title("Integrated Gradients band importance")
    ax[7].set_xlabel("share of total attribution")

    for a in ax[:7]:
        a.axis("off")
    fig.suptitle(name, fontsize=14)
    fig.tight_layout()
    fig.savefig(out_path, dpi=120)
    plt.close(fig)


def main():
    args = parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = load_model(args.checkpoint, device)

    ds = Sen1Floods11(args.data_root, args.split)
    if not 0 <= args.index < len(ds):
        raise IndexError(f"--index must be in [0, {len(ds) - 1}]")
    name = ds.name(args.index)
    s1, s2, y = ds[args.index]
    s1, s2 = s1[None].to(device), s2[None].to(device)

    # Prediction + sensor gates (gates are filled by this forward pass)
    with torch.no_grad():
        logits = model(s1, s2)
    pred = logits.argmax(1)[0]
    reliance = sensor_reliance(model, s1.shape[-2:])

    # Explain the predicted water pixels; fall back to the whole chip if none
    mask = (pred == 1).float()[None]
    if mask.sum() == 0:
        print("No water predicted; explaining the water score over the whole chip.")
        mask = torch.ones_like(mask)

    cam = grad_cam(model, s1, s2, args.cam_layer, mask)
    attr1, attr2 = integrated_gradients(model, s1, s2, mask, args.ig_steps, args.ig_chunk)
    importance = band_importance(attr1, attr2)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    y_np, pred_np = y.numpy(), pred.cpu().numpy()
    plot(out_dir / f"{name}.png", name, s1[0].cpu().numpy(), s2[0].cpu().numpy(),
         y_np, pred_np, reliance, cam, importance)

    valid = y_np != IGNORE_INDEX
    tp = int(((pred_np == 1) & (y_np == 1) & valid).sum())
    fp = int(((pred_np == 1) & (y_np == 0) & valid).sum())
    fn = int(((pred_np == 0) & (y_np == 1) & valid).sum())
    s1_share = sum(v for k, v in importance.items() if k.startswith("S1"))
    summary = {
        "chip": name,
        "mode": model.mode,
        "iou_water": tp / (tp + fp + fn) if (tp + fp + fn) else None,
        "ig_sensor_share": {"S1": s1_share, "S2": 1 - s1_share},
        "mean_sar_gate_weight": float(reliance.mean()) if reliance is not None else None,
        "band_importance": importance,
    }
    (out_dir / f"{name}.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "band_importance"}, indent=2))
    print(f"Saved {out_dir / (name + '.png')}")


if __name__ == "__main__":
    main()
