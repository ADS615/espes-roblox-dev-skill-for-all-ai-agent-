# 01 — Luau Syntax and Types (Step-by-Step)

Goal: write modern, `--!strict` Luau that the type checker accepts and that runs identically in Studio and production.

## Step 1 — Every file opts into strict mode

```luau
--!strict
local Players = game:GetService("Players")
```

`--!strict` turns on the full solver. Use `--!nonstrict` only for legacy shims. `--!nocheck` is forbidden in this repository.

## Step 2 — Primitive and structural types

```luau
local count: number = 0
local name: string = "Sword"
local alive: boolean = true
local maybe: number? = nil            -- optional (union with nil)
local anything: any = nil             -- avoid; last resort only
```

Annotate function parameters and returns:

```luau
local function clampStat(value: number, minValue: number, maxValue: number): number
	return math.clamp(value, minValue, maxValue)
end
```

## Step 3 — Type unions, intersections, and aliases

```luau
type WeaponKind = "Sword" | "Bow" | "Staff"

type DamageResult = {
	Amount: number,
	IsCritical: boolean,
	AppliedTo: Player,
}

type Track = BasePart & { CanCollide: boolean } -- intersection: narrows

local function classifyWeapon(raw: string): WeaponKind?
	local lower = raw:lower()
	if lower == "sword" then return "Sword" end
	if lower == "bow" then return "Bow" end
	if lower == "staff" then return "Staff" end
	return nil
end
```

Literal-string unions give you exhaustiveness-style checking in `if` chains and `match`-style helpers.

## Step 4 — Generics

```luau
local function firstValid<T>(items: {T}, predicate: (T) -> boolean): T?
	for _, item in items do
		if predicate(item) then
			return item
		end
	end
	return nil
end

local function map<T, U>(items: {T}, fn: (T, number) -> U): {U}
	local out: {U} = table.create(#items)
	for i, item in items do
		out[i] = fn(item, i)
	end
	return out
end

local Service = {}
Service.__index = Service

type Service<State> = typeof(setmetatable({} :: { state: State }, Service))

function Service.new<State>(initialState: State): Service<State>
	local self = table.freeze({ state = initialState })
	return setmetatable(self :: any, Service) :: Service<State>
end
```

Generics let one implementation serve many element types with zero runtime cost and full autocomplete.

## Step 5 — Tables as structs, arrays, and dictionaries

```luau
type Inventory = { [string]: number }        -- dictionary: itemId -> count
type Waypoints = { Vector3 }                 -- array

local function addItem(inv: Inventory, itemId: string, amount: number): boolean
	local current = inv[itemId] or 0
	inv[itemId] = current + amount
	return true
end
```

Prefer array shorthand `{T}` and explicit dictionary form `{[K]: V}`. Mixed tables are allowed but annotate the constructor precisely.

## Step 6 — Metatables and operator metamethods

```luau
local Vector2i = {}
Vector2i.__index = Vector2i

type IVector2i = typeof(setmetatable({} :: { x: number, y: number }, Vector2i))

function Vector2i.new(x: number, y: number): IVector2i
	return setmetatable({ x = x, y = y }, Vector2i) :: any
end

function Vector2i.__add(a: IVector2i, b: IVector2i): IVector2i
	return Vector2i.new(a.x + b.x, a.y + b.y)
end

function Vector2i.__eq(a: IVector2i, b: IVector2i): boolean
	return a.x == b.x and a.y == b.y
end

function Vector2i.__tostring(self: IVector2i): string
	return string.format("IVector2i(%d, %d)", self.x, self.y)
end
```

Supported metamethods you may rely on: `__index`, `__newindex`, `__add`, `__sub`, `__mul`, `__div`, `__mod`, `__pow`, `__unm`, `__eq`, `__lt`, `__le`, `__tostring`, `__len`, `__call`, `__concat`.

## Step 7 — Classes via metatables (canonical OOP)

```luau
--!strict
local Weapon = {}
Weapon.__index = Weapon

export type Weapon = typeof(setmetatable(
	{} :: { Name: string, Damage: number, Durability: number },
	Weapon
))

function Weapon.new(name: string, damage: number): Weapon
	local self = {
		Name = name,
		Damage = damage,
		Durability = 100,
	}
	return setmetatable(self, Weapon) :: any
end

function Weapon.TakeDamage(self: Weapon, amount: number): number
	self.Durability = math.max(0, self.Durability - amount)
	return self.Durability
end

function Weapon.IsBroken(self: Weapon): boolean
	return self.Durability <= 0
end
```

Rules:
- Constructor is `Type.new`, never a global.
- `__index = Type` makes methods resolve through the class table.
- Export the type alias so other modules get autocomplete and checking.
- Use `table.freeze` on config tables, never on instances with methods that mutate.

## Step 8 — Errors, asserts, and exhaustiveness

```luau
local function requireArg<T>(value: T?, name: string): T
	assert(value ~= nil, string.format("missing required argument: %s", name))
	return value :: T
end

-- Exhaustiveness dance for unions:
local function describe(kind: WeaponKind): string
	if kind == "Sword" then return "melee"
	elseif kind == "Bow" then return "ranged"
	elseif kind == "Staff" then return "caster"
	else
		error(string.format("unhandled WeaponKind: %s", tostring(kind)))
	end
end
```

Prefer `pcall` around any engine call that can fault across an API boundary (asset load, DataStore, HTTP). Never swallow errors silently — log via a shared logger.

## Step 9 — String, table, and math idioms you must know

```luau
local parts = string.split("a,b,c", ",")       -- {"a","b","c"}
local joined = table.concat(parts, ";")        -- "a;b;c"
table.sort(parts, function(a, b) return a < b end)
local created = table.create(128, 0)           -- preallocate array
local unpacked = table.pack(1, 2, 3)           -- {n=3, [1]=1, ...}
local args = table.unpack({1, 2, 3})
local t = os.clock()                           -- high-res timer
local rng = Random.new(42)                     -- seeded RNG for tests
```

`table.create(count, value)` preallocates — use it on hot paths. `os.clock()` beats `tick()` for benchmarking.

## Step 10 — Idioms that fail review

- `pairs`/`ipairs` in new code: use generalized iteration `for _, v in t do`.
- Implicit global (`foo = 1`): caught by strict mode; never allowed.
- `wait()`, `spawn()`, `delay()`: use `task.wait`, `task.spawn`, `task.delay`.
- `game.Workspace`: use `game:GetService("Workspace")`.
- Studio API objects passed into pure logic: inject services, don't reach globals inside testable modules.

## Checklist before committing any Luau file

- [ ] First line is `--!strict`
- [ ] No `any` without an inline justification comment
- [ ] All exported functions annotated (params + return)
- [ ] No deprecated globals (`wait`, `spawn`, `delay`, `game.Workspace`)
- [ ] Runs under `tests/test_luau_compilation.sh`
