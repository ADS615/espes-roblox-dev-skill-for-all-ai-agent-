--!strict
-- NetBoot.luau — single source of truth for RemoteEvent instances.
-- Server-only module (lives in ServerScriptService). Requiring it creates the remotes.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CombatShared = require(ReplicatedStorage:WaitForChild("CombatShared"))

local NetBoot = {}

local function folder(parent: Instance, name: string): Folder
	local existing = parent:FindFirstChild(name)
	if existing then
		return existing :: Folder
	end
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

local function event(parent: Folder, name: string): RemoteEvent
	local existing = parent:FindFirstChild(name)
	if existing then
		return existing :: RemoteEvent
	end
	local e = Instance.new("RemoteEvent")
	e.Name = name
	e.Parent = parent
	return e
end

local remotes = folder(ReplicatedStorage, "Remotes")
NetBoot.Attack = event(remotes, CombatShared.REMOTES.Attack)
NetBoot.DamageDealt = event(remotes, CombatShared.REMOTES.DamageDealt)
NetBoot.HealthChanged = event(remotes, CombatShared.REMOTES.HealthChanged)

function NetBoot.getClient()
	-- Client-side accessor (StarterPlayerScripts requires the generated folder, not this).
	local folderRef = ReplicatedStorage:WaitForChild("Remotes")
	return {
		Attack = folderRef:WaitForChild(CombatShared.REMOTES.Attack) :: RemoteEvent,
		DamageDealt = folderRef:WaitForChild(CombatShared.REMOTES.DamageDealt) :: RemoteEvent,
		HealthChanged = folderRef:WaitForChild(CombatShared.REMOTES.HealthChanged) :: RemoteEvent,
	}
end

return NetBoot
