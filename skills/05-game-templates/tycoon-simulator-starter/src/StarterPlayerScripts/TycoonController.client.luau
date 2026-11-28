--!strict
-- TycoonController.client.luau — cash HUD binding + purchase intent.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local TycoonShared = require(ReplicatedStorage:WaitForChild("TycoonShared"))

local localPlayer = Players.LocalPlayer
local remotesFolder = ReplicatedStorage:WaitForChild("Remotes")
local purchaseRemote = remotesFolder:WaitForChild(TycoonShared.REMOTES.PurchaseUpgrade) :: RemoteEvent
local cashRemote = remotesFolder:WaitForChild(TycoonShared.REMOTES.CashChanged) :: RemoteEvent

local cashLabel: TextLabel? = nil

local function findCashLabel(): TextLabel?
	if cashLabel then return cashLabel end
	local playerGui = localPlayer:WaitForChild("PlayerGui")
	local hud = playerGui:FindFirstChild("TycoonHUD")
	if not hud then return nil end
	local label = hud:FindFirstChild("CashLabel", true)
	if label and label:IsA("TextLabel") then
		cashLabel = label
		return label
	end
	return nil
end

cashRemote.OnClientEvent:Connect(function(balance: unknown, stats: unknown)
	if typeof(balance) ~= "number" then return end
	local label = findCashLabel()
	if label then
		label.Text = string.format("$%d", math.floor(balance :: number))
	end
end)

-- Wire any button named "Upgrade_<Id>" in the HUD to send a purchase intent.
-- Server validates cost and applies the effect; the client never touches state.
local function bindUpgradeButtons()
	local playerGui = localPlayer:WaitForChild("PlayerGui")
	local hud = playerGui:FindFirstChild("TycoonHUD")
	if not hud then return end
	for _, desc in hud:GetDescendants() do
		if desc:IsA("TextButton") and desc.Name:match("^Upgrade_") then
			local upgradeId = desc.Name:gsub("^Upgrade_", "")
			desc.MouseButton1Click:Connect(function()
				purchaseRemote:FireServer(upgradeId)
			end)
		end
	end
end

-- Defer binding until the HUD appears (screen GUIs load before/after scripts nondeterministically).
local playerGui = localPlayer:WaitForChild("PlayerGui")
playerGui.ChildAdded:Connect(function(child)
	if child.Name == "TycoonHUD" then
		bindUpgradeButtons()
	end
end)
bindUpgradeButtons()

-- Keyboard shortcuts for debugging: Numpad1..3 purchase the first three upgrades.
local DEBUG_SHORTCUTS = {
	[Enum.KeyCode.KeypadOne] = "DropValue_x2",
	[Enum.KeyCode.KeypadTwo] = "Speed_x2",
	[Enum.KeyCode.KeypadThree] = "Collector_x2",
}
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	local upgradeId = DEBUG_SHORTCUTS[input.KeyCode]
	if upgradeId then
		purchaseRemote:FireServer(upgradeId)
	end
end)
