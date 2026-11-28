# 02 — Roblox Services and the DataModel Hierarchy

Goal: know the tree you are programming against and which service owns what.

## The DataModel at a glance

```
game (DataModel)
├── Workspace               -- 3D world, streamed to clients
├── ReplicatedStorage       -- shared data: modules, remotes, templates
├── ReplicatedFirst         -- loads before everything; loading screens
├── ServerScriptService     -- server-only scripts + modules
├── ServerStorage           -- server-only data/assets
├── StarterGui              -- copied into each Player's PlayerGui at join
├── StarterPack             -- tools copied into each Player's Backpack
├── StarterPlayer           -- StarterPlayerScripts + StarterCharacterScripts
├── Players                 -- Player instances, each with PlayerScripts/PlayerGui/Character
├── Lighting                -- environment, atmosphere, post-processing
├── SoundService            -- global sound groups and mute control
├── Chat                    -- chat channels and bubbles
├── Teams                   -- Team objects
├── TestService             -- Studio test harness
└── HttpService             -- HTTP requests (must be enabled)
```

Rules of thumb:
- If the server should own it → `ServerScriptService` / `ServerStorage`.
- If both sides need it → `ReplicatedStorage`.
- If the client needs it instantly at join → `ReplicatedFirst`.
- Never put secrets (API keys, admin lists) in anything replicated.

## Service roster and correct usage

### RunService
Frame-aligned loops. Know the phase:

```luau
local RunService = game:GetService("RunService")

-- Server simulation (physics step order: Stepped → physics → Heartbeat)
RunService.Heartbeat:Connect(function(dt: number)
	-- integrate timers, decay buffs; dt is real seconds
end)

-- Client render step: camera-relative effects, UI shake
RunService.RenderStepped:Connect(function(dt: number) end)     -- deprecated alias; use PreRender
RunService:BindToRenderStep("CameraShake", Enum.RenderPriority.Camera.Value + 1, function(dt: number) end)
```

`PreRender` (client), `PreSimulation`, `PostSimulation` are the modern events. Use `Heartbeat` on the server, `PreRender` for camera/VFX on the client.

### TweenService
Interpolated animation of any number/vector/CFrame/Color3 property:

```luau
local TweenService = game:GetService("TweenService")
local Info = TweenInfo.new(0.35, Enum.EasingStyle.Quad, Enum.EasingDirection.Out, 0, false, 0)
local tween = TweenService:Create(frame, Info, { Position = UDim2.fromScale(0.5, 0.5), BackgroundTransparency = 0 })
tween:Play()
tween.Completed:Wait()   -- only inside a task, never in Heartbeat
```

### CollectionService
Tag-based query and lifecycle hooking — the backbone of entity management:

```luau
local CollectionService = game:GetService("CollectionService")
local DROPPER_TAG = "Dropper"

local function onDropperAdded(inst: Instance)
	-- wire up behavior
end

for _, d in CollectionService:GetTagged(DROPPER_TAG) do
	onDropperAdded(d)
end
CollectionService:GetInstanceAddedSignal(DROPPER_TAG):Connect(onDropperAdded)
```

### UserInputService / ContextActionService
Raw input vs. bindable actions. Prefer ContextActionService for game actions so multiple systems can share keys:

```luau
local ContextActionService = game:GetService("ContextActionService")
ContextActionService:BindAction("Interact", function(actionName, state, input)
	if state == Enum.UserInputState.Begin then
		-- handle interact
	end
	return Enum.ContextActionResult.Sink
end, false, Enum.KeyCode.E)
```

Touch buttons: pass `true` as the touch parameter to auto-create a mobile button.

### Players
```luau
local Players = game:GetService("Players")
Players.PlayerAdded:Connect(function(player: Player) end)
Players.PlayerRemoving:Connect(function(player: Player) end)
local localPlayer = Players.LocalPlayer   -- client only; nil on server
```

### Debris
Fire-and-forget destruction with a lifetime — prevents leaked temp parts:

```luau
local Debris = game:GetService("Debris")
Debris:AddItem(impactPart, 5)   -- auto-destroys after 5s
```

### Other services you will reach for
`Lighting` (atmospheres, Bloom/DepthOfField are editable at runtime), `SoundService` (groups for music/SFX volume), `HttpService` (`JSONEncode/Decode`, `RequestAsync` — enable in Game Settings → Security), `ReplicatedStorage` remotes, `MarketplaceService` (purchases — always validate `ProcessReceipt`), `DataStoreService` (server-only persistence), `PathfindingService` (NPC navigation), `PhysicsService` (collision groups), `TextService` (`FilterStringAsync` — mandatory for chat/UGC text).

## Hierarchy hygiene

- Find instances by service + typed path helpers, never by naked `game.Workspace.Foo.Bar` chains that break on rename.
- Shared `WaitForChild` with timeout and explicit failure:

```luau
local function waitFor(parent: Instance, name: string, timeout: number?): Instance
	local child = parent:WaitForChild(name, timeout or 10)
	assert(child, string.format("Timed out waiting for %s under %s", name, parent:GetFullName()))
	return child :: Instance
end
```

- Keep `ReplicatedStorage` organized: `Shared/Modules`, `Shared/Remotes` (created by one bootstrapper), `Shared/Assets`.
- Instances created at runtime that must replicate: set Parent as the LAST step after all properties are set.

## Server/client boundary sanity table

| Concern | Location |
|---|---|
| Damage calculation | Server module |
| Hit effects | Client (RemoteEvent fire) |
| Inventory truth | Server (DataStore-backed) |
| Shop UI | Client, purchases confirmed server-side |
| Physics ownership | Server; client parts they own via `SetNetworkOwner` |
| Config/balance tables | ReplicatedStorage, read-only |
