# 06 — Optimization and Memory Discipline

Goal: 60 FPS on mid-tier phones, 200-player servers without leaks.

## Budgets that matter

| Budget | Target |
|---|---|
| Frame time (client) | ≤ 16 ms (60 FPS); ≤ 33 ms acceptable on low-end |
| Heartbeat handler cost | ≤ 1 ms average; spikes logged |
| Server script memory | ≤ 50 MB growth per hour (leak check via `gcinfo`/`collectgarbage`) |
| Instance count | ≤ 30k streamed instances; use StreamingEnabled |
| Remote traffic | ≤ ~20 KB/s per player average |

## Core rules

1. **Never allocate in hot loops.** Preallocate tables with `table.create`, reuse Vector3/CFrame temps as module-level locals, cache `os.clock()` reads per frame.
2. **Event-driven over polling.** `AttributeChangedSignal`, `GetInstanceAddedSignal`, `Changed:Connect` — not `while true do check() end`.
3. **Scope big tables.** `for _, v in pairs(bigTable)` on 10k entries per frame is the classic self-inflicted wound. Build an index once, update incrementally.
4. **instance.new cost** — creating parts at runtime is fine; creating *meshes* or *sounds* per effect is not. Pool VFX.

## Measuring first

```luau
local t0 = os.clock()
heavyWork()
local elapsed = (os.clock() - t0) * 1000
if elapsed > 2 then
	warn(string.format("heavyWork took %.2f ms", elapsed))
end
```

`gcinfo()` gives KB in use (Luau). Take snapshots at round start/end to catch growth. Studio MicroProfiler (Ctrl+F6) for frame breakdown; Developer Console (F9) Memory tab for instance counts.

## Object pooling (projectiles, damage numbers, impact VFX)

```luau
--!strict
local Pool = {}
Pool.__index = Pool

function Pool.new(factory: () -> Instance, reset: (Instance) -> (), initialSize: number?)
	local self = { _free = {} :: {Instance}, _factory = factory, _reset = reset }
	for _ = 1, initialSize or 16 do
		table.insert(self._free, factory())
	end
	return setmetatable(self, Pool)
end

function Pool.Acquire(self): Instance
	local item = table.remove(self._free)
	if not item then item = self._factory() end
	return item
end

function Pool.Release(self, item: Instance)
	self._reset(item)
	item.Parent = nil
	table.insert(self._free, item)
end
```

Impact VFX pooling alone can recover 5–10 ms/frame in combat games.

## StreamingEnabled

For worlds larger than ~512×512 studs:

- `Workspace.StreamingEnabled = true`
- `StreamingTargetRadius` ~ 256–512; `StreamingMinRadius` ~ 128
- Client scripts must not assume all instances exist — use `WaitForChild` and `IsDescendantOf` guards, and `workspace:WaitForChild` patterns for models within radius.
- Persistent state lives on the server (values on replicated roots stream with their model).

## Memory leak checklist

- [ ] Every `Connect` is stored in a Trove/Maid scoped to the thing that owns it, or disconnected on `Destroy`
- [ ] Round-end destroys spawned NPCs/VFX/tool clones; Troves flushed
- [ ] No tables keyed by `Player` survive `PlayerRemoving` — clear them
- [ ] No `while true` loops without `task.wait` or event waits
- [ ] `connections` on Workspace/Lighting cleaned when place re-inits

## Remote traffic shaping

- Batch small updates: one `Sync` event per frame with a diff list beats 20 events.
- Quantize: send integers for health (0–100), enums for states; never raw floats you can avoid.
- Compress strings you control with delta arrays.
- Throttle cosmetic events (footsteps, swings) to 10–15 Hz server → client.

## Rendering performance

- MeshParts over unioned parts. Unions are legacy and cost more.
- Fewer, bigger meshes beat many tiny parts (instancing is per-part).
- `CastShadow = false` on small dynamic props; shadows are the top hidden cost.
- Particles: `Rate` matters more than texture. Cap `Rate` on mobile (`UserInputService.TouchEnabled` heuristic or `UserSettings` quality).
- `Texture`, `Decal` transparency > 0 disables instancing benefits — minimize overlapping transparent surfaces.
- `CanvasGroup` groups UI tweens into one render pass.

## DataStore discipline (server)

- Session-lock or at least version your saves; debounce writes (≥ 30 s between autosaves, plus on `PlayerRemoving` and `BindToClose`).
- `UpdateAsync` with retry + exponential backoff; never `SetAsync` in a loop.
- Cap payload size; strip derived data before saving.

## Anti-patterns that fail review

- `game:GetService` inside per-frame loops (hoist to locals)
- `:GetChildren()` each frame instead of signal-driven lists
- String concatenation to build identifiers per frame
- `Clone()` of deeply parented models in tight loops (flatten templates)
- Client `Heartbeat` reading every part's position globally (stream, don't scan)
