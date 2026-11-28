--!strict
-- NetBoot.luau — remote creation for the tycoon.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TycoonShared = require(ReplicatedStorage:WaitForChild("TycoonShared"))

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
NetBoot.PurchaseUpgrade = event(remotes, TycoonShared.REMOTES.PurchaseUpgrade)
NetBoot.CashChanged = event(remotes, TycoonShared.REMOTES.CashChanged)

return NetBoot
