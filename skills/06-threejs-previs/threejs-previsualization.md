# Three.js Pre-Visualization — Plan Before You Model

**The law:** no asset of consequence is built in Mini Blender blind. Mini Blender is slow to iterate in (export, convert, render, QA). Three.js is instant. Every 3D build therefore happens in two media:

1. **three.js contract scene** — the design, proven in minutes, screenshots as "evidence of understanding"
2. **Mini Blender build** — the production model, executed against the approved three.js scene

Mini Blender ships with an embedded three.js viewport, so the same `.three.html` file is both your sketch and (via `mini-blender preview --three`) the look-dev surface you tune under real export lighting. What you learn there — exact dimensions, colors, angles, material response — is *copied*, not re-guessed, into the Mini Blender command sequence.

This applies to **assets, kits, VFX meshes, and map geometry**. UI has its own equivalent (`skills/04-ui-designer/html-css-first-workflow.md`).

---

## Stage 0 — Brief and constraints (2 minutes, no skipping)

Write down, in the plan document:

- Asset name, class (accessory / weapon / prop-small / prop-large / head / VFX-mesh / map kit piece)
- Triangle budget for the class (`skills/03-mini-blender-pipeline/modeling-instructions.md`) — restate it in the plan
- Collision intent (`box` / `convex` / `mesh`)
- The **one silhouette sentence**: "a stout iron-banded supply crate wider than it is tall"
- Target game slot (e.g., "tycoon starter dropper feed") and who/what it must not fight visually (palette clash with island base)

## Stage 1 — Reference board (see `skills/02-autonomous-research/`)

Collect 2–5 references. If one matches the brief and you like the style, it becomes the **style donor** (§ reference replication in `.opencode/agent-rules.md`). Log them in `docs/research/reference-log.md` with source, what you took, and why it matches the brief.

## Stage 2 — BUILD_PLAN.md (the plan you must write first)

Write this BEFORE opening three.js. Template (filled example: Ironband Crate):

```markdown
# BUILD PLAN — Ironband Crate
Asset class: prop-small (budget 1,000 tris) | Collision: box | Scale: real studs (1 stud = 0.4 m ref)
Silhouette: stout box, flat top, X-banded iron corners, recessed lid seam
Palette: body #8a5a2b (wood), band #3c3f45 (iron), stencil #d8c9a3 (paint) — vertex colors
Pivot: center bottom (0,0,0) for stable stacking; Origin at ground contact

## Parts (ordered build list)
| # | Part | Op | Dims (studs) | Pos | Mat | Tris |
|---|------|----|--------------|-----|-----|------|
| 1 | body | cube | 3.2 × 2.2 × 3.2 | y=1.1 | wood VC | 12 |
| 2 | lid | cube | 3.3 × 0.28 × 3.3 | y=2.34 | wood VC (lighter) | 12 |
| 3 | bands ×4 | cube scaled | 3.34 × 0.34 × 0.30 | ±1.6 on edges, y=1.1 | iron | 48 |
| 4 | corner bolts ×8 | cyl 6-sided | r=0.12 h=0.1 | band ends | iron | 96 |
| 5 | stencil decal | plane | 1.4 × 0.7 | front face +0.02 | paint VC | 2 |
Total tris ≈ 170 + bevel allowance — FAR under budget.

## Assembly pivots & parenting: all → root group at ground
## Export: FBX, scale 1.0 (stud-modeled), apply transforms, vertex colors on
## Do-not: no N-gons, no floating bolts, no >0.02 stud coplanar faces (lid seam offset 0.02)
```

If you cannot fill this in, you do not understand the asset yet. Stop and research.

## Stage 3 — The three.js contract scene

Write a self-contained `.three.html` (import map → CDN three.js or the vendored copy Mini Blender embeds). See `examples/threejs-previs/ironband_crate.three.html` for a full working scene. Rules:

1. **Fixed cameras**: front, side, perspective (3/4) at identical framing every iteration — screenshots are only comparable if the camera never moves.
2. **Real proportions**: model in studs (or meters with stud conversion), never "whatever looks right".
3. **Vertex colors / materials approximating final PBR**: MeshStandardMaterial with roughness/metalness matching the Mini Blender material plan.
4. **Budget discipline in the sketch**: if the three.js sketch needs 40 parts to look right, the Mini Blender build will blow the budget — fix the design here, for free.
5. **Annotate**: add an on-canvas caption with part count + tri estimate so screenshots are self-describing.

Run it:

```bash
# Browser: open the .three.html directly (module import of three.js), OR
mini-blender preview --three examples/threejs-previs/ironband_crate.three.html
# Save renders:
mini-blender preview --three crate.three.html --shot front,side,perspective --out qa/crate_previs
```

## Stage 4 — Look at it, score it, iterate

Open the three renders (or the Mini Blender three.js viewport) and ask:

- Silhouette readable as one sentence? (`"fat box with corner iron and a stencil"`)
- Proportions right vs a 5-stud reference human (`--with-scale-reference`)?
- Palette harmony (≤ 6 colors + neutrals)? Materials distinguishable at gameplay distance (5 studs)?
- Any part invisible/absurd → delete it in the sketch.

Then the numeric gate:

```bash
python3 tools/vision-inspector/visual_validator.py \
  --baseline docs/research/frames/crate_donor.png \
  --candidate qa/crate_previs_perspective.png \
  --mode auto --report qa/crate_previs_report.json
```

Pass criteria: SSIM ≥ 0.75 when a style donor exists (≥ 0.85 for exact 1:1 briefs); otherwise PASS = the plan's silhouette sentence confirmed by the vision-qa subagent. Iterate the sketch until it passes — typically 1–4 loops, each under 2 minutes.

**Do not open Mini Blender until this gate passes.** Sketch iterations are free; Mini Blender iterations are not.

## Stage 5 — Translate three.js → Mini Blender (the copying step)

This is mechanical, not creative. Copy the *measured values* from the approved sketch:

| three.js | Mini Blender |
|---|---|
| `BoxGeometry(3.2, 2.2, 3.2)` at y=1.1 | `mini-blender add cube --size 3.2,2.2,3.2 --location 0,1.1,0` |
| `CylinderGeometry(0.12,0.12,0.1,6)` at band ends | `mini-blender add cylinder --radius 0.12 --depth 0.1 --vertices 6 --location …` |
| `MeshStandardMaterial({color:0x8a5a2b, roughness:.85})` | `mini-blender material assign body --color '#8a5a2b' --roughness .85 --metallic 0` |
| group transforms | same `--location/--rotation` on every `add` |
| tri budget check | `mini-blender stats` after each boolean |

Work strictly down the build list in BUILD_PLAN.md, part #1 to #N. After each `boolean` re-run `mini-blender stats` — booleans silently add tris.

## Stage 6 — Build, render, QA, import (existing pipeline)

1. Build per plan in Mini Blender.
2. `mini-blender render --angles front,side,perspective --out qa/crate`
3. Vision QA per `skills/03-mini-blender-pipeline/vision-qa-verification.md` — compare Mini Blender renders against **the three.js previs screenshots** (not the donor) with `visual_validator.py --mode ssim`; target ≥ 0.90 structural similarity between "approved sketch" and "production render". Big deviation = you drifted from the plan; diff and correct.
4. Export → `asset_converter.py --collision auto` → manifest QA block → enqueue → Studio plugin import.

## Failure protocol

- Sketch parity < 0.75 after 3 iterations on the *same design*: the design is wrong, not the camera. Return to Stage 2 (change the plan) instead of tweaking pixels.
- Mini Blender drift > 10% from sketch: stop; reconcile BUILD_PLAN.md line items 1:1 against scene graph (`mini-blender scene list --json`), fix the divergent part, re-render.
- Two consecutive Vision QA failures in Stage 6: escalate per the failure protocol with both render sets attached.

## Checklist (paste into plan doc)

- [ ] BUILD_PLAN.md written (parts table, palette, pivot, budget)
- [ ] three.js scene renders 3 angles with fixed cameras
- [ ] vision-qa subagent PASS on the sketch (or SSIM ≥ donor target)
- [ ] Reference log updated (if a donor was used)
- [ ] Translation table filled from measured values, not memory
- [ ] Post-build parity vs sketch ≥ 0.90
- [ ] Manifest QA block complete
