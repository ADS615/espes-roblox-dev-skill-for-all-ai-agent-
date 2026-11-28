--!strict
--[[
	ImporterPlugin.server.luau — Roblox Studio Importer Bridge

	How it works
	------------
	1. The external bridge (tools/importer-bridge/asset_converter.py serve) keeps a
	   pending queue on a loopback HTTP socket. Studio plugins cannot read arbitrary
	   files, so all transport happens over HTTP to 127.0.0.1.
	2. This plugin polls GET /queue every POLL_INTERVAL seconds.
	3. For each pending manifest:
	     - mesh artifacts are created in-place with AssetService:CreateMeshPartAsync
	       (Studio ≥ 2024 API) using the bridge's loopback URL as the content source.
	     - manifest metadata (scale, collision intent, bone groups) is copied onto the
	       imported Model as Attributes.
	     - collision fidelity is set from the manifest.
	     - animations/textures cannot be auto-published by a plugin; they are staged
	       under ReplicatedStorage.Imported.Staged with full instructions as Attributes.
	4. POST /ack marks the item imported; POST /result records the outcome.

	Requirements
	------------
	- Game Settings → Security → "Allow HTTP Requests" enabled on the place (or use a
	  team-create session you control). The plugin only talks to 127.0.0.1.
	- Bridge server running (python3 tools/importer-bridge/asset_converter.py serve).

	Nothing in this plugin phones home. It never leaves localhost.
--]]

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local AssetService = game:GetService("AssetService")
local Selection = game:GetService("Selection")

local BRIDGE_URL = "http://127.0.0.1:45771"
local POLL_INTERVAL_SECONDS = 2
local IMPORT_FOLDER_NAME = "Imported"

-- ---------------------------------------------------------------- UI widget
local toolbar = plugin:CreateToolbar("Importer Bridge")
local button = toolbar:CreateButton("Import Queue", "Show Importer Bridge queue", "rbxassetid://6031068423")
button.ClickableWhenViewportHidden = true

local widgetInfo = DockWidgetPluginGuiInfo.new(
	Enum.InitialDockState.RightSidebar,
	false,   -- initially minimized
	false,
	300,     -- default width
	240,     -- default height
	260,     -- min width
	160      -- min height
)
local widget = plugin:CreateDockWidgetPluginGui("ImporterBridgeWidget", widgetInfo)
widget.Title = "Importer Bridge"
widget.Name = "ImporterBridgeWidget"

local statusLabel = Instance.new("TextLabel")
statusLabel.Size = UDim2.fromScale(1, 0)
statusLabel.Position = UDim2.fromScale(0, 0)
statusLabel.AutomaticSize = Enum.AutomaticSize.Y
statusLabel.BackgroundColor3 = Color3.fromRGB(32, 36, 42)
statusLabel.TextColor3 = Color3.fromRGB(235, 235, 235)
statusLabel.Font = Enum.Font.Gotham
statusLabel.TextSize = 14
statusLabel.TextXAlignment = Enum.TextXAlignment.Left
statusLabel.TextWrapped = true
statusLabel.Text = "Bridge: polling 127.0.0.1:45771…"
statusLabel.Parent = widget

local scroll = Instance.new("ScrollingFrame")
scroll.Name = "Items"
scroll.Position = UDim2.fromScale(0, 0)
scroll.AnchorPoint = Vector2.new(0, 0)
scroll.Size = UDim2.fromScale(1, 1)
scroll.BackgroundTransparency = 1
scroll.BorderSizePixel = 0
scroll.CanvasSize = UDim2.new(0, 0, 0, 800)
scroll.ScrollBarThickness = 6
scroll.Parent = widget

local list = Instance.new("UIListLayout")
list.Padding = UDim.fromOffset(4)
list.SortOrder = Enum.SortOrder.LayoutOrder
list.Parent = scroll

local padding = Instance.new("UIPadding")
padding.PaddingTop = UDim.fromOffset(4)
padding.PaddingLeft = UDim.fromOffset(4)
padding.PaddingRight = UDim.fromOffset(4)
padding.Parent = scroll

local logLines: { TextLabel } = {}
local MAX_LOG_LINES = 40

local function pushLine(text: string, color: Color3?)
	local line = Instance.new("TextLabel")
	line.Size = UDim2.new(1, -8, 0, 20)
	line.AutomaticSize = Enum.AutomaticSize.Y
	line.BackgroundTransparency = 1
	line.TextColor3 = color or Color3.fromRGB(210, 210, 210)
	line.Font = Enum.Font.Gotham
	line.TextSize = 12
	line.TextWrapped = true
	line.TextXAlignment = Enum.TextXAlignment.Left
	line.Text = text
	line.LayoutOrder = -os.clock() -- newest first
	line.Parent = scroll
	table.insert(logLines, line)
	while #logLines > MAX_LOG_LINES do
		local old = table.remove(logLines, 1)
		if old then
			old:Destroy()
		end
	end
end

button.Click:Connect(function()
	widget.Enabled = not widget.Enabled
end)

-- ---------------------------------------------------------------- helpers

local function importedRoot(): Folder
	local folder = ReplicatedStorage:FindFirstChild(IMPORT_FOLDER_NAME)
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = IMPORT_FOLDER_NAME
		folder.Parent = ReplicatedStorage
	end
	return folder :: Folder
end

local function stagedRoot(kind: string): Folder
	local root = importedRoot()
	local staged = root:FindFirstChild("Staged")
	if not staged then
		staged = Instance.new("Folder")
		staged.Name = "Staged"
		staged.Parent = root
	end
	local kindFolder = staged:FindFirstChild(kind)
	if not kindFolder then
		kindFolder = Instance.new("Folder")
		kindFolder.Name = kind
		kindFolder.Parent = staged
	end
	return kindFolder :: Folder
end

local function httpJson(method: string, path: string, body: any?): (boolean, any)
	local ok, response = pcall(function()
		if method == "GET" then
			return HttpService:RequestAsync({ Url = BRIDGE_URL .. path, Method = "GET" })
		end
		local encoded = HttpService:JSONEncode(body or {})
		return HttpService:RequestAsync({
			Url = BRIDGE_URL .. path,
			Method = method,
			Headers = { ["Content-Type"] = "application/json" },
			Body = encoded,
		})
	end)
	if not ok then
		return false, tostring(response)
	end
	if not response.Success then
		return false, string.format("HTTP %d: %s", response.StatusCode, tostring(response.Body))
	end
	if response.Body == "" then
		return true, nil
	end
	local decoded: any = nil
	local decodedOk = pcall(function()
		decoded = HttpService:JSONDecode(response.Body)
	end)
	if not decodedOk then
		return true, response.Body
	end
	return true, decoded
end

local function attr(instance: Instance, name: string, value: any)
	pcall(function()
		instance:SetAttribute(name, value)
	end)
end

local function importMesh(item: any): (boolean, string)
	local artifact = tostring(item.artifact or "")
	if artifact == "" then
		return false, "manifest missing artifact name"
	end
	local url = BRIDGE_URL .. "/file/" .. artifact

	-- CreateMeshPartAsync accepts a Content; loopback URLs are permitted for
	-- local-file workflows in Studio. PreciseConvexDecomposition honors the
	-- Auto-generated collision intent from the manifest.
	local fidelity = Enum.CollisionFidelity.PreciseConvexDecomposition
	if item.collision and item.collision.mode == "box" then
		fidelity = Enum.CollisionFidelity.Box
	elseif item.collision and item.collision.mode == "convex" then
		fidelity = Enum.CollisionFidelity.Hull
	elseif item.collision and item.collision.mode == "mesh" then
		fidelity = Enum.CollisionFidelity.PreciseConvexDecomposition
	end

	local ok, meshPart = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromUri(url), fidelity, Enum.RenderFidelity.Automatic)
	end)
	if not ok or not meshPart then
		return false, "CreateMeshPartAsync failed: " .. tostring(meshPart)
	end

	meshPart.Name = tostring(item.name or "ImportedMesh")
	meshPart.Anchored = false

	local model = Instance.new("Model")
	model.Name = meshPart.Name
	meshPart.Parent = model
	model.PrimaryPart = meshPart

	-- Manifest → attributes (bone groups, scale, tris, source hash)
	attr(model, "ImporterBridgeId", item.id)
	attr(model, "SourceFormat", item.format)
	attr(model, "SourceSha1", item.sourceSha1)
	attr(model, "Triangles", item.triangles)
	attr(model, "Scale", item.scale)
	attr(model, "CollisionMode", item.collision and item.collision.mode or "auto")
	if item.boneVertexGroups then
		attr(model, "HasBoneVertexGroups", item.boneVertexGroups.JOINTS_0 == true)
		attr(model, "HasBoneWeights", item.boneVertexGroups.WEIGHTS_0 == true)
	end
	if typeof(item.skins) == "table" and #item.skins > 0 then
		attr(model, "SkinJointCount", item.skins[1].jointCount)
	end

	-- Uniform scale from Mini Blender export (FBX 0.01 default)
	local scale = tonumber(item.scale) or 1
	if scale ~= 1 and scale > 0 then
		meshPart.Size = meshPart.Size * (1 / 0.01) * scale -- normalize FBX centimeters → studs
	end

	local folder = importedRoot()
	model.Parent = folder
	return true, "imported → ReplicatedStorage.Imported." .. model.Name
end

local function importAnimation(item: any): (boolean, string)
	-- Plugin cannot publish an AnimationClip to the catalog; stage instead.
	local folder = stagedRoot("Animations")
	local anim = Instance.new("Animation")
	anim.Name = tostring(item.name or "ImportedAnimation")
	attr(anim, "ImporterBridgeId", item.id)
	attr(anim, "SourceFile", item.artifact)
	attr(anim, "Note", "Open Animation Clip Editor, import this FBX clip, then set AnimationId. Bridge staged the file in <bridge>/completed/.")
	anim.Parent = folder
	return true, "staged Animation under ReplicatedStorage.Imported.Staged.Animations"
end

local function importTexture(item: any): (boolean, string)
	local folder = stagedRoot("Textures")
	local img = Instance.new("Decal")
	img.Name = tostring(item.name or "ImportedTexture")
	attr(img, "ImporterBridgeId", item.id)
	attr(img, "SourceFile", item.artifact)
	attr(img, "Note", "Upload the texture via Asset Manager, then set Texture to rbxassetid://<id>.")
	img.Parent = folder
	return true, "staged texture placeholder (upload required for delivery)"
end

local function handleItem(item: any): (boolean, string)
	local assetType = tostring(item.type or "mesh")
	if assetType == "mesh" or assetType == "vfx-mesh" then
		return importMesh(item)
	elseif assetType == "animation" then
		return importAnimation(item)
	elseif assetType == "texture" then
		return importTexture(item)
	end
	return false, "unknown asset type: " .. assetType
end

-- ---------------------------------------------------------------- poll loop

local processing = false

local function poll()
	if processing then return end
	processing = true
	local ok, queue = httpJson("GET", "/queue")
	if not ok then
		statusLabel.Text = "Bridge: unreachable (start asset_converter.py serve)"
		processing = false
		return
	end
	statusLabel.Text = "Bridge: connected — queue polled " .. os.date("!%H:%M:%S")

	local items = (queue and queue.items) or {}
	for _, item in ipairs(items) do
		local id = tostring(item.id or item.manifestFile or "unknown")
		if item.error then
			pushLine(string.format("✗ %s — %s", id, tostring(item.error)), Color3.fromRGB(255, 140, 120))
		else
			local success, message = handleItem(item)
			local ackOk = httpJson("POST", "/ack", { id = id })
			httpJson("POST", "/result", { id = id, ok = success, message = message })
			if success then
				pushLine(string.format("✓ %s — %s", tostring(item.name or id), message), Color3.fromRGB(140, 255, 160))
			else
				pushLine(string.format("✗ %s — %s", tostring(item.name or id), message), Color3.fromRGB(255, 140, 120))
			end
			_ = ackOk
		end
	end
	processing = false
end

local running = true
plugin.Unloading:Connect(function()
	running = false
end)

task.spawn(function()
	while running do
		poll()
		task.wait(POLL_INTERVAL_SECONDS)
	end
end)

pushLine("Importer Bridge ready. Enable HTTP requests and run asset_converter.py serve.", Color3.fromRGB(150, 200, 255))
