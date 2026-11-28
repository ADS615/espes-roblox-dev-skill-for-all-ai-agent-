# Example: HTML/CSS-First Combat HUD

Stage-A-to-C worked example of `skills/04-ui-designer/html-css-first-workflow.md`.

| Step | File | Notes |
|---|---|---|
| A. Mock | `combat_hud.html` + `styles.css` | Fixed 1920×1080 design canvas, opens in any browser |
| A. Baseline capture | `mocks/combat_hud.png` | **You capture this** (browser tool or Playwright); it is the SSIM baseline |
| B. Self-prompt → layout.json | `combat_hud.layout.json` | Hand-verified example of the Stage B conversion; canvas space for roots, parent space for children |
| C. Convert | `python3 tools/ui-designer/convert.py combat_hud.layout.json --out generated/` | Produces `generated/init.luau` + `generated/manifest.json` |
| D. Parity | `visual_validator.py --mode ssim --baseline mocks/combat_hud.png --candidate <Studio capture>` | ≥ 0.85 |

Regenerate the Roblox builder:

```bash
python3 tools/ui-designer/convert.py examples/html-ui/combat_hud.layout.json \
  --out examples/html-ui/generated
```

Textures referenced conceptually (panel gradient, ability-button states, icon atlas) are generated with `tools/ui-designer/make_texture.py` — see `skills/04-ui-designer/ui-texturing-guide.md`.
