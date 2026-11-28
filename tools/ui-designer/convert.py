#!/usr/bin/env python3
"""
ui-designer convert — UI Designer layout.json → Roblox native Luau GUI builder.

Usage:
  python3 tools/ui-designer/convert.py <layout.json> [--out DIR] [--asset-map map.json]

Outputs:
  <out>/init.luau      — returns a ModuleScript table with build(): ScreenGui
  <out>/manifest.json  — source hash, generated node count, parity stub

The generator is deterministic: same input JSON → byte-identical init.luau.
All positioning is Scale-based. Absolute offsets are never emitted for Size/Position.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

FONT_MAP = {
    "gotham": "Gotham",
    "gothambold": "GothamBold",
    "gothamblack": "GothamBlack",
    "sourcesanspro": "SourceSansPro",
    "sourcesansprobold": "SourceSansProBold",
    "montserrat": "Montserrat",
    "arial": "Arial",
    "legacyarial": "Arial",
}

TYPE_MAP = {
    "frame": "Frame",
    "image": "ImageLabel",
    "text": "TextLabel",
    "button": "TextButton",
    "scroll": "ScrollingFrame",
    "group": "CanvasGroup",
}


def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def hex_to_class3(hex_str: str) -> str:
    h = hex_str.lstrip("#")
    if len(h) == 6:
        h = "ff" + h
    r, g, b = int(h[2:4], 16), int(h[4:6], 16), int(h[6:], 16)
    return f"Color3.fromRGB({r}, {g}, {b})"


class Node:
    def __init__(self, raw: dict, frame: dict):
        # Rects are expressed in the PARENT's coordinate space; roots use the canvas.
        self.raw = raw
        self.frame = frame  # {"w": float, "h": float}
        cw, ch = frame.get("w", 1920), frame.get("h", 1080)
        self.children = [Node(c, {"w": raw.get("rect", {}).get("w", cw), "h": raw.get("rect", {}).get("h", ch)})
                         for c in raw.get("children", [])]

    @property
    def type(self) -> str:
        return self.raw.get("type", "frame")

    @property
    def name(self) -> str:
        return str(self.raw.get("name") or self.raw.get("id") or "Node")

    @property
    def anchor(self) -> dict:
        return self.raw.get("anchor", {"x": 0, "y": 0})

    def size_scale(self) -> tuple[float, float]:
        rect = self.raw.get("rect", {})
        fw, fh = self.frame.get("w", 1920), self.frame.get("h", 1080)
        return (rect.get("w", 100) / fw, rect.get("h", 100) / fh)

    def pos_scale(self) -> tuple[float, float]:
        rect = self.raw.get("rect", {})
        fw, fh = self.frame.get("w", 1920), self.frame.get("h", 1080)
        ax, ay = self.anchor.get("x", 0), self.anchor.get("y", 0)
        return ((rect.get("x", 0) + rect.get("w", 0) * ax) / fw,
                (rect.get("y", 0) + rect.get("h", 0) * ay) / fh)


def luau_lines_for(node: Node, canvas: dict, indent: int, out: list[str]) -> None:
    pad = "\t" * indent
    t = node.type
    class_name = TYPE_MAP.get(t, "Frame")
    rect = node.raw.get("rect", {})
    sx, sy = node.size_scale()
    px, py = node.pos_scale()
    anchor = node.anchor
    var = "n_" + "".join(ch if ch.isalnum() else "_" for ch in str(node.raw.get("id", node.name)))

    out.append(f'{pad}local {var} = Instance.new("{class_name}")')
    out.append(f'{pad}{var}.Name = "{esc(node.name)}"')
    out.append(f"{pad}{var}.AnchorPoint = Vector2.new({anchor.get('x', 0)}, {anchor.get('y', 0)})")
    out.append(f"{pad}{var}.Position = UDim2.fromScale({px:.6f}, {py:.6f})")
    out.append(f"{pad}{var}.Size = UDim2.fromScale({sx:.6f}, {sy:.6f})")

    fill = node.raw.get("fill")
    background = node.raw.get("background") or (fill if t != "text" else None)
    if background:
        out.append(f"{pad}{var}.BackgroundColor3 = {hex_to_class3(background.get('color', '#ffffff'))}")
        out.append(f"{pad}{var}.BackgroundTransparency = {float(background.get('transparency', 0))}")
    else:
        out.append(f"{pad}{var}.BackgroundTransparency = 1")

    corner = node.raw.get("corner")
    if corner:
        min_dim = max(1.0, min(rect.get("w", 1), rect.get("h", 1)))
        out.append(f'{pad}do')
        out.append(f'{pad}\tlocal c = Instance.new("UICorner")')
        out.append(f"{pad}\tc.CornerRadius = UDim.fromScale({float(corner) / min_dim:.6f})")
        out.append(f"{pad}\tc.Parent = {var}")
        out.append(f"{pad}end")

    stroke = node.raw.get("stroke")
    if stroke:
        out.append(f'{pad}do')
        out.append(f'{pad}\tlocal s = Instance.new("UIStroke")')
        out.append(f"{pad}\ts.Thickness = {float(stroke.get('thickness', 1))}")
        out.append(f"{pad}\ts.Color = {hex_to_class3(stroke.get('color', '#000000'))}")
        out.append(f"{pad}\ts.Transparency = {float(stroke.get('transparency', 0))}")
        out.append(f"{pad}\ts.Parent = {var}")
        out.append(f"{pad}end")

    if t == "text":
        text = esc(str(node.raw.get("text", "")))
        font_key = str(node.raw.get("font", "gotham")).lower().replace(" ", "")
        font = FONT_MAP.get(font_key, "Gotham")
        size = int(node.raw.get("size", 18))
        text_color = node.raw.get("textColor") or (fill.get("color") if fill else None) or "#ffffff"
        out.append(f'{pad}{var}.Text = "{text}"')
        out.append(f"{pad}{var}.Font = Enum.Font.{font}")
        out.append(f"{pad}{var}.TextColor3 = {hex_to_class3(text_color)}")
        out.append(f"{pad}{var}.TextScaled = true")
        out.append(f'{pad}do')
        out.append(f'{pad}\tlocal t = Instance.new("UITextSizeConstraint")')
        out.append(f"{pad}\tt.MaxTextSize = {size}")
        out.append(f"{pad}\tt.Parent = {var}")
        out.append(f"{pad}end")
        out.append(f"{pad}{var}.TextXAlignment = Enum.TextXAlignment.Left")
        out.append(f"{pad}{var}.TextYAlignment = Enum.TextYAlignment.Center")
        out.append(f"{pad}{var}.RichText = false")

    if t == "image":
        src = esc(str(node.raw.get("source", "")))
        nine = node.raw.get("nineSlice")
        out.append(f'{pad}{var}.Image = "{src}"')  # replaced with asset id by the asset pipeline
        if nine:
            l, t_, r, b = [int(v) for v in nine]
            out.append(f"{pad}{var}.ScaleType = Enum.ScaleType.NineSlice")
            out.append(f"{pad}{var}.SliceCenter = Rect.new({l}, {t_}, {r}, {b})")

    aspect = node.raw.get("aspect")
    if aspect:
        ratio = rect.get("w", 1) / max(1.0, rect.get("h", 1))
        out.append(f'{pad}do')
        out.append(f'{pad}\tlocal a = Instance.new("UIAspectRatioConstraint")')
        out.append(f"{pad}\ta.AspectRatio = {ratio:.6f}")
        out.append(f"{pad}\ta.AspectType = Enum.AspectType.FitWithinMaxSize")
        out.append(f"{pad}\ta.DominantAxis = Enum.DominantAxis.Width")
        out.append(f"{pad}\ta.Parent = {var}")
        out.append(f"{pad}end")

    if node.raw.get("minSize") or node.raw.get("maxSize"):
        mn = node.raw.get("minSize", [0, 0])
        mx = node.raw.get("maxSize", [2**31 - 1, 2**31 - 1])
        out.append(f'{pad}do')
        out.append(f'{pad}\tlocal s = Instance.new("UISizeConstraint")')
        out.append(f"{pad}\ts.MinSize = Vector2.new({int(mn[0])}, {int(mn[1])})")
        out.append(f"{pad}\ts.MaxSize = Vector2.new({int(mx[0])}, {int(mx[1])})")
        out.append(f"{pad}\ts.Parent = {var}")
        out.append(f"{pad}end")

    for child in node.children:
        luau_lines_for(child, canvas, indent, out)
    for child_var_src, child in ((None, c) for c in node.children):
        child_var = "n_" + "".join(ch if ch.isalnum() else "_" for ch in str(child.raw.get("id", child.name)))
        out.append(f"{pad}{child_var}.Parent = {var}")


def generate(layout_path: Path) -> tuple[str, dict]:
    raw = json.loads(layout_path.read_text(encoding="utf-8"))
    canvas = raw.get("canvas", {"width": 1920, "height": 1080})
    nodes = raw.get("nodes", [])
    root_nodes = nodes if isinstance(nodes, list) else [nodes]

    out: list[str] = []
    out.append("--!strict")
    out.append(f"-- GENERATED from {layout_path.name} by tools/ui-designer/convert.py — do not hand-edit.")
    out.append("local ScreenGuiBuilder = {}")
    out.append("")
    out.append("function ScreenGuiBuilder.build(): ScreenGui")
    out.append('\tlocal gui = Instance.new("ScreenGui")')
    out.append(f'\tgui.Name = "{esc(raw.get("name", "GeneratedUI"))}"')
    out.append("\tgui.ResetOnSpawn = false")
    out.append("\tgui.IgnoreGuiInset = true")
    out.append("\tgui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling")

    canvas_frame = {"w": canvas.get("width", 1920), "h": canvas.get("height", 1080)}
    for root in root_nodes:
        node = Node(root, canvas_frame)
        luau_lines_for(node, canvas, 1, out)

    for root in root_nodes:
        root_var = "n_" + "".join(ch if ch.isalnum() else "_" for ch in str(root.get("id", root.get("name"))))
        out.append(f"\t{root_var}.Parent = gui")

    out.append("\treturn gui")
    out.append("end")
    out.append("")
    out.append("return ScreenGuiBuilder")
    out.append("")

    node_count = _count_nodes(root_nodes)
    manifest = {
        "name": raw.get("name", "GeneratedUI"),
        "source": str(layout_path),
        "sourceSha1": hashlib.sha1(layout_path.read_bytes()).hexdigest(),
        "canvas": canvas,
        "nodeCount": node_count,
        "generatedBy": "tools/ui-designer/convert.py",
        "parity": {"ssim": None, "pass": None, "note": "run skills/04-ui-designer/vision-ui-matching.md loop"},
    }
    return "\n".join(out), manifest


def _count_nodes(nodes) -> int:
    count = 0
    for n in nodes:
        count += 1 + _count_nodes(n.get("children", []))
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("layout", help="UI Designer layout.json")
    parser.add_argument("--out", default=None, help="output dir (default: build/ui/<layout-stem>)")
    args = parser.parse_args()

    layout_path = Path(args.layout)
    if not layout_path.exists():
        print(json.dumps({"ok": False, "error": f"layout not found: {layout_path}"}))
        return 2

    out_dir = Path(args.out) if args.out else Path("build/ui") / layout_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)

    luau, manifest = generate(layout_path)
    init_path = out_dir / "init.luau"
    init_path.write_text(luau, encoding="utf-8")
    manifest["output"] = str(init_path)
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "init": str(init_path), "manifest": str(out_dir / 'manifest.json'), "nodes": manifest["nodeCount"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
