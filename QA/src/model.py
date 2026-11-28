"""Multisensor U-Net for flood segmentation.

Modes:
  fusion : two encoders (S1 SAR, S2 optical) merged by per-pixel gated fusion at every scale
  early  : S1 + S2 stacked as input channels to one encoder (baseline)
  s1     : SAR only (baseline)
  s2     : optical only (baseline)

The fusion gates are interpretable: at each pixel they output softmax weights
(w_sar, w_opt) that show which sensor the model relies on (e.g. SAR under clouds).
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

MODES = ("fusion", "early", "s1", "s2")


def conv_block(in_ch, out_ch):
    return nn.Sequential(
        nn.Conv2d(in_ch, out_ch, 3, padding=1, bias=False),
        nn.BatchNorm2d(out_ch),
        nn.ReLU(inplace=True),
        nn.Conv2d(out_ch, out_ch, 3, padding=1, bias=False),
        nn.BatchNorm2d(out_ch),
        nn.ReLU(inplace=True),
    )


class Encoder(nn.Module):
    def __init__(self, in_ch, widths):
        super().__init__()
        self.stages = nn.ModuleList()
        prev = in_ch
        for w in widths:
            self.stages.append(conv_block(prev, w))
            prev = w

    def forward(self, x):
        feats = []
        for i, stage in enumerate(self.stages):
            if i > 0:
                x = F.max_pool2d(x, 2)
            x = stage(x)
            feats.append(x)
        return feats


class GatedFusion(nn.Module):
    """Per-pixel softmax gate over the two sensors' feature maps."""

    def __init__(self, ch):
        super().__init__()
        hidden = max(ch // 4, 8)
        self.gate = nn.Sequential(
            nn.Conv2d(2 * ch, hidden, 1, bias=False),
            nn.BatchNorm2d(hidden),
            nn.ReLU(inplace=True),
            nn.Conv2d(hidden, 2, 1),
        )
        self.last_weights = None  # (B, 2, h, w): [:,0]=SAR weight, [:,1]=optical weight

    def forward(self, f_sar, f_opt):
        w = torch.softmax(self.gate(torch.cat([f_sar, f_opt], dim=1)), dim=1)
        self.last_weights = w.detach()
        return w[:, 0:1] * f_sar + w[:, 1:2] * f_opt


class Decoder(nn.Module):
    def __init__(self, widths, num_classes):
        super().__init__()
        self.ups = nn.ModuleList()
        self.blocks = nn.ModuleList()
        for i in range(len(widths) - 1, 0, -1):
            self.ups.append(nn.ConvTranspose2d(widths[i], widths[i - 1], 2, stride=2))
            self.blocks.append(conv_block(2 * widths[i - 1], widths[i - 1]))
        self.head = nn.Conv2d(widths[0], num_classes, 1)

    def forward(self, feats):
        x = feats[-1]
        for up, block, skip in zip(self.ups, self.blocks, reversed(feats[:-1])):
            x = up(x)
            if x.shape[-2:] != skip.shape[-2:]:
                x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
            x = block(torch.cat([x, skip], dim=1))
        return self.head(x)


class FloodSegNet(nn.Module):
    def __init__(self, mode="fusion", s1_ch=2, s2_ch=13, num_classes=2,
                 widths=(32, 64, 128, 256, 512)):
        super().__init__()
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.mode = mode
        if mode == "fusion":
            self.enc_s1 = Encoder(s1_ch, widths)
            self.enc_s2 = Encoder(s2_ch, widths)
            self.fusions = nn.ModuleList(GatedFusion(w) for w in widths)
        else:
            in_ch = {"early": s1_ch + s2_ch, "s1": s1_ch, "s2": s2_ch}[mode]
            self.encoder = Encoder(in_ch, widths)
        self.decoder = Decoder(widths, num_classes)

    def encode(self, s1, s2):
        if self.mode == "fusion":
            f1, f2 = self.enc_s1(s1), self.enc_s2(s2)
            return [fuse(a, b) for fuse, a, b in zip(self.fusions, f1, f2)]
        if self.mode == "early":
            return self.encoder(torch.cat([s1, s2], dim=1))
        return self.encoder(s1 if self.mode == "s1" else s2)

    def forward(self, s1, s2):
        return self.decoder(self.encode(s1, s2))

    def modality_weights(self):
        """List of (B, 2, h, w) gate maps from the last forward pass (fusion mode only)."""
        if self.mode != "fusion":
            return None
        return [f.last_weights for f in self.fusions]
