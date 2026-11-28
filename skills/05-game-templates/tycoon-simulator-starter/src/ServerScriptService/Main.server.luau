--!strict
-- Main.server.luau — tycoon bootstrapper.
local ServerScriptService = game:GetService("ServerScriptService")

local Services = ServerScriptService:WaitForChild("Services")
require(Services:WaitForChild("NetBoot"))

local modules: { [string]: any } = {}
for _, child in Services:GetChildren() do
	if child:IsA("ModuleScript") and child.Name ~= "NetBoot" then
		modules[child.Name] = require(child)
	end
end

for _, service in modules do
	if service.KnitInit then
		service:KnitInit(modules)
	end
end

for _, service in modules do
	if service.KnitStart then
		service:KnitStart(modules)
	end
end
