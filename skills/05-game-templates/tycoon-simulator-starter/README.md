# Tycoon Simulator Starter

A complete single-player tycoon loop: droppers generate parts, a collector absorbs them for cash, upgrades scale income. All economy authority is server-side; clients only render and click.

## Layout

```
src/
├── ReplicatedStorage/
│   ├── Config.luau              -- dropper tiers, prices, rates (frozen)
│   └── TycoonShared.luau        -- remote names, tags
├── ServerScriptService/
│   ├── Main.server.luau         -- bootstrapper
│   └── Services/
│       ├── NetBoot.luau         -- remote creation
│       ├── EconomyService.luau  -- wallet + audited grants
│       └── TycoonService.luau   -- dropper loop, collector, upgrades
└── StarterPlayerScripts/
    └── TycoonController.client.luau -- HUD hooks, purchase intent
```

## The loop

1. Player spawns with a starter plot (greyed-out dropper models tagged `Locked`).
2. `TycoonService` spawns a dropper thread per owned plot dropper.
3. Droppers clone a `Drop` part above them; `Drop` parts get the tag `TycoonDrop` and `Massless = true`-ish physics settings (set `CanCollide=false`, `Anchored=false` but tiny).
4. Collector volume (tagged `Collector`) absorbs `TycoonDrop` parts on touch, awards cash via `EconomyService:Grant`.
5. Upgrade buttons (client) fire `PurchaseUpgrade`; server validates cost, deducts, applies.

## Setup in Studio

1. Copy the `ReplicatedStorage` modules.
2. Copy `Main.server.luau` and the `Services` folder.
3. Build a plot model: Base plate, a `Dropper` model with a `SpawnPoint` attachment/part, a `Collector` part (CanCollide=false, CanTouch=true), and upgrade pads tagged `UpgradePad` with `UpgradeId` attribute.
4. Tag dropper models with `Dropper` (CollectionService) and set attributes: `Tier` (number), `Owner` (UserId number, set at spawn).
5. Play and buy.

## Design invariants

- Clients never set cash; they only request purchases/upgrades.
- All grants go through `EconomyService:Grant`/`Spend` with a reason string (audit log).
- Drop parts are pooled server-side; max 120 live drops per plot.
- Dropper interval and drop value come from `Config` only — never from client input.
