--!strict
-- Config.luau — tycoon balance. Frozen.
local Config = table.freeze({
	VERSION = 1,

	STARTER_CASH = 0,
	COLLECTOR_VALUE_MULTIPLIER = 1,

	DROPPER_TIERS = table.freeze({
		[1] = table.freeze({ Name = "Basic Dropper", DropValue = 1, IntervalSeconds = 2.0, Cost = 0 }),
		[2] = table.freeze({ Name = "Iron Dropper", DropValue = 5, IntervalSeconds = 2.0, Cost = 250 }),
		[3] = table.freeze({ Name = "Gold Dropper", DropValue = 25, IntervalSeconds = 1.6, Cost = 1500 }),
		[4] = table.freeze({ Name = "Diamond Dropper", DropValue = 120, IntervalSeconds = 1.2, Cost = 9000 }),
	}),

	UPGRADES = table.freeze({
		["DropValue_x2"] = table.freeze({ Name = "Polished Product", Description = "All drops worth 2x", Cost = 500, Effect = { DropValueMultiplier = 2 } }),
		["Speed_x2"] = table.freeze({ Name = "Overclocked Line", Description = "Droppers tick 2x faster", Cost = 800, Effect = { IntervalMultiplier = 0.5 } }),
		["Collector_x2"] = table.freeze({ Name = "Magnet Array", Description = "Collector yield x2", Cost = 1200, Effect = { CollectorMultiplier = 2 } }),
	}),

	MAX_LIVE_DROPS_PER_PLOT = 120,
	DROP_LIFETIME_SECONDS = 45,
})

return Config
