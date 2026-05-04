"""Preview generation: storyboard, snapshots, waveform visualization."""

import math
import os
import struct
import subprocess
import tempfile
from typing import Any

from .engine import register_handler
from .utils import ensure_dir, get_media_metadata, image_to_base64, log, run_ffmpeg


def handle_render_preview(params: dict[str, Any]) -> dict[str, Any]:
    """Render a storyboard preview: extract keyframes, composite into grid."""
    video_path = params["videoPath"]
    num_frames = params.get("numFrames", 20)
    output_dir = params.get("outputDir", tempfile.mkdtemp())
    cols = params.get("cols", 5)

    metadata = get_media_metadata(video_path)
    duration = metadata.get("duration", 0)

    if duration <= 0:
        raise ValueError("Video has no duration")

    # Calculate timestamps for frame extraction
    timestamps = [duration * i / num_frames for i in range(num_frames)]

    # Extract frames
    frame_paths = []
    frames_dir = os.path.join(output_dir, "frames")
    ensure_dir(frames_dir)

    for i, ts in enumerate(timestamps):
        frame_path = os.path.join(frames_dir, f"frame_{i:03d}.jpg")
        run_ffmpeg([
            "-ss", str(ts),
            "-i", video_path,
            "-frames:v", "1",
            "-q:v", "2",
            "-vf", "scale=320:-1",
            frame_path,
        ])
        if os.path.exists(frame_path):
            frame_paths.append(frame_path)

    if not frame_paths:
        raise RuntimeError("Failed to extract any frames")

    # Composite into grid using Pillow
    from PIL import Image, ImageDraw, ImageFont

    rows = math.ceil(len(frame_paths) / cols)

    # Load first frame to get dimensions
    first_frame = Image.open(frame_paths[0])
    thumb_w, thumb_h = first_frame.size
    padding = 4
    label_height = 20

    grid_w = cols * (thumb_w + padding) + padding
    grid_h = rows * (thumb_h + padding + label_height) + padding

    storyboard = Image.new("RGB", (grid_w, grid_h), (30, 30, 30))
    draw = ImageDraw.Draw(storyboard)

    for i, fp in enumerate(frame_paths):
        row = i // cols
        col = i % cols
        x = col * (thumb_w + padding) + padding
        y = row * (thumb_h + padding + label_height) + padding

        try:
            img = Image.open(fp)
            img = img.resize((thumb_w, thumb_h))
            storyboard.paste(img, (x, y))

            # Add timestamp label
            ts = timestamps[i]
            label = f"{int(ts // 60):02d}:{ts % 60:05.2f}"
            draw.text((x + 2, y + thumb_h + 2), label, fill=(200, 200, 200))
        except Exception as e:
            log(f"Error processing frame {i}: {e}")

    # Save storyboard
    storyboard_path = os.path.join(output_dir, "storyboard.jpg")
    storyboard.save(storyboard_path, "JPEG", quality=85)

    # Clean up individual frames
    for fp in frame_paths:
        os.unlink(fp)
    os.rmdir(frames_dir)

    base64_image = image_to_base64(storyboard_path, "image/jpeg")
    file_size = os.path.getsize(storyboard_path)

    log(f"Storyboard generated: {len(frame_paths)} frames, {cols}x{rows} grid, {file_size} bytes")

    return {
        "image": base64_image,
        "mimeType": "image/jpeg",
        "path": storyboard_path,
        "frameCount": len(frame_paths),
        "grid": {"cols": cols, "rows": rows},
        "duration": duration,
        "fileSize": file_size,
    }


def handle_take_snapshot(params: dict[str, Any]) -> dict[str, Any]:
    """Take a single frame snapshot at a specific timestamp."""
    video_path = params["videoPath"]
    timestamp = params.get("timestamp", 0)
    output_dir = params.get("outputDir", tempfile.mkdtemp())
    max_width = params.get("maxWidth", 1280)

    ensure_dir(output_dir)
    snapshot_path = os.path.join(output_dir, f"snapshot_{timestamp:.2f}.jpg")

    run_ffmpeg([
        "-ss", str(timestamp),
        "-i", video_path,
        "-frames:v", "1",
        "-q:v", "2",
        "-vf", f"scale='min({max_width},iw)':-1",
        snapshot_path,
    ])

    if not os.path.exists(snapshot_path):
        raise RuntimeError(f"Failed to extract frame at {timestamp}s")

    base64_image = image_to_base64(snapshot_path, "image/jpeg")

    return {
        "image": base64_image,
        "mimeType": "image/jpeg",
        "path": snapshot_path,
        "timestamp": timestamp,
        "fileSize": os.path.getsize(snapshot_path),
    }


def handle_get_audio_waveform(params: dict[str, Any]) -> dict[str, Any]:
    """Generate an audio waveform visualization."""
    video_path = params["videoPath"]
    output_dir = params.get("outputDir", tempfile.mkdtemp())
    width = params.get("width", 1200)
    height = params.get("height", 200)

    ensure_dir(output_dir)

    # Extract raw audio
    raw_path = os.path.join(output_dir, "audio_raw.raw")
    run_ffmpeg([
        "-i", video_path,
        "-ac", "1",           # mono
        "-ar", "8000",        # 8kHz sample rate (enough for visualization)
        "-f", "f32le",        # 32-bit float little-endian
        "-acodec", "pcm_f32le",
        raw_path,
    ])

    if not os.path.exists(raw_path) or os.path.getsize(raw_path) == 0:
        raise RuntimeError("Failed to extract audio")

    # Read raw audio data
    import numpy as np

    samples = np.fromfile(raw_path, dtype=np.float32)
    os.unlink(raw_path)

    if len(samples) == 0:
        raise RuntimeError("No audio samples extracted")

    # Compute RMS values for visualization
    chunk_size = max(1, len(samples) // width)
    rms_values = []
    for i in range(0, len(samples), chunk_size):
        chunk = samples[i:i + chunk_size]
        rms = float(np.sqrt(np.mean(chunk ** 2)))
        rms_values.append(rms)

    # Normalize
    max_rms = max(rms_values) if rms_values else 1.0
    if max_rms > 0:
        rms_values = [v / max_rms for v in rms_values]

    # Draw waveform using Pillow
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (width, height), (20, 20, 30))
    draw = ImageDraw.Draw(img)

    # Center line
    center_y = height // 2
    draw.line([(0, center_y), (width, center_y)], fill=(60, 60, 80), width=1)

    # Draw bars
    bar_width = max(1, width // len(rms_values))
    for i, rms in enumerate(rms_values[:width]):
        x = i * bar_width
        bar_height = int(rms * (height // 2 - 10))

        # Color gradient: green for quiet, yellow for medium, red for loud
        if rms < 0.3:
            color = (80, 200, 120)
        elif rms < 0.7:
            color = (240, 200, 60)
        else:
            color = (240, 80, 60)

        draw.rectangle(
            [x, center_y - bar_height, x + bar_width - 1, center_y + bar_height],
            fill=color,
        )

    waveform_path = os.path.join(output_dir, "waveform.png")
    img.save(waveform_path, "PNG")

    base64_image = image_to_base64(waveform_path, "image/png")

    return {
        "image": base64_image,
        "mimeType": "image/png",
        "path": waveform_path,
        "sampleCount": len(samples),
        "peakRms": float(max_rms),
        "fileSize": os.path.getsize(waveform_path),
    }


def register() -> None:
    """Register preview handlers."""
    register_handler("render_preview", handle_render_preview)
    register_handler("take_snapshot", handle_take_snapshot)
    register_handler("get_audio_waveform", handle_get_audio_waveform)
