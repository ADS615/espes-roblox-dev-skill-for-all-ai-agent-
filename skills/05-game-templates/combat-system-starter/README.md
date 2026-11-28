# Combat System Starter

A minimal but server-authoritative melee combat scaffold. Drop `src/` into a place (or use Rojo to sync), press Play, and every system here already enforces the rules in `skills/01-luau-mastery`.

## Layout

```
src/
├── ReplicatedStorage/
│   ├── Config.luau              -- all balance/tuning constants (frozen)
│   └── CombatShared.luau        -- shared types, remote name table
├── ServerScriptService/
│   ├── Main.server.luau         -- bootstrapper: requires Services, inits, starts
│   └── Services/
│       └── CombatService.luau   -- damage authority, hit validation, rate limits
└── StarterPlayerScripts/
    └── CombatController.client.luau -- input → intent, local feedback only
```

## What it implements

- Remotes created once (`Attack` intent client→server, `DamageDealt` server→client VFX cue)
- Server-side token-bucket rate limit per player
- Server-side range + type validation and damage resolution
- Attribute-replicated `Health` on characters (clients read; server writes)
- Client combo animation trigger with local cooldown UI hook (cosmetic only)

## Setup in Studio

1. Copy `ReplicatedStorage/Config.luau` and `CombatShared.luau` into ReplicatedStorage.
2. Copy `ServerScriptService/Main.server.luau` + `Services/CombatService.luau`.
3. Copy `StarterPlayerScripts/CombatController.client.luau`.
4. Insert a blocky dummy with a `Humanoid` and the tag `Enemy`, or press Play — players get the `Combatant` tag automatically on spawn.
5. Press E near an enemy. Watch `Health` attribute drop on the dummy.

## Extending

- **Combos**: extend `Config.COMBOS`, client fires one intent per swing; server validates combo index vs. time window.
- **Weapons**: add to `Config.WEAPONS`; server picks damage by the weapon the server replicated to the player (e.g., via tool).
- **Hitboxes**: swap the sphere check in `CombatService:_attemptHit` for a swept `workspace:Spherecast`.
- **Data**: wire `EconomyService` into `CombatService:_onKill` for rewards — through one audited grant path only.

## Testing

- `tests/test_luau_compilation.sh` lints every `.luau` in this template.
- In Studio: two-player local server; spam-click the attack to verify the server rate limiter drops excess (server output warns once per second).

## Design invariants (do not break)

- Client never sends damage values. Only `WeaponId`, `TargetServerId`, `ComboIndex`.
- Server computes everything: distance, cooldown, damage, death.
- Client effects are pure feedback; they never gate gameplay.
