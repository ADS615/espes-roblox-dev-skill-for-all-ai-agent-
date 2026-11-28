# Animation Rigging Guide — Skeletons, Armatures, and Keyframing

Goal: export rigs that Roblox's Animation Editor and `Humanoid` can actually drive.

## Skeleton choices

| Rig | When to use | Joint count |
|---|---|---|
| R15 (default) | All new characters, emotes, combat | 16 rigid joints + hands |
| R6 | Retro FPS/tycoons only | 6 |
| Custom armature | Creatures, mechs, bosses | ≤ 30 bones (Roblox anim limit per clip: 128 keyframes × joints — keep small) |

R15 joint names (must match exactly for engine retargeting):
`HumanoidRootPart, LowerTorso, UpperTorso, Head, LeftUpperArm, LeftLowerArm, LeftHand, RightUpperArm, RightLowerArm, RightHand, LeftUpperLeg, LeftLowerLeg, LeftFoot, RightUpperLeg, RightLowerLeg, RightFoot`.

## Building an R15-compatible custom rig in Mini Blender

1. Model the mesh in rest pose (T-pose or A-pose — A-pose preferred for deformation, T-pose required for some retarget paths; A-pose is the safer default).
2. `mini-blender armature create --preset r15` generates the bone hierarchy with correct names and rest orientation.
3. Parent mesh to armature: `mini-blender armature parent <mesh> <armature> --with-automatic-weights`.
4. Weight paint hotspots: shoulders, elbows, wrists, hips, knees. Keep max 4 bone influences per vertex (Roblox limit).
5. `mini-blender armature validate` — reports: non-deforming bones (ok), > 4 influences, unweighted vertices (must be 0), scale on bones (must be 1,1,1 in rest).
6. Export: `mini-blender export --format fbx --out build/hero.fbx --scale 0.01 --bake-bones --apply-transforms`.

## Keyframing workflow

1. Blocking pass: keys at extremes only (contact → down → passing → up). Pose-to-pose, not straight-ahead, for game clips.
2. Spline pass: `mini-blender anim set-interpolation <clip> <bone> --type bezier|linear|constant`. Linear for mechanical/robots, bezier for flesh, constant for stepped VFX toggles.
3. Graph editor polish: fix overshoot on rotation channels (bones must not pass through torso/mesh — check with ghost view).
4. Loop clips: first frame == last frame pose, or mark `loop` in export manifest. Locomotion (walk/run/idle) must be seamless.
5. Root motion: decide per clip. Roblox `Animation` + `Humanoid` has no built-in root-motion translation for game characters — keep root translation OFF for locomotion; drive motion from scripts (`LinearVelocity`). Root motion is fine for cinematics.

Export clips:
```bash
mini-blender anim export <armature> --clip Run --format fbx --sample-rate 30 --out build/anim_run.fbx
mini-blender anim export <armature> --all --format fbx --sample-rate 30 --out build/anim_all.fbx
```

Sample rate: 30 fps matches Roblox defaults; 60 for fast combat only (file size doubles).

## Keyframe budgets

| Clip | Frames @30fps | Notes |
|---|---|---|
| Idle | 90 (3s loop) | breathing only; keep cheap |
| Walk | 30 (1s) | seamless loop |
| Run | 24 | seamless loop |
| Attack combo (×3) | 15–22 each | cancel windows marked |
| Hit reaction | 12 | head/arms only |
| Death | 45 | ends ragdoll-blend pose |
| Emote | 60–120 | one-shot |

## Vision QA for animations

Render turntable/side views at contact frames: `mini-blender render --armature <a> --clip Run --frames 1,8,16,24 --angles front,side,perspective --out qa/run_<frame>_<angle>.png`. Then run the vision model over each image with the checklist in `vision-qa-verification.md`. Foot sliding: check that the planted foot's world XZ travels < 2 cm during stance frames.

## Roblox-side import

1. `assets-bridge import build/anim_run.fbx --type animation` (or via Studio: Animation Clip Editor → import FBX).
2. Animation publishes as an `Animation` object with `AnimationId`.
3. Server/client plays via `Animator:LoadAnimation(animation)` — get `Animator` from the Humanoid, never `Humanoid:LoadAnimation` directly in new work.
4. Priorities matter: set `Idle/Action/Action2/Action3/Action4` correctly; emotes use `Action4` + `AnimationPriority` overrides for overlays.

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| "Animation failed to load" | Clip exported without baked bones / wrong joint names | Re-bake, verify names Table-exact |
| Mesh explodes on play | Scale on armature ≠ 1 | Apply scale, re-export |
| T-pose in game | Animation priority below movement anims | Raise priority to `Action` |
| Feet slide | Root motion baked in | Re-export with root XZ zeroed |
| Console crash on load | > 10k tris per animated mesh part | Decimate |
