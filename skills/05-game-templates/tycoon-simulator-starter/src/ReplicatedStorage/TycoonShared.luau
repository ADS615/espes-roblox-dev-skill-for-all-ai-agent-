--!strict
-- TycoonShared.luau — tags, remote names, shared types.
local TycoonShared = table.freeze({
	TAGS = table.freeze({
		Dropper = "Dropper",
		Collector = "Collector",
		Drop = "TycoonDrop",
		UpgradePad = "UpgradePad",
	}),
	REMOTES = table.freeze({
		PurchaseUpgrade = "Tycoon_PurchaseUpgrade",  -- client → server
		CashChanged = "Tycoon_CashChanged",          -- server → client
	}),
})

return TycoonShared
