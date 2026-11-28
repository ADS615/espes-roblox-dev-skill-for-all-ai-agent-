# Subagent Fidelity & Playtest Protocol — Nobody Grades Their Own Homework

This skill forces correct separation of duties when the agent builds anything non-trivial (any 3D asset, any screen, any map, any game system). It defines the subagent roster, the mandatory hand-offs, and the exact fidelity + playtest evidence required at each gate.

## Roster (configured in `.opencode/config.json` → `agents`)

| Subagent | Mode | Writes files? | Job |
|---|---|---|---|
| `planner` | read-only | No | Produces the build plan (`BUILD_PLAN.md`, `SITE_PLAN.md`, UI spec). Never builds. |
| `builder` | write | Yes | Implements the plan exactly. Cannot approve its own output. |
| `vision-qa` | read + bash + vision | No | Fresh-context visual judge: renders vs checklist/reference; SSIM/IoU/silhouette scores |
| `playtester` | read + bash | No | Fresh-context playtest runner: Studio matrix, soak, mobile, stress; reports repro steps |
| `reviewer` | read + vision | No | Final fidelity gate vs brief + logged references; sign-off or rejection with reasons |

"Fresh context" means the subagent receives ONLY: the artifact (paths/renders/captures), the checklist, and the reference (if any). It does not see the builder's reasoning — that's the point; builders rationalize.

## The mandatory hand-off map

```
brief ──► planner ──► BUILD_PLAN / SITE_PLAN / UI spec ──► (user or reviewer sanity check)
                                                            │
              ┌─────────────────────────────────────────────▼─────────────┐
              │ builder implements (Mini Blender / Luau / HTML-CSS / gen)  │
              └─────────────────────────────────────────────┬─────────────┘
                                                            ▼
                                              vision-qa (fresh context)
                                              - renders + checklist/ref
                                              - scores: SSIM/IoU/pass-fail items
                                                            │
                              ┌──────────── PASS ───────────┤──────── FAIL ───┐
                              ▼                             ▼                 │
                        playtester                     builder fixes          │
                        - Studio matrix                 (max 2 rounds)        │
                        - repro steps                   then escalate ───────►│
                              │                             │                 │
                              ▼                             ▼                 ▼
                         reviewer ──► sign-off or rejection (2 FAILs → user)  │
```

## Fidelity checks — what "matches" means, quantified

| Artifact | Gate A (builder self-check, required but not sufficient) | Gate B (vision-qa) | Gate C (reviewer) |
|---|---|---|---|
| 3D asset | renders 3 angles exist; tri count printed | silhouette pass + normals clean + no clipping; parity vs three.js sketch ≥ 0.90 | matches plan & brief |
| VFX mesh/flipbook | emits ≤ budget particles | no black backfaces; readable at gameplay distance; QA vs sketch | matches intended effect class |
| UI screen | opens in Studio | SSIM ≥ 0.85 vs HTML mock (1:1) or ≥ 0.75 (style donor); edge slice clean | hierarchy obvious without reading |
| Map zone | Eye-height screenshots exist | no coplanar shimmer (grazing sweep), no floats, paths ≥ 4 studs clear | matches SITE_PLAN zones & landmark |
| Game system | `npm test` green | n/a — playtester instead | mechanics match brief |

Reference-match gate (when replicating a style donor): the vision-qa subagent additionally scores the candidate against `docs/research/frames/<donor>.png`. ≥ 0.75 SSIM proves stylistic affinity; ≥ 0.85 for explicit 1:1. Anything below after 2 rounds → ask the user whether the target is still "match the reference" or "inspire loosely" — do not silently downgrade the bar.

## Playtest matrix (playtester subagent, in order)

1. **Static pass** — clean place open, Output window open; zero errors/warnings (any `Content provider failed` for shipped assets = fail).
2. **Two-client pass** — Start Server + 2 clients; verify replication symmetry (damage/economy/UI state identical on both).
3. **Solo death/respawn loop** — 5 cycles; no leaks (`gcinfo()` stable), no lingering VFX parts.
4. **Input abuse pass** — In the client console, fire remotes at 10× legal rate; server must drop/reject; no errors, no free damage/currency (audit the server log line).
5. **Mobile profile pass** — Studio device emulator (or phone if available): touch targets ≥ 44 px, layout per 6-device matrix, HUD legible.
6. **Soak** — 10 minutes idle + active play; memory growth < 20%; no hitches on zone transitions.
7. **Stress** — spawn 100 collectible drops / 50 NPCs / 30 simultaneous VFX; FPS ≥ 30 on mid-tier profile; note the exact count where it dips.
8. **Persistence** (if DataStore wired) — save → leave → rejoin; state restored; version field respected.

Report format (playtester returns exactly this):

```
VERDICT: PASS | FAIL
ENV: Studio <version>, place <name>, clients: 2, device profile: desktop+phone-emulator
FINDINGS:
  1. [repro] Steps... [expected] ... [actual] ... [severity: blocker|major|minor]
EVIDENCE: screenshot paths, Output excerpt lines (≤ 10), gcinfo before/after
```

Blocker or ≥ 2 majors = FAIL. Minors go to the issue list with repro steps; builder fixes; playtester re-runs only affected steps.

## Orchestration pseudocode (OpenCode agents)

```
plan = planner.run(brief)                       # BUILD_PLAN.md / SITE_PLAN.md / UI spec
assert plan.exists()
builder.run(plan)                               # implements
r = vision_qa.run(artifact=paths, checklist=QA_CHECKLIST[type], reference=ref_or_none)
if r.status == FAIL:
    builder.fix(r.findings); r = vision_qa.run(...)   # max 2 rounds
if r.status == FAIL: escalate_to_user(r)              # never loop forever
p = playtester.run(place, MATRIX)                # fresh context
if p.has_blockers(): builder.fix(p.findings); p = playtester.run(place, AFFECTED_ONLY)
reviewer.run(deliverable, brief, reference_log)  # sign-off or rejection with reasons
report(all_evidence)                             # hashes, scores, repro steps
```

## Rules that are not negotiable

1. Builder never writes `VERDICT` — only qa/playtester/reviewer do.
2. QA subagents get no write access (`permissions.edit/write: deny`). Their value is independence.
3. Every FAIL finding carries repro steps or coordinates — "looks off" is rejected as a finding.
4. Two failed rounds on the same gate → escalate with both report sets; do not attempt a third silent iteration.
5. Evidence is attached to the PR/summary: test output, SSIM numbers, playtest report, reference-log entry.

## Cost discipline

Cheap order: builder self-check → vision-qa (minutes) → playtester (5–15 min Studio) → reviewer (fast read). Don't burn playtester time on an asset that hasn't passed vision-qa. Don't burn reviewer time on a system that fails `npm test`.
