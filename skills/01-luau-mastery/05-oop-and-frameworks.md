# 05 — OOP and Frameworks (Knit / Nevermore Style)

Goal: structure a game so 40 scripts don't melt down on day 30.

## Module pattern first, framework second

Roblox has no built-in DI container; Knit and Nevermore are community frameworks. You can use them, but this repository's convention is a **lightweight Knit-like layout** you can generate without dependencies. Understand the underlying pattern so you can adopt real Knit later with zero retraining.

## The canonical service/controller shape

Server side (`ServerScriptService/Services/CombatService.luau`):

```luau
--!strict
local CombatService = {}
CombatService.Name = "CombatService"

export type Dependencies = { PlayerService: any }

function CombatService:KnitInit(deps: Dependencies)
	self._playerService = deps.PlayerService
	self._attackers: { [Player]: number } = {}
end

function CombatService:KnitStart()
	NetBoot.Attack.OnServerEvent:Connect(function(player, ...)
		self:_onAttack(player, ...)
	end)
end

function CombatService:_onAttack(player: Player, ...) end

return CombatService
```

Client side mirrors with `Controllers`. A single bootstrapper (`Main.server.luau` / `Main.client.luau`) requires, inits (inject deps), then starts everything in order.

## Tiny bootstrapper (dependency-injected)

```luau
--!strict
-- ServerScriptService/Main.server.luau
local servicesFolder = script.Parent:WaitForChild("Services")
local NetBoot = require(game.ServerScriptService:WaitForChild("NetBoot"))

local modules = {}
for _, mod in servicesFolder:GetChildren() do
	if mod:IsA("ModuleScript") then
		modules[mod.Name] = require(mod)
	end
end

-- Init phase: cross-references available, no side effects yet
for name, service in modules do
	if service.KnitInit then
		service:KnitInit(modules)
	end
end
-- Start phase: side effects allowed (connect signals, spawn loops)
for name, service in modules do
	if service.KnitStart then
		service:KnitStart(modules)
	end
end
```

Client bootstrap is identical with `Controllers` folder.

## OOP with composition over inheritance

Prefer composition: a `HealthComponent`, `InventoryComponent`, `HitboxComponent` composed into an `Entity`. Inheritance hierarchies in Luau are fine for 1–2 levels (`Weapon` → `Sword extends Weapon`) but rot beyond that.

```luau
--!strict
local HealthComponent = {}
HealthComponent.__index = HealthComponent

type Health = typeof(setmetatable({} :: { Max: number, Current: number, Changed: RBXScriptSignal }, HealthComponent))

function HealthComponent.new(max: number): Health
	local self = setmetatable({ Max = max, Current = max }, HealthComponent)
	-- changed signal via BindableEvent stored on self
	return self :: any
end

function HealthComponent.Damage(self: Health, amount: number): number
	self.Current = math.max(0, self.Current - amount)
	return self.Current
end
```

## State machines

Every match, NPC, or ability with phases is a state machine. Hand-rolled FSM:

```luau
--!strict
type StateName = "Idle" | "Spawning" | "InMatch" | "Intermission" | "Ended"

local MatchFSM = {}
MatchFSM.__index = MatchFSM

function MatchFSM.new(): any
	local self = { _state = "Idle" :: StateName, _t = 0 }
	return setmetatable(self, MatchFSM)
end

function MatchFSM.Transition(self: any, next: StateName)
	local prev = self._state
	self._state = next
	self._t = os.clock()
	-- fire statechanged bindable
end
```

Rules: transitions only through one `Transition` function; each state has `Enter/Exit/Update`; timers measured with `os.clock()`; never block inside a state Update.

## Nevermore-style utilities worth copying

- `Trove` — a bin of connections/instances/callbacks disposed together (prevents leaks on round end).
- `Maid` — simpler Trove.
- `Signal` — typed custom signals (BindableEvent wrapper with generics).
- `TableUtil`, `Dictionary`, `Symbol` — small, dependency-free.

Implement your own `Trove` once (30 lines) and reuse it everywhere:

```luau
local Trove = {}
Trove.__index = Trove
function Trove.new() return setmetatable({ _items = {} }, Trove) end
function Trove.Add(self, item)
	table.insert(self._items, item)
	return item
end
function Trove.Destroy(self)
	for _, item in self._items do
		if typeof(item) == "RBXScriptConnection" then item:Disconnect()
		elseif typeof(item) == "Instance" then item:Destroy()
		elseif typeof(item) == "function" then item() end
	end
	table.clear(self._items)
end
```

## Knit adoption notes (when dependency-managed)

```luau
local Knit = require(ReplicatedStorage.Packages.Knit)
local CombatService = Knit.CreateService { Name = "CombatService", Client = { DamageDealt = Knit.CreateSignal() } }
Knit.Start():andThen(function() end):catch(warn)
```

`Knit.CreateController` on the client; `Knit.CreateSignal` for typed remotes; `service.Client` table auto-generates namespaced remotes. If you adopt real Knit, keep this repo's file layout identical — only the require paths change.

## Folder conventions in this repository's templates

```
src/
├── ReplicatedStorage/
│   ├── Config.luau           -- shared balance/config, frozen
│   ├── Shared/               -- pure modules, no side effects
│   └── Remotes.luau          -- waitFor helper for remote folder
├── ServerScriptService/
│   ├── Main.server.luau      -- bootstrapper
│   └── Services/*.luau
└── StarterPlayerScripts/
    ├── Main.client.luau
    └── Controllers/*.luau
```

## Review checklist

- [ ] No module does work at require time beyond defining tables
- [ ] Init does no yielding; Start does the wiring
- [ ] Cross-service calls go through injected deps, never via `require` spaghetti
- [ ] Troves dispose round-scoped connections
- [ ] States enumerated as literal unions, not magic strings scattered across files
