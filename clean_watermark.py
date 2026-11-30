"""
Gemini & Google Flow Watermark Remover (Reverse Alpha Blending)
Auto-detects Google Flow / Gemini corner overlays (4-pointed Star & rounded 'AI' Pill)
and mathematically reverses sRGB alpha blending:
    I_clean = (I_watermarked - 255 * alpha) / (1 - alpha)
preserving underlying textures, film grain, and fine details with zero blur.
"""

import argparse
from pathlib import Path
import cv2
import numpy as np

ROOT_DIR = Path(__file__).parent
ASSETS_DIR = ROOT_DIR / "assets" if (ROOT_DIR / "assets").exists() else ROOT_DIR

STAR_ALPHA_PATH = ASSETS_DIR / "flow_star_alpha_1376x768.npy"
PILL_ALPHA_PATH = ASSETS_DIR / "flow_ai_pill_alpha_1376x768.npy"

STAR_ROI = (610, 670, 1218, 1278)   # 60x60 ROI calibrated on 1376x768
PILL_ROI = (698, 738, 1292, 1348)   # 40x56 ROI calibrated on 1376x768

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def _scale_roi(roi, w, h):
    y0, y1, x0, x1 = roi
    if (h, w) == (768, 1376):
        return y0, y1, x0, x1
    sx, sy = w / 1376.0, h / 768.0
    return int(round(y0 * sy)), int(round(y1 * sy)), int(round(x0 * sx)), int(round(x1 * sx))


def _detect_overlay(img_f32, roi, alpha):
    """Detect watermark presence via normalized gradient correlation + positive luminance lift."""
    y0, y1, x0, x1 = roi
    patch = img_f32[y0:y1, x0:x1].mean(axis=2)
    a = alpha if alpha.shape == patch.shape else cv2.resize(alpha, (patch.shape[1], patch.shape[0]), interpolation=cv2.INTER_LANCZOS4)

    gx_p = cv2.Sobel(patch, cv2.CV_32F, 1, 0, ksize=3)
    gy_p = cv2.Sobel(patch, cv2.CV_32F, 0, 1, ksize=3)
    gx_a = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3)
    gy_a = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)

    num = float(np.sum(gx_p * gx_a + gy_p * gy_a))
    den = float(np.sqrt(np.sum(gx_p**2 + gy_p**2) * np.sum(gx_a**2 + gy_a**2)) + 1e-6)
    corr = num / den

    core = patch[a >= (0.85 * a.max())].mean() if np.any(a >= 0.85 * a.max()) else 0.0
    ring = patch[a < 0.01].mean() if np.any(a < 0.01) else 0.0
    lift = float(core - ring)
    return (corr > 0.18 and lift > 15.0), corr


def _apply_reverse_alpha(out_f32, roi, alpha, heal_rim=False):
    y0, y1, x0, x1 = roi
    h, w = y1 - y0, x1 - x0
    a = alpha if alpha.shape == (h, w) else cv2.resize(alpha, (w, h), interpolation=cv2.INTER_LANCZOS4)
    a_clipped = np.clip(a, 0.0, 0.95)
    a3 = a_clipped[:, :, None]

    sub = out_f32[y0:y1, x0:x1]
    clean_sub = np.clip((sub - 255.0 * a3) / (1.0 - a3), 0.0, 255.0)

    if heal_rim:
        u8 = np.round(clean_sub).astype(np.uint8)
        rim = ((a_clipped > 0.02) & (a_clipped < 0.45)).astype(np.uint8) * 255
        if rim.shape == (40, 56):
            rim[10:30, 14:45] = 0
        u8 = cv2.inpaint(u8, rim, inpaintRadius=1, flags=cv2.INPAINT_TELEA)
        clean_sub = u8.astype(np.float32)

    out_f32[y0:y1, x0:x1] = clean_sub
    return out_f32


def clean_watermark(image_path, output_path=None):
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Could not open image: {image_path}")
    h, w = img.shape[:2]
    out_f32 = img.astype(np.float32)
    applied = []

    if STAR_ALPHA_PATH.exists():
        star_a = np.load(str(STAR_ALPHA_PATH)).astype(np.float32)
        s_roi = _scale_roi(STAR_ROI, w, h)
        ok, score = _detect_overlay(out_f32, s_roi, star_a)
        if ok:
            out_f32 = _apply_reverse_alpha(out_f32, s_roi, star_a, heal_rim=False)
            applied.append(f"star(corr={score:.2f})")

    if PILL_ALPHA_PATH.exists():
        pill_a = np.load(str(PILL_ALPHA_PATH)).astype(np.float32)
        p_roi = _scale_roi(PILL_ROI, w, h)
        ok, score = _detect_overlay(out_f32, p_roi, pill_a)
        if ok:
            out_f32 = _apply_reverse_alpha(out_f32, p_roi, pill_a, heal_rim=True)
            applied.append(f"ai_pill(corr={score:.2f})")

    cleaned = np.round(out_f32).astype(np.uint8)
    out_path = Path(output_path or image_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), cleaned)
    tag = ", ".join(applied) if applied else "none_detected"
    print(f"[{tag}] {image_path} -> {out_path}")
    return str(out_path)


def main():
    parser = argparse.ArgumentParser(description="Remove Gemini / Google Flow watermarks via reverse alpha blending.")
    parser.add_argument("input", help="Path to an image file or directory of images")
    parser.add_argument("-o", "--output", help="Optional output file or directory (defaults to in-place or *_clean)")
    args = parser.parse_args()

    inp = Path(args.input)
    if inp.is_dir():
        out_dir = Path(args.output) if args.output else inp
        files = sorted(p for p in inp.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
        for p in files:
            clean_watermark(p, out_dir / p.name)
    elif inp.is_file():
        clean_watermark(inp, args.output)
    else:
        raise FileNotFoundError(f"Input path does not exist: {inp}")


if __name__ == "__main__":
    main()
