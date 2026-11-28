# Modeling Instructions — Mini Blender Pipeline

Mini Blender is the local low-poly 3D authoring tool (CLI + headless render) used by this agent for all 3D assets. It exposes a deterministic command surface over STEP-free low-poly modeling: primitives, modifiers, booleans, UVs, and render passes.

## Precondition — plan first, then build

No asset is modeled before its three.js contract scene is approved. Write `BUILD_PLAN.md` (see `skills/06-threejs-previs/threejs-previsualization.md` and `examples/threejs-previs/BUILD_PLAN.md`), render the sketch cameras, get the vision-qa subagent PASS, then translate the sketch 1:1 into the commands below. If the sketch says 170 tris, the build says 170 tris.

## Invocation

```bash
mini-blender <command> [options]      # system-wide install, or:
python3 -m mini_blender <command>     # module invocation inside the sandbox
```

All commands accept `--out <path>` and emit a JSON result line `{"ok": true, "path": "...", "tris": 1234}` on stdout for machine consumption. Exit code 0 on success, non-zero with `{"ok": false, "error": "..."}` otherwise.

## Core modeling commands

```bash
# Primitives
mini-blender add cube      --size 2 --location 0,0,0
mini-blender add cylinder  --radius 1 --depth 2 --vertices 12
mini-blender add sphere    --radius 1 --segments 12 --rings 8
mini-blender add plane     --size 4
mini-blender add ico-sphere --radius 1 --subdivisions 1

# Booleans (hard-surface)
mini-blender boolean <target> <cutter> --op difference|union|intersect

# Modifiers
mini-blender mirror <obj> --axis x
mini-blender array  <obj> --count 6 --offset 2.2,0,0
mini-blender decimate <obj> --ratio 0.5
mini-blender solidify <obj> --thickness 0.05
mini-blender smooth  <obj> --iterations 2
mini-blender flat-shade <obj>

# Materials (PBR base color / vertex colors)
mini-blender material assign <obj> --color "#8a5a2b" --metallic 0.0 --roughness 0.8
mini-blender material vertex-paint <obj> --from-normals   # slope-based vertex color
mini-blender material pbr <obj> --base-color tex.png --normal tex_n.png --orm tex_orm.png
```

## Pipeline for a stylized asset (example: low-poly crate)

1. `add cube --size 2` → base body
2. `add cylinder --radius 0.35 --depth 2.2 --vertices 8` rotated 90° → corner bolts (×4 via `array`)
3. `boolean difference crate_bolt_hole` per bolt recess → panel lines
4. `solidify --thickness 0.04` for hollowed lid rim (optional)
5. `flat-shade` for stylized facets
6. UV unwrap: `mini-blender uv unwrap --method smart --island-margin 0.02`
7. `material vertex-paint --from-normals` (wood top lighter, sides darker) or PBR set
8. `mini-blender export --format fbx --out build/crate.fbx --scale 0.01 --apply-transforms --embed-colors`
9. Vision QA render (see `vision-qa-verification.md`)

## Polygon budgets (hard limits for Roblox)

| Asset class | Triangle budget | Notes |
|---|---|---|
| Character accessory | ≤ 2,000 | attachable, single mesh |
| Weapon | ≤ 4,000 | handle + blade separate meshes |
| Small prop (crate, barrel) | ≤ 1,000 | |
| Large prop (building, vehicle hull) | ≤ 8,000 | split into ≥ 2 MeshParts past 6k |
| Character head (Head MeshPart) | ≤ 10,000 | Roblox hard limit |
| General single MeshPart | ≤ 20,000 | Roblox hard limit |
| Terrain features | use voxel terrain, not meshes | |

Exceeding limits = fail Vision QA automatically. `decimate` is the fix; re-meshing by hand is the correct fix when silhouette collapses.

## UV unwrapping rules

- Smart UV project with `island-margin ≥ 0.02` (Roblox blur bleeds neighbors otherwise).
- Target texel density ≈ 0.25–0.5 m per 256 px tile; avoid > 4 unique texture resolutions per scene.
- Vertex colors for stylized/flat assets (free, no texture memory); textures only when detail justifies it.
- No mirrored UV islands on asymmetric details (bakes artifacts) — mirror only with symmetric assets.

## PBR / material guidance for Roblox

- Roblox SurfaceAppearance maps: `ColorMap`, `NormalMap`, `MetalnessMap`, `RoughnessMap` (or combined ORM — confirm current importer support via docs).
- Keep metalness binary-ish (0 or 1) for stylized look; purely rough dielectrics everywhere for low-poly.
- Emissive: fake with separate small mesh + `SurfaceAppearance` emissive or `ParticleEmitter`, not baked bloom.

## Export contract (what asset_converter.py expects)

```json
{
  "name": "Crate",
  "format": "fbx|obj|gltf",
  "path": "build/crate.fbx",
  "triangles": 812,
  "vertexColors": true,
  "skeleton": null,
  "collision": "box|convex|mesh",
  "scale": 0.01
}
```

`mini-blender export` emits this manifest automatically to `<out>.manifest.json`. The converter reads it; do not hand-author manifests.

## Anti-patterns

- N-gons (always triangulate pre-export; the exporter does it, but check counts)
- Non-uniform scale left unapplied (Roblox import breaks physics bounds)
- Double-sided materials on closed solids (shadow artifacts)
- Textures > 1024×1024 for props (mobile memory)
- `.blend` as a Roblox asset — always export FBX/OBJ/glTF
