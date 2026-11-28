--!strict
-- CombatShared.luau — types + remote names shared by client and server.
local Config = require(script.Parent.Config)

export type WeaponId = keyof<typeof(Config.WEAPONS)>

local CombatShared = table.freeze({
	REMOTES = table.freeze({
		Attack = "Combat_Attack",           -- client → server: intent
		DamageDealt = "Combat_DamageDealt", -- server → client: VFX cue
		HealthChanged = "Combat_HealthChanged", -- server → client: explicit sync (optional; attributes also replicate)
	}),

	TAGS = table.freeze({
		Enemy = "Enemy",
		Combatant = "Combatant",
	}),
})

return CombatShared
