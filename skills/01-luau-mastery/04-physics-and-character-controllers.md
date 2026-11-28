# 04 — Physics and Character Controllers

Goal: make things move like a game, not like a tech demo.

## Assembly hierarchy and root parts

Every physics-simulated model needs a **primary part**; the engine simulates assemblies, not lone parts. Welded parts join the nearest simulating ancestor's assembly — weld before parenting, or use `WeldConstraint` for runtime welds.

```luau
local model = Instance.new("Model")
local root = Instance.new("Part")
root.Name = "HumanoidRootPart"
root.Anchored = false
root.Parent = model
model.PrimaryPart = root
model:PivotTo(CFrame.new(0, 5, 0))
```

Set `Anchored = true` on anything the server fully controls (moving platforms are the exception: unanchor and drive via constraints or `PivotTo` on an anchored root with `Anchored` mover part).

## Constraints (modern physics movers)

Legacy BodyMovers (`BodyVelocity`, `BodyGyro`, `BodyForce`) are deprecated. Use constraints:

```luau
-- Velocity-style: LinearVelocity (Assembly, world or line direction)
local attach = Instance.new("Attachment")
attach.Parent = root

local lv = Instance.new("LinearVelocity")
lv.Attachment0 = attach
lv.VelocityConstraintMode = Enum.VelocityConstraintMode.Vector
lv.VectorVelocity = Vector3.new(0, 0, -40)
lv.MaxForce = 1e5
lv.Parent = root

-- Rotation-style: AngularVelocity or AlignOrientation
local ao = Instance.new("AlignOrientation")
ao.Mode = Enum.OrientationAlignmentMode.OneAttachment
ao.Attachment0 = attach
ao.RigidityEnabled = false          -- false = torque-limited, smoother
ao.MaxTorque = 4e4
ao.Responsiveness = 25
ao.CFrame = CFrame.new()            -- target orientation (relative mode uses CFrame)
ao.Parent = root

-- Position servo: AlignPosition (replaces BodyPosition)
local ap = Instance.new("AlignPosition")
ap.Mode = Enum.PositionAlignmentMode.OneAttachment
ap.Attachment0 = attach
ap.MaxForce = 2e5
ap.Responsiveness = 30
ap.Position = Vector3.new(0, 10, 0)
ap.Parent = root
```

`SpringConstraint`, `HingeConstraint`, `BallSocketConstraint`, `PrismaticConstraint`, `RopeConstraint` cover mechanical builds. `NoCollisionConstraint` + collision groups for ragdoll-like behavior.

## Character controllers and Humanoids

R15 vs R6: R15 is the modern default — 17+ joints, `AnimationClip` friendly, native `Humanoid` with accessories. R6 for retro. Pick once per project.

```luau
local humanoid = character:WaitForChild("Humanoid") :: Humanoid
humanoid.WalkSpeed = 16
humanoid.JumpPower = 50
humanoid.MaxHealth = 100
humanoid.Health = 100

-- Custom states
humanoid:SetStateEnabled(Enum.HumanoidStateType.Ragdoll, false)
humanoid.StateChanged:Connect(function(old: Enum.HumanoidStateType, new: Enum.HumanoidStateType)
	-- react to landing, ragdoll, etc.
end)

-- Programmatic movement
humanoid:Move(Vector3.new(0, 0, -1), false)   -- world-space direction
humanoid.Jump = true                          -- triggers jump on next step
```

Custom controllers (parkour, wall-climb) usually disable `AutomaticJump`/default states:

```luau
humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, false)
humanoid:SetStateEnabled(Enum.HumanoidStateType.FallingDown, false)
-- then drive movement via LinearVelocity on the root + your own state machine
```

## Network ownership — who simulates what

Server owns physics for parts unless you delegate:

```luau
root:SetNetworkOwner(player)    -- client authoritative for their own character assembly
root:SetNetworkOwner(nil)       -- back to server
root:SetNetworkOwnershipAuto()  -- engine decides by proximity
```

Delegate only assemblies the client legitimately simulates (their character, their projectiles). Validate server-side afterward: clamp teleports (max plausible displacement per heartbeat), raycast server-side for hits.

## Raycasting (shape, ignore list, reality)

```luau
local params = RaycastParams.new()
params.FilterDescendantsInstances = {character}
params.FilterType = Enum.RaycastFilterType.Exclude
params.IgnoreWater = true

local result = workspace:Raycast(origin, direction, params)
if result then
	-- result.Position, result.Normal, result.Instance, result.Distance
end
```

`workspace:Blockcast`, `Spherecast`, `Shapecast` for swept volumes. `GetPartBoundsInBox` / `GetPartsInPart` for overlap queries (use sparingly; they iterate).

## Forces, velocity, and timing sanity

- Apply impulses in `PreSimulation` (server `Heartbeat` is PostSimulation-adjacent for reads).
- `AssemblyLinearVelocity`, `AssemblyAngularVelocity` are the read/write handles.
- Gravity: `workspace.Gravity` (default 196.2). Change per-experience, not per-part.
- Friction/elasticity come from `PhysicalProperties`. Set `CustomPhysicalProperties` on parts that ice, bounce, or grip.

## Common failure modes

| Symptom | Cause | Fix |
|---|---|---|
| Character slides after teleport | Network ownership fight | Set owner explicitly, then `PivotTo` |
| Jittering NPC | Server + client both own | `SetNetworkOwner(nil)` |
| Constraints explode | Zero-size attachments / huge MaxForce | Clamp force, check attachment offsets |
| WalkSpeed ignored | Animation overrides or seated state | Check `humanoid.Sit`, animations weight |
| Falls through floor | `CanCollide=false` on root + no `CanQuery` | Audit properties per part |

## Vehicle and projectile recipe (minimal)

```luau
-- Server: spawn projectile, weld a mesh, delegate ownership, auto-expire
local p = projectileTemplate:Clone()
p.Parent = workspace
p:PivotTo(muzzleCFrame)
p.PrimaryPart:SetNetworkOwner(player)
local lv = instanceLinearVelocity(p.PrimaryPart, direction * speed)
game:GetService("Debris"):AddItem(p, 10)
-- Server validates hits via a single Heartbeat raycast per projectile, not per-frame client claims.
```
