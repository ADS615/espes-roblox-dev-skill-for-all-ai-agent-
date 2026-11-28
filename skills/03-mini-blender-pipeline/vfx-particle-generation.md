# VFX and Particle Generation — Mesh-Based Effects for Roblox

Goal: readable, mobile-safe effects that read at 12 inches from a phone screen.

## VFX taxonomy in Roblox

1. **ParticleEmitter** — flipbooks, sparks, smoke, magic dust. Cheapest; texture memory bound.
2. **Beam** — lasers, trails, lightning bolts, tethers. Two Attachments + WidthCurve/FaceCamera.
3. **Mesh-based VFX** — slash arcs, aura shells, impact craters, shockwave rings. One MeshPart with transparency animation (`TweenService` on `Transparency` / `Size` / color via vertex-colored emissive meshes).
4. **SurfaceAppearance emissive** — glow without particles.
5. **BillboardGui frames** — nameplates only; do not abuse for VFX.

Mini Blender's role: generate the meshes and flipbook textures; Roblox assembles emitters.

## Slash arc (canonical recipe)

1. `mini-blender add torus --major 1.2 --minor 0.18 --segments 24 --rings 6` → cut 40% arc (`boolean difference` with a box) → crescent.
2. Flatten: `scale 1,0.15,1`, then apply transforms.
3. Vertex-paint gradient: opaque core → transparent tips (alpha in vertex color requires `LocalTransparencyModifier`-style handling; for true alpha use a texture).
4. Export `slash_arc.fbx`, tris ≤ 300.
5. Runtime: clone, weld to weapon tip attachment, tween `Transparency 0→1` + `Size +30%` + rotation sweep over 0.18 s, `Debris:AddItem(arc, 0.25)`.
6. Pair with `ParticleEmitter` hit burst at endpoint.

## Aura shell (buffs, enrage, level-up)

1. Ico-sphere radius slightly larger than character (subdivisions 1), `solidify` not needed.
2. Inverted normals → renders only backfaces: `mini-blender flip-normals aura.fbx`.
3. Vertex color gradient: bottom hot → top transparent-white.
4. Material emissive cyan/orange. In Roblox: `MeshPart` with `SurfaceAppearance` emissive + `ParticleEmitter` on chest attachment shooting slow rising wisps.
5. Animate: `Size` 0.9→1.15 pulse (`TweenService` loop, `EasingDirection.InOut`, `EasingStyle.Sine`), Transparency 0.6→0.9.

## Impact crater / shockwave

1. Ring: `add torus --major 2 --minor 0.35 --segments 32 --rings 4`, flattened, vertex alpha from inner-opaque to outer-transparent.
2. Crater decal: 1024px radial crack texture (generate or source CC0), `Decal` on ground part, fade over 6 s.
3. Dust: one-shot `ParticleEmitter` (`Rate=0`, `Emit(24)` on impact), `Acceleration` upward, `Drag=2`, `Lifetime=1.2`.

## Beams and procedural bolts

- Lightning: 3 segmented cylinders between attachments with `Beam` texture (`Lightning` flipbook), `Width0=0.6, Width1=0.2`, `LightInfluence=0`, jitter `Attachment` positions per 60 ms for 0.3 s then destroy.
- Laser sight: thin `Beam` (Width 0.05) + `ParticleEmitter` at muzzle (Rate 8).
- Tether/chain: `Beam` with chain texture, `FaceCamera=true` (renders as screen-facing ribbon).

## ParticleEmitter tuning reference

| Effect | Rate | Lifetime | Speed | Size | Key params |
|---|---|---|---|---|---|
| Impact burst | 0 (use Emit 20–40) | 0.4–0.8 | 18–30 | 0.6→0 | `SpreadAngle=180`, `EmissionDirection=Top` |
| Magic swirl | 40 | 1.5 | 6 | 0.4 | `Orbit`, `LockedToPart=false` |
| Smoke | 12 | 2.5 | 3 | 2→5 | `Drag=1.5`, `Squash=true` |
| Sparks | 25 | 0.7 | 25 | 0.15 | `Acceleration=(0,-60,0)` |
| Aura wisp | 14 | 1.8 | 4 | 0.5 | `Acceleration=(0,8,0)` |

Mobile rule: total particles on screen ≤ 150 per player-facing effect archetype; halve `Rate` on `UserInputService.TouchEnabled` devices.

## Flipbook generation

```bash
mini-blender flipbook render --scene fire_swirl.mb --rows 4 --cols 8 --frame 32 --out build/fx_fire_swirl.png
```
Output: 512×512 PNG, rows×cols frames, uniform padding. In Studio: `ParticleEmitter.Texture = <id>`, `FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x8`, `FlipbookFramerate = 30`.

## Vision QA loop for VFX

1. Render the effect mesh from front/side/perspective at frame 0 (spawn), mid-life, and end — `mini-blender render --clip <fx> --frames 0,50%,100%`.
2. Vision model checks (see vision-qa-verification.md): silhouette readable against busy background? No z-fighting with character? Additive blending set (`LightInfluence=0`, `Color` bright, `Transparency` ramped)? No opaque black backfaces?
3. In Studio, capture 3 screenshots (A/B angles); run `tools/vision-inspector/visual_validator.py --baseline ui_mock.png --candidate shot.png` for UI-adjacent effects (progress bars, hit flashes).
4. Performance gate: `particleEmitter:Emit` count logged; if > 200 on mobile test, reduce.

## Anti-patterns

- `Neon` material on everything (white clip, zero depth)
- Textures > 1024 or per-frame `Texture` swaps (texture memory churn)
- Looping `TweenService` tweens never destroyed (use `Debris` or Trove)
- Billboard-only "3D" effects (no parallax, breaks immersion)
- Emitting particles every heartbeat frame instead of via cooldowns/bursts
