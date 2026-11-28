# SITE PLAN — Downtown Block (tycoon zone example)

Grid: 4 studs, all coordinates multiples of 4. Snap: 4. Scale reference: 5-stud character.<br>
Palette: warm brick `#8a5a2b`, soot `#3c3f45`, cream `#d8c9a3`, painted teal `#2f6f6a` (accent, hero only).

## Zones
| Zone | Bounds (studs) | Purpose | Collision intent | Tri budget | Lights |
|---|---|---|---|---|---|
| SPAWNPLAZA | 0,0 → 64,48 | Player spawn, signage, first-pickup | Structural / Dressing mix | 25k | 2 shadow + 4 point |
| MARKETROW | 64,0 → 176,48 | Vendors, shop pads (6 stalls) | Structural + Trigger pads | 40k | 6 point |
| BACKLOT | 176,0 → 240,48 | Delivery, crate storage, NPC pathing | Structural + Dressing | 20k | 1 shadow + 2 point |
| ALLEY | 0,48 → 240,64 | Alternate route, 1 locked gate | Structural | 10k | 0 (emissive strips) |
| HERO — ClockTower | center 32,24 | Landmark visible from spawn | Structural mesh (convex) | 9k | 1 shadow spot |

**Map tri total ≈ 104k + terrain — OK (budget 150k).** Kit repeat target: every building = 12-piece kit, max 3 consecutive identical facades before variant swap.

## Circulation & sightlines
- Spawn sightline: spawn (8,24) faces +X down MARKETROW; ClockTower fills the terminus of the axis (rule of thirds, thirds grid overlay).
- Primary path: 6 studs wide, SPAWNPLAZA → MARKETROW → BACKLOT. ALLEY = 4 studs, gated.
- Dead-ends: none — every pocket re-connects to MARKETROW ring.
- Clearance: door furniture 7 studs; stall counters 3.2; railings 3.5. Verified vs 5-stud capsule.

## Kit list (all pre-vis'd in three.js before Mini Blender)
| Piece | Dims (studs) | Pivot | Tris | Notes |
|---|---|---|---|---|
| kit_wall_straight | 16×14×1 | ground center | 32 | vertex-color brick; 2 variants (clean/sooty) |
| kit_wall_corner | 16×14×1, 90° | ground center | 48 | corner trim baked |
| kit_roof_gable | 16×4×16 | ground center | 26 | pitched, overhang 1 stud |
| kit_roof_flat | 16×0.8×16 | ground center | 12 | parapet 0.5 |
| kit_door_frame | 4×7×1 | ground center | 64 | arch trim; pivot bottom |
| kit_window_frame | 4×4×0.5 | center | 44 | emissive glass variant for MARKETROW night lip |
| kit_trim_corner | 1.5×14×1.5 | ground center | 24 | corner pilaster |
| kit_awning | 6×0.4×3 | top pivot | 18 | striped VC (2-tone) |
| kit_crate_stack | 3×3×3 | ground center | 170 | the Ironband Crate example asset |
| kit_lamp_post | 1×8×1 | ground center | 90 | head emissive; light via point light |
| kit_sign_hanging | 3×1.2×0.2 | top pivot | 26 | chain + board; text via SurfaceGui |
| kit_ac_box | 2×1.5×1.5 | wall pivot | 30 | wall-mounted greeble |
| kit_pipe_vertical | 0.8×10×0.8 | ground center | 20 | 2 corner variants |
**Hero — ClockTower**: lathe-based tower, clock emissive face, weathervane; own pre-vis + plan.

## Placement rules this map enforces
- 1 hero : 3 secondary (awning/crate/post) : 6+ fill (greebles, scuffs) per facade bay
- All trims +0.05 stud offset from walls; awnings +0.1; signs hang on chains (no tangents)
- No crate at path edge tighter than 5 studs from centerline
- Every static part anchored; dressing `CanCollide=false`, `CastShadow=false` except awnings/posts
- `StreamingEnabled = true`; StreamingTargetRadius 200; MARKETROW streams first (spawn zone)

## QA gates for this map
- [ ] three.js sketch of ClockTower approved (SSIM ≥ 0.75 vs reference donor, or brief-match PASS)
- [ ] Kit: all 13 pieces through `mini-blender stats` ≤ listed tris; vertex colors applied
- [ ] Grazing-angle Z-fight sweep along MARKETROW north wall — PASS
- [ ] Eye-height screenshots at (8,24), (120,24), (200,24), (32,56) — vision-qa PASS
- [ ] Two-client playtest: spawn → buy 3 stalls → soak 10 min — PASS
- [ ] Mobile emulator: 4-stud path legible; HALO no; touch targets on pads ≥ 44 px
