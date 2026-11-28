--!strict
-- Config.luau — all combat balance lives here. Frozen; server and client require this read-only.
local Config = table.freeze({
	VERSION = 1,

	WEAPONS = table.freeze({
		Sword = table.freeze({ Damage = 25, Range = 12, Cooldown = 0.4, Name = "Sword" }),
		Axe = table.freeze({ Damage = 45, Range = 9, Cooldown = 0.8, Name = "Axe" }),
		Dagger = table.freeze({ Damage = 12, Range = 8, Cooldown = 0.2, Name = "Dagger" }),
	}),

	COMBOS = table.freeze({
		Sword = table.freeze({
			{ DamageMult = 1.0, WindowSeconds = 0.9 },
			{ DamageMult = 1.2, WindowSeconds = 0.9 },
			{ DamageMult = 1.8, WindowSeconds = 1.2 },
		}),
	}),

	RATE_LIMIT = table.freeze({
		AttackTokensPerSecond = 6,
		AttackBurst = 12,
	}),

	DEFAULT_HEALTH = 100,
	RESPAWN_DELAY_SECONDS = 5,
})

return Config
