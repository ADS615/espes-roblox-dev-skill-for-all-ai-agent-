# Vision QA Verification — Multi-Angle Render Inspection

Every 3D asset, animation frame set, and VFX that leaves the pipeline passes through this protocol. The agent MUST NOT export or import an unverified asset.

## Render requirements

> When a pre-visualization exists, render `--with-scale-reference` off for final QA but ALSO diff against the sketch: `visual_validator.py --mode ssim --baseline qa/<name>_previs_perspective.png --candidate qa/<name>_perspective.png` must report ≥ 0.90.


For every asset, render **three angles** at neutral 3/4 lighting (key + fill, no dramatic shadows):

```bash
mini-blender render <asset> --angles front,side,perspective \
  --resolution 1024x1024 --background "#20242a" --out qa/<name>
# produces qa/<name>_front.png, qa/<name>_side.png, qa/<name>_perspective.png
```

For animations, add `--clip <name> --frames <comma-list>` and render the contact/extreme frames. For VFX, render spawn / mid-life / end frames.

## Vision-model inspection checklist

Inspect each render and answer every item explicitly (write the verdict into the manifest QA block):

1. **Silhouette** — Is the shape readable as the intended asset in pure black? (Ask vision model: "describe this silhouette in one sentence"; if it can't name the asset type, silhouette fails.)
2. **Normals** — Any inverted/black faces? Look for patches that render darker/`\*` different when lit from the front but not the side. Mini Blender flag: `mini-blender validate <asset> --normals` lists faces with flipped winding.
3. **Clipping/intersection** — Do parts (bolts, blade + guard, wing + body) interpenetrate beyond intentional boolean seams? Z-fighting shows as flicker patches in perspective view.
4. **Scale sanity** — Props must read at human scale vs the built-in 1.8m scale reference (`mini-blender render --with-scale-reference`). A crate towering 6 m over a reference human fails.
5. **Topology/deformation** — For skinned meshes: no collapsed joints, twist artifacts around shoulders/wrists at extreme poses.
6. **Material alignment** — Vertex colors/PBR maps align with UVs; no smearing, no stretched islands; normal map strength not blown out (verify in both flat even light and grazing angle).
7. **Budget** — Tris within the per-class table in `modeling-instructions.md`.
8. **Axis/orientation** — Exporter convention: +Y up, -Z forward for FBX (glTF). Asset faces the expected forward; if sideways, re-export with `--rotate-up y` rather than fixing in Roblox.
9. **Collision preview** — `mini-blender collision preview --type box|convex` renders the collision cage overlay; cage must enclose visuals without > 15% margin (or Roblox characters snag).

Verdicts: `PASS`, `PASS-WITH-NOTES` (minor cosmetic; list them), or `FAIL`. Any `FAIL` on items 1, 2, 3, 5, or 7 blocks export.

## Automated silhouette check

`tools/vision-inspector/visual_validator.py` provides a cheap deterministic silhouette diff:

```bash
python3 tools/vision-inspector/visual_validator.py \
  --baseline qa/crate_perspective.png --candidate qa/crate_perspective_v2.png \
  --report qa/crate_report.json
```

It binarizes both images (alpha-aware), aligns via centroid + scale normalization, and reports `iou` (intersection-over-union), `edge_ratio` (edge pixel match), and `mean_abs_diff`. Thresholds: `iou >= 0.90` for "unchanged silhouette" checks; for QA sign-off of a *new* asset, use `--check-silhouette-only` which asserts the mask is non-degenerate and roughly centered instead.

## Compare-against-reference flow (UI/mock parity)

For UI screenshots and key-art VFX:

```bash
python3 tools/vision-inspector/visual_validator.py \
  --baseline mocks/combat_hud.png --candidate captures/combat_hud_studio.png \
  --mode ssim --report qa/hud_parity.json
```

`--mode ssim` reports a structural-similarity score (0–1); target ≥ 0.85 for parity sign-off. The report lists the worst-matching regions (grid cells) so you know *where* padding/anchors drifted — feed that back into the UI conversion engine.

## QA report block (appended to manifest by asset_converter.py)

```json
"qa": {
  "angles": ["front", "side", "perspective"],
  "silhouette": "PASS",
  "normals": "PASS",
  "clipping": "PASS-WITH-NOTES: bolt head intersects lid by 0.4cm (intentional seam)",
  "tris": 812,
  "verifiedAt": "2026-11-28T12:00:00Z",
  "verifiedBy": "agent+vision"
}
```

## Failure protocol

- One FAIL → fix, re-render, re-inspect. Two FAILs on the same asset → stop; present the renders and the failing checklist items to the user; request art direction. Do not silently iterate past two rounds.
- Never lower a threshold to make a FAIL pass. Thresholds live in `visual_validator.py` and are versioned.
