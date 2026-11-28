# UI Texturing — Step-by-Step Guide for Agents

Roblox UI that looks "AAA" is 80% textures: baked gradients, noise, inner shadows, nine-sliced frames, icon art. Flat `BackgroundColor3` panels are a placeholder, never a deliverable. This guide is the step-by-step you follow for every screen.

## Step 0 — Inventory the textures the screen needs

From the HTML/CSS mock (Stage A of `html-css-first-workflow.md`), list every textured element:

```
combat_hud: panel_frame (nine-slice), btn_ability (normal/hover/pressed),
            hp_fill (gradient + subtle noise), scanline_overlay, icon_slash, icon_bow, icon_staff
ui_generic: vignette, divider_ornate?, glow_ping
```

Name outputs `<screen>_<element>_<state?>.png`, all power-of-two where possible (512² panels, 256² buttons, 128² icons), sRGB, ≤ 1024².

## Step 1 — Generate or source every texture

Order of preference (all legal, all logged):

1. **Generate with `tools/ui-designer/make_texture.py`** (deterministic, seeded):
   ```bash
   # Vertical-gradient rounded panel with stroke (the .panel workhorse)
   python3 tools/ui-designer/make_texture.py panel \
     --out assets/ui/panel_combat.png --size 512 --radius 28 \
     --top '#3a4150' --bottom '#232833' --stroke '#4a5364' --stroke-width 6
   # Full button state set (normal/hover/pressed) in one shot
   python3 tools/ui-designer/make_texture.py button-states \
     --out-dir assets/ui/btn_ability --top '#4a5364' --bottom '#333947' \
     --accent '#ffd24a' --hover-lighten 0.10 --press-darken 0.12
   # Tileable noise overlay (multiply/additive inside frames)
   python3 tools/ui-designer/make_texture.py noise \
     --out assets/ui/noise_512.png --size 512 --alpha 0.10 --seed 7
   # CRT scanlines for diegetic screens
   python3 tools/ui-designer/make_texture.py scanlines --out assets/ui/scan.png --size 512 --period 4 --alpha 0.14
   # Vignette for full-screen overlays
   python3 tools/ui-designer/make_texture.py vignette --out assets/ui/vignette.png --size 1024 --strength 0.38
   # Radial glow dot (minimap pings, reward pops)
   python3 tools/ui-designer/make_texture.py glow --out assets/ui/glow_gold.png --size 256 --color '#ffd24a'
   ```
2. **Render in Mini Blender** for textures with real depth: brushed metal `btn_special`, engraved `panel_heroic`, painted `hp_fill` (marble/wood/brushed steel via PBR materials + orthographic camera + `--alpha` straight copy).
3. **CC0/own assets** the user provided or that you download from allowed hosts (check license; log it).
4. **NEVER** rip textures from commercial games/UI kits you don't own. Recreate with (1)–(3) instead — see §8 Reference Replication in `.opencode/agent-rules.md`.

## Step 2 — Nine-slicing (the frame technique)

Any `Frame`-like element with a textured border must nine-slice or corners stretch:

1. Author/generate the frame image (e.g., 512² `panel_combat.png`) with uniform corner radius `R` px and uniform border width `B`.
2. In Roblox, `ImageLabel.ScaleType = NineSlice`, `SliceCenter = Rect.new(B, B, W - B, H - B)` where W,H are the source image dims (Rect = position+size region kept unscaled).
3. **Content safe zone**: keep all child content inside `R + B` px inset of the frame's own bounds. The conversion engine maps the designer's `nineSlice: [l, t, r, b]` into `SliceCenter` — see `ui-conversion-engine.md` for the exact convention (absolute boundaries in source-image pixels).
4. Verify by extreme-aspect test renders: a 512×64 pill and a 64×512 column must both show perfect corners — if corners smear, your SliceCenter is wrong (usually off-by-B).

## Step 3 — Compositing elements (Roblox-side)

- **Layering**: background panel (NineSlice) → noise overlay (`ImageLabel`, `ImageTransparency` 0.90, `ScaleType = Tile`, `TileSize = UDim2.fromScale(0.5,0.5)`) → gradient fill (`UIGradient` 2-stop vertical, matching Step 2's top/bottom) → content (text/icons) → stroke (`UIStroke` subtle) → inner highlight (1-px white `UIStroke` at 0.85 transparency on the top edge only — fake with a dedicated thin `Frame` if you need control).
- **UIGradient** does the vertex-color lifting; bake textures only when gradients can't do it (noise, sheen, engraved).
- **Icons**: single atlas PNG (e.g., 4×4 grid 1024², 256px cells) + `ImageRectOffset`/`ImageRectSize` per icon; one texture memory block instead of 16. Keep a manifest `IconAtlas.md` mapping names → cells.
- **Button states**: `ImageButton` with `HoverImage`/`PressedImage` if you generated triples; or one base texture + `AutoButtonColor = true` for simple tint states; stylized buttons always get explicit state textures (tint ≠ pressed feel).

## Step 4 — Color & alpha discipline

- Premultiply nothing manually; save straight-alpha PNG; Roblox handles blend.
- Edge halos: one-pixel transparent border OR fill background bleed pixels with the average edge color, else dark halos on dark panels in motion.
- Text contrast: every text sits on a textured area of known luminance — verify ≥ 4.5:1 (mock test `contrast-ratio` or sample in the screenshot). Gold-on-brown passes; gold-on-white fails.
- Don't bake "shadow" text into textures; use `TextStrokeTransparency`/`TextStrokeColor3` or a 1px offset duplicate label.

## Step 5 — Import to Roblox

- UI textures **cannot auto-upload**: the bridge stages them under `Imported.Staged.Textures` with `SourceFile` + instructions. The user (or you, with explicit confirmation `assetUpload: manual-confirm`) uploads via Asset Manager, then wires `rbxassetid://` into the generated `init.luau`.
- Workflow: `asset_converter.py convert assets/ui/panel_combat.png --asset-type texture --enqueue` (converter passes images through with sha1 + manifest), upload, paste id into `layout.json` node's `source`, re-run `convert.py`, done.
- Sizes re-checked post-upload: if the game is on memory-tight mobile tier, downscale 512² → 256² for background panels.

## Step 6 — Verify (fidelity, not feelings)

1. SSIM of the Studio capture vs `mocks/<screen>.png` ≥ 0.85 (`ui-texturing guide` pairs with the parity loop in `vision-ui-matching.md`).
2. **Edge sampling**: crop 3 corner regions of the Studio capture at 200% zoom — corners must be crisp (no stretching artifacts = correct nine-slice).
3. **Motion pass**: record 10 s scrolling/opening the panel; any halo shimmer or edge crawling = texture edge bleed → fix Step 4.
4. Consultant review: vision-qa subagent views the capture with fresh eyes and answers: "can you name every button's function without reading?" If no → hierarchy/icon problem, back to Step 1.

## Worked micro-example — ability button

```
mocks/combat_hud.html  → .btn-ability { background-image: btn_ability_normal.png; border-radius: 14px }
generate: button-states → btn_ability_{normal,hover,pressed}.png (512²)
atlas:   icons into icons_combat.png cells (slash=0,0 bow=1,0 staff=2,0)
layout.json node: { type:"button", source:"assets/ui/btn_ability_normal.png",
                    stateImages:{hover,pressed}, nineSlice:[28,28,484,484], minSize:[88,88] }
convert.py → init.luau → Studio → SSIM 0.91 vs mock → PASS → playtester 6-device → PASS
```

## Checklist

- [ ] Texture inventory written (name, size, state, source)
- [ ] All textures generated deterministically or licensed & logged
- [ ] Nine-slice SliceCenter verified at extreme aspect ratios
- [ ] Icon atlas used (no one-off 128px PNGs per icon)
- [ ] Contrast ≥ 4.5:1 on every text element
- [ ] Uploads explicitly confirmed by user; asset ids wired into layout.json
- [ ] SSIM ≥ 0.85 + edge sampling clean + vision-qa verdict attached
