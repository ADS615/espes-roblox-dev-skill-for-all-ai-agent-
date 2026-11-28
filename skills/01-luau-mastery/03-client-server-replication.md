# 03 — Client–Server Replication and Secure Remotes

Goal: build networking that an exploiter cannot weaponize and a designer can reason about.

## Mental model

The server owns truth. The client owns presentation and intention. Every Remote is a small API endpoint: authenticate by player (the `player` argument Roblox hands you), authorize by rule, validate by type and range, then act.

Rate limit every endpoint. Replicate state, not events, where possible.

## Canonical remote bootstrap (server)

```luau
--!strict
-- ServerScriptService/NetBoot.luau
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local function folder(parent: Instance, name: string): Folder
	local f = parent:FindFirstChild(name)
	if not f then
		f = Instance.new("Folder")
		f.Name = name
		f.Parent = parent
	end
	return f :: Folder
end

local remotes = folder(ReplicatedStorage, "Remotes")

local function event(name: string): RemoteEvent
	local existing = remotes:FindFirstChild(name)
	if existing then return existing :: RemoteEvent end
	local e = Instance.new("RemoteEvent")
	e.Name = name
	e.Parent = remotes
	return e
end

local function func(name: string): RemoteFunction
	local existing = remotes:FindFirstChild(name)
	if existing then return existing :: RemoteFunction end
	local f = Instance.new("RemoteFunction")
	f.Name = name
	f.Parent = remotes
	return f
end

return {
	Attack = event("Attack"),          -- client → server intent
	DamageDealt = event("DamageDealt"),-- server → client VFX cue
	GetInventory = func("GetInventory"),
}
```

Callers `require` this module on both sides. Single source of truth for remote names.

## Rate limiting (token bucket, server-side)

```luau
--!strict
-- ReplicatedStorage/Shared/RateLimiter.luau
local RateLimiter = {}
RateLimiter.__index = RateLimiter

type Bucket = { tokens: number, lastRefill: number }
type Limiter = typeof(setmetatable({} :: {
	rate: number,      -- tokens per second
	burst: number,     -- bucket capacity
	buckets: { [Player]: Bucket },
}, RateLimiter))

function RateLimiter.new(ratePerSecond: number, burst: number): Limiter
	return setmetatable({
		rate = ratePerSecond,
		burst = burst,
		buckets = {},
	}, RateLimiter) :: any
end

function RateLimiter.Allow(self: Limiter, player: Player): boolean
	local now = os.clock()
	local b = self.buckets[player]
	if not b then
		b = { tokens = self.burst, lastRefill = now }
		self.buckets[player] = b
	end
	local elapsed = now - b.lastRefill
	b.tokens = math.min(self.burst, b.tokens + elapsed * self.rate)
	b.lastRefill = now
	if b.tokens >= 1 then
		b.tokens -= 1
		return true
	end
	return false
end

function RateLimiter.Clear(self: Limiter, player: Player)
	self.buckets[player] = nil
end

game:GetService("Players").PlayerRemoving:Connect(function(player)
	-- each limiter should clear; simplest is per-limiter cleanup below
end)

return RateLimiter
```

Wire cleanup: on `PlayerRemoving`, call `limiter:Clear(player)` for every limiter you allocated.

## The secure endpoint pattern

```luau
--!strict
local NetBoot = require(game.ServerScriptService.NetBoot)
local RateLimiter = require(game.ReplicatedStorage.Shared.RateLimiter)

local attackLimiter = RateLimiter.new(4, 8)   -- 4 attacks/sec, burst 8

NetBoot.Attack.OnServerEvent:Connect(function(player: Player, weaponName: unknown, targetId: unknown)
	-- 1. Rate limit
	if not attackLimiter:Allow(player) then return end
	-- 2. Type-check every argument
	if typeof(weaponName) ~= "string" or typeof(targetId) ~= "number" then return end
	if #weaponName > 64 then return end
	-- 3. Range / sanity check
	if targetId < 1 or targetId > 1e6 then return end
	-- 4. Authority: server decides the outcome from its own state
	CombatService:ResolveAttack(player, weaponName :: string, targetId :: number)
end)
```

What you never do:
- `OnServerEvent:Connect(function(player, damage) health -= damage end)` — client-authored damage.
- Trusting client CFrame teleports without delta validation.
- Using `RemoteEvent` as a datastore (chat spam your own pipeline).

## RemoteFunction rules

- Server → client RemoteFunctions are forbidden (client can yield forever, hanging your server thread).
- Client → server RemoteFunctions: wrap the handler body in `pcall`, return a typed result `{ Ok: boolean, Data: ... }`, never raw Instance trees you haven't validated.
- Prefer RemoteEvents + explicit reply events (request/response pairs) for anything slow.

## State replication without trusting the client

1. **Server-owned values replicate automatically** if they live on replicated Instances: e.g., `IntValue` under a model, `Attribute` on a part. Prefer **Attributes** — typed, lightweight, replicate out of the box.

```luau
part:SetAttribute("Health", 100)
part:GetAttributeChangedSignal("Health"):Connect(function()
	local hp = part:GetAttribute("Health") :: number
end)
```

2. **For large structured state**, push via RemoteEvent with a schema version field:

```luau
envelope = { v = 1, kind = "InventorySync", payload = snapshot }
```

3. **Interpolation**: server sends discrete transforms at low frequency; clients lerp/slide (CFrame:Lerp) at 60 Hz. Use `Pose`/`ReplicatedCFrame` style helpers; never match 100% frame-exact positions.
4. **Interest management**: for 50+ entities, tag-replicate only relevant entities per player. `SetNetworkOwner` on physics parts the client simulates; server owns the rest.

## Anti-exploit checklist

- [ ] Arguments type-checked with `typeof`, strings length-capped
- [ ] Numeric ranges clamped server-side
- [ ] Rate limit per player per endpoint
- [ ] Cooldowns enforced on the server (client cooldowns are cosmetic)
- [ ] Hit validation: server raycast or distance check, not client-reported hits
- [ ] Economy: all grants flow through one `EconomyService:Grant(player, currency, amount, reason)` with an audit log
- [ ] `filterStringAsync` on any user text that will be shown to others

## Debugging replication

- Studio → Test tab → "Start Server / Start Client" for two-machine simulation.
- Watch `ReplicatedStorage.Remotes` traffic with the built-in Developer Console (F9) → Server tab.
- Add server-side assert logging with player name and argument summary; ship it behind a `Config.Debug` flag.
