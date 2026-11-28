# Responsive Design Guide — Scale, Constraints, and Cross-Platform

Goal: one layout that looks correct on phone (360×740), tablet (800×1280), desktop (1920×1080), and TV/console (1280×720, ten-foot distance).

## The cardinal rule

**Positions and sizes in Scale. Only absolute pixels allowed: stroke thickness, minimum tap sizes, and `UITextSizeConstraint.MaxTextSize`.**

```luau
frame.Size = UDim2.fromScale(0.25, 0.06)          -- good
frame.Position = UDim2.fromScale(0.5, 0.92)       -- good
local constraint = Instance.new("UISizeConstraint")
constraint.MinSize = Vector2.new(120, 44)          -- good (minimum tappable)
constraint.MaxSize = Vector2.new(520, 72)          -- good (don't balloon on 4K)
constraint.Parent = frame
```

## Layout strategies

### 1. Edge-anchored HUD (health bars, minimaps, currency)
Use anchor points: top-left anchored `(0,0)` for bars, top-right `(1,0)` for currency, bottom-center `(0.5,1)` for abilities. Never recompute pixel origins manually.

### 2. Center-modal panels
`AnchorPoint = (0.5, 0.5)`, `Position = UDim2.fromScale(0.5, 0.5)`, `Size = UDim2.fromScale(0.42, 0.6)` + `UIAspectRatioConstraint` if the panel has a designed aspect; `UISizeConstraint` to clamp on ultra-wide.

### 3. Lists and grids
`UIListLayout` / `UIGridLayout` with `FillDirection`, `Padding = UDim.fromScale(...)`, `SortOrder = LayoutOrder`. Grids: set `CellSize` in Scale via `UDim2.fromScale` and `CellPadding` accordingly; `UIGridStyleLayout.FixedCellSize` is the default and correct for inventory/shop.

### 4. Side sheets / responsive collapse
Above threshold width, two-pane; below, single pane + toggle. Implement with one `UIListLayout` + `Visible` swaps driven by a root `UIScale`/`AbsoluteSize` check:

```luau
local gui = script.Parent :: ScreenGui
local root = gui:WaitForChild("Root") :: Frame
local SIDE_PANE_MIN = 720                     -- absolute px threshold

local function refresh()
	local wide = root.AbsoluteSize.X >= SIDE_PANE_MIN
	root:SetAttribute("LayoutMode", wide and "Wide" or "Narrow")
	narrowButton.Visible = not wide
	sidePane.Visible = wide or narrowOpen
end

root:GetPropertyChangedSignal("AbsoluteSize"):Connect(refresh)
refresh()
```

`AbsoluteSize`/`AbsolutePosition` are the only honest measures — never guess device by user agent.

## Anchor + size recipe table

| Element | AnchorPoint | Position | Size | Extra |
|---|---|---|---|---|
| Health bar (top-left) | (0,0) | (0.02,0.03) | (0.28,0.05) | AspectRatio 10 |
| Boss bar (top-center) | (0.5,0) | (0.5,0.02) | (0.5,0.045) | AspectRatio 14 |
| Ammo counter (bottom-right) | (1,1) | (0.98,0.97) | (0.18,0.07) | TextScaled |
| Ability slots (bottom-center) | (0.5,1) | (0.5,0.98) | (0.4,0.09) | UIGridLayout 4 cells |
| Interact prompt (center-low) | (0.5,0.5) | (0.5,0.62) | (0.2,0.06) | Hidden tween in |
| Currency (top-right) | (1,0) | (0.98,0.03) | (0.14,0.05) | AutoButtonColor if clickable |

## Text policy

- `TextScaled = true` on anything that must survive narrow screens + `UITextSizeConstraint.MaxTextSize = designedSize`.
- `FontFace`/`Enum.Font` from the conversion engine's mapping; avoid legacy fonts.
- `RichText` only for static strings; filter all user input.

## Touch, gamepad, mouse — one UI

- Min tap target 44×44 logical px (`UISizeConstraint.MinSize`).
- `ContextActionService:BindAction(..., true, ...)` creates mobile buttons automatically — don't hand-roll them.
- Console/TV: enable `GuiService.TenFootInterface` awareness; wrap panels in `UIScale` bumped to 1.25 when ten-foot; ensure `SelectionGroup` for directional nav.
- `Selected` property + `UIStroke` highlight for gamepad focus; `SelectionImageObject` for explicit focus visuals.

## Performance rules

- `CanvasGroup` around any panel that fades/slides as a unit (one render target).
- No more than ~6 nested transparent frames; flatten with baked images.
- `ClipsDescendants = true` on content frames; `ClipsDescendants` off where impossible (text with shadows) — prefer `TextStrokeTransparency`.
- Tween only `Position`, `Size`, `Rotation`, `Transparency`, `GroupTransparency`, `BackgroundTransparency`. Tweening `TextColor3` per frame × 200 labels is a jank generator.

## Safe area & insets

- `ScreenGui.IgnoreGuiInset = true` for full-bleed art, but keep **interactive** content inside `GuiService:GetGuiInset()` bounds (top bar) and bottom gesture area.
- On Xbox, the top ~5% is effectively unusable — anchor critical controls away from `Y=0`.

## Test matrix before calling a layout done

1. Phone portrait (smallest supported)
2. Phone landscape
3. Tablet portrait
4. Desktop 1080p
5. Ultrawide 21:9
6. Console ten-foot emulation

For each: no clipped text (`TextBounds` vs frame), no overflow, touch targets ≥ 44 px, all anchors correct. Screenshot all six and compare against the UI Designer mock (see `vision-ui-matching.md`).
