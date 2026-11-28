# UI Conversion Engine — UI Designer → Roblox Native GUIs

Converts UI Designer project files (JSON export) into native Roblox Instance hierarchies (`ScreenGui`, `CanvasGroup`, `Frame`, `TextLabel`, `ImageLabel`, `UIScale`, `UIStroke`, etc.) with responsive Scale-based layout.

## UI Designer export format (input contract)

UI Designer exports a `layout.json`:

```json
{
  "version": 1,
  "name": "CombatHUD",
  "canvas": { "width": 1920, "height": 1080, "safeArea": true },
  "nodes": [
    {
      "id": "root", "type": "frame", "name": "HUDRoot",
      "rect": { "x": 0, "y": 0, "w": 1920, "h": 1080 },
      "anchor": { "x": 0.5, "y": 0.5 }, "pivot": { "x": 0.5, "y": 0.5 },
      "children": [
        {
          "id": "hpbar", "type": "image", "name": "HealthBar",
          "rect": { "x": 48, "y": 920, "w": 480, "h": 44 },
          "source": "assets/hp_bar.png", "nineSlice": [12, 12, 12, 12],
          "children": [
            { "id": "hpfill", "type": "frame", "name": "Fill",
              "rect": { "x": 6, "y": 6, "w": 468, "h": 32 },
              "fill": { "color": "#37d67a", "transparency": 0 }, "corner": 6 },
            { "id": "hptext", "type": "text", "name": "Label",
              "rect": { "x": 10, "y": 6, "w": 300, "h": 32 },
              "text": "100 / 100", "font": "GothamBold", "size": 22,
              "fill": { "color": "#ffffff" } }
          ]
        }
      ]
    }
  ]
}
```

Node types: `frame`, `image`, `text`, `button`, `scroll`, `group` (maps to `CanvasGroup`), `aspect` (marker for forced aspect).

## Conversion algorithm (deterministic)

For each node, in document order:

1. **Create instance** by type mapping:
   - `frame` → `Frame`
   - `image` → `ImageLabel` (or `ImageButton` if it has an action)
   - `text` → `TextLabel`
   - `button` → `TextButton` (with `AutomaticSize = None`)
   - `scroll` → `ScrollingFrame`
   - `group` → `CanvasGroup`
2. **Size**: `UDim2.fromScale(w / canvas.width, h / canvas.height)` — always Scale.
3. **Position**: `UDim2.fromScale(x / canvas.width, y / canvas.height)` with `AnchorPoint = (anchor.x, anchor.y)`.
4. **Constraints**:
   - If node has explicit aspect (`w/h` ratio and `aspect: true`) → `UIAspectRatioConstraint { AspectRatio = w/h, AspectType = FitWithinMaxSize, DominantAxis = Width }`.
   - If min size needed → `UISizeConstraint { MinSize, MaxSize }`.
5. **Corner radius** → `UICorner { CornerRadius = UDim.fromScale(corner / min(w, h)) }`.
6. **Border/stroke** → `UIStroke { Thickness, Color, Transparency }`.
7. **Nine-slice** images → `ScaleType = NineSlice`, `SliceCenter = Rect.new(l, t, r, b)`. The designer's `nineSlice: [left, top, right, bottom]` array is interpreted as **absolute slice boundaries in source-image pixels** (Rect position + size semantics), matching Roblox's `SliceCenter` type.
8. **Coordinate spaces**: node `rect` values are expressed in the **parent's** coordinate space (roots use the canvas). The generator normalizes each rect against its parent's rect — not against the canvas — and `AnchorPoint` is honored by offsetting `Position` by `w*anchor.x` / `h*anchor.y`.
9. **Text vs. background**: for `text` nodes, `fill.color` is the *text* color and the background stays transparent unless an explicit `background` object is set. For `frame`/`image`/`button` nodes, `fill` drives `BackgroundColor3`/`BackgroundTransparency`.
8. **Text** → font mapping table (UI Designer font name → Roblox `Enum.Font`); `TextScaled = true` + `UITextSizeConstraint { MaxTextSize = <designed size> }` for auto-fit; otherwise `TextSize` fixed offset (allowed only inside scaled frames).
9. **Padding** → `UIPadding` with `PaddingLeft/Right/Top/Bottom = UDim.fromScale(px / canvas.width-ish)` — i.e., normalize by canvas width for horizontal and canvas height for vertical.
10. **Groups with transparency** → `CanvasGroup.GroupTransparency`.

### Font mapping table

| UI Designer | Roblox Enum.Font |
|---|---|
| Gotham / GothamBold / GothamBlack | Gotham / GothamBold / GothamBlack |
| SourceSansPro | SourceSansPro / SourceSansProBold |
| Montserrat | Montserrat |
| LegacyArial | Legacy — avoid; map to Arial |

Unknown font → `Gotham` + log warning.

## Generated output layout

```
build/ui/<ScreenName>/
├── init.luau              -- returns ScreenGui builder function
├── components/…           -- one module per reusable node
└── manifest.json          -- source layout hash, asset ids, parity score
```

`init.luau` shape:

```luau
--!strict
local ScreenGuiBuilder = {}
local ASSETS = require(script.components.Assets)

function ScreenGuiBuilder.build(): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = "CombatHUD"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	local root = Instance.new("Frame")
	root.Name = "HUDRoot"
	root.AnchorPoint = Vector2.new(0.5, 0.5)
	root.Position = UDim2.fromScale(0.5, 0.5)
	root.Size = UDim2.fromScale(1, 1)
	root.BackgroundTransparency = 1
	root.Parent = gui
	-- … generated tree, bottom-up parented
	return gui
end

return ScreenGuiBuilder
```

Client code clones `gui` into `PlayerGui`. Nothing is built at require time.

## Validation gates

1. **Structure lint** — every generated node has Scale-based Size/Position (regex check: `UDim2.fromOffset` only allowed for `UIStroke.Thickness`/`UICorner` equivalents or explicit `textSizeAbsolute` mode), `ZIndexBehavior` set, `Name`s unique per parent.
2. **Asset existence** — every `source` maps to an uploaded/queued Decal or Image id; run through `asset_converter.py` if raw files.
3. **Render & parity** — see `vision-ui-matching.md`.

## Edge cases

- **Safe area** (`canvas.safeArea`): apply `ScreenGui.SafeAreaCompatibility` default and keep interactive elements inside the inner 90% on mobile; TV/console overscan → `IgnoreGuiInset = false` when `GuiService` reports ten-foot UI.
- **ScrollingFrame**: convert `contentHeight` → `CanvasSize = UDim2.fromScale(0, contentH / canvasH)`.
- **Text length variance**: prefer `AutomaticSize.X` with `UISizeConstraint` max bounds over hard width when the designer text is dynamic (names, counters).
- **Dark/light themes**: emit two `Color3` tables from design tokens and a `Theme` attribute on root; switching themes tweens all named fills.
- **Nine-slice corners** smaller than 4 px: round up to 4 to avoid sampling artifacts.

## CLI usage

```bash
python3 tools/ui-designer/convert.py build/layouts/combat_hud.json --out build/ui/combat_hud
# → build/ui/combat_hud/init.luau + manifest.json
```

`tools/ui-designer/convert.py` is a complete, deterministic implementation of the algorithm in this document: same `layout.json` → byte-identical `init.luau`. If you modify the generator, keep the algorithm section and the code in lockstep.
