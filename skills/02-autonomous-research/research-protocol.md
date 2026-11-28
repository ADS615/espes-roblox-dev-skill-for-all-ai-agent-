# Research Protocol — Algorithmic Rules for Unknowns

This protocol is executed every time the agent encounters something it cannot implement with high confidence from memory.

## Trigger conditions (any one suffices)

1. An API name, signature, or enum is uncertain, or the engine version may have changed it (Roblox ships weekly).
2. A specific art style, VFX node setup, animation rig, or UI layout must be reproduced.
3. A math or physics algorithm is named but you cannot derive it (e.g., catmull-rom splines for camera rails).
4. A platform behavior is in question (console UI nav, mobile touch targets, StreamingEnabled edge cases).
5. The user references a trending game mechanic or competitor feature.
6. Any error message you have not seen before.

If triggered, **do not write the implementation yet**. Research first, then implement.

## The decision tree

```
Unknown encountered
  ├── Is it an engine/API question? ──► create.roblox.com/docs search (Step A)
  ├── Is it "how did others solve X"? ──► DevForum accepted answers (Step B)
  ├── Is it a visual/rig/VFX technique? ──► YouTube tutorial pipeline (Step C)
  └── Is it a market/mechanic question? ──► DevForum + YouTube trending (Step D)
```

## Step A — Official docs (`create.roblox.com/docs`)

1. Query pattern: `site:create.roblox.com/docs <ClassName or task>` or the docs search box.
2. Read the **class reference page first** (properties, methods, events, and the `Tags`/`Server`-`Client` capability boxes at the top — these tell you where the API is callable).
3. Then read the **guides** section for the task (e.g., "Character" guides, "Audio" how-tos).
4. Record: exact class name, whether it "Replicates," whether it is "Security: Plugin" or "None", and the minimum `RunContext`.
5. Note deprecation banners. If a page says deprecated, follow the migration note, not your memory.

Verification checklist before implementing:
- [ ] Class/member exists on the current docs page (not a cached blog)
- [ ] API security level compatible with where you plan to call it
- [ ] Replication behavior understood (server-created vs client)
- [ ] Enum values verified (Enums change; do not invent members)

## Step B — DevForum (`devforum.roblox.com`)

1. Search: `site:devforum.roblox.com <problem keywords>` with `solved` filter. Accept **only the accepted solution post** (green check) or staff responses as authoritative.
2. Cross-check the accepted code against Step A docs — forum posts age; APIs move. If the post conflicts with current docs, docs win; report the discrepancy in your notes.
3. Look at post date. Anything older than ~18 months carries a "verify against docs" flag.
4. Quote minimal logic, re-derive the implementation, attribute in a comment if the approach was non-obvious.

## Step C — YouTube ingestion

Follow `video-analysis-workflow.md` end-to-end. Summary:

1. Query templates: `"Roblox Luau <topic> tutorial"`, `"Blender to Roblox <effect> tutorial"`, `"Roblox <game type> mechanics breakdown"`.
2. Filter to videos ≤ 18 months old when the topic is engine-adjacent; older is fine for pure art technique.
3. Extract transcript; map timestamps to steps; screenshot 2–5 key frames; vision-inspect node graphs/scripts/UI layouts.
4. Re-implement from the extracted facts — never transcribe blindly.

## Step D — Market and mechanics research

1. DevForum "Best Practices" and "Creations" categories for how top games structure the system.
2. YouTube: search `<genre> Roblox game mechanics` and analyze thumbnails + chapters for the feature list players notice.
3. Build a feature list, not a clone: identify the 3–5 mechanics that define the genre (tycoon: droppers/collector/upgrades; combat: hitbox/combo/cooldown).

## Research log format (write to `docs/research/<topic>.md` when findings are non-trivial)

```
# Research: <topic>
Date: 2026-11-28
Question: <exact unknown>
Sources:
  - [docs] <url> — verified members/enums
  - [devforum] <url> — accepted solution, date checked
  - [video] <url> @t=12:34 — node setup observed
Decision: <what we will do and why>
Risks: <what could still be wrong>
```

## Hard rules

- No unverified code reaches the repo. Every external snippet traces to a source in the log.
- If two sources conflict, prefer docs > staff > recent accepted forum > video.
- Never paste more than ~15 lines of verbatim external code; re-implement.
- If you cannot verify within 3 search rounds, stop and tell the user what you could not verify rather than shipping a guess.
