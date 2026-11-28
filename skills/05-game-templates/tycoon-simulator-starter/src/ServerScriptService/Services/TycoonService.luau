--!strict
-- TycoonService.luau — dropper loop, collector absorption, upgrade purchases.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local ServerScriptService = game:GetService("ServerScriptService")
local Debris = game:GetService("Debris")

local Config = require(ReplicatedStorage:WaitForChild("Config"))
local TycoonShared = require(ReplicatedStorage:WaitForChild("TycoonShared"))
local NetBoot = require(ServerScriptService:WaitForChild("Services"):WaitForChild("NetBoot"))

local TycoonService = {}
TycoonService.Name = "TycoonService"

local economy: any = nil        -- injected in KnitInit
local dropTemplate: BasePart
local liveDrops: { [number]: number } = {} -- owner UserId -> live drop count

local function ensureDropTemplate(): BasePart
	if dropTemplate then return dropTemplate end
	local t = Instance.new("Part")
	t.Name = "TycoonDrop"
	t.Size = Vector3.new(1, 1, 1)
	t.Shape = Enum.PartType.Ball
	t.Color = Color3.fromRGB(255, 210, 60)
	t.Material = Enum.Material.Metal
	t.CanCollide = false
	t.Massless = true
	dropTemplate = t
	return t
end

local function ownerOf(instance: Instance): number?
	local owner = instance:GetAttribute("Owner")
	return typeof(owner) == "number" and owner :: number or nil
end

function TycoonService:KnitInit(deps: { [string]: any })
	economy = deps.EconomyService
	ensureDropTemplate()
end

function TycoonService:KnitStart(_deps: { [string]: any })
	-- Absorb drops on touch
	CollectionService:GetInstanceAddedSignal(TycoonShared.TAGS.Collector):Connect(self._hookCollector)
	for _, c in CollectionService:GetTagged(TycoonShared.TAGS.Collector) do
		self._hookCollector(c)
	end

	-- Dropper threads
	Players.PlayerAdded:Connect(function(player)
		liveDrops[player.UserId] = 0
		task.spawn(function()
			self:_dropperLoop(player)
		end)
	end)
	Players.PlayerRemoving:Connect(function(player)
		liveDrops[player.UserId] = nil
	end)

	-- Upgrade purchases
	NetBoot.PurchaseUpgrade.OnServerEvent:Connect(function(player: Player, upgradeId: unknown)
		self:_onPurchase(player, upgradeId)
	end)
end

function TycoonService._hookCollector(part: Instance)
	if not part:IsA("BasePart") then return end
	part.Touched:Connect(function(hit: BasePart)
		if not CollectionService:HasTag(hit, TycoonShared.TAGS.Drop) then return end
		local ownerId = ownerOf(hit)
		if not ownerId then
			hit:Destroy()
			return
		end
		local value = hit:GetAttribute("Value")
		local player = Players:GetPlayerByUserId(ownerId)
		if player and typeof(value) == "number" then
			local s = economy and economy:Stats(player)
			local mult = (s and s.collectorMultiplier) or 1
			economy:Grant(player, (value :: number) * mult, "collector")
		end
		hit:Destroy() -- AncestryChanged handler decrements liveDrops
	end)
end

function TycoonService:_dropperLoop(player: Player)
	while player.Parent == Players do
		local droppers = CollectionService:GetTagged(TycoonShared.TAGS.Dropper)
		for _, dropper in droppers do
			if dropper:IsA("Model") then
				local owner = ownerOf(dropper)
				if owner == player.UserId then
					local tier = dropper:GetAttribute("Tier")
					if typeof(tier) == "number" then
						self:_tickDropper(player, dropper, math.floor(tier :: number))
					end
				end
			end
		end
		task.wait(0.5) -- coarse poll; refine with heartbeat timers for production
	end
end

function TycoonService:_tickDropper(player: Player, dropper: Model, tier: number)
	local cfg = (Config.DROPPER_TIERS :: any)[tier]
	if not cfg then return end
	local live = liveDrops[player.UserId] or 0
	if live >= Config.MAX_LIVE_DROPS_PER_PLOT then return end

	local s = economy and economy:Stats(player)
	local interval = cfg.IntervalSeconds * ((s and s.intervalMultiplier) or 1)
	local value = cfg.DropValue * ((s and s.dropValueMultiplier) or 1)

	-- Per-dropper cooldown stored on the instance
	local now = os.clock()
	local nextAt = dropper:GetAttribute("NextDropAt")
	if typeof(nextAt) == "number" and now < (nextAt :: number) then
		return
	end
	dropper:SetAttribute("NextDropAt", now + interval)

	local spawnPoint = dropper:FindFirstChild("SpawnPoint", true)
	local origin: Vector3
	if spawnPoint and spawnPoint:IsA("BasePart") then
		origin = spawnPoint.Position + Vector3.new(0, 2, 0)
	elseif dropper.PrimaryPart then
		origin = dropper.PrimaryPart.Position + Vector3.new(0, 4, 0)
	else
		origin = dropper:GetPivot().Position + Vector3.new(0, 4, 0)
	end

	local drop = ensureDropTemplate():Clone()
	drop.Position = origin
	drop:SetAttribute("Value", value)
	drop:SetAttribute("Owner", player.UserId)
	drop.Parent = workspace
	CollectionService:AddTag(drop, TycoonShared.TAGS.Drop)
	liveDrops[player.UserId] = live + 1
	local ownerId = player.UserId
	drop.AncestryChanged:Connect(function(_, parent)
		if parent == nil then
			liveDrops[ownerId] = math.max(0, (liveDrops[ownerId] or 1) - 1)
		end
	end)
	Debris:AddItem(drop, Config.DROP_LIFETIME_SECONDS)
end

function TycoonService:_onPurchase(player: Player, upgradeId: unknown)
	if typeof(upgradeId) ~= "string" then return end
	local upgrade = (Config.UPGRADES :: any)[upgradeId :: string]
	if not upgrade then return end
	if not economy then return end

	if economy:Spend(player, upgrade.Cost, "upgrade:" .. tostring(upgradeId)) then
		local effect = upgrade.Effect
		if effect.DropValueMultiplier then
			economy:Multiply(player, "dropValueMultiplier", effect.DropValueMultiplier)
		end
		if effect.IntervalMultiplier then
			economy:Multiply(player, "intervalMultiplier", effect.IntervalMultiplier)
		end
		if effect.CollectorMultiplier then
			economy:Multiply(player, "collectorMultiplier", effect.CollectorMultiplier)
		end
	end
end

return TycoonService
