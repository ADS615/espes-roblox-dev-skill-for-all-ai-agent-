--!strict
-- GENERATED from combat_hud.layout.json by tools/ui-designer/convert.py — do not hand-edit.
local ScreenGuiBuilder = {}

function ScreenGuiBuilder.build(): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = "CombatHUD"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	local n_root = Instance.new("Frame")
	n_root.Name = "HUDRoot"
	n_root.AnchorPoint = Vector2.new(0.5, 0.5)
	n_root.Position = UDim2.fromScale(0.500000, 0.500000)
	n_root.Size = UDim2.fromScale(1.000000, 1.000000)
	n_root.BackgroundTransparency = 1
	local n_hp_panel = Instance.new("Frame")
	n_hp_panel.Name = "HealthPanel"
	n_hp_panel.AnchorPoint = Vector2.new(0, 0)
	n_hp_panel.Position = UDim2.fromScale(0.022917, 0.851852)
	n_hp_panel.Size = UDim2.fromScale(0.250000, 0.081481)
	n_hp_panel.BackgroundColor3 = Color3.fromRGB(46, 53, 67)
	n_hp_panel.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.159091)
		c.Parent = n_hp_panel
	end
	do
		local s = Instance.new("UIStroke")
		s.Thickness = 3.0
		s.Color = Color3.fromRGB(74, 83, 100)
		s.Transparency = 0.0
		s.Parent = n_hp_panel
	end
	local n_hp_track = Instance.new("Frame")
	n_hp_track.Name = "Track"
	n_hp_track.AnchorPoint = Vector2.new(0, 0)
	n_hp_track.Position = UDim2.fromScale(0.150000, 0.250000)
	n_hp_track.Size = UDim2.fromScale(0.812500, 0.500000)
	n_hp_track.BackgroundColor3 = Color3.fromRGB(23, 27, 34)
	n_hp_track.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.227273)
		c.Parent = n_hp_track
	end
	local n_hp_fill = Instance.new("Frame")
	n_hp_fill.Name = "Fill"
	n_hp_fill.AnchorPoint = Vector2.new(0, 0)
	n_hp_fill.Position = UDim2.fromScale(0.007692, 0.068182)
	n_hp_fill.Size = UDim2.fromScale(0.707692, 0.863636)
	n_hp_fill.BackgroundColor3 = Color3.fromRGB(55, 214, 122)
	n_hp_fill.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.210526)
		c.Parent = n_hp_fill
	end
	local n_hp_text = Instance.new("TextLabel")
	n_hp_text.Name = "Label"
	n_hp_text.AnchorPoint = Vector2.new(0, 0)
	n_hp_text.Position = UDim2.fromScale(0.035897, 0.000000)
	n_hp_text.Size = UDim2.fromScale(0.769231, 1.000000)
	n_hp_text.BackgroundTransparency = 1
	n_hp_text.Text = "72 / 100"
	n_hp_text.Font = Enum.Font.GothamBold
	n_hp_text.TextColor3 = Color3.fromRGB(242, 242, 242)
	n_hp_text.TextScaled = true
	do
		local t = Instance.new("UITextSizeConstraint")
		t.MaxTextSize = 22
		t.Parent = n_hp_text
	end
	n_hp_text.TextXAlignment = Enum.TextXAlignment.Left
	n_hp_text.TextYAlignment = Enum.TextYAlignment.Center
	n_hp_text.RichText = false
	n_hp_fill.Parent = n_hp_track
	n_hp_text.Parent = n_hp_track
	n_hp_track.Parent = n_hp_panel
	local n_dock = Instance.new("Frame")
	n_dock.Name = "AbilityDock"
	n_dock.AnchorPoint = Vector2.new(0, 0)
	n_dock.Position = UDim2.fromScale(0.387500, 0.851852)
	n_dock.Size = UDim2.fromScale(0.225000, 0.088889)
	n_dock.BackgroundTransparency = 1
	local n_ab1 = Instance.new("TextButton")
	n_ab1.Name = "Ability1"
	n_ab1.AnchorPoint = Vector2.new(0, 0)
	n_ab1.Position = UDim2.fromScale(0.000000, 0.000000)
	n_ab1.Size = UDim2.fromScale(0.222222, 1.000000)
	n_ab1.BackgroundColor3 = Color3.fromRGB(61, 69, 87)
	n_ab1.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.145833)
		c.Parent = n_ab1
	end
	do
		local s = Instance.new("UIStroke")
		s.Thickness = 3.0
		s.Color = Color3.fromRGB(255, 210, 74)
		s.Transparency = 0.0
		s.Parent = n_ab1
	end
	do
		local s = Instance.new("UISizeConstraint")
		s.MinSize = Vector2.new(88, 88)
		s.MaxSize = Vector2.new(2147483647, 2147483647)
		s.Parent = n_ab1
	end
	local n_ab2 = Instance.new("TextButton")
	n_ab2.Name = "Ability2"
	n_ab2.AnchorPoint = Vector2.new(0, 0)
	n_ab2.Position = UDim2.fromScale(0.259259, 0.000000)
	n_ab2.Size = UDim2.fromScale(0.222222, 1.000000)
	n_ab2.BackgroundColor3 = Color3.fromRGB(61, 69, 87)
	n_ab2.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.145833)
		c.Parent = n_ab2
	end
	do
		local s = Instance.new("UIStroke")
		s.Thickness = 3.0
		s.Color = Color3.fromRGB(74, 83, 100)
		s.Transparency = 0.0
		s.Parent = n_ab2
	end
	do
		local s = Instance.new("UISizeConstraint")
		s.MinSize = Vector2.new(88, 88)
		s.MaxSize = Vector2.new(2147483647, 2147483647)
		s.Parent = n_ab2
	end
	local n_ab3 = Instance.new("TextButton")
	n_ab3.Name = "Ability3"
	n_ab3.AnchorPoint = Vector2.new(0, 0)
	n_ab3.Position = UDim2.fromScale(0.518519, 0.000000)
	n_ab3.Size = UDim2.fromScale(0.222222, 1.000000)
	n_ab3.BackgroundColor3 = Color3.fromRGB(61, 69, 87)
	n_ab3.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.145833)
		c.Parent = n_ab3
	end
	do
		local s = Instance.new("UIStroke")
		s.Thickness = 3.0
		s.Color = Color3.fromRGB(74, 83, 100)
		s.Transparency = 0.0
		s.Parent = n_ab3
	end
	do
		local s = Instance.new("UISizeConstraint")
		s.MinSize = Vector2.new(88, 88)
		s.MaxSize = Vector2.new(2147483647, 2147483647)
		s.Parent = n_ab3
	end
	local n_ab4 = Instance.new("TextButton")
	n_ab4.Name = "Ability4"
	n_ab4.AnchorPoint = Vector2.new(0, 0)
	n_ab4.Position = UDim2.fromScale(0.777778, 0.000000)
	n_ab4.Size = UDim2.fromScale(0.222222, 1.000000)
	n_ab4.BackgroundColor3 = Color3.fromRGB(61, 69, 87)
	n_ab4.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.145833)
		c.Parent = n_ab4
	end
	do
		local s = Instance.new("UIStroke")
		s.Thickness = 3.0
		s.Color = Color3.fromRGB(74, 83, 100)
		s.Transparency = 0.0
		s.Parent = n_ab4
	end
	do
		local s = Instance.new("UISizeConstraint")
		s.MinSize = Vector2.new(88, 88)
		s.MaxSize = Vector2.new(2147483647, 2147483647)
		s.Parent = n_ab4
	end
	n_ab1.Parent = n_dock
	n_ab2.Parent = n_dock
	n_ab3.Parent = n_dock
	n_ab4.Parent = n_dock
	local n_ammo = Instance.new("Frame")
	n_ammo.Name = "AmmoPanel"
	n_ammo.AnchorPoint = Vector2.new(0, 0)
	n_ammo.Position = UDim2.fromScale(0.862500, 0.851852)
	n_ammo.Size = UDim2.fromScale(0.114583, 0.081481)
	n_ammo.BackgroundColor3 = Color3.fromRGB(46, 53, 67)
	n_ammo.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.159091)
		c.Parent = n_ammo
	end
	do
		local s = Instance.new("UIStroke")
		s.Thickness = 3.0
		s.Color = Color3.fromRGB(74, 83, 100)
		s.Transparency = 0.0
		s.Parent = n_ammo
	end
	local n_ammo_count = Instance.new("TextLabel")
	n_ammo_count.Name = "Count"
	n_ammo_count.AnchorPoint = Vector2.new(0, 0)
	n_ammo_count.Position = UDim2.fromScale(0.400000, 0.090909)
	n_ammo_count.Size = UDim2.fromScale(0.527273, 0.636364)
	n_ammo_count.BackgroundTransparency = 1
	n_ammo_count.Text = "12"
	n_ammo_count.Font = Enum.Font.GothamBlack
	n_ammo_count.TextColor3 = Color3.fromRGB(242, 242, 242)
	n_ammo_count.TextScaled = true
	do
		local t = Instance.new("UITextSizeConstraint")
		t.MaxTextSize = 52
		t.Parent = n_ammo_count
	end
	n_ammo_count.TextXAlignment = Enum.TextXAlignment.Left
	n_ammo_count.TextYAlignment = Enum.TextYAlignment.Center
	n_ammo_count.RichText = false
	local n_ammo_max = Instance.new("TextLabel")
	n_ammo_max.Name = "Max"
	n_ammo_max.AnchorPoint = Vector2.new(0, 0)
	n_ammo_max.Position = UDim2.fromScale(0.072727, 0.340909)
	n_ammo_max.Size = UDim2.fromScale(0.290909, 0.318182)
	n_ammo_max.BackgroundTransparency = 1
	n_ammo_max.Text = "/ 24"
	n_ammo_max.Font = Enum.Font.GothamBold
	n_ammo_max.TextColor3 = Color3.fromRGB(169, 177, 192)
	n_ammo_max.TextScaled = true
	do
		local t = Instance.new("UITextSizeConstraint")
		t.MaxTextSize = 24
		t.Parent = n_ammo_max
	end
	n_ammo_max.TextXAlignment = Enum.TextXAlignment.Left
	n_ammo_max.TextYAlignment = Enum.TextYAlignment.Center
	n_ammo_max.RichText = false
	n_ammo_count.Parent = n_ammo
	n_ammo_max.Parent = n_ammo
	local n_enemy = Instance.new("Frame")
	n_enemy.Name = "EnemyPlate"
	n_enemy.AnchorPoint = Vector2.new(0, 0)
	n_enemy.Position = UDim2.fromScale(0.312500, 0.033333)
	n_enemy.Size = UDim2.fromScale(0.375000, 0.059259)
	n_enemy.BackgroundColor3 = Color3.fromRGB(46, 53, 67)
	n_enemy.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.187500)
		c.Parent = n_enemy
	end
	do
		local s = Instance.new("UIStroke")
		s.Thickness = 2.0
		s.Color = Color3.fromRGB(74, 83, 100)
		s.Transparency = 0.0
		s.Parent = n_enemy
	end
	local n_enemy_name = Instance.new("TextLabel")
	n_enemy_name.Name = "Name"
	n_enemy_name.AnchorPoint = Vector2.new(0, 0)
	n_enemy_name.Position = UDim2.fromScale(0.000000, 0.093750)
	n_enemy_name.Size = UDim2.fromScale(1.000000, 0.343750)
	n_enemy_name.BackgroundTransparency = 1
	n_enemy_name.Text = "RIDGE STALKER"
	n_enemy_name.Font = Enum.Font.GothamBlack
	n_enemy_name.TextColor3 = Color3.fromRGB(255, 90, 70)
	n_enemy_name.TextScaled = true
	do
		local t = Instance.new("UITextSizeConstraint")
		t.MaxTextSize = 18
		t.Parent = n_enemy_name
	end
	n_enemy_name.TextXAlignment = Enum.TextXAlignment.Left
	n_enemy_name.TextYAlignment = Enum.TextYAlignment.Center
	n_enemy_name.RichText = false
	local n_enemy_hp = Instance.new("Frame")
	n_enemy_hp.Name = "EnemyHP"
	n_enemy_hp.AnchorPoint = Vector2.new(0, 0)
	n_enemy_hp.Position = UDim2.fromScale(0.025000, 0.562500)
	n_enemy_hp.Size = UDim2.fromScale(0.950000, 0.250000)
	n_enemy_hp.BackgroundColor3 = Color3.fromRGB(23, 27, 34)
	n_enemy_hp.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.500000)
		c.Parent = n_enemy_hp
	end
	local n_enemy_hp_fill = Instance.new("Frame")
	n_enemy_hp_fill.Name = "Fill"
	n_enemy_hp_fill.AnchorPoint = Vector2.new(0, 0)
	n_enemy_hp_fill.Position = UDim2.fromScale(0.002924, 0.125000)
	n_enemy_hp_fill.Size = UDim2.fromScale(0.447368, 0.750000)
	n_enemy_hp_fill.BackgroundColor3 = Color3.fromRGB(255, 90, 70)
	n_enemy_hp_fill.BackgroundTransparency = 0.0
	do
		local c = Instance.new("UICorner")
		c.CornerRadius = UDim.fromScale(0.500000)
		c.Parent = n_enemy_hp_fill
	end
	n_enemy_hp_fill.Parent = n_enemy_hp
	n_enemy_name.Parent = n_enemy
	n_enemy_hp.Parent = n_enemy
	n_hp_panel.Parent = n_root
	n_dock.Parent = n_root
	n_ammo.Parent = n_root
	n_enemy.Parent = n_root
	n_root.Parent = gui
	return gui
end

return ScreenGuiBuilder
