--!strict
-- CombatController.client.luau — input capture and cosmetic feedback only.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ContextActionService = game:GetService("ContextActionService")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage:WaitForChild("Config"))
local CombatShared = require(ReplicatedStorage:WaitForChild("CombatShared"))

local localPlayer = Players.LocalPlayer
local playerGui = localPlayer:WaitForChild("PlayerGui")
local remotesFolder = ReplicatedStorage:WaitForChild("Remotes")
local attackRemote = remotesFolder:WaitForChild(CombatShared.REMOTES.Attack) :: RemoteEvent
local damageRemote = remotesFolder:WaitForChild(CombatShared.REMOTES.DamageDealt) :: RemoteEvent

local spinLocalCooldown: (number) -> ()
local spawnDamageNumber: (Instance, number) -> ()

local COMBO_RESET_SECONDS = 1.25
local comboIndex = 1
local lastSwing = 0
local selectedWeapon: string = "Sword"

local function findTargetId(): number?
	-- Nearest enemy in front of the camera within weapon range + slack.
	local character = localPlayer.Character
	if not character then return nil end
	local root = character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then return nil end

	local bestId: number? = nil
	local bestDist = math.huge
	for _, inst in workspace:GetDescendants() do
		if inst:IsA("Model") then
			local id = inst:GetAttribute("CombatId")
			if typeof(id) == "number" then
				local enemyRoot = inst:FindFirstChild("HumanoidRootPart")
				if enemyRoot and enemyRoot:IsA("BasePart") then
					local d = (enemyRoot.Position - root.Position).Magnitude
					if d < bestDist then
						bestDist = d
						bestId = id :: number
					end
				end
			end
		end
	end
	return bestId
end

local function onAttack(_actionName: string, state: Enum.UserInputState): Enum.ContextActionResult
	if state ~= Enum.UserInputState.Begin then
		return Enum.ContextActionResult.Pass
	end

	local now = os.clock()
	if now - lastSwing > COMBO_RESET_SECONDS then
		comboIndex = 1
	end
	lastSwing = now

	local weapon = (Config.WEAPONS :: any)[selectedWeapon]
	if not weapon then
		comboIndex = 1
		return Enum.ContextActionResult.Pass
	end

	local targetId = findTargetId()
	if targetId then
		attackRemote:FireServer(selectedWeapon, targetId, comboIndex)
	end

	-- Cosmetic cooldown UI hook: tint the action button briefly.
	spinLocalCooldown(weapon.Cooldown)

	comboIndex = (comboIndex % 3) + 1
	return Enum.ContextActionResult.Sink
end

function spinLocalCooldown(seconds: number)
	-- Hook for HUD: flash the combat button. Implemented defensively.
	local hud = playerGui:FindFirstChild("CombatHUD")
	if not hud then return end
	local button = hud:FindFirstChild("AttackButton", true)
	if button and button:IsA("GuiObject") then
		local tween = TweenService:Create(button, TweenInfo.new(seconds, Enum.EasingStyle.Linear), {
			BackgroundTransparency = 0.75,
		})
		tween:Play()
	end
end

damageRemote.OnClientEvent:Connect(function(targetModel: Instance, damage: unknown, attacker: Player)
	-- Pure feedback: spawn a floating damage number. Server already applied damage.
	if typeof(damage) ~= "number" then return end
	spawnDamageNumber(targetModel, damage :: number)
end)

spawnDamageNumber = function(targetModel: Instance, damage: number)
	local anchorPart = targetModel:FindFirstChild("HumanoidRootPart")
	if not anchorPart or not anchorPart:IsA("BasePart") then return end
	local billboard = Instance.new("BillboardGui")
	billboard.Name = "DamageNumber"
	billboard.Size = UDim2.fromScale(2.2, 0.9)
	billboard.StudsOffset = Vector3.new(0, 2.5, 0)
	billboard.Adornee = anchorPart
	billboard.AlwaysOnTop = true
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Text = string.format("-%d", damage)
	label.TextColor3 = Color3.fromRGB(255, 90, 70)
	label.TextStrokeTransparency = 0.4
	label.TextScaled = true
	label.Font = Enum.Font.GothamBold
	label.Parent = billboard
	billboard.Parent = localPlayer.PlayerGui
	task.delay(0.8, function()
		billboard:Destroy()
	end)
end

ContextActionService:BindAction("Combat_Attack", onAttack, true, Enum.KeyCode.E, Enum.UserInputType.MouseButton1)
