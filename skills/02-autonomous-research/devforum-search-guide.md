# DevForum Search Guide — `devforum.roblox.com`

The DevForum (category IDs and search syntax change; verify behavior occasionally) is the highest-signal source for "how do people actually do X on Roblox."

## Search syntax that works

Use the forum's search with these operators:

```
<keywords> #help-and-feedback:scripting       -- scripting subcategory
<keywords> #help-and-feedback:art-design      -- art/3D subcategory
<keywords> #resources                          -- open-source modules, plugins
<keywords> order:latest                        -- newest first
<keywords> after:2025-01-01                    -- recency filter
```

Google fallback: `site:devforum.roblox.com <keywords> solved`

## What to trust, in order

1. **Roblox staff (Official tag / emerald badges)** — authoritative for engine behavior.
2. **Accepted Solution** (green check on a reply) — community-validated for the poster's specific version.
3. **High-reply threads in `#resources`** — battle-tested open-source tools (read the code before vendoring).
4. **Random confident replies** — treat as leads, not answers.

Never trust: unsourced "just do X" replies, links to off-platform "free model" downloads (malware/backdoor scripts), or posts whose code you cannot map to current docs.

## Workflow

1. **Search twice**: once with the symptom (`"mesh texture stretches"`), once with the subsystem (`"SurfaceAppearance UV tiling"`). Combine what both return.
2. Open the thread; read the **OP** fully (constraints matter — R6 vs R15, StreamingEnabled, DataStore vs profile store).
3. Find the accepted solution. Check the solution's date and any follow-up posts (reliability notes, engine updates).
4. Extract the minimal principle (e.g., "set `CollisionFidelity = PreciseConvexDecomposition` for concave meshes"), then find the current doc page for the class to confirm property names.
5. Log it: URL, date of solution, one-line principle, any caveats.

## Symptom → query cheat sheet

| Symptom | Queries |
|---|---|
| RemoteEvent fires but no effect | `OnServerEvent not firing`, `RemoteEvent replication` |
| Mesh looks black in Studio | `MeshPart black normals`, `SurfaceAppearance import 2026` |
| DataStore data loss | `DataStore session lock`, `ProfileService vs DataStore` |
| Animation not playing on rig | `AnimationClip editor R15 vs R6`, `Animation weight` |
| UI blurry on mobile | `ScreenGui pixel density`, `UIScale`, `CanvasGroup` |
| Memory leak in rounds | `Trove round cleanup`, `RBXScriptConnection leak` |
| Pathfinding targets unreachable | `PathfindingService agent parameters` |
| Particle VFX invisible on device | `ParticleEmitter rate mobile`, `Billboard transparency` |

## Validation checklist before using a forum solution

- [ ] Accepted solution or staff post, dated within ~18 months (or still current per docs)
- [ ] Principle confirmed against `create.roblox.com/docs`
- [ ] No fabricated enums/properties (forum typos are common — `Enum.RenderPriority.Camera.Value + 1` style details must match docs)
- [ ] License OK if pasting module code (MIT/Apache preferred; "free to use" without a license means re-implement)
- [ ] Logged in research notes with URL

## Reporting back

When a forum fix is non-obvious, include the thread URL in your implementation notes and a one-line explanation of *why* it works. Future agents (and the user) will thank you.
