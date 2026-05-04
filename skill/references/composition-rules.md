# Composition Rules

## Safe Zones

- **Action safe**: Inner 90% of frame (5% margin each side) — critical content here
- **Title safe**: Inner 80% of frame (10% margin each side) — all text here
- **Platform UI zones**: Additional margins per platform (see platform-specs.md)

## Rule of Thirds

Divide the frame into a 3x3 grid. Place key subjects at intersection points for visual interest. Dead-center framing is boring for most content.

## Visual Hierarchy

1. **Largest/boldest element** = Primary message (what you want them to read first)
2. **Medium element** = Supporting info (context, subtitle)
3. **Smallest element** = Tertiary info (timestamp, handle, hashtag)

## Text Placement Rules

- Never overlap with the speaker's face
- Prefer top or bottom third of the frame
- Left-align or center-align (never right-align for Western languages)
- Maximum 2 text elements visible at once

## Z-Pattern Reading

For multi-element layouts:
1. Primary info: top-left
2. Secondary info: top-right
3. Supporting: bottom-left
4. CTA/action: bottom-right

## Breathing Room

- Text padding: ≥16px from edges at 1080p
- Between text elements: ≥24px gap
- Text box margin from frame edge: ≥10% of frame width/height

## Contrast Requirements

- Text must be readable against ANY frame it appears over
- Always use outline (2px) OR background box OR drop shadow
- Test worst-case: white text on bright background, dark text on dark background
- When in doubt, use background box (most reliable)
