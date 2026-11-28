#!/usr/bin/env python3
"""
visual_validator.py — deterministic visual QA for renders and Roblox UI captures.

Modes:
  ssim        — structural similarity over the whole frame (0..1), plus PSNR and
                mean absolute difference. Reports the worst 8x8-grid cells so you
                know where padding/anchors drifted. Target >= 0.85.
  silhouette  — alpha/luminance binarization, centroid + scale normalization,
                then IoU and edge-pixel match ratio between two renders.
  auto        — run both, emit a combined report.

Checks:
  --check-silhouette-only : assert the candidate has a non-degenerate, roughly
                            centered silhouette (for signing off NEW assets where
                            there is no baseline).

Manifest integration:
  --write-manifest PATH   : overlay the scores into a build manifest JSON
                            (adds .parity block) — used by the UI conversion engine.

Only stdlib + numpy + Pillow. No GPU, no network.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

DEFAULT_THRESHOLD = 0.85
GRID = 8  # worst-region grid is GRIDxGRID


# ---------------------------------------------------------------- io

def load_rgb(path: Path, size: tuple[int, int] | None = None) -> np.ndarray:
    img = Image.open(path).convert("RGBA")
    if size is not None:
        img = img.resize(size, Image.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return arr


def luminance(arr: np.ndarray) -> np.ndarray:
    # Rec. 709 luma
    return 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]


# ---------------------------------------------------------------- SSIM

def _gaussian_kernel(size: int = 11, sigma: float = 1.5) -> np.ndarray:
    coords = np.arange(size, dtype=np.float64) - (size - 1) / 2.0
    g = np.exp(-(coords ** 2) / (2 * sigma ** 2))
    g /= g.sum()
    return g


def _filter2d(x: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    from numpy.lib.stride_tricks import sliding_window_view
    k = len(kernel)
    pad = k // 2
    padded = np.pad(x, pad, mode="reflect")
    windows = sliding_window_view(padded, (k, k))
    kv = np.outer(kernel, kernel)
    return np.einsum("ijkl,kl->ij", windows, kv)


def ssim_map(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    kernel = _gaussian_kernel()
    mu_x = _filter2d(x, kernel)
    mu_y = _filter2d(y, kernel)
    mu_x2, mu_y2, mu_xy = mu_x * mu_x, mu_y * mu_y, mu_x * mu_y
    sigma_x = _filter2d(x * x, kernel) - mu_x2
    sigma_y = _filter2d(y * y, kernel) - mu_y2
    sigma_xy = _filter2d(x * y, kernel) - mu_xy
    numerator = (2 * mu_xy + c1) * (2 * sigma_xy + c2)
    denominator = (mu_x2 + mu_y2 + c1) * (sigma_x + sigma_y + c2)
    return numerator / denominator


def score_ssim(baseline: np.ndarray, candidate: np.ndarray) -> dict:
    if baseline.shape != candidate.shape:
        raise ValueError(f"shape mismatch: baseline {baseline.shape} vs candidate {candidate.shape}")

    xb, yb = baseline[..., :3], candidate[..., :3]
    L = (luminance(xb), luminance(yb))
    full = (float(ssim_map(L[0], L[1]).mean())
            if L[0].shape[0] >= 16 and L[0].shape[1] >= 16 else float(1.0 - np.abs(L[0] - L[1]).mean()))

    diff = np.abs(xb - yb).mean(axis=2)
    mse = float(((xb - yb) ** 2).mean())
    psnr = float(10 * math.log10(1.0 / max(mse, 1e-12)))
    mad = float(diff.mean() * 255.0)

    # Worst-cell grid (luminance-SSIM per cell)
    worst = []
    h, w = L[0].shape
    cell_h, cell_w = h // GRID, w // GRID
    flat = ssim_map(L[0], L[1]) if cell_h >= 16 and cell_w >= 16 else None
    for gy in range(GRID):
        for gx in range(GRID):
            y0, y1 = gy * cell_h, (gy + 1) * cell_h if gy < GRID - 1 else h
            x0, x1 = gx * cell_w, (gx + 1) * cell_w if gx < GRID - 1 else w
            cell = float(flat[y0:y1, x0:x1].mean()) if flat is not None else float(1.0 - np.abs(L[0][y0:y1, x0:x1] - L[1][y0:y1, x0:x1]).mean())
            if cell < 0.6:
                worst.append({
                    "grid": [gx, gy],
                    "cell": f"{x1 - x0}x{y1 - y0} @ ({x0},{y0})",
                    "ssim": round(cell, 4),
                })
    worst.sort(key=lambda r: r["ssim"])
    return {
        "ssim": round(full, 4),
        "psnr": round(psnr, 2),
        "meanAbsDiff": round(mad, 3),
        "worstRegions": worst[:6],
    }


# ---------------------------------------------------------------- silhouette

def _foreground_mask(arr: np.ndarray) -> np.ndarray:
    alpha = arr[..., 3]
    if alpha.min() < 0.98:
        return alpha > 0.35
    # Opaque render: treat pixels far from the most common corner color as foreground
    corners = np.concatenate([
        arr[:4, :4, :3].reshape(-1, 3),
        arr[:4, -4:, :3].reshape(-1, 3),
        arr[-4:, :4, :3].reshape(-1, 3),
        arr[-4:, -4:, :3].reshape(-1, 3),
    ])
    bg = np.median(corners, axis=0)
    dist = np.sqrt(((arr[..., :3] - bg) ** 2).sum(axis=2))
    return dist > 0.12


def _normalize_mask(mask: np.ndarray, out_size: int = 128) -> np.ndarray:
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return np.zeros((out_size, out_size), dtype=bool)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop = mask[y0:y1, x0:x1]
    h, w = crop.shape
    scale = (out_size * 0.8) / max(h, w)
    nh, nw = max(1, int(round(h * scale))), max(1, int(round(w * scale)))
    resized = np.asarray(
        Image.fromarray(crop.astype(np.uint8) * 255).resize((nw, nh), Image.NEAREST)
    ) > 127
    canvas = np.zeros((out_size, out_size), dtype=bool)
    off_y, off_x = (out_size - nh) // 2, (out_size - nw) // 2
    canvas[off_y:off_y + nh, off_x:off_x + nw] = resized
    return canvas


def score_silhouette(baseline: np.ndarray, candidate: np.ndarray) -> dict:
    mb = _normalize_mask(_foreground_mask(baseline))
    mc = _normalize_mask(_foreground_mask(candidate))
    inter = np.logical_and(mb, mc).sum()
    union = np.logical_or(mb, mc).sum()
    iou = float(inter) / float(union) if union else 1.0

    def edges(m):
        eroded = np.asarray(Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(3))) > 0
        return m & ~eroded

    eb, ec = edges(mb), edges(mc)
    if eb.sum() == 0 or ec.sum() == 0:
        edge_ratio = 1.0 if eb.sum() == ec.sum() else 0.0
    else:
        edge_ratio = float(np.logical_and(eb, ec).sum()) / float(np.logical_or(eb, ec).sum())

    return {
        "iou": round(iou, 4),
        "edgeRatio": round(edge_ratio, 4),
        "foregroundFillBaseline": round(float(mb.mean()), 4),
        "foregroundFillCandidate": round(float(mc.mean()), 4),
    }


def check_silhouette_only(candidate: np.ndarray) -> dict:
    mask = _foreground_mask(candidate)
    fill = float(mask.mean())
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return {"ok": False, "reason": "empty silhouette — render is blank or background detection failed", "fill": 0.0}
    h, w = mask.shape
    cy, cx = float(ys.mean()) / h, float(xs.mean()) / w
    centered = abs(cx - 0.5) < 0.25 and abs(cy - 0.5) < 0.25
    degenerate = fill < 0.005
    return {
        "ok": centered and not degenerate,
        "fill": round(fill, 4),
        "centroid": [round(cx, 3), round(cy, 3)],
        "centered": centered,
        "degenerate": degenerate,
    }


# ---------------------------------------------------------------- main

def compare(args) -> int:
    baseline_path = Path(args.baseline) if args.baseline else None
    candidate_path = Path(args.candidate)
    if not candidate_path.exists():
        print(json.dumps({"ok": False, "error": f"candidate not found: {candidate_path}"}))
        return 2

    cand = load_rgb(candidate_path)
    threshold = args.threshold

    if args.check_silhouette_only:
        result = check_silhouette_only(cand)
        result = {"mode": "silhouette-only", **result}
        _emit(result, args)
        return 0 if result["ok"] else 3

    if baseline_path is None or not baseline_path.exists():
        print(json.dumps({"ok": False, "error": "--baseline required unless --check-silhouette-only"}))
        return 2

    base = load_rgb(baseline_path)

    report: dict = {"mode": args.mode, "baseline": str(baseline_path), "candidate": str(candidate_path), "threshold": threshold}

    if args.mode in ("ssim", "auto"):
        cand_r = cand
        if cand.shape != base.shape:
            cand_r = np.asarray(
                Image.open(candidate_path).convert("RGBA").resize((base.shape[1], base.shape[0]), Image.LANCZOS),
                dtype=np.float32,
            ) / 255.0
        report.update(score_ssim(base, cand_r))

    if args.mode in ("silhouette", "auto"):
        report.update(score_silhouette(base, cand))

    _finalize(report, args, threshold)
    return 0 if report.get("pass") else 3


def _finalize(report: dict, args, threshold: float) -> None:
    ssim = report.get("ssim")
    iou = report.get("iou")
    checks = []
    if ssim is not None:
        checks.append(ssim >= threshold)
    if iou is not None:
        checks.append(iou >= max(0.75, threshold - 0.1))
    report["pass"] = bool(checks) and all(checks)
    _emit(report, args)


def _emit(report: dict, args) -> None:
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.write_manifest:
        manifest_path = Path(args.write_manifest)
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            manifest = {}
        manifest["parity"] = {
            "ssim": report.get("ssim"),
            "iou": report.get("iou"),
            "pass": report.get("pass"),
            "capturedAt": _utcnow(),
        }
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def _utcnow() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baseline", help="reference image (mock / approved render)")
    parser.add_argument("--candidate", required=True, help="image under test")
    parser.add_argument("--mode", choices=["ssim", "silhouette", "auto"], default="auto")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    parser.add_argument("--report", help="write JSON report to this path")
    parser.add_argument("--write-manifest", help="overlay parity results into a build manifest.json")
    parser.add_argument("--check-silhouette-only", action="store_true",
                        help="assert candidate silhouette is non-degenerate and centered (no baseline needed)")
    args = parser.parse_args()
    return compare(args)


if __name__ == "__main__":
    sys.exit(main())
