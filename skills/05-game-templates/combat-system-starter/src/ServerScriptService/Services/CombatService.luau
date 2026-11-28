--!strict
-- CombatService.luau — server authority for melee damage.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local ServerScriptService = game:GetService("ServerScriptService")

local Config = require(ReplicatedStorage:WaitForChild("Config"))
local CombatShared = require(ReplicatedStorage:WaitForChild("CombatShared"))
local NetBoot = require(ServerScriptService:WaitForChild("Services"):WaitForChild("NetBoot"))

local CombatService = {}
CombatService.Name = "CombatService"

-- Token bucket rate limiter (4 attacks/sec sustained per tuned config, bursty).
local buckets: { [Player]: { tokens: number, last: number } } = {}
local RATE = Config.RATE_LIMIT.AttackTokensPerSecond
local BURST = Config.RATE_LIMIT.AttackBurst

local function rateAllow(player: Player): boolean
	local now = os.clock()
	local b = buckets[player]
	if not b then
		b = { tokens = BURST, last = now }
		buckets[player] = b
	end
	b.tokens = math.min(BURST, b.tokens + (now - b.last) * RATE)
	b.last = now
	if b.tokens < 1 then
		return false
	end
	b.tokens -= 1
	return true
end

local function distance(a: Vector3, b: Vector3): number
	return (a - b).Magnitude
end

local function characterRoot(player: Player): BasePart?
	local char = player.Character
	if not char then return nil end
	return char:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function targetRoot(instance: Instance): BasePart?
	if instance:IsA("BasePart") then return instance end
	local model = instance:FindFirstAncestorWhichIsA("Model")
	if model then
		local root = model:FindFirstChild("HumanoidRootPart")
		if root and root:IsA("BasePart") then
			return root
		end
	end
	return nil
end

local function getOrInitHealth(model: Model): number
	local hp = model:GetAttribute("Health")
	if typeof(hp) ~= "number" then
		model:SetAttribute("Health", Config.DEFAULT_HEALTH)
		return Config.DEFAULT_HEALTH
	end
	return hp :: number
end

local function setHealth(model: Model, value: number)
	model:SetAttribute("Health", math.max(0, value))
end

function CombatService:KnitInit(_deps: { [string]: any })
	self._lastAttack: { [Player]: number } = {}
end

function CombatService:KnitStart(_deps: { [string]: any })
	Players.PlayerRemoving:Connect(function(player)
		buckets[player] = nil
		self._lastAttack[player] = nil
	end)

	-- Tag spawned player characters as Combatants.
	Players.PlayerAdded:Connect(function(player)
		player.CharacterAdded:Connect(function(char)
			CollectionService:AddTag(char, CombatShared.TAGS.Combatant)
			getOrInitHealth(char)
		end)
	end)

	NetBoot.Attack.OnServerEvent:Connect(function(player: Player, weaponId: unknown, targetId: unknown, comboIndex: unknown)
		self:_onAttack(player, weaponId, targetId, comboIndex)
	end)
end

function CombatService:_onAttack(player: Player, weaponId: unknown, targetId: unknown, comboIndex: unknown)
	-- 1. Rate limit (cheap first)
	if not rateAllow(player) then
		return
	end
	-- 2. Type validation
	if typeof(weaponId) ~= "string" or typeof(targetId) ~= "number" then
		return
	end
	if typeof(comboIndex) ~= "number" then
		comboIndex = 1
	end
	local combo = math.clamp(math.floor(comboIndex :: number), 1, 3)

	-- 3. Weapon must be known
	local weapon = (Config.WEAPONS :: any)[weaponId :: string]
	if not weapon then
		return
	end

	-- 4. Cooldown (server-authoritative; client cooldown is cosmetic)
	local now = os.clock()
	local last = self._lastAttack[player] or 0
	if now - last < (weapon.Cooldown * 0.5) then
		return -- forgive 50% jitter, never negative
	end

	-- 5. Locate attacker and target
	local attackerRoot = characterRoot(player)
	if not attackerRoot then return end

	local targetModel: Model? = nil
	for _, enemy in CollectionService:GetTagged(CombatShared.TAGS.Enemy) do
		if enemy:IsA("Model") then
			local id = enemy:GetAttribute("CombatId")
			if id == targetId :: number then
				targetModel = enemy
				break
			end
		end
	end
	if not targetModel then
		-- Also allow targeting player characters by their UserId as targetId.
		for _, other in Players:GetPlayers() do
			if other.UserId == targetId :: number and other.Character then
				targetModel = other.Character
				break
			end
		end
	end
	if not targetModel then return end

	local targetPart = targetRoot(targetModel)
	if not targetPart then return end

	-- 6. Range check from server positions — never from client-reported ones.
	if distance(attackerRoot.Position, targetPart.Position) > weapon.Range + 4 then
		return
	end

	-- 7. Resolve damage with combo multiplier
	local mult = 1
	local combos = (Config.COMBOS :: any)[weaponId :: string]
	if combos and combos[combo] then
		mult = combos[combo].DamageMult
	end
	local damage = math.floor(weapon.Damage * mult + 0.5)

	self._lastAttack[player] = now

	local hp = getOrInitHealth(targetModel) - damage
	setHealth(targetModel, hp)

	-- 8. Broadcast for VFX (client never decides outcomes, only plays feedback)
	NetBoot.DamageDealt:FireAllClients(targetModel, damage, player)

	if hp <= 0 then
		self:_onKill(player, targetModel)
	end
end

function CombatService:_onKill(killer: Player, target: Model)
	print(string.format("[Combat] %s defeated %s", killer.Name, target.Name))
	local humanoid = target:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.Health = 0
	end
end

return CombatService
