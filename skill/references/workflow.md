# 10-Phase Editing Workflow

## Phase 1: DISCOVERY
Interrogate the user to understand the project:
- What footage do you have?
- What story/message?
- What platform? (Instagram Reels, TikTok, YouTube Shorts, etc.)
- What mood/tone?
- What target duration?
- Any specific style preferences?

Check EDITOR_MEMORY.md for learned preferences. Pre-fill answers where possible.

Lock requirements into PROJECT.md.

## Phase 2: FOOTAGE ANALYSIS
Understand the raw material before editing:
- Import all assets via `import_media`
- `take_snapshot` at 0%, 25%, 50%, 75% of each video
- Identify key moments, speakers, scene changes
- Assess technical quality (resolution, lighting, audio quality)
- Decide what to keep, what to cut

## Phase 3: ROUGH CUT
Structure first — don't worry about polish:
- Select best segments based on content/story
- Arrange in narrative order
- `trim_clip` / `cut_clip` / `merge_clips` to build skeleton
- Target: within 20% of target duration

## Phase 4: FINE CUT
Precision editing:
- Tighten timing on each cut
- Apply J-cuts and L-cuts where appropriate
- Ensure hook exists in first 3 seconds
- Apply editing rules from editing-rules.md
- Target: exact target duration

## Phase 5: TRANSITIONS
Add movement between scenes:
- Hard cut: same location/speaker, within-scene (90% of cuts)
- AI transition: major scene/topic change (2-3 per video max)
- Basic crossfade: gentle mood shift (1-2 per video)
- NEVER over-transition — most cuts should be hard cuts

## Phase 6: COLOR & VISUAL
Polish the look:
- Apply base color grade per PROJECT.md color profile
- Ensure consistency across all scenes
- Apply filters if appropriate (subtle, never heavy-handed)
- Check exposure, white balance, saturation per scene

## Phase 7: TEXT & OVERLAYS
Add information layers:
- Title card (if needed): first 1-2 seconds
- Lower thirds for speakers/names
- CTA in final 3-5 seconds
- All text within safe zone (inner 80% of frame)

## Phase 8: AUDIO
Sound design:
- Normalize voice/dialogue to -14 LUFS
- Add background music at 15-25% of voice level
- Apply ducking: music drops during speech
- Fade in: 0.5-1s at start
- Fade out: 1-2s at end
- Check for clipping, silence, inconsistency

## Phase 9: CAPTIONS
Accessibility and engagement:
- Generate captions via `add_captions`
- Style: bold sans-serif, minimum 48px at 1080p
- Position: bottom-center with semi-transparent background
- Timing: match speech exactly, 2-3 word chunks

## Phase 10: REVIEW & ITERATE
Quality assurance:
1. `render_preview` → see storyboard
2. `review_edit` → get 5-dimension scores
3. For each dimension < 8.0: read notes, apply targeted fix
4. Re-render and re-review until all pass (max 3 iterations)
5. Present final storyboard + score report to user
6. On user approval: `export_video` + `save_memory`
