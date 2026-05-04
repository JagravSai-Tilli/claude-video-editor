"""Review system: 5-dimension quality scoring for video edits."""

import os
import subprocess
import tempfile
from typing import Any

from .engine import register_handler
from .utils import get_media_metadata, log, run_ffmpeg


def handle_review_edit(params: dict[str, Any]) -> dict[str, Any]:
    """Run 5-dimension quality review on a rendered video."""
    video_path = params["videoPath"]
    target_platform = params.get("targetPlatform", "custom")
    max_duration = params.get("maxDuration", 60)
    text_overlays = params.get("textOverlays", [])

    metadata = get_media_metadata(video_path)
    duration = metadata.get("duration", 0)

    pacing = _score_pacing(video_path, duration, max_duration)
    visual = _score_visual_consistency(video_path, duration)
    audio_score = _score_audio(video_path)
    composition = _score_composition(text_overlays, metadata)
    compliance = _score_platform_compliance(metadata, target_platform, max_duration)

    # Weighted overall score
    weights = {
        "pacing": 0.25,
        "visual": 0.20,
        "audio": 0.20,
        "composition": 0.15,
        "compliance": 0.20,
    }

    overall = (
        pacing["score"] * weights["pacing"]
        + visual["score"] * weights["visual"]
        + audio_score["score"] * weights["audio"]
        + composition["score"] * weights["composition"]
        + compliance["score"] * weights["compliance"]
    )

    passed = overall >= 8.0 and all(
        d["score"] >= 6.0
        for d in [pacing, visual, audio_score, composition, compliance]
    )

    return {
        "pacing": pacing,
        "visual": visual,
        "audio": audio_score,
        "composition": composition,
        "compliance": compliance,
        "overall": round(overall, 1),
        "passed": passed,
        "weights": weights,
    }


def _score_pacing(video_path: str, duration: float, max_duration: float) -> dict[str, Any]:
    """Score pacing using scene detection."""
    base = 8.0
    penalties = []
    notes = []

    # Detect scene changes using FFmpeg
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "quiet",
                "-f", "lavfi",
                "-i", f"movie={video_path},select=gt(scene\\,0.3)",
                "-show_entries", "frame=pts_time",
                "-print_format", "json",
            ],
            capture_output=True, text=True, timeout=60,
        )

        import json
        probe_data = json.loads(result.stdout) if result.stdout.strip() else {}
        frames = probe_data.get("frames", [])
        scene_times = [float(f.get("pts_time", 0)) for f in frames if "pts_time" in f]
    except Exception as e:
        log(f"Scene detection failed: {e}")
        scene_times = []
        notes.append("Scene detection failed; using default scoring")

    # Calculate scene durations
    all_times = [0.0] + scene_times + [duration]
    scene_durations = [all_times[i + 1] - all_times[i] for i in range(len(all_times) - 1)]

    # Check for hook in first 3 seconds
    if not scene_times or scene_times[0] > 3.0:
        penalties.append({"reason": "No hook in first 3 seconds", "amount": 1.0})
        notes.append("Missing hook: first scene change after 3s or no scene changes detected")

    # Check for overly long scenes
    long_scenes = [d for d in scene_durations if d > 8.0]
    for d in long_scenes[:4]:
        penalties.append({"reason": f"Scene too long: {d:.1f}s", "amount": 0.5})
    if long_scenes:
        notes.append(f"{len(long_scenes)} scene(s) longer than 8s")

    # Check for overly short scenes
    short_scenes = [d for d in scene_durations if d < 0.3]
    for d in short_scenes[:5]:
        penalties.append({"reason": f"Scene too short: {d:.2f}s (jump cut?)", "amount": 0.3})
    if short_scenes:
        notes.append(f"{len(short_scenes)} scene(s) shorter than 0.3s (possible jump cuts)")

    # Duration variance
    if scene_durations:
        import statistics
        try:
            cv = statistics.stdev(scene_durations) / statistics.mean(scene_durations) if statistics.mean(scene_durations) > 0 else 0
            if cv > 1.5:
                penalties.append({"reason": "High duration variance between scenes", "amount": 1.0})
                notes.append("Scene durations are highly inconsistent")
        except statistics.StatisticsError:
            pass

    total_penalty = min(sum(p["amount"] for p in penalties), 5.0)
    score = max(1.0, base - total_penalty)

    return {
        "score": round(score, 1),
        "weight": 0.25,
        "notes": notes,
        "penalties": penalties,
        "sceneCount": len(scene_durations),
        "sceneDurations": [round(d, 2) for d in scene_durations],
    }


def _score_visual_consistency(video_path: str, duration: float) -> dict[str, Any]:
    """Score visual consistency by analyzing frame brightness and color."""
    base = 9.0
    penalties = []
    notes = []

    # Extract frames every 2 seconds
    interval = 2.0
    num_frames = max(2, int(duration / interval))

    frame_stats = []
    tmp_dir = tempfile.mkdtemp()

    try:
        for i in range(num_frames):
            ts = i * interval
            frame_path = os.path.join(tmp_dir, f"vis_{i:03d}.jpg")
            run_ffmpeg([
                "-ss", str(ts),
                "-i", video_path,
                "-frames:v", "1",
                "-vf", "scale=160:-1",
                "-q:v", "5",
                frame_path,
            ])

            if os.path.exists(frame_path):
                try:
                    from PIL import Image
                    import numpy as np

                    img = Image.open(frame_path).convert("RGB")
                    pixels = np.array(img)

                    brightness = float(np.mean(pixels))
                    r_mean = float(np.mean(pixels[:, :, 0]))
                    g_mean = float(np.mean(pixels[:, :, 1]))
                    b_mean = float(np.mean(pixels[:, :, 2]))

                    frame_stats.append({
                        "timestamp": ts,
                        "brightness": brightness,
                        "r": r_mean,
                        "g": g_mean,
                        "b": b_mean,
                    })
                except Exception as e:
                    log(f"Error analyzing frame at {ts}s: {e}")
                finally:
                    os.unlink(frame_path)
    finally:
        try:
            os.rmdir(tmp_dir)
        except OSError:
            pass

    if len(frame_stats) < 2:
        notes.append("Not enough frames to analyze visual consistency")
        return {"score": base, "weight": 0.20, "notes": notes, "penalties": penalties}

    import numpy as np

    brightnesses = [s["brightness"] for s in frame_stats]
    brightness_std = float(np.std(brightnesses))

    # Check for under/overexposed frames
    for s in frame_stats:
        if s["brightness"] < 30:
            penalties.append({"reason": f"Underexposed frame at {s['timestamp']:.1f}s", "amount": 1.0})
        elif s["brightness"] > 240:
            penalties.append({"reason": f"Overexposed frame at {s['timestamp']:.1f}s", "amount": 1.0})

    # Check brightness consistency
    if brightness_std > 40:
        penalties.append({"reason": f"High brightness variance (std={brightness_std:.1f})", "amount": 1.5})
        notes.append("Brightness varies significantly across scenes")

    # Check color histogram jumps between adjacent frames
    jump_count = 0
    for i in range(1, len(frame_stats)):
        prev = frame_stats[i - 1]
        curr = frame_stats[i]
        color_diff = abs(prev["r"] - curr["r"]) + abs(prev["g"] - curr["g"]) + abs(prev["b"] - curr["b"])
        if color_diff > 60:
            jump_count += 1
            if jump_count <= 4:
                penalties.append({
                    "reason": f"Color jump between {prev['timestamp']:.1f}s and {curr['timestamp']:.1f}s",
                    "amount": 0.5,
                })

    if jump_count > 0:
        notes.append(f"{jump_count} color inconsistencies detected between adjacent frames")

    total_penalty = min(sum(p["amount"] for p in penalties), 5.0)
    score = max(1.0, base - total_penalty)

    return {
        "score": round(score, 1),
        "weight": 0.20,
        "notes": notes,
        "penalties": penalties,
        "brightnessStd": round(brightness_std, 1),
        "frameCount": len(frame_stats),
    }


def _score_audio(video_path: str) -> dict[str, Any]:
    """Score audio quality by analyzing levels, clipping, and silence."""
    base = 10.0
    penalties = []
    notes = []

    # Extract raw audio
    tmp_raw = tempfile.mktemp(suffix=".raw")
    try:
        run_ffmpeg([
            "-i", video_path,
            "-ac", "1",
            "-ar", "16000",
            "-f", "f32le",
            "-acodec", "pcm_f32le",
            tmp_raw,
        ])

        if not os.path.exists(tmp_raw) or os.path.getsize(tmp_raw) == 0:
            notes.append("No audio stream found")
            return {"score": base, "weight": 0.20, "notes": notes, "penalties": penalties}

        import numpy as np

        samples = np.fromfile(tmp_raw, dtype=np.float32)

        if len(samples) == 0:
            notes.append("Empty audio stream")
            return {"score": base, "weight": 0.20, "notes": notes, "penalties": penalties}

        # Overall RMS in dBFS
        rms = float(np.sqrt(np.mean(samples ** 2)))
        rms_db = 20 * np.log10(rms + 1e-10)

        # Peak detection
        peak = float(np.max(np.abs(samples)))
        peak_db = 20 * np.log10(peak + 1e-10)

        # Clipping detection (samples at or near +/-1.0)
        clipping_samples = int(np.sum(np.abs(samples) > 0.99))
        clipping_ratio = clipping_samples / len(samples)

        if clipping_ratio > 0.01:
            penalties.append({"reason": f"Significant clipping detected ({clipping_ratio:.2%})", "amount": 3.0})
            notes.append("Audio clipping — peak limiter needed")
        elif clipping_ratio > 0.001:
            penalties.append({"reason": f"Minor clipping detected ({clipping_ratio:.4%})", "amount": 1.0})

        # Too quiet
        if rms_db < -30:
            penalties.append({"reason": f"Audio too quiet (RMS: {rms_db:.1f} dBFS)", "amount": 2.0})
            notes.append("Audio levels are very low — consider normalizing")

        # Too loud
        if rms_db > -3:
            penalties.append({"reason": f"Audio too loud (RMS: {rms_db:.1f} dBFS)", "amount": 1.5})
            notes.append("Audio levels are too high — risk of distortion")

        # Silence detection (chunks of >1s silence)
        chunk_size = 16000  # 1 second at 16kHz
        silence_count = 0
        for i in range(0, len(samples), chunk_size):
            chunk = samples[i:i + chunk_size]
            chunk_rms = float(np.sqrt(np.mean(chunk ** 2)))
            if chunk_rms < 0.001:
                silence_count += 1

        if silence_count > 0:
            penalty_amount = min(silence_count * 0.5, 2.0)
            penalties.append({"reason": f"{silence_count} silent segments (>1s each)", "amount": penalty_amount})
            notes.append(f"{silence_count} sections of silence detected")

        # Level consistency (RMS of 1-second chunks)
        chunk_rms_values = []
        for i in range(0, len(samples), chunk_size):
            chunk = samples[i:i + chunk_size]
            if len(chunk) >= chunk_size // 2:
                c_rms = float(np.sqrt(np.mean(chunk ** 2)))
                if c_rms > 0.001:  # Ignore silent chunks
                    chunk_rms_values.append(c_rms)

        if len(chunk_rms_values) > 2:
            level_std = float(np.std(chunk_rms_values))
            level_mean = float(np.mean(chunk_rms_values))
            if level_mean > 0 and level_std / level_mean > 0.8:
                penalties.append({"reason": "Inconsistent audio levels across segments", "amount": 1.0})
                notes.append("Audio levels vary significantly between segments")

    except Exception as e:
        log(f"Audio analysis error: {e}")
        notes.append(f"Audio analysis error: {str(e)}")
    finally:
        if os.path.exists(tmp_raw):
            os.unlink(tmp_raw)

    total_penalty = min(sum(p["amount"] for p in penalties), 6.0)
    score = max(1.0, base - total_penalty)

    return {
        "score": round(score, 1),
        "weight": 0.20,
        "notes": notes,
        "penalties": penalties,
    }


def _score_composition(text_overlays: list, metadata: dict[str, Any]) -> dict[str, Any]:
    """Score composition of text overlays and visual elements."""
    base = 10.0
    penalties = []
    notes = []

    if not text_overlays:
        notes.append("No text overlays to evaluate")
        return {"score": base, "weight": 0.15, "notes": notes, "penalties": penalties}

    width = metadata.get("width", 1920)
    height = metadata.get("height", 1080)

    safe_margin = 0.10  # 10% margin = inner 80% safe zone
    title_margin = 0.05  # 5% margin = inner 90% title safe

    for overlay in text_overlays:
        pos = overlay.get("position", {})
        x = pos.get("x", 0.5)
        y = pos.get("y", 0.5)

        # Check safe zone
        if x < safe_margin or x > (1 - safe_margin) or y < safe_margin or y > (1 - safe_margin):
            penalties.append({"reason": f"Text '{overlay.get('text', '')[:20]}...' outside safe zone", "amount": 1.0})
            notes.append(f"Text at ({x:.2f}, {y:.2f}) is outside the safe zone (inner 80%)")

        # Check font size
        size = overlay.get("size", 48)
        min_size = 36 if height >= 1920 else 24
        if size < min_size:
            penalties.append({"reason": f"Text too small: {size}px (min: {min_size}px)", "amount": 1.0})

    # Check for overlapping text (simplified check)
    if len(text_overlays) > 1:
        for i in range(len(text_overlays)):
            for j in range(i + 1, len(text_overlays)):
                a = text_overlays[i]
                b = text_overlays[j]
                a_pos = a.get("position", {})
                b_pos = b.get("position", {})

                # Check time overlap
                a_time = a.get("timeRange", {})
                b_time = b.get("timeRange", {})
                time_overlap = (
                    a_time.get("start", 0) < b_time.get("end", float("inf"))
                    and b_time.get("start", 0) < a_time.get("end", float("inf"))
                )

                # Check spatial proximity
                if time_overlap:
                    dist = abs(a_pos.get("y", 0) - b_pos.get("y", 0))
                    if dist < 0.1:
                        penalties.append({"reason": "Overlapping text elements", "amount": 0.5})

    total_penalty = min(sum(p["amount"] for p in penalties), 5.0)
    score = max(1.0, base - total_penalty)

    return {
        "score": round(score, 1),
        "weight": 0.15,
        "notes": notes,
        "penalties": penalties,
    }


def _score_platform_compliance(
    metadata: dict[str, Any], target_platform: str, max_duration: float
) -> dict[str, Any]:
    """Score compliance with platform specifications."""
    base = 10.0
    penalties = []
    notes = []

    platform_specs = {
        "instagram-reels": {"width": 1080, "height": 1920, "maxDuration": 90, "maxSize": 250 * 1024 * 1024},
        "tiktok": {"width": 1080, "height": 1920, "maxDuration": 60, "maxSize": 287 * 1024 * 1024},
        "youtube-shorts": {"width": 1080, "height": 1920, "maxDuration": 60, "maxSize": 256 * 1024 * 1024},
        "twitter": {"width": 1920, "height": 1080, "maxDuration": 140, "maxSize": 512 * 1024 * 1024},
        "youtube": {"width": 1920, "height": 1080, "maxDuration": float("inf"), "maxSize": 256 * 1024 * 1024 * 1024},
    }

    specs = platform_specs.get(target_platform)
    if not specs:
        notes.append(f"No platform specs for '{target_platform}', using custom defaults")
        return {"score": base, "weight": 0.20, "notes": notes, "penalties": penalties}

    # Resolution check
    vid_w = metadata.get("width", 0)
    vid_h = metadata.get("height", 0)
    if vid_w != specs["width"] or vid_h != specs["height"]:
        penalties.append({
            "reason": f"Wrong resolution: {vid_w}x{vid_h} (expected {specs['width']}x{specs['height']})",
            "amount": 3.0,
        })
        notes.append(f"Resolution mismatch: resize to {specs['width']}x{specs['height']}")

    # Aspect ratio check
    if vid_w > 0 and vid_h > 0:
        actual_ar = vid_w / vid_h
        expected_ar = specs["width"] / specs["height"]
        if abs(actual_ar - expected_ar) > 0.05:
            penalties.append({
                "reason": f"Wrong aspect ratio: {actual_ar:.2f} (expected {expected_ar:.2f})",
                "amount": 3.0,
            })

    # Duration check
    duration = metadata.get("duration", 0)
    if duration > specs["maxDuration"]:
        penalties.append({
            "reason": f"Duration {duration:.1f}s exceeds max {specs['maxDuration']}s",
            "amount": 2.0,
        })
        notes.append(f"Video is {duration - specs['maxDuration']:.1f}s too long")

    if duration > max_duration:
        penalties.append({
            "reason": f"Duration {duration:.1f}s exceeds target {max_duration}s",
            "amount": 2.0,
        })

    # File size check
    file_size = metadata.get("fileSize", 0)
    if file_size > specs["maxSize"]:
        penalties.append({
            "reason": f"File size {file_size / (1024*1024):.1f}MB exceeds max {specs['maxSize'] / (1024*1024):.0f}MB",
            "amount": 2.0,
        })

    total_penalty = min(sum(p["amount"] for p in penalties), 8.0)
    score = max(1.0, base - total_penalty)

    return {
        "score": round(score, 1),
        "weight": 0.20,
        "notes": notes,
        "penalties": penalties,
    }


def register() -> None:
    """Register review handlers."""
    register_handler("review_edit", handle_review_edit)
