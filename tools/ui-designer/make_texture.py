#!/usr/bin/env python3
"""
make_texture.py — deterministic UI texture generator for Roblox UI assets.

Generates the textures `skills/04-ui-designer/ui-texturing-guide.md` calls for:
  panel          vertical-gradient rounded panel with stroke outline
  button-states  normal/hover/pressed triple in one shot
  noise          tileable alpha noise overlay
  scanlines      horizontal CRT scanline overlay
  vignette       radial darkening overlay
  glow           radial color glow (pings, reward highlights)

Output: PNG with alpha. All strings colors are '#rrggbb' or '#rrggbbaa'.
Noise/dithering is seeded (--seed) so output is byte-identical across runs.

Examples:
  python3 tools/ui-designer/make_texture.py panel --out panel.png --size 512 --radius 28 \
      --top '#3a4150' --bottom '#232833' --stroke '#4a5364' --stroke-width 6
  python3 tools/ui-designer/make_texture.py button-states --out-dir assets/ui --prefix btn \
      --top '#4a5364' --bottom '#333947' --accent '#ffd24a'
  python3 tools/ui-designer/make_texture.py noise --out noise.png --size 512 --alpha 0.10 --seed 7
"""
import argparse
import colorsys
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def parse_color(s: str) -> tuple[int, int, int]:
    h = s.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) == 8:
        h = h[:6]
    if len(h) != 6:
        raise SystemExit(f"bad color: {s!r} (expected #rrggbb)")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def hex_str(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(int(c) for c in rgb))


def lighten(rgb, factor: float):
    r, g, b = [c / 255.0 for c in rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = min(1.0, l + (1.0 - l) * factor)
    r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
    return tuple(int(round(c * 255)) for c in (r2, g2, b2))


def darken(rgb, factor: float):
    r, g, b = [c / 255.0 for c in rgb]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = max(0.0, l * (1.0 - factor))
    r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
    return tuple(int(round(c * 255)) for c in (r2, g2, b2))


def vertical_gradient(size: int, top, bottom) -> Image.Image:
    top_a = np.array(top + (255,), dtype=np.float64)   # 4 channels, opaque
    bot_a = np.array(bottom + (255,), dtype=np.float64)
    t = np.linspace(0.0, 1.0, size)[:, None, None]  # size × 1 × 1
    grad = top_a * (1 - t) + bot_a * t              # size × 1 × 4
    grad = np.repeat(grad, size, axis=1)            # size × size × 4
    arr = grad.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def stroke_layer(size: int, radius: int, stroke_rgb, width: int) -> Image.Image:
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    w = max(1, int(width))
    for i in range(w):
        draw.rounded_rectangle([i, i, size - 1 - i, size - 1 - i], radius=max(1, radius - i),
                               outline=stroke_rgb + (255,), width=1)
    return layer


def make_panel(out: Path, size: int, radius: int, top, bottom, stroke, stroke_width: int) -> None:
    img = vertical_gradient(size, top, bottom)
    mask = rounded_mask(size, radius)
    if stroke_width > 0:
        stroke_img = stroke_layer(size, radius, stroke, stroke_width)
        # Composite stroke onto gradient, then clip to rounded mask
        img = Image.alpha_composite(img, stroke_img)
    img.putalpha(mask)
    img.save(out)


def cmd_panel(args) -> int:
    make_panel(Path(args.out), args.size, args.radius,
               parse_color(args.top), parse_color(args.bottom),
               parse_color(args.stroke), args.stroke_width)
    print(f"panel → {args.out} ({args.size}px, radius {args.radius})")
    return 0


def cmd_button_states(args) -> int:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    top, bottom, accent = parse_color(args.top), parse_color(args.bottom), parse_color(args.accent)
    radius = args.radius
    size = args.size
    variants = {
        "normal": (top, bottom, args.stroke and parse_color(args.stroke)),
        "hover": (lighten(top, args.hover_lighten), lighten(bottom, args.hover_lighten), lighten(accent, 0.05)),
        "pressed": (darken(top, args.press_darken), darken(bottom, args.press_darken), accent),
    }
    for state, (t, b, st) in variants.items():
        stroke_rgb = st if st else parse_color(args.stroke)
        out = out_dir / f"{args.prefix}_{state}.png"
        make_panel(out, size, radius, t, b, stroke_rgb, args.stroke_width)
        print(f"{state:8s} → {out}")
    return 0


def cmd_noise(args) -> int:
    rng = np.random.default_rng(args.seed)
    size = args.size
    # Tileable-ish: generate at half size then mirror-pad — cheap and good enough for overlays
    half = rng.random((size // 2, size // 2), dtype=np.float64)
    noise = np.block([[half, half[:, ::-1]], [half[::-1, :], half[::-1, ::-1]]])
    noise = (noise * 255).astype(np.uint8)
    alpha = (noise.astype(np.float64) * args.alpha).astype(np.uint8)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0:3] = 255  # white speckle; tint via ImageTransparency in Roblox
    arr[..., 3] = alpha
    Image.fromarray(arr, "RGBA").save(args.out)
    print(f"noise → {args.out} (alpha≤{args.alpha:.2f}, seed {args.seed})")
    return 0


def cmd_scanlines(args) -> int:
    size, period = args.size, max(2, args.period)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    a = int(255 * args.alpha)
    for y in range(0, size, period):
        draw.line([(0, y), (size, y)], fill=(0, 0, 0, a), width=1)
    img.save(args.out)
    print(f"scanlines → {args.out} (period {period}, alpha {args.alpha:.2f})")
    return 0


def cmd_vignette(args) -> int:
    size = args.size
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    c = (size - 1) / 2.0
    dist = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (size / 2.0)
    falloff = np.clip((dist - 0.55) / 0.45, 0.0, 1.0) ** 1.6 * args.strength
    alpha = (falloff * 255).astype(np.uint8)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 3] = alpha
    Image.fromarray(arr, "RGBA").save(args.out)
    print(f"vignette → {args.out} (strength {args.strength:.2f})")
    return 0


def cmd_glow(args) -> int:
    size = args.size
    color = np.array(parse_color(args.color), dtype=np.float64)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    c = (size - 1) / 2.0
    dist = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (size / 2.0)
    intensity = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2
    alpha = (intensity * 255).astype(np.uint8)
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    arr[..., 0:3] = color.astype(np.uint8)
    arr[..., 3] = alpha
    img = Image.fromarray(arr, "RGBA").filter(ImageFilter.GaussianBlur(radius=max(1, size // 128)))
    img.save(args.out)
    print(f"glow → {args.out} ({args.color})")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("panel", help="vertical gradient rounded panel with stroke")
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=int, default=512)
    p.add_argument("--radius", type=int, default=28)
    p.add_argument("--top", default="#3a4150")
    p.add_argument("--bottom", default="#232833")
    p.add_argument("--stroke", default="#4a5364")
    p.add_argument("--stroke-width", type=int, default=6)
    p.set_defaults(func=cmd_panel)

    b = sub.add_parser("button-states", help="emit normal/hover/pressed triple")
    b.add_argument("--out-dir", required=True)
    b.add_argument("--prefix", default="btn")
    b.add_argument("--size", type=int, default=512)
    b.add_argument("--radius", type=int, default=28)
    b.add_argument("--top", default="#4a5364")
    b.add_argument("--bottom", default="#333947")
    b.add_argument("--stroke", default="#5a6478")
    b.add_argument("--stroke-width", type=int, default=6)
    b.add_argument("--accent", default="#ffd24a")
    b.add_argument("--hover-lighten", type=float, default=0.10)
    b.add_argument("--press-darken", type=float, default=0.12)
    b.set_defaults(func=cmd_button_states)

    n = sub.add_parser("noise", help="tileable alpha noise overlay")
    n.add_argument("--out", required=True)
    n.add_argument("--size", type=int, default=512)
    n.add_argument("--alpha", type=float, default=0.10)
    n.add_argument("--seed", type=int, default=7)
    n.set_defaults(func=cmd_noise)

    s = sub.add_parser("scanlines", help="horizontal scanline overlay")
    s.add_argument("--out", required=True)
    s.add_argument("--size", type=int, default=512)
    s.add_argument("--period", type=int, default=4)
    s.add_argument("--alpha", type=float, default=0.14)
    s.set_defaults(func=cmd_scanlines)

    v = sub.add_parser("vignette", help="radial darkening overlay")
    v.add_argument("--out", required=True)
    v.add_argument("--size", type=int, default=1024)
    v.add_argument("--strength", type=float, default=0.38)
    v.set_defaults(func=cmd_vignette)

    g = sub.add_parser("glow", help="radial color glow")
    g.add_argument("--out", required=True)
    g.add_argument("--size", type=int, default=256)
    g.add_argument("--color", default="#ffd24a")
    g.set_defaults(func=cmd_glow)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
