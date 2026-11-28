--!strict
-- Main.server.luau — server bootstrapper. Requiring and wiring only; no logic here.
local ServerScriptService = game:GetService("ServerScriptService")

-- Require NetBoot first: it creates the Remote events under ReplicatedStorage.Remotes.
local Services = ServerScriptService:WaitForChild("Services")
require(Services:WaitForChild("NetBoot"))

local modules: { [string]: any } = {}
for _, child in Services:GetChildren() do
	if child:IsA("ModuleScript") and child.Name ~= "NetBoot" then
		modules[child.Name] = require(child)
	end
end

-- Init phase (no side effects; dependency wiring only)
for _, service in modules do
	if service.KnitInit then
		service:KnitInit(modules)
	end
end

-- Start phase (connect signals, spawn loops)
for _, service in modules do
	if service.KnitStart then
		service:KnitStart(modules)
	end
end
