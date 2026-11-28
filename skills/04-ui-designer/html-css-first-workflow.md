# HTML/CSS-First UI Workflow — Know What You're Building Before Luau

**The law:** no Roblox UI is generated blind. The AI writes a **real, openable HTML/CSS mock** first, screenshots it, and treats that screenshot as the contract for the rest of the pipeline. The screenshot is the baseline for parity scoring. If the mock is ugly, you fix it in minutes — before converting anything to Roblox.

Equivalent of `skills/06-threejs-previs/threejs-previsualization.md`, but for UI. Same discipline, same failure protocol.

## The five stages

```
brief → (A) HTML/CSS mock ─screenshot─► mock.png (THE baseline)
       → (B) self-prompt: HTML/CSS → layout.json (UI Designer document)
       → (C) tools/ui-designer/convert.py → build/ui/<screen>/init.luau
       → (D) visual_validator.py --mode ssim mock.png vs Studio capture → ≥ 0.85
       → (E) import into StarterGui; playtester subagent verifies 6-device matrix
```

## Stage A — Write the mock

Create `mocks/<screen>.html` + `mocks/<screen>.css`. Self-contained, no build step, no framework — plain HTML/CSS at a **fixed design canvas** (1920×1080 landscape master; 720×1560 portrait for phone-first games). A complete working example lives in `examples/html-ui/combat_hud.html` + `styles.css`.

### Design tokens (write these down FIRST)

```css
:root {
  --panel-top: #3a4150;   --panel-bottom: #232833;   /* vertical gradient pair */
  --panel-stroke: #4a5364;
  --accent: #ffd24a;      /* one saturated accent, 3 uses max per screen */
  --danger: #ff5a46;
  --text: #f2f2f2;        --text-dim: #a9b1c0;
  --radius: 14px;         --space: 8px;              /* 8px spacing scale */
  --font: "Gotham", "Inter", system-ui, sans-serif;
}
```

Rules for the mock:

1. **Real layout, not a wireframe zine** — actual gradients, real radii, real type sizes, drop shadows if you want them in Roblox (`UIStroke` + gradients, or baked textures).
2. **Scale everything in `px` of the design canvas**, then the conversion is a divide. No `%` soup — use fixed px against the 1920×1080 canvas; responsive scaling is Roblox's Scale job later.
3. **Reusable classes** = reusable Roblox components (`.panel` → `UICorner`+`UIGradient`+stroke; `.btn` → button with state colors).
4. **State mockups too**: normal / hover / pressed for buttons (needed for the button-state textures in `ui-texturing-guide.md`).
5. Screenshot at exactly the design canvas resolution → save as `mocks/<screen>.png`. (Browser tool screenshot, or `npx playwright screenshot --viewport-size=1920,1080 mocks/x.html mocks/x.png` if Playwright is available.)

**You must open this screenshot and critique it before Stage B.** Contrast ≥ 4.5:1 for text, touch targets ≥ 44 px, one visual hierarchy per screen.

## Stage B — Self-prompt: HTML/CSS → UI Designer `layout.json`

The agent converts its own mock into the UI Designer contract format. Use this exact prompt to yourself (fill the blanks):

```
You are converting a fixed 1920×1080 HTML/CSS mock into UI Designer layout.json (schema:
skills/04-ui-designer/ui-conversion-engine.md). Rules:
1. Each absolutely-positioned HTML element becomes one node; preserve DOM nesting as children.
2. rect = {x, y, w, h} in CANVAS pixels (root children) or PARENT pixels (nested children).
3. type map: div.panel→frame, img→image, .label/.text→text, button→button, .scroll→scroll, .card-group→group.
4. anchor: map CSS `transform-origin`-style placement; default top-left (0,0); centered modals use (0.5,0.5) with Position at canvas center.
5. Attach corner (from border-radius px), nineSlice [l,t,r,b] boundaries for .panel images,
   fill {color,transparency} from the CSS background, font/size from computed styles,
   minSize/maxSize for touch targets, aspect:true + rect ratio for icon slots.
6. Output ONLY JSON matching the schema. No prose.
MOCK HTML: <paste>   MOCK CSS: <paste>   SCREENSHOT: <attach mocks/<screen>.png>
```

Cross-check the output against the screenshot: every visible element in the mock must have a node. The example `examples/html-ui/combat_hud.layout.json` shows a hand-verified conversion of the example mock.

## Stage C — Convert and wire

```bash
python3 tools/ui-designer/convert.py mocks/combat_hud.layout.json --out build/ui/combat_hud
```

Produces `init.luau` (a `ScreenGuiBuilder.build()` function — no work at require time) + `manifest.json`. To preview in Studio: paste `init.luau` into a ModuleScript under `ReplicatedStorage.UI.CombatHUD`, then:

```luau
local builder = require(ReplicatedStorage.UI.CombatHUD)
local gui = builder.build()
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
```

Or sync the tree with your normal workflow. Nothing else about Studio changes.

## Stage D — Parity loop vs the HTML screenshot (not vs vibes)

```bash
python3 tools/vision-inspector/visual_validator.py \
  --mode ssim --baseline mocks/combat_hud.png --candidate captures/combat_hud_studio.png \
  --report qa/hud.json --threshold 0.85
```

Target ≥ 0.85. The report's `worstRegions` tell you exactly which grid cells drifted — fix with the ordered levers in `vision-ui-matching.md` (anchor → font → nine-slice → padding → color). One lever per iteration; re-capture; re-score. Typical result after Stage A discipline: 1–2 iterations, because the design was already vetted in HTML.

## Stage E — Import & playtest

- ScreenGui goes to `StarterGui` (or cloned by a client controller); `ResetOnSpawn = false`, `IgnoreGuiInset = true`, `ZIndexBehavior = Sibling`.
- Playtester subagent runs the 6-device matrix (`responsive-design-guide.md`) and reports tap-target violations or clipping on the smallest canvas.
- Record final SSIM + screenshot in `manifest.json` (`--write-manifest`).

## Failure protocol

- Mock screenshot fails self-critique → fix the mock (Stage A), never "fix it later in Luau".
- layout.json misses visible elements → re-prompt Stage B with the screenshot attached; never hand-drop elements "because they're decorative".
- SSIM stuck < 0.85 after 3 Stage-D iterations → the mock and the conversion disagree structurally; diff them side-by-side, fix the layout.json, not just the Luau.

## Checklist

- [ ] `mocks/<screen>.html` + `.css` open and self-critiqued (contrast, targets, hierarchy)
- [ ] `mocks/<screen>.png` captured at exact design canvas size
- [ ] layout.json contains every visible mock element; nested rects in parent space
- [ ] `convert.py` output passes `tests/test_luau_compilation.sh`
- [ ] SSIM ≥ 0.85 vs mock screenshot; report attached to manifest
- [ ] Playtester subagent 6-device pass complete
