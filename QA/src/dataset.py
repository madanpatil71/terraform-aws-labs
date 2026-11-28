"""Sen1Floods11 hand-labelled dataset: Sentinel-1 SAR + Sentinel-2 optical + water mask.

Label values in LabelHand: -1 = no data, 0 = not water, 1 = water.
No-data pixels are mapped to IGNORE_INDEX so the loss and metrics skip them.
"""
import csv
from pathlib import Path

import numpy as np
import rasterio
import torch
from torch.utils.data import Dataset

IGNORE_INDEX = 255
S1_BANDS = ["VV", "VH"]
S2_BANDS = ["B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B8A", "B9", "B10", "B11", "B12"]
ALL_BANDS = [f"S1-{b}" for b in S1_BANDS] + [f"S2-{b}" for b in S2_BANDS]

SPLIT_FILES = {
    "train": "flood_train_data.csv",
    "valid": "flood_valid_data.csv",
    "test": "flood_test_data.csv",
    "bolivia": "flood_bolivia_data.csv",  # country never seen in training
}


def read_tif(path: Path) -> np.ndarray:
    with rasterio.open(path) as src:
        return src.read().astype(np.float32)  # (bands, H, W)


def normalize_s1(x: np.ndarray) -> np.ndarray:
    """SAR backscatter in dB -> [0, 1]. Water is dark (very negative dB)."""
    x = np.nan_to_num(x, nan=-30.0, posinf=0.0, neginf=-30.0)
    return (np.clip(x, -30.0, 0.0) + 30.0) / 30.0


def normalize_s2(x: np.ndarray) -> np.ndarray:
    """Sentinel-2 L1C reflectance (0-10000) -> [0, 1]."""
    x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    return np.clip(x / 10000.0, 0.0, 1.0)


def prepare_label(y: np.ndarray) -> np.ndarray:
    y = y[0].astype(np.int64)
    y[(y != 0) & (y != 1)] = IGNORE_INDEX
    return y


class Sen1Floods11(Dataset):
    def __init__(self, root, split="train", crop_size=None, augment=False):
        root = Path(root)
        hand = root / "HandLabeled"
        split_csv = root / "splits" / SPLIT_FILES[split]
        if not split_csv.exists():
            raise FileNotFoundError(f"{split_csv} not found. Run scripts/download_data.ps1 first.")

        self.items = []
        with open(split_csv, newline="") as f:
            for row in csv.reader(f):
                if len(row) < 2:
                    continue
                s1_name, label_name = row[0].strip(), row[1].strip()
                s2_name = s1_name.replace("S1Hand", "S2Hand")
                self.items.append((
                    hand / "S1Hand" / s1_name,
                    hand / "S2Hand" / s2_name,
                    hand / "LabelHand" / label_name,
                ))
        if not self.items:
            raise RuntimeError(f"No samples listed in {split_csv}")
        for p in self.items[0]:
            if not p.exists():
                raise FileNotFoundError(f"Missing chip {p}. Is the download complete?")

        self.crop_size = crop_size
        self.augment = augment

    def __len__(self):
        return len(self.items)

    def name(self, idx):
        return self.items[idx][0].name.replace("_S1Hand.tif", "")

    def _augment(self, s1, s2, y):
        # Same random crop / flip / rotation for all three arrays
        if self.crop_size:
            h, w = y.shape
            c = self.crop_size
            top = np.random.randint(0, h - c + 1)
            left = np.random.randint(0, w - c + 1)
            s1 = s1[:, top:top + c, left:left + c]
            s2 = s2[:, top:top + c, left:left + c]
            y = y[top:top + c, left:left + c]
        if np.random.rand() < 0.5:
            s1, s2, y = s1[:, :, ::-1], s2[:, :, ::-1], y[:, ::-1]
        if np.random.rand() < 0.5:
            s1, s2, y = s1[:, ::-1, :], s2[:, ::-1, :], y[::-1, :]
        k = np.random.randint(4)
        s1, s2, y = np.rot90(s1, k, (1, 2)), np.rot90(s2, k, (1, 2)), np.rot90(y, k)
        return s1, s2, y

    def __getitem__(self, idx):
        s1_path, s2_path, y_path = self.items[idx]
        s1 = normalize_s1(read_tif(s1_path))
        s2 = normalize_s2(read_tif(s2_path))
        y = prepare_label(read_tif(y_path))
        if self.augment:
            s1, s2, y = self._augment(s1, s2, y)
        return (
            torch.from_numpy(np.ascontiguousarray(s1)),
            torch.from_numpy(np.ascontiguousarray(s2)),
            torch.from_numpy(np.ascontiguousarray(y)),
        )
