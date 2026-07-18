"""Crop the top photo from composite social-media style images."""

from __future__ import annotations

import base64
import io
import re

import numpy as np
from PIL import Image
from scipy.signal import find_peaks

_DATA_URI_RE = re.compile(r"^data:image/[\w+.-]+;base64,", re.IGNORECASE)


def decode_base64_image(data: str) -> Image.Image:
    """Decode a base64 string (with or without data-URI prefix) to a PIL Image."""
    cleaned = _DATA_URI_RE.sub("", data.strip())
    raw = base64.b64decode(cleaned)
    return Image.open(io.BytesIO(raw))


def encode_base64_image(image: Image.Image, fmt: str = "PNG") -> str:
    """Encode a PIL Image as a base64 string."""
    buffer = io.BytesIO()
    image.save(buffer, format=fmt)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _find_text_split(dark_ratios: list[float], height: int) -> int:
    split_y = height // 2
    for y in range(height // 5, height * 4 // 5):
        if dark_ratios[y] <= 0.75:
            continue
        for transition in range(y, max(y - 80, 0), -1):
            if dark_ratios[transition] < 0.25:
                return transition
        break
    return split_y


def _detect_tight_photo_box(arr: np.ndarray, panel_l: int, panel_r: int, split_y: int) -> tuple[int, int, int, int]:
    """Detect inner photo rectangle within the content panel (excludes blur sidebars)."""
    panel = arr[:, panel_l : panel_r + 1]
    photo_lum = (
        0.299 * panel[:split_y, :, 0]
        + 0.587 * panel[:split_y, :, 1]
        + 0.114 * panel[:split_y, :, 2]
    )
    _, pw = photo_lum.shape

    gx = np.abs(np.diff(photo_lum, axis=1))
    col_edge = gx.sum(axis=0)

    col_peaks, _ = find_peaks(col_edge, height=float(col_edge.mean()), distance=8)

    left_zone = col_peaks[col_peaks < pw * 0.35]
    right_zone = col_peaks[col_peaks > pw * 0.65]

    left_x = int(left_zone[np.argmax(col_edge[left_zone])]) if len(left_zone) else 0
    right_x = int(right_zone[np.argmax(col_edge[right_zone])]) if len(right_zone) else pw - 1

    return panel_l + left_x, 0, panel_l + right_x + 1, split_y


def crop_top_photo(image: Image.Image) -> Image.Image:
    """
    Extract the top photograph from a composite image.

    Detects the content panel, the photo/text boundary, and the inner
    photo box (excluding blur letterboxing on the sides).
    """
    arr = np.array(image.convert("RGB"))
    height, width = arr.shape[:2]

    luminance = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    gx_full = np.abs(np.diff(luminance, axis=1))
    col_gx_full = gx_full.mean(axis=0)
    gt = float(col_gx_full.mean() + col_gx_full.std())
    edge_cols = np.where(col_gx_full > gt)[0]

    col_std = luminance.std(axis=0)
    content_cols = np.where(col_std > 15)[0]
    std_left = int(content_cols[0]) if len(content_cols) else 0
    std_right = int(content_cols[-1]) if len(content_cols) else width - 1

    if len(edge_cols):
        panel_l, panel_r = int(edge_cols[0]), int(edge_cols[-1])
    else:
        panel_l, panel_r = std_left, std_right

    strip = arr[:, panel_l : panel_r + 1]
    dark_ratios: list[float] = []
    for y in range(height):
        row = strip[y]
        lum = 0.299 * row[:, 0] + 0.587 * row[:, 1] + 0.114 * row[:, 2]
        dark_ratios.append(float((lum < 35).mean()))

    split_y = _find_text_split(dark_ratios, height)
    box = _detect_tight_photo_box(arr, panel_l, panel_r, split_y)

    return image.crop(box)
