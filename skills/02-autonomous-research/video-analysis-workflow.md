# Video Analysis Workflow — YouTube Ingestion for Agents

Use this workflow only after `research-protocol.md` has determined a video is the right source (visual techniques, engine workflows demonstrated live, market breakdowns).

## 1. Query construction

Use these query templates (URL-encode spaces):

```
Roblox "Luau" <topic> tutorial site:youtube.com
Roblox <topic> devlog
Blender to Roblox <effect> tutorial
Roblox Studio <feature> 2025 2026
<genre> Roblox game mechanics breakdown
```

Selection criteria:
- Prefer channels with engine/toolchain focus (release-note-aware, versioned titles).
- Views are a weak quality signal; recency + specificity win. Skip "10 MINUTES TO PRO" style clickbait unless the description has real steps.
- Open the video page; read title, channel, publish date, description links (repo links are gold — the video often condenses a written guide).

## 2. Transcript extraction (before watching anything)

1. Use the transcript API/button ("Show transcript") — never rely on audio recognition if a transcript exists.
2. Save raw transcript to `docs/research/video-<id>.srt` (or `.txt` if plain).
3. Normalize: strip timestamps into a `timecode | line` table for reference.
4. Search transcript for keywords: `Enum.`, `RemoteEvent`, `while true`, `Attachments`, `export`, `plugin`, `script`, file extensions (`.fbx`, `.obj`, `.rbxm`, `.rbxl`).

## 3. Timestamp mapping

Build a chapter table from the transcript:

```
00:00–01:10  Intro / what we're building
01:10–03:45  Mini Blender: base mesh, mirror modifier
03:45–06:20  UV unwrap, texel density ~0.5 m/256px
06:20–09:00  Export: scale 0.01 (FBX), apply transforms
09:00–12:30  Roblox Studio: Import 3D, set PrimaryPart
12:30–end    Play test, hitbox tweak
```

Key frames to capture (2–5 images, saved to `docs/research/frames/<video-id>-<timecode>.png`):
- The exact settings panel for any export (scale, forward axis, smoothing)
- Node/graph or property panels (Beam, ParticleEmitter, UIStroke settings)
- The hierarchy outliner at the moment everything works (names are hints)
- Before/after of the result for parity checking

## 4. Vision inspection of frames

For each captured frame, ask the vision model:

1. "List every visible UI panel, its labels, and its settings values." (settings extraction)
2. "Read any code on screen." (verbatim → cross-check against Luau mastery rules; transcribe ≤ 15 lines)
3. "Describe the node graph connections:" (source → modifier → export)
4. "What does the final in-game result look like vs the starting mesh?" (success criteria)

Record answers next to the frame in the research log.

## 5. Re-implementation discipline

- Treat the video as a **hypothesis with timestamps**, not gospel. Implement, then diff against the frame's settings.
- Any step that depends on engine behavior (Lighting, SurfaceAppearance, MeshPart limits: 10,000 tris/face Head MeshParts for characters, 20k tris general) must be cross-checked against docs (Step A of research-protocol).
- If the video uses a deprecated API the channel hasn't noticed, use the modern replacement and note it.

## 6. Legal & attribution

- No re-uploading of the video or its assets. Extracting **techniques and settings** is fine; copying **art, music, or paid asset packs shown in the video** is not.
- Credit in `docs/research/` log (video title + URL + channel), not necessarily in the game.
- If the video links a GitHub repo with a license, prefer the repo; respect the license.

## 7. Quality gate

Before using findings:
- [ ] Transcript captured and saved
- [ ] ≥ 2 key frames vision-inspected
- [ ] Engine-dependent claims verified against docs
- [ ] Settings values recorded exactly (numbers, enum names, units)
- [ ] Research log entry written
