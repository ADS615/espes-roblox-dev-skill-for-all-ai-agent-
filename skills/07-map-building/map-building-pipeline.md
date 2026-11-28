# Map Building Pipeline — From Brief to Walkable Roblox World

Maps fail in two ways: **geometry that hurts** (Z-fighting, clipping, floating props) and **geometry that bores** (ugly, unvetted models slapped down without a plan). Both are prevented here, before Studio, not after.

This pipeline applies to any map: tycoon islands, arenas, towns, interiors. It composes with `skills/06-threejs-previs/threejs-previsualization.md` (kit pieces and hero landmarks get their own pre-vis) and `skills/07-map-building/z-fighting-prevention.md` (the rules every piece obeys).

## Stage 1 — Site plan (before any geometry)

Write `SITE_PLAN.md` (template in `examples/map-building/downtown_block_plan.md`):

1. **Zones** — named rectangles on a stud grid (e.g., `SPAWNPLAZA 0,0 → 120,80`; `MARKETROW 120,0 → 260,80`). Grid size: 4 or 8 studs; everything snaps to it.
2. **Circulation** — walk paths (≥ 4 studs clear for mobile, ≥ 6 for vehicles), one-way flows for tycoons, sightlines to landmarks from spawn (players orient by what they see first).
3. **Landmark rule** — one silhouette-readable landmark visible from spawn (rivaling "follow the light tower" behavior). Hero landmark gets its own three.js pre-vis + Mini Blender hero build.
4. **Zone budgets** — tris per zone, prop count per zone, lights per zone (see Stage 5). Sum = map total. If a zone blows budget, cut dressing, not structure.
5. **Collision intent per zone** — `Structural` (CanCollide true, precise), `Dressing` (CanCollide false), `Trigger` (invisible, CanTouch only). Decide up front; retrofitting collision is misery.

## Stage 2 — Modular kit first (never one-off buildings)

Design a **kit** before placing anything: typically 12–30 pieces — wall_straight, wall_corner, roof_gable, roof_flat, door_frame, window_frame, trim_corner, fence, lamp_post, crate_stack, sign. Rules:

- Every piece modeled in Mini Blender per `skills/06-threejs-previs/threejs-previsualization.md` (yes, even "simple" walls — they anchor the whole map's look).
- **One pivot convention**: ground-center, forward = -Z. Studio placement then needs no per-piece fixups.
- **One texel density** across the whole kit (e.g., 0.3 m per 256 px). Mismatch here is the #1 "ugly map" tell.
- **One palette**: 5–6 hues + neutrals, chosen with the brief (see Stage 3). Kit pieces share vertex-color or atlas texture — no per-piece one-off materials.
- Budgets: kit piece ≤ 1,500 tris; hero landmark ≤ 10,000; map total ≤ 150k tris + terrain voxel terrain (terrain is ~free; mesh everything else sparingly).

## Stage 3 — Make it not ugly (the anti-ugly checklist)

Ugly maps come from predictable sins. Check each:

1. **Palette discipline** — max one saturated hue per zone; neighbors must not clash on the hue wheel (complementary accents only on hero assets).
2. **Scale truth** — doorway clearance ≥ 7 studs vs 5-stud character; counters at 3 studs; railings at 3.5. Put a 5-stud reference capsule in every pre-vis shot named `REF`.
3. **Seam discipline** — overlapping trim/panels offset ≥ 0.05 studs; never two faces at the same depth (that's Z-fighting *and* visual mud).
4. **Vertex-color bake** — bake AO (cavity darkening) into vertex colors during Mini Blender export; flat-shaded surfaces with no depth cue read as "default greybox forever".
5. **Silhouette variety** — break long straight runs: offset one wall segment, vary roof heights, cluster props (1 hero : 3 secondary : 6 fill).
6. **Floating = broken** — every prop either sockets (explicit `Socket_Bottom` attachment point in the piece) or embeds ≥ 0.1 stud into ground/wall. No "hovering" crates.
7. **Greeble** — add non-functional detail at hands-distance: vents, cables, scuffs (vertex color), signage. Cheap tris, enormous perceived quality.
8. **Repetition breakers** — kit pieces get 2–3 rotation/variant placements per zone max in a row; then one of {flipped, damaged, overgrown variant}.

## Stage 4 — Assemble in Studio (or generated world file)

- Build **zone by zone**, structure → dressing → lights. Save `place` checkpoints per zone (`Map_SpawnPlaza_v1.rbxl`).
- **Anchor** every static part; `CanQuery` off on pure decoration; `CastShadow` off on small dressing (perf).
- **Grouping**: `CollectionService`-tag map pieces (`MapKit`, `Zone:<Name>`) — enables scripted queries (e.g., damage zones, streaming priorities) and bulk fixes.
- **StreamingEnabled** on by default for anything > 200×200 studs; set `Model.LevelOfDetail = Automatic` on kit meshes; verify in 2-client test that spawn zone streams before player moves.
- Collision check: Studio Settings → Physics shows collision decomposition — every player-touchable structural piece must have collision within 15% of visual bounds.

## Stage 5 — Lighting and atmosphere (the other half of "pretty")

- One `Lighting` recipe per biome, committed in the place file: `Atmosphere` (Density 0.3–0.45, Haze 1–2), `ColorCorrectionEffect` (saturation ±0.08, contrast +0.05), `Bloom` (Threshold 0.9, Intensity 0.4 — subtle!), optional `DepthOfField` off for gameplay.
- **Sun** (`Lighting.Brightness`, `ClockTime`) fixed per zone mood — tycoon daylight vs arena dusk are different scenes; do not "eyeball at runtime".
- Interiors: warm fill `PointLight`s, shadows on only for key 1–2 lights; light budget ≤ 12 shadow-casting lights per zone.
- Emissive surfaces: `SurfaceAppearance.Emission` or neon strips for signage — reads at distance, guides navigation.

## Stage 6 — QA (subagents do the judging)

1. `vision-qa` subagent renders/screenshots: **player eye height (5 studs)** forward views down every path, grazing-angle shots along every wall seam (Z-fight detector), one aerial site shot.
2. Z-fight sweep: `tools/vision-inspector/visual_validator.py` on frame-pairs from a slow camera pan — any pair with `meanAbsDiff > 8` along static geometry flags for inspection. See `z-fighting-prevention.md`.
3. `playtester` subagent: spawn → walk every path → 30-minute soak → mobile-profile pass; reports: stuck points, sightline dead zones, clipping during jumps/mantles, floating props with repro coordinates.
4. Fix, re-shoot the failing camera, re-run only the failing checks.

## Anti-pattern blacklist (auto-reject in review)

- Single mega-mesh buildings (> 10k tris, no LOD, uncollidable)
- Default-greybox left in final
- Identical crate repeated 30× in a row
- Coplanar decals/walls ("I'll fix the shimmer later" — no, fix now)
- Map reads correctly only from one camera height (test 3: crouch/stand/aerial)
- Lighting baked at runtime or left at Studio default (flat, washed, soulless)

## Checklist

- [ ] SITE_PLAN.md: zones, paths, landmark, budgets, collision intent
- [ ] Kit designed (≤ 30 pieces, one pivot, one texel density, one palette)
- [ ] Hero landmark pre-vis'd in three.js and built in Mini Blender
- [ ] No coplanar faces (`z-fighting-prevention.md` sweep clean)
- [ ] Clustering 1:3:6, no floats, no 30× repeats
- [ ] StreamingEnabled + LOD set; 2-client spawn test passes
- [ ] vision-qa PASS eye-height + grazing shots; playtester matrix done
