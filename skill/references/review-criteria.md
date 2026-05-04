# Review Scoring Rubrics

## Scoring Scale

Each dimension is scored 1-10. Overall must be ≥ 8.0 to pass.

---

## 1. Pacing (Weight: 0.25)

### 9-10: Excellent
Perfect rhythm. Hook grabs in first 2s. Every cut is motivated. Scene durations match mood perfectly. No dead spots. Energy builds appropriately.

### 7-8: Good
Hook exists but could be stronger. Mostly motivated cuts. 1-2 scenes slightly too long or short. Overall flow is engaging.

### 5-6: Mediocre
Hook is weak or arrives late. Multiple unmotivated cuts. Pacing feels uneven. Some dead spots where attention wanders.

### 3-4: Poor
No hook. Long static shots. Jarring jump cuts. Viewer would scroll past. No sense of rhythm.

### 1-2: Unwatchable
Random cuts. No structure. No timing awareness. Feels like raw footage with random slices.

### Fix Guide
- No hook → Move the most compelling moment to the first 2-3 seconds
- Scenes too long → Trim to core content, cut dead air
- Scenes too short → Merge related clips, let moments breathe
- No rhythm → Apply pacing formula for the target mood

---

## 2. Visual Consistency (Weight: 0.20)

### 9-10: Excellent
Consistent color temperature, exposure, and look across all scenes. Intentional grade applied. Professional appearance.

### 7-8: Good
Mostly consistent. 1-2 scenes slightly off in color or exposure. Easily fixable.

### 5-6: Mediocre
Noticeable color shifts between scenes. Some under/overexposed frames. Inconsistent white balance.

### 3-4: Poor
Major exposure problems. Random color temperature shifts. Looks unedited.

### 1-2: Unwatchable
Extreme over/underexposure. Wildly different looks between shots. Color shifts on every cut.

### Fix Guide
- Color temperature shifts → Apply matching color_grade to off scenes
- Underexposed → Increase brightness on affected clips
- Overexposed → Decrease brightness, increase contrast slightly
- Inconsistent look → Apply same base grade to all clips

---

## 3. Audio Quality (Weight: 0.20)

### 9-10: Excellent
Clean levels (-14 LUFS). No clipping. Music ducked perfectly during speech. Smooth fades. No unintentional silence.

### 7-8: Good
Generally clean. Minor level inconsistencies. Music slightly too loud in 1-2 spots.

### 5-6: Mediocre
Noticeable level jumps. Some clipping. Music competes with speech. Awkward silence gaps.

### 3-4: Poor
Significant clipping. Audio too quiet or too loud. No ducking. Jarring silence.

### 1-2: Unwatchable
Severely clipped/distorted. Inaudible speech. Deafening music over dialogue.

### Fix Guide
- Clipping → Reduce volume to 0.8-0.9x, or adjust_audio with lower volume
- Too quiet → Normalize volume up
- Music too loud → Reduce music volume to 15-20% of speech level
- Silence gaps → Trim silence or add background music
- Level jumps → Apply consistent volume across all clips

---

## 4. Composition (Weight: 0.15)

### 9-10: Excellent
All text in safe zones. Clear visual hierarchy. No overlapping elements. Readable against all backgrounds.

### 7-8: Good
Text mostly in safe zones. Minor positioning issues. Readable.

### 5-6: Mediocre
Some text near edges. Overlapping elements. Occasional readability issues.

### 3-4: Poor
Text outside safe zones. Overlapping with face/subject. Hard to read.

### 1-2: Unwatchable
Text cut off by platform UI. Completely illegible. Chaotic layout.

### Fix Guide
- Text outside safe zone → Reposition to inner 80% of frame
- Overlapping text → Stagger timing or change positions
- Text too small → Increase to minimum 48px at 1080p
- Poor readability → Add background box or outline

---

## 5. Platform Compliance (Weight: 0.20)

### 10: Perfect
Exact platform specs: correct resolution, aspect ratio, duration, file size, codec.

### 7-9: Minor Issues
Slightly off on one spec. Easily fixable with crop_resize or trim.

### 4-6: Significant Issues
Wrong aspect ratio or resolution. Duration significantly over limit.

### 1-3: Non-Compliant
Wrong resolution, aspect ratio, AND duration. Would be rejected by platform.

### Fix Guide
- Wrong resolution → crop_resize to target dimensions
- Wrong aspect ratio → crop_resize with target aspectRatio
- Duration exceeded → Trim content, tighten cuts
- File too large → Export at lower quality or reduce duration
