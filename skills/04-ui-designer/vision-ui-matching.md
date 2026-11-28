# Vision UI Matching — Closing the Loop to Pixel Parity

Goal: generated Roblox UI is automatically compared against the UI Designer mock and iteratively corrected until visual parity ≥ 0.85 SSIM (or explicit user sign-off on lower).

## The parity loop

```
┌─────────────────────────────────────────────────────────┐
│ 1. Render mock reference (UI Designer export → PNG)      │
│ 2. Build generated Roblox UI (conversion engine output)  │
│ 3. Capture Studio screenshot at SAME resolution          │
│ 4. visual_validator.py --mode ssim baseline/candidate    │
│ 5. Read parity report → locate worst-matching regions    │
│ 6. Adjust: anchor, padding, font, size, nine-slice       │
│ 7. Re-run 3–6 until score ≥ 0.85 or 3 iterations done    │
└─────────────────────────────────────────────────────────┘
```

## Step 1 — Reference render

Export the UI Designer frame at exactly the capture resolution (1920×1080 for desktop parity checks; 720×1560 for phone portrait checks). Background must match in-game (screenshot over actual gameplay scene, not transparency) unless the UI is full-screen with known backdrop — then use solid `#000`/`#20242a` placeholder for both.

## Step 2 — Studio capture

- Run in Studio PlaySolo (F5), or a test server + client.
- Force the same viewport: `TestService:SetResolution`? (Not public — instead use the Studio viewport resize or `game:GetService("GuiService"):GetGuiInset()` aware framing; simplest: capture at the fixed client window size the test runner sets.)
- Take 3 shots: default state, button hover (or `.Selected`), and any toggled/open state. The mock compares against the default state; state screenshots catch z-order/stroke bugs.

## Step 3 — Scoring

```bash
python3 tools/vision-inspector/visual_validator.py \
  --mode ssim \
  --baseline mocks/combat_hud_1920.png \
  --candidate captures/combat_hud_1920.png \
  --report qa/hud_parity.json
```

Report contents:

```json
{
  "ssim": 0.91,
  "psnr": 34.2,
  "meanAbsDiff": 6.1,
  "worstRegions": [
    {"grid": [3, 1], "cell": "384x128 @ (1152,128)", "ssim": 0.52, "hint": "icon/text mismatch"},
    {"grid": [0, 6], "cell": "ground-left ability", "ssim": 0.61}
  ],
  "threshold": 0.85,
  "pass": true
}
```

`worstRegions` maps to a 8×8 grid; each cell reports local SSIM. Cells below `0.6` are the fix sites.

## Step 4 — Iterate (fix levers, in order of leverage)

1. **AnchorPoint/Position mismatch** — elements offset uniformly. Fix anchor first; it shifts everything.
2. **Scale vs Offset typo** — generated `fromOffset` slipped in. Fix conversion output, regenerate.
3. **Font mismatch** — fallback font wider/narrower → overflow. Apply correct mapping + `TextScaled` or reduce size.
4. **Nine-slice misalignment** — corners round wrong. Verify `SliceCenter` values from export; adjust `ScaleType`.
5. **Padding** — `UIPadding` off by ~5–15%. Nudge `Percent` values.
6. **Color** — sample pixel from mock (`#RRGGBB`) vs `Color3.fromHex`; verify `BackgroundTransparency`/`TextStrokeTransparency`.
7. **Z-order** — `ZIndexBehavior` and explicit `ZIndex` on overlapping panels.
8. **Tween state** — screenshot caught a tween mid-flight; freeze animations (`TweenService:GetTweens` → `Pause`) or capture at rest.

After each single change: re-capture, re-score. One change per iteration — otherwise you regress blindly.

## Step 5 — Sign-off

- `pass == true` → record `parity` block in the UI manifest: `{ ssim, iterations, resolution, signedAt }`.
- After 3 iterations below threshold → stop. Attach `worstRegions` and screenshots; ask the user whether to (a) accept current parity, (b) wait for designer fixes, or (c) relax threshold for this screen.
- Never edit the mock to make parity pass.

## Automated hook

The conversion engine emits `manifest.json` with `parity: { score: null }`. After QA, fill it programmatically:

```bash
python3 tools/vision-inspector/visual_validator.py --mode ssim ... \
  --write-manifest build/ui/combat_hud/manifest.json
```

(`--write-manifest` overlays `ssim`, `pass`, `capturedAt` into the manifest.)

## Failure modes & tells

| Tell in report | Likely cause |
|---|---|
| Whole-screen low score, uniform | Wrong resolution/scale between mock and capture |
| Single band low score | One anchored element misplaced (rows/columns) |
| Text cells low, shapes high | Font fallback or size; check `TextBounds` overflow |
| Edge halos on images | Missing `SliceCenter` or wrong `ScaleType` |
| Right-side columns shifted | `IgnoreGuiInset` mismatch or non-Scale positioning |
