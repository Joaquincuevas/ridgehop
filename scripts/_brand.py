"""Shared helpers for the generated brand images (repo social preview and Open Graph cards).

The logo artwork lives in docs/site/assets/brand/ (SVG sources plus PNG exports). The PNG layers these scripts
paste are plain 8-bit RGBA, so a tiny stdlib decoder is enough and no imaging library is needed.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BRAND_DIR = ROOT / "docs/site/assets/brand"

# Brand colours, taken from the approved logo artwork.
BG = (7, 7, 6, 255)
BONE = (234, 229, 216, 255)
MINT = (80, 213, 152, 255)
MUTED = (154, 150, 140, 255)


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def read_png_rgba(path: Path) -> np.ndarray:
    """Decode a non-interlaced 8-bit RGBA PNG into an (h, w, 4) uint8 array."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG")
    pos, idat, w = 8, [], 0
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        tag, body = data[pos + 4 : pos + 8], data[pos + 8 : pos + 8 + length]
        if tag == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if (depth, ctype, interlace) != (8, 6, 0):
                raise ValueError(f"{path}: only 8-bit RGBA, non-interlaced PNGs are supported")
        elif tag == b"IDAT":
            idat.append(body)
        pos += 12 + length
    raw = zlib.decompress(b"".join(idat))
    stride = w * 4
    rows = len(raw) // (stride + 1)
    out = np.zeros((rows, stride), dtype=np.uint8)
    prev = np.zeros(stride, dtype=np.int32)
    for y in range(rows):
        ftype = raw[y * (stride + 1)]
        line = np.frombuffer(raw, dtype=np.uint8, count=stride, offset=y * (stride + 1) + 1).astype(np.int32)
        if ftype == 0:
            cur = line
        elif ftype == 1:
            cur = np.cumsum(line.reshape(-1, 4), axis=0).reshape(-1) % 256
        elif ftype == 2:
            cur = (line + prev) % 256
        else:
            cur = line.copy()
            for i in range(stride):
                a = int(cur[i - 4]) if i >= 4 else 0
                c = int(prev[i - 4]) if i >= 4 else 0
                pred = (a + int(prev[i])) // 2 if ftype == 3 else _paeth(a, int(prev[i]), c)
                cur[i] = (cur[i] + pred) % 256
        out[y] = cur
        prev = cur
    return out.reshape(rows, w, 4)


def paste_rgba(img: np.ndarray, layer: np.ndarray, x: int, y: int) -> None:
    """Alpha-composite an RGBA layer onto an opaque RGBA image in place, top-left corner at (x, y)."""
    h, w = layer.shape[:2]
    region = img[y : y + h, x : x + w].astype(np.float32)
    src = layer[: region.shape[0], : region.shape[1]].astype(np.float32)
    alpha = src[..., 3:4] / 255.0
    region[..., :3] = src[..., :3] * alpha + region[..., :3] * (1.0 - alpha)
    img[y : y + h, x : x + w] = region.astype(np.uint8)
