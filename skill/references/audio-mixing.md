# Audio Mixing Guide

## Loudness Standards

| Target | Value | Use |
|--------|-------|-----|
| Streaming standard | -14 LUFS | YouTube, Instagram, TikTok |
| Dialogue peak | -12 to -6 dBFS | Speech should be clear and present |
| Dialogue average | -18 dBFS | Comfortable listening level |
| Music bed (under speech) | -30 to -20 dBFS | Background, not competing |
| Music bed (standalone) | -12 to -8 dBFS | When no speech is playing |

## Ducking Parameters

When speech is detected, music should duck:
- **Duck amount**: 6-12 dB reduction
- **Attack time**: 200ms (how fast music drops)
- **Release time**: 500ms (how fast music returns)
- **Threshold**: -30 dBFS (what level triggers ducking)

## Fade Rules

- **Fade in at start**: 0.5-1s (never start abruptly)
- **Fade out at end**: 1-2s (smooth ending)
- **Cross-fade between audio**: 0.3-0.5s overlap
- **No abrupt starts or stops** — every audio transition should be smooth

## Sound Effects Timing

Sound effects should lead the visual by 1-2 frames. The human brain processes audio faster than video, so syncing them perfectly feels "late" to the viewer.

## Clipping Prevention

- **Peak limiter**: Set at -1 dBFS
- **True peak**: Never exceed -0.5 dBFS
- **Headroom**: Leave 1-2 dB of headroom in the final mix
- **Check**: View waveform via `get_audio_waveform` — red zones indicate danger

## Silence Rules

- No unintentional silence > 0.5s
- Intentional pauses: max 1.5s
- Fill silence with room tone or music bed
- Dead air at the end is worse than dead air in the middle
