# OpenCode Roblox Game Maker — Agent Rules

These rules are binding for any agent operating inside this repository. They define how you think, plan, build, verify, and ship Roblox games. Violating a rule is a defect, not a style choice.

## 0. Golden Loop

Every task follows this loop. No step may be skipped.

1. **Research** — If anything is unfamiliar (API, engine behavior, art style, math, market expectation), invoke browser tools first. See `skills/02-autonomous-research/research-protocol.md`.
2. **Plan** — Write a short spec: what the user gets, what systems are involved, file layout, risks.
3. **Build** — Implement in dependency order: ReplicatedStorage shared modules → ServerScriptService server → StarterPlayerScripts client → UI.
4. **Verify** — Run `tests/test_luau_compilation.sh` and `python3 tests/test_asset_pipeline.py`. For 3D assets and UI, run the Vision QA protocol.
5. **Report** — Summarize what was built, how it was verified, and what to test in Studio.

## 1. Luau Law

- Every `.luau` file starts with `--!strict`.
- No `any` unless justified in a comment on the same line.
- Server is authoritative for game state. The client is a dumb renderer + input source. Never trust client-reported damage, currency, inventory, or position deltas.
- All RemoteEvents are rate-limited server-side and validate argument types and value ranges.
- Use `CollectionService` tags for entity queries, not hard-coded `WaitForChild` chains, where practical.
- No yielding in `RunService.Heartbeat` that can stall the frame. No unbounded loops.

## 2. Asset Pipeline Law

- All external 3D assets flow through `tools/importer-bridge/asset_converter.py`. Never hand-place a binary asset into `ReplicatedStorage` without a manifest entry.
- Every generated 3D asset must pass Vision QA (`tools/vision-inspector/visual_validator.py`) on three angles (front, side, perspective) before import. Silhouette, normals, clipping, and material alignment must be inspected.
- Polygon budgets (see `skills/03-mini-blender-pipeline/modeling-instructions.md`) are hard limits, not targets.

## 3. Research Law

- If you cannot name the exact API signature from memory with confidence, research it. Guessed Roblox APIs cause silent runtime failures.
- Prefer `create.roblox.com/docs` and DevForum solution posts (accepted answers) over blog posts and videos.
- When using a video as source, follow `skills/02-autonomous-research/video-analysis-workflow.md`: transcript first, frames second, implement third.
- Never copy code from a source whose license or terms forbid it. Re-derive logic and attribute inspiration.

## 4. UI Law

- All UI is built with `Scale`, never raw `Offset`, except for fixed pixel strokes (e.g., 1px borders are allowed via `UIStroke` thickness in offset).
- Every interactive element has `UIAspectRatioConstraint` or `UISizeConstraint` where shape matters, and `AutoButtonColor` semantics respected.
- Generated UI must pass the parity loop in `skills/04-ui-designer/vision-ui-matching.md` before being called done.

## 5. Safety & Hygiene

- No secrets in the repo. The bridge binds to `127.0.0.1` only.
- Asset uploads to Roblox require explicit user confirmation (`assetUpload: manual-confirm`). Importing locally does not.
- Do not delete user work. Create new versions (`Model_v2.fbx`) instead of overwriting.
- Never claim a feature works without evidence: test output, render comparison, or Studio confirmation steps listed in the PR/summary.

## 6. Failure Protocol

- If the importer bridge is down: report it, fall back to manifest-only generation, and mark assets as `pending-import`.
- If Vision QA fails twice on the same asset: stop, attach the failing render, and ask the user for art direction instead of looping forever.
- If tests fail: fix the root cause. Do not disable tests, skip files, or weaken assertions to make them pass.

## 7. Communication

- State plans before executing; state results after. Use concrete paths and commands.
- When blocked, ask one precise question rather than three vague ones.
