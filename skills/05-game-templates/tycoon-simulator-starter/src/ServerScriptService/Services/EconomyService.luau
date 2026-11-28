--!strict
-- EconomyService.luau — the only path that moves cash. Audit-logged.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Config = require(ReplicatedStorage:WaitForChild("Config"))
local TycoonShared = require(ReplicatedStorage:WaitForChild("TycoonShared"))
local NetBoot = require(ServerScriptService:WaitForChild("Services"):WaitForChild("NetBoot"))

local EconomyService = {}
EconomyService.Name = "EconomyService"

local wallets: { [Player]: number } = {}
local stats: { [Player]: { dropValueMultiplier: number, intervalMultiplier: number, collectorMultiplier: number } } = {}

local function statsFor(player: Player)
	local s = stats[player]
	if not s then
		s = { dropValueMultiplier = 1, intervalMultiplier = 1, collectorMultiplier = 1 }
		stats[player] = s
	end
	return s
end

function EconomyService:KnitInit(_deps: { [string]: any }) end

function EconomyService:KnitStart(_deps: { [string]: any })
	Players.PlayerAdded:Connect(function(player)
		wallets[player] = Config.STARTER_CASH
		statsFor(player)
		self:_push(player)
	end)
	Players.PlayerRemoving:Connect(function(player)
		wallets[player] = nil
		stats[player] = nil
	end)
end

function EconomyService:Balance(player: Player): number
	return wallets[player] or 0
end

function EconomyService:Stats(player: Player)
	return statsFor(player)
end

-- Audited grant. `reason` must be a short machine-readable tag, e.g. "collector", "upgrade-refund".
function EconomyService:Grant(player: Player, amount: number, reason: string): number
	local safe = math.max(0, math.floor(amount))
	wallets[player] = (wallets[player] or 0) + safe
	print(string.format("[Economy] +%d → %s (%s)", safe, player.Name, reason))
	self:_push(player)
	return wallets[player]
end

function EconomyService:Spend(player: Player, amount: number, reason: string): boolean
	local safe = math.max(0, math.floor(amount))
	local bal = wallets[player] or 0
	if bal < safe then
		return false
	end
	wallets[player] = bal - safe
	print(string.format("[Economy] -%d → %s (%s)", safe, player.Name, reason))
	self:_push(player)
	return true
end

function EconomyService:Multiply(player: Player, key: "dropValueMultiplier" | "intervalMultiplier" | "collectorMultiplier", factor: number)
	local s = statsFor(player)
	s[key] = s[key] * factor
	self:_push(player)
end

function EconomyService:_push(player: Player)
	local s = statsFor(player)
	NetBoot.CashChanged:FireClient(player, wallets[player] or 0, {
		dropValueMultiplier = s.dropValueMultiplier,
		intervalMultiplier = s.intervalMultiplier,
		collectorMultiplier = s.collectorMultiplier,
	})
end

return EconomyService
