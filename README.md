# OpenCode Roblox Game Maker

**An autonomous intelligence system and tool suite that teaches an AI agent to build complete Roblox games — from a one-line brief to a playable place.**

This repository is not a game. It is the **operating system for an AI game-development agent** working inside OpenCode (or any comparable agent runtime): step-by-step Luau guidance, an autonomous research protocol, a Mini Blender 3D/VFX/animation pipeline with computer-vision QA, a UI Designer → Roblox conversion engine, an automated Studio Importer Bridge, and two playable starter templates.

```
brief ─► research ─► plan ─► build (Luau) ─► assets (Mini Blender) ─► vision QA ─► import (Bridge) ─► verify ─► ship
```

---

## Table of contents

1. [What this gives your agent](#what-this-gives-your-agent)
2. [Quickstart (10 minutes)](#quickstart-10-minutes)
3. [Repository map](#repository-map)
4. [How the agent operates](#how-the-agent-operates)
5. [The tools](#the-tools)
   - [UI texture generator](#ui-texture-generator)
   - [Importer Bridge (`tools/importer-bridge`)](#importer-bridge)
   - [Vision Inspector (`tools/vision-inspector`)](#vision-inspector)
   - [UI Designer → Luau (`tools/ui-designer`)](#ui-designer--luau)
6. [The skill library](#the-skill-library)
7. [Game templates](#game-templates)
8. [Testing & QA](#testing--qa)
9. [Building an actual game — end-to-end walkthrough](#building-an-actual-game--end-to-end-walkthrough)
10. [Security model](#security-model)
11. [Troubleshooting](#troubleshooting)
12. [FAQ](#faq)
13. [Contributing & versioning](#contributing--versioning)
14. [License](#license)

---

## What this gives your agent

| Capability | Where | What the agent learns to do |
|---|---|---|
| Luau mastery | `skills/01-luau-mastery/` | Strict typing, generics, metatables, services, replication, physics, frameworks, optimization |
| Autonomous research | `skills/02-autonomous-research/` | When/how to search docs, DevForum, YouTube; verification before implementing |
| 3D pipeline | `skills/03-mini-blender-pipeline/` | Mini Blender modeling, R15 rigging/animation, mesh VFX, multi-angle vision QA |
| UI conversion | `skills/04-ui-designer/` | HTML/CSS-first mock workflow, UI texturing, UI Designer `layout.json` → native `ScreenGui` hierarchy, Scale-based responsive layout, CV parity loop |
| 3D pre-visualization | `skills/06-threejs-previs/` | Plan every asset in a fixed-camera three.js sketch, gate on parity, then translate 1:1 into Mini Blender |
| Map building | `skills/07-map-building/` | Site planning, modular kits, Z-fighting prevention with fixed offsets, anti-ugly checklist, lighting |
| Subagent orchestration | `skills/08-orchestration/` | planner/builder/vision-qa/playtester/reviewer separation of duties, quantified fidelity gates, playtest matrix |
| Templates | `skills/05-game-templates/` | Server-authoritative combat & tycoon scaffolds |
| Importer Bridge | `tools/importer-bridge/` | OBJ/glTF/FBX analysis, optimization, collision generation, loopback HTTP bridge into Studio |
| Vision QA | `tools/vision-inspector/` | SSIM/silhouette scoring with worst-region diagnostics |
| Agent brain | `.opencode/` | OpenCode config + binding agent rules |

**Who this is for:** AI agents (OpenCode-class runtimes) building Roblox experiences professionally, and the humans supervising them. Every skill file is written to be loaded into a context window and followed verbatim.

---

## Quickstart (10 minutes)

### Prerequisites

- **Python 3.10+** (developed/tested on 3.11)
- **Roblox Studio** (Windows or macOS) for the in-Studio plugin half of the bridge
- **Mini Blender** for asset generation (any environment that emits OBJ/glTF/FBX works; Mini Blender output is the tested path)

### 1. Clone & install Python deps

```bash
git clone <this-repository-url>   # the repository you are reading this in
cd opencode-roblox-game-maker     # (or your clone's directory name)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

> macOS/Linux note: if `pip` refuses with an "externally-managed-environment" error, the venv above is the supported path — do not use `--break-system-packages`.

### 2. Run the test suite

```bash
bash tests/test_luau_compilation.sh     # static checks on every .luau in the repo
python3 tests/test_asset_pipeline.py    # converter, bridge, validator, installer
```

Expected: `checked: N file(s), failures: 0` and `Ran 15 tests ... OK`.

### 3. Install the Importer Bridge into Studio

```bash
python3 tools/importer-bridge/install_importer.py            # add --dry-run to preview
```

Then in Studio: **Game Settings → Security → Allow HTTP Requests**, restart Studio, and you'll get an **Importer Bridge** toolbar button.

### 4. Start the bridge server

```bash
python3 tools/importer-bridge/asset_converter.py serve --port 45771
```

### 5. Convert + import your first asset

```bash
python3 tools/importer-bridge/asset_converter.py convert crate.obj --out build --collision auto --enqueue
```

Open Studio — the Importer Bridge dock widget lists the imported mesh under `ReplicatedStorage.Imported`, with `Triangles`, `CollisionMode`, `SourceSha1` attributes attached.

### 6. Point your agent at the repo

In OpenCode, register this repository as the working context. `.opencode/config.json` auto-loads the skill tree in order (`01-luau-mastery` → `05-game-templates`) and binds the tools above. The agent's governing law lives in `.opencode/agent-rules.md` — read it before your first build.

---

## Repository map

```
opencode-roblox-game-maker/
├── .opencode/
│   ├── config.json              # OpenCode agent definition: skills, tools, permissions, pipelines
│   └── agent-rules.md           # Binding operating law for the agent (golden loop, asset law, safety)
├── skills/
│   ├── 01-luau-mastery/         # 01 syntax/types · 02 services · 03 replication · 04 physics · 05 OOP/frameworks · 06 optimization
│   ├── 02-autonomous-research/  # research-protocol · video-analysis-workflow · devforum-search-guide
│   ├── 03-mini-blender-pipeline/# modeling · rigging/animation · VFX/particles · vision QA (precondition: pre-vis)
│   ├── 04-ui-designer/          # html-css-first-workflow · ui-texturing-guide · ui-conversion-engine · responsive-design-guide · vision-ui-matching
│   ├── 05-game-templates/       # server-authoritative combat + tycoon simulator starters
│   ├── 06-threejs-previs/       # threejs-previsualization (plan → sketch → gate → translate → build)
│   ├── 07-map-building/         # map-building-pipeline (site plan, kits, anti-ugly) · z-fighting-prevention
│   └── 08-orchestration/        # subagent-fidelity-and-playtest (separation of duties, quantified gates)
│       ├── combat-system-starter/   # server-authoritative melee combat (rate limit, attributes, combos)
│       └── tycoon-simulator-starter/# droppers, collector, upgrades, audited economy
├── tools/
│   ├── importer-bridge/
│   │   ├── install_importer.py      # one-click bridge + Studio plugin install (per-OS detection)
│   │   ├── asset_converter.py       # OBJ/GLB/glTF/FBX → optimized asset + collision + manifest; `serve` bridge
│   │   └── roblox_plugin/           # ImporterPlugin.server.luau + plugin.json (polls 127.0.0.1:45771/queue)
│   ├── ui-designer/
│   │   ├── convert.py               # layout.json → deterministic init.luau ScreenGui builder + manifest
│   │   └── make_texture.py          # deterministic UI textures: panels, button states, noise, scanlines, vignette, glow
│   └── vision-inspector/
│       └── visual_validator.py      # SSIM / silhouette IoU / silhouette-only checks; JSON reports; manifest parity overlay
├── examples/
│   ├── threejs-previs/              # BUILD_PLAN.md template + ironband_crate.three.html (fixed QA cameras)
│   ├── html-ui/                     # CombatHUD HTML/CSS mock → layout.json → generated/init.luau
│   └── map-building/                # downtown_block_plan.md — full SITE_PLAN example
├── tests/
│   ├── test_luau_compilation.sh     # strict-mode header, placeholder scan, deprecated globals, bracket/keyword balance, optional luau parser
│   └── test_asset_pipeline.py       # 22 end-to-end tests (converter, hull, bridge round trip, validator, installer, UI converter, textures)
├── package.json                 # npm scripts: test / install:bridge / convert:asset / vision:qa / lint:json
├── requirements.txt             # pillow, numpy, scipy
└── LICENSE                      # MIT
```

---

## How the agent operates

The repository enforces a **golden loop** (see `.opencode/agent-rules.md`):

1. **Research** — unknown API? new engine behavior? specific art style? → browser first (`skills/02-autonomous-research/research-protocol.md`). Never implement from a guess.
2. **Plan** — before touching Mini Blender or Luau, write the plan: `BUILD_PLAN.md` for 3D assets, `SITE_PLAN.md` for maps, `mocks/<screen>.html` for UI (see the new `skills/06-threejs-previs/`, `skills/07-map-building/`, `skills/04-ui-designer/html-css-first-workflow.md`).
3. **Pre-visualize** — prove the design in the cheap medium first (three.js / HTML/CSS), gate on a measured check, then port 1:1 to Mini Blender / Luau.
4. **Build** — dependency order: shared config/modules (`ReplicatedStorage`) → server (`ServerScriptService`) → client (`StarterPlayerScripts`) → UI (`StarterGui`).
5. **Verify with subagents** — builder never grades its own work: `vision-qa` scores renders, `playtester` runs the Studio matrix, `reviewer` signs off vs the brief (`skills/08-orchestration/subagent-fidelity-and-playtest.md`).
6. **Report** — what was built, how it was verified (tests, SSIM scores, playtest repro), what to test in Studio.

### The agent's skill load order and why

`01-luau-mastery` first — everything else is meaningless if the Luau is unsound. `02-autonomous-research` second — the agent must know how to *find facts* before generating assets. `03` and `04` are mutually independent production pipelines. `05` is reference architecture to clone instead of inventing your own combat/economy from scratch.

### Asset law (non-negotiable)

- Every binary asset flows through the converter and carries a **manifest** (`<name>.manifest.json`: sha1, triangle count, collision intent, bone groups, QA block).
- Every mesh/VFX is **vision-QA'd at front/side/perspective** before import; QA verdicts are written into the manifest (`pass`, `iou`, `checks`).
- UI screens close the **parity loop** until SSIM ≥ 0.85 or the user signs off.
- Asset **uploads to Roblox** always require explicit user confirmation; local imports never do.

---

## The tools

### Importer Bridge

`tools/importer-bridge/asset_converter.py` does real work, not stubs:

| Stage | OBJ | glTF / GLB | FBX |
|---|---|---|---|
| Parse | native (v/vt/vn/f, groups, fan-triangulation, degenerate-face dropping) | native (JSON + BIN chunk; external buffers resolved; POSITION bounds via accessor `min/max` fast path) | ASCII scanned (Vertices/PolygonVertexIndex); binary → copied through un-analyzed with a loud warning (export glTF/OBJ) |
| Triangle count | exact | exact (indices count/3; non-indexed falls back to POSITION/3) | approximate for ASCII |
| AABB | exact | exact (accessor `min/max`) | approximate/none |
| Bone vertex groups | n/a (OBJ has none) | extracted: `JOINTS_0`/`WEIGHTS_0` presence + joint names from skins | not available |
| Collision | AABB box · **convex hull** (scipy QuickHull, downsampled to ≤20k pts, AABB fallback) · mesh-ref for PreciseConvexDecomposition | same | box only |
| Budget gate | `--budget meshpart|prop-large|weapon|...`; nonzero exit + `overBudget:true` when exceeded | same | n/a |
| Output | `*.optimized.obj` + `*.collision.json` + `*.manifest.json` | copy + json | copy + json |

**The bridge protocol.** Studio plugins cannot read arbitrary files, so the bridge speaks HTTP on loopback only. `asset_converter.py serve` (default `127.0.0.1:45771`) exposes:

```
GET  /health            → {"ok": true}
GET  /queue             → pending manifests (+ artifact existence flags)
GET  /file/<artifact>   → raw asset bytes
POST /ack    {id}       → moves manifest+artifact from pending/ to completed/
POST /result {id,...}   → writes completed/result-<id>.json
```

The Studio plugin (`roblox_plugin/ImporterPlugin.server.luau`) polls `/queue` every 2 s with a dock widget that renders the live queue and an audit log. Meshes import via `AssetService:CreateMeshPartAsync` with the collision fidelity from the manifest (`box`/`hull`/`precise`), wrapped in a `Model` with `PrimaryPart`, `Scale`, `Triangles`, `SourceSha1`, `HasBoneVertexGroups` attributes. Animations and textures **cannot** be auto-published by a plugin — they're staged under `Imported.Staged.*` with explicit instructions rather than silently broken.

**CLI**

```bash
# Convert + enqueue for Studio
python3 tools/importer-bridge/asset_converter.py convert build/crate.obj \
    --out build --collision auto --budget prop-small --enqueue

# Inspect/validate any manifest
python3 tools/importer-bridge/asset_converter.py validate build/crate.manifest.json

# Run the bridge in the foreground
python3 tools/importer-bridge/asset_converter.py serve --port 45771
```

Environment override: `ROBLOX_IMPORTER_BRIDGE=/path/to/bridge` relocates the bridge home (default `~/.roblox_importer_bridge`).

**`install_importer.py`** detects your OS, creates the bridge home (`pending/`, `completed/`, `logs/`, `staging/`), writes `config.json`, and copies the plugin to:

- Windows: `%LOCALAPPDATA%\Roblox\Plugins\opencode-importer-bridge\`
- macOS: `~/Documents/Roblox/Plugins/opencode-importer-bridge/`
- Linux: no Studio — plugin is staged under `<bridge>/plugin/` with copy instructions (`--dry-run` shows everything without touching disk).

### Vision Inspector

`tools/vision-inspector/visual_validator.py` — pure stdlib + numpy + Pillow, fully offline.

```bash
# SSIM + PSNR + mean-abs-diff with worst-8×8-cell diagnostics
python3 tools/vision-inspector/visual_validator.py \
  --mode ssim --baseline mocks/hud.png --candidate captures/hud_studio.png \
  --report qa/hud.json --threshold 0.85

# Silhouette comparison (binarize → centroid/scale normalize → IoU + edge match)
python3 tools/vision-inspector/visual_validator.py \
  --mode silhouette --baseline qa/crate_front.png --candidate qa/crate_v2_front.png \
  --report qa/crate.json

# Sign off a NEW asset (no baseline): non-degenerate, roughly centered silhouette
python3 tools/vision-inspector/visual_validator.py \
  --candidate qa/crate_perspective.png --check-silhouette-only

# Overlay parity scores into a build manifest
python3 tools/vision-inspector/visual_validator.py --mode ssim \
  --baseline mocks/hud.png --candidate captures/hud.png \
  --write-manifest build/ui/combat_hud/manifest.json
```

Exit codes: `0` pass · `2` usage error · `3` QA failure. Reports are machine-readable JSON with worst-region hints ("grid [3,1] ssim 0.52") that map directly to the fixes in `skills/04-ui-designer/vision-ui-matching.md`.

### UI Designer → Luau

`tools/ui-designer/convert.py` implements `skills/04-ui-designer/ui-conversion-engine.md` deterministically:

```bash
python3 tools/ui-designer/convert.py layout.json --out build/ui/combat_hud
```

- Emits `--!strict` Luau: a `ScreenGuiBuilder.build()` that constructs `ScreenGui` → `Frame` → `TextLabel`/`ImageLabel`/… bottom-up.
- **Scale, not offset** for all Size/Position; honors `AnchorPoint`, `UIAspectRatioConstraint`, `UISizeConstraint`, `UICorner`, `UIStroke`, `UITextSizeConstraint`, `ScaleType.NineSlice` with `SliceCenter`.
- Coordinate spaces handled correctly: child rects are normalized against the **parent's** rect (roots use the canvas); anchor-aware positioning.
- Emits `manifest.json` with source sha1, node count, and a `parity` stub for the vision loop to fill in.

### UI texture generator

`tools/ui-designer/make_texture.py` deterministically generates the panel/button/noise textures the UI texturing guide calls for:

```bash
python3 tools/ui-designer/make_texture.py panel   --out assets/ui/panel.png --size 512 --radius 28   --top '#3a4150' --bottom '#232833' --stroke '#4a5364' --stroke-width 6
python3 tools/ui-designer/make_texture.py button-states --out-dir assets/ui --prefix btn --accent '#ffd24a'
python3 tools/ui-designer/make_texture.py noise --size 512 --alpha 0.10 --seed 7 --out noise.png
python3 tools/ui-designer/make_texture.py scanlines --size 512 --period 4 --alpha 0.14 --out scan.png
python3 tools/ui-designer/make_texture.py vignette --size 1024 --strength 0.38 --out vig.png
python3 tools/ui-designer/make_texture.py glow --size 256 --color '#ffd24a' --out glow.png
```

Noise is seeded (byte-identical runs); all output is straight-alpha PNG. Covered by `TextureGeneratorTests`.

---

## The skill library

### `01-luau-mastery` — write Luau that survives production

| File | Contents |
|---|---|
| `01-syntax-and-types.md` | `--!strict`, generics, unions/aliases, metatables & metamethods, canonical OOP, error handling, review checklist |
| `02-roblox-services-and-hierarchy.md` | DataModel map, service roster (`RunService` phase table, `TweenService`, `CollectionService`, `UserInputService`/`ContextActionService`, `Players`, `Debris`…), hierarchy hygiene, server/client sanity table |
| `03-client-server-replication.md` | Remote bootstrap module, token-bucket rate limiter, secure-endpoint pattern, `RemoteFunction` rules, attribute/state replication, anti-exploit checklist |
| `04-physics-and-character-controllers.md` | Assemblies & root parts, modern constraints (`LinearVelocity`, `AlignPosition`, `AlignOrientation`…), Humanoid customization, network ownership, raycasting (`RaycastParams`, `Spherecast`), failure-mode table |
| `05-oop-and-frameworks.md` | Module/service pattern, DI bootstrapper, composition over inheritance, Trove/Maid lifetime management, hand-rolled state machines, Knit adoption notes |
| `06-optimization-and-memory.md` | Frame budgets, preallocation, object pooling (full `Pool` implementation), `StreamingEnabled`, leak checklist, remote traffic shaping |

### `02-autonomous-research` — the agent's epistemics

- **`research-protocol.md`** — trigger conditions, a decision tree (docs → DevForum → YouTube → market), the `docs/research/<topic>.md` log format, hard anti-fabrication rules.
- **`video-analysis-workflow.md`** — query templates, transcript-first ingestion, timestamp chapter mapping, 2–5 key frames with vision inspection, re-implementation discipline, legal/attribution.
- **`devforum-search-guide.md`** — search syntax, trust ordering (staff > accepted solution > resources > replies), symptom→query cheat sheet, pre-implementation checklist.

### `03-mini-blender-pipeline` — assets that pass review

- **`modeling-instructions.md`** — Mini Blender CLI, stylized-asset pipelines, **hard triangle budgets** (accessory 2k … meshpart 20k), UV rules (island margin, texel density), PBR/vertex-color guidance, the export contract the converter expects.
- **`animation-rigging-guide.md`** — R15 joint table, armature creation/validation, keyframing (blocking → spline → loop polish), clip budgets, root-motion policy, FBX clip export, Roblox-side import via `Animator:LoadAnimation`.
- **`vfx-particle-generation.md`** — mesh VFX recipes (slash arc, aura shell, shockwave), `Beam` recipes, `ParticleEmitter` tuning table + mobile caps, flipbook generation, VFX QA loop.
- **`vision-qa-verification.md`** — mandatory front/side/perspective renders, a 9-point inspection checklist, the `visual_validator.py` thresholds, QA report block, failure protocol (two FAILs → stop and ask).

### `04-ui-designer` — design-to-pixels, measured

- **`ui-conversion-engine.md`** — input `layout.json` contract, the deterministic conversion algorithm, font mapping, coordinate-space rules, edge cases (safe area, scrolling frames, themes).
- **`responsive-design-guide.md`** — the Scale-not-Offset law, anchor recipe table, layout strategies, touch/gamepad/ten-foot policy, performance rules, the 6-device test matrix.
- **`vision-ui-matching.md`** — the 7-step parity loop, worst-region interpretation, fix levers ordered by leverage, sign-off criteria (SSIM ≥ 0.85), manifest overlay via `--write-manifest`.
- **`html-css-first-workflow.md`** — write a real 1920×1080 HTML/CSS mock first, screenshot it (the SSIM baseline for everything after), self-prompt into `layout.json`, convert, iterate to ≥ 0.85. Includes the exact self-prompt and a complete worked example in `examples/html-ui/`.
- **`ui-texturing-guide.md`** — step-by-step UI texturing: texture inventory, generated panels/button-states/noise/scanlines/vignette/glow (`tools/ui-designer/make_texture.py`), Mini Blender-rendered depth textures, nine-slice SliceCenter rules, icon atlases, contrast discipline, import + parity verification.

### `06-threejs-previs` — never build blind

- **`threejs-previsualization.md`** — the plan-before-Mini-Blender law: `BUILD_PLAN.md` (parts/palette/pivots/tri estimate) → fixed-camera three.js contract scene (front/side/perspective) → SSIM gate vs the reference donor (≥ 0.75 style / ≥ 0.85 1:1) → mechanical translate table into Mini Blender commands → post-build parity vs the sketch ≥ 0.90. Includes the Ironband Crate case study (`examples/threejs-previs/`).

### `07-map-building` — worlds without shimmer or sludge

- **`map-building-pipeline.md`** — site planning on a 4-stud grid (zones, circulation, landmark rule, per-zone tri/light budgets), modular 12–30 piece kits (one pivot, one texel density, one palette), the anti-ugly checklist (palette discipline, scale truth vs the 5-stud character, seam offsets, vertex-color AO bake, clustering 1:3:6, socket-or-embed, greebles), Studio assembly rules, lighting recipes, staged vision-qa + playtester gates.
- **`z-fighting-prevention.md`** — the minimum-offset table (decals/trims/lids/transparent shells/terrain/UI frames), far-field depth precision fixes (StreamingEnabled, fog, FoV), clipping rules (character clearance, camera boom, VFX tangents), a grazing-sweep detection protocol, and a fix cookbook.

### `08-orchestration` — nobody grades their own homework

- **`subagent-fidelity-and-playtest.md`** — the planner/builder/vision-qa/playtester/reviewer roster (configured in `.opencode/config.json`), mandatory fresh-context judging, quantified fidelity gates per artifact type, reference-match SSIM gates, and the 8-step playtest matrix (two-client replication, remote-spam abuse, mobile emulator, soak, stress) with a strict report format.

---

## Game templates

Two production-grade starting points. **Do not rewrite them — extend them.**

### `combat-system-starter`

Server-authoritative melee: `Config.luau` (weapons/combos/rate limit), one-way intent remotes (`Attack`), server-side type/range/cooldown/rate-limit validation, combo multipliers with server-enforced windows, attribute-replicated `Health`, pooled-friendly client feedback (floating damage numbers), `ContextActionService` input (E / mouse button 1). Playtest: fill dummies with the `Enemy` tag + `CombatId` attribute.

### `tycoon-simulator-starter`

Dropper → drop → collector → cash loop: `Config.luau` tiers (Basic→Diamond), `EconomyService` (the *only* cash path, audited grants/spends, multipliers), `TycoonService` (drop spawning with per-plot live caps, collector touch absorption, upgrade purchases validated server-side), HUD binding via remote names. Playtest: tag plot droppers `Dropper` with `Tier`/`Owner` attributes, a part `Collector`, done.

Both templates pass `tests/test_luau_compilation.sh`.

---

## Testing & QA

```bash
npm test          # alias for both suites
bash tests/test_luau_compilation.sh
python3 tests/test_asset_pipeline.py     # or .venv/bin/python
```

`test_luau_compilation.sh` runs on every `.luau` in the repo: `--!strict` header, placeholder-marker scan (`TODO/FIXME/XXX/HACK`), deprecated-global scan (`wait/spawn/delay`, `game.Workspace`), bracket balance (string/comment aware), block-keyword balance, and a real parse when `luau` or `lune` is on PATH.

`test_asset_pipeline.py` — 15 tests across 4 suites: converter correctness (OBJ counts/AABB/degenerate drop, glTF accessor bounds + skins, GLB container), collision (box exactness, QuickHull), the live bridge (queue→ack round trip over loopback HTTP on an ephemeral port), the validator (SSIM=1 for identical, ordering for different), and the installer (dry-run writes nothing; real install creates the layout).

**When you add code, add/extend tests.** Never weaken an assertion to make a suite green.

CI (suggested `.github/workflows/test.yml` sketch):

```yaml
name: test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.11" }
      - run: pip install -r requirements.txt
      - run: bash tests/test_luau_compilation.sh
      - run: python3 tests/test_asset_pipeline.py
```

---

## Building an actual game — end-to-end walkthrough

Here is the exact sequence the agent follows to ship, e.g., *"a low-poly knight arena brawler"*:

1. **Research** (`skills/02-autonomous-research`): query 4 sources on arena combat feel; log to `docs/research/arena_combat.md`. Extract: TTK targets, combo windows, camera distance, hit-pause norms.
2. **Scaffold** from `skills/05-game-templates/combat-system-starter`: copy to a fresh place; change `Config.WEAPONS` to the knight's moveset; tag enemy NPCs `Enemy`.
2.5. **Reference donor** — if a combat-feel video matches the brief, log it (`docs/research/reference-log.md`) and reuse its style (§8 Reference Replication in `.opencode/agent-rules.md`).
3. **Pre-vis → Assets** (`skills/06-threejs-previs`, `skills/03-mini-blender-pipeline`): `BUILD_PLAN.md` for knight + weapons; fixed-camera three.js sketch; SSIM gate vs donor; then `mini-blender` build (≤ 4,000 tris weapon / ≤ 10,000 character); R15 armature, Walk/Run/Swing clips; export FBX; `asset_converter.py convert --budget weapon`; vision QA; fix flips; re-render until PASS. Static world geometry follows `skills/07-map-building/` (site plan, modular kit, Z-fight sweep).
4. **Import**: `asset_converter.py convert knight.fbx --enqueue` with the bridge running → Studio auto-imports under `ReplicatedStorage.Imported`; bind `Animation` objects via the staged payload + Animation Clip Editor (one-time publish), then `Animator:LoadAnimation`.
5. **UI** (`skills/04-ui-designer`): write the HTML/CSS mock first (`html-css-first-workflow.md`), screenshot it (the SSIM baseline); generate UI textures (`ui-texturing-guide.md` + `make_texture.py`); self-prompt to `layout.json`; `convert.py`; drop into `StarterGui`; capture in Studio; `visual_validator.py --mode ssim` vs the mock; iterate to ≥ 0.85.
6. **Verify**: `npm test`; dispatch `playtester` for the Studio matrix (two-client replication, rate-limit spam on `Attack`, 10-min soak, mobile-emulator pass); `vision-qa` judges renders/captures; `reviewer` signs off vs the brief. Fresh context for each — builder never self-approves (`skills/08-orchestration/`).
7. **Ship**: place file saved; assets uploaded only after **explicit user confirmation**; release notes listing asset ids and the manifest hashes.

---

## Security model

- **The bridge binds to `127.0.0.1` only.** It never exposes a routable port. If you need Studio on another machine, rethink — do not bind `0.0.0.0`.
- **No credentials in this repo, ever.** Roblox asset upload uses the user's own Studio session.
- **Server authority always.** Clients send intents; servers decide outcomes. Every remote in the templates is type-checked, range-checked, and rate-limited. Server-side checklist: `skills/01-luau-mastery/03-client-server-replication.md`.
- **DataStores**: writes only from server, `UpdateAsync` with backoff; never `SetAsync` loops.
- **User text** → `TextService:FilterStringAsync` before display. No exceptions.
- **Installer `--dry-run` first** on shared machines; the plugin goes only into the current user's Studio plugins folder.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `pip install` blocked (PEP 668) | Use a venv: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` |
| `python3 tests/test_asset_pipeline.py` → `ModuleNotFoundError: numpy` | You ran system Python; use `.venv/bin/python` or activate the venv |
| Bridge widget says "unreachable" | `python3 tools/importer-bridge/asset_converter.py serve --port 45771` — and enable **Allow HTTP Requests** |
| Plugin not in Studio | Restart Studio; confirm plugins folder (`%LOCALAPPDATA%\Roblox\Plugins` / `~/Documents/Roblox/Plugins`); re-run installer |
| `CreateMeshPartAsync failed` | Loopback URL rejected on old Studio builds; update Studio; confirm bridge `/file/<artifact>` works via `curl` |
| Mesh imports on its side / wrong scale | Mini Blender exports FBX in centimeters; manifest `Scale=0.01`; plugin normalizes — verify `Scale` attribute on the imported Model |
| glTF bounds are `0..0` | Accessor missing `min/max` and BIN chunk unreadable (truncated export) — re-export; converter tolerates but hull falls back to AABB |
| `overBudget: true` | `mini-blender decimate <obj> --ratio ...`; re-run converter with the right `--budget` |
| SSIM stuck < 0.85 | Read `worstRegions` in the report — fix **one** lever per iteration (anchor → font → nine-slice → padding → color), re-capture between each |
| `TestService`/`luau` parser missing | Lexical checks still run; install the [Luau CLI](https://github.com/luau-lang/luau) for full parse validation |

---

## FAQ

**Does this require Mini Blender specifically?** No — any tool emitting OBJ/glTF/GLB works, but Mini Blender is the supported path (deterministic, scriptable, headless renders for vision QA).

**Can the agent upload assets to Roblox by itself?** It can prepare everything; it cannot and must not complete catalog uploads without explicit user confirmation (`.opencode/config.json` → `permissions.assetUpload = manual-confirm`).

**Can the agent copy a style it saw in a video?** Yes — explicitly authorized, under §8 Reference Replication Policy in `.opencode/agent-rules.md`: the reference must match the written brief, style/technique/composition may be replicated, protected assets/logos may not be re-published, SSIM gates apply (≥ 0.75 donor / ≥ 0.85 for 1:1), and every donor goes in `docs/research/reference-log.md`.

**Why not Rojo?** The bridge is Studio-native and requires no external sync tool; Rojo users can still use this repo — skills and templates are file layouts, not a sync mandate. If you prefer rojo, mirror `skills/*/src` into your `default.project.json` tree.

**Why is binary FBX "copied un-analyzed"?** Parsing binary FBX correctly needs the FBX SDK; pretending to parse it produces confident garbage. Export glTF (best fidelity incl. skins) or OBJ instead.

**Will this work in other agent runtimes?** Yes — the skills are plain Markdown loaded in dependency order; `.opencode/config.json` is OpenCode-specific, everything else is portable.

---

## Contributing & versioning

Semver (`package.json`). Keep `.opencode/config.json` version and `requirements.txt` lower bounds in sync with reality. Any change to `tools/` must keep `python3 tests/test_asset_pipeline.py` green; any new `.luau` must pass `tests/test_luau_compilation.sh`. Skill files must be actionable specification prose, not vibes — if a step can't be executed and verified, rewrite it.

## License

MIT — see [LICENSE](LICENSE).
