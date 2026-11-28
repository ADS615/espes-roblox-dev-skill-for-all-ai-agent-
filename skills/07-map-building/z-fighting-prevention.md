# Z-Fighting & Clipping Prevention — Concrete Rules and Distances

Z-fighting = two surfaces at nearly the same depth fight for the depth buffer; the winner changes frame-to-frame (shimmer). Clipping = geometry intersecting where it shouldn't (props inside walls, UI inside UI). Both are defects. Both are preventable with fixed minimum offsets. **"Looks fine in the editor" is not verification.**

## 1. The minimum offset table (Roblox, studs)

| Pair | Minimum separation | Method |
|---|---|---|
| Decal/Texture vs base face | 0.01 (face-aware) | Always set `Face = Enum.NormalId.Front` (etc.) — never `Face = Top` on the "general" side; increase offset if distant shimmer persists |
| Mesh decal plane vs wall | 0.03 | Physical offset in the asset (stencil plane at z = wall + 0.02..0.03) |
| Trim/panel over wall | 0.05 | Distinct depth per layer; never flush |
| Lid seam over body | 0.02 | Recessed groove (boolean) beats coplanar stripe every time |
| Transparent over opaque shell | avoid, or ≥ 0.1 | Prefer `CanvasGroup` flattening; if layered, distinct `Transparency` steps ≥ 0.08 and render order via `ZIndex` (UI) / `LocalTransparencyModifier` (3D) |
| Two transparent shells (aura + shield) | avoid | Merge into one mesh with vertex-color alpha gradient |
| Props embedded into ground | embed 0.1+ | Never sit a crate at exact y = ground plane; sink feet 0.1 |
| Props adjacent (bolt on band) | overlap or protrude ≥ 0.05 | Never touching tangentially — tangency z-fights at grazing angles |
| Terrain vs part floor | embed 0.25+ | Parts must sink into voxel terrain hills to avoid seam shimmer |
| Mesh vs mesh in kit corner | overlap 0.05+ | Overlap reads as a joint; coplanar reads as shimmer |
| UI Frame vs UI Frame | 0.25–1 px or integer px | Same-pixel-size overlapping `ImageLabel`s shimmer; offset by ≥ 1 px or flatten into one texture |

Rule of thumb: **if two faces face the camera from the same direction, one of them must move.**

## 2. Depth precision (the invisible enemy)

Roblox uses a reversed infinite-ish projection with limited depth precision far from camera. Symptoms at distance > 200 studs: decals shimmering, far walls flickering.

Mitigations:
- `Workspace.StreamingEnabled = true` — less far geometry = fewer depth fights
- Avoid camera `FieldOfView` > 90 (concentrates precision loss at edges)
- Distant signage: bake text into the surface texture instead of a floating plane
- Keep player-facing gameplay within ~150 studs sightlines; use fog/atmosphere to own the far field
- Never stack > 2 decal layers on one face

## 3. Clipping rules (intersections)

- **Character vs world**: door leaves 7+ studs clear; railings 3.5; tabletops 3; counters block (CanCollide) at body height, not waist-low steps.
- **Props vs paths**: dressing may not narrow a walk path below 4 studs (mobile) — enforce with a 4-stud-wide clearance strip in the site plan and verify in playtest.
- **Camera vs geometry**: third-person boom must not clip walls — set `CameraMinZoomDistance` and enable occlusion transparency (`LocalTransparencyModifier = 1` on occluding parts via script) or design sightlines to avoid occlusion traps.
- **VFX meshes**: slash arcs/auras must clear character by 0.2 stud or intentionally embed (never tangent).
- **Sockets**: use `Attachment` sockets (`Socket_Bottom`, `Socket_Wall`) instead of eyeballing — socket snap eliminates both float and intersection.

## 4. Detection protocol (what the vision-qa subagent runs)

1. **Grazing sweep** — camera at 5 studs height, 1° pitch, slow 90° pan across each long wall; frame-pair `visual_validator.py` comparisons must show `edgeRatio ≥ 0.95` on the static geometry mask; any alternating-pattern diff indicates z-fighting → find the coplanar pair.
2. **Orbit check** — hero assets: front/side/perspective; look for flicker patches and doubled silhouettes (normals + coplanar).
3. **Distance check** — same props at 25/100/200 studs; shimmer at 200 = depth precision issue → apply §2 fixes.
4. **Walk-through video** — record 20 s strafing along the main path; export 10 frames; all must pass checklist §1 on inspection.
5. **Studio evidence** — enable "Show Collision" (Studio settings) for one crew pass; screenshot collision hulls vs meshes for structural pieces.

## 5. Fix cookbook

| Symptom | Fix |
|---|---|
| Decal shimmer | Set explicit `Face`, raise to next-highest offset tier (0.03 → 0.05), or bake into texture |
| Wall seam shimmer | Boolean groove in Mini Blender (recessed 0.02), or offset trim 0.05 |
| Transparent aura flicker | Single merged mesh w/ vertex alpha; never two coplanar transparent shells |
| Far-field flicker | StreamingEnabled, fog, merge decals, reduce FoV, split giant meshes into LOD chunks |
| Bolt/edge shimmer | Overlap 0.05 or protrude 0.05; never tangent |
| Terrain seam shimmer | Sink floor parts 0.25 into terrain; terrain height quantize to 1 stud in hills |
| UI icon shimmer over Panel | 1 px offset or bake icon into panel texture; avoid same-size stacking |
| Character clips counter | Raise counter collision to 3.2 studs; move dressing 1 stud inward |

## 6. Sign-off

A map/asset ships only when the vision-qa subagent reports: zero coplanar flagged pairs, grazing-sweep pass, and no shimmer in the distance check — numbers attached, not adjectives.
