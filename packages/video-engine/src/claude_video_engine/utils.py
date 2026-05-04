"""Utility functions for video processing."""

import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def log(message: str) -> None:
    """Log to stderr (stdout is reserved for JSON protocol)."""
    print(f"[video-engine] {message}", file=sys.stderr, flush=True)


def run_ffprobe(file_path: str) -> dict[str, Any]:
    """Run ffprobe and return parsed JSON output."""
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        file_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def get_media_metadata(file_path: str) -> dict[str, Any]:
    """Extract comprehensive metadata from a media file."""
    probe = run_ffprobe(file_path)
    fmt = probe.get("format", {})
    streams = probe.get("streams", [])

    video_stream = next((s for s in streams if s["codec_type"] == "video"), None)
    audio_stream = next((s for s in streams if s["codec_type"] == "audio"), None)

    metadata: dict[str, Any] = {
        "fileSize": int(fmt.get("size", 0)),
        "format": fmt.get("format_name", "unknown"),
        "duration": float(fmt.get("duration", 0)),
        "bitrate": int(fmt.get("bit_rate", 0)),
    }

    if video_stream:
        metadata.update({
            "width": int(video_stream.get("width", 0)),
            "height": int(video_stream.get("height", 0)),
            "codec": video_stream.get("codec_name", "unknown"),
            "fps": _parse_fps(video_stream.get("r_frame_rate", "0/1")),
        })

    if audio_stream:
        metadata.update({
            "audioCodec": audio_stream.get("codec_name", "unknown"),
            "sampleRate": int(audio_stream.get("sample_rate", 0)),
            "channels": int(audio_stream.get("channels", 0)),
        })

    return metadata


def _parse_fps(fps_str: str) -> float:
    """Parse FFmpeg fractional FPS string like '30000/1001'."""
    try:
        if "/" in fps_str:
            num, den = fps_str.split("/")
            return round(float(num) / float(den), 3)
        return float(fps_str)
    except (ValueError, ZeroDivisionError):
        return 0.0


def detect_media_type(file_path: str) -> str:
    """Detect media type from file extension and ffprobe."""
    ext = Path(file_path).suffix.lower()

    video_exts = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".flv", ".wmv"}
    audio_exts = {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a", ".wma"}
    image_exts = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff", ".svg"}
    font_exts = {".ttf", ".otf", ".woff", ".woff2"}

    if ext in video_exts:
        return "video"
    elif ext in audio_exts:
        return "audio"
    elif ext in image_exts:
        return "image"
    elif ext in font_exts:
        return "font"

    # Fallback: try ffprobe
    try:
        probe = run_ffprobe(file_path)
        streams = probe.get("streams", [])
        has_video = any(s["codec_type"] == "video" for s in streams)
        has_audio = any(s["codec_type"] == "audio" for s in streams)
        if has_video:
            return "video"
        elif has_audio:
            return "audio"
    except Exception:
        pass

    return "unknown"


def image_to_base64(file_path: str, mime_type: str = "image/jpeg") -> str:
    """Read an image file and return base64-encoded string."""
    with open(file_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def run_ffmpeg(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    """Run an FFmpeg command with standard flags."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + args
    log(f"Running: {' '.join(cmd)}")
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def get_temp_path(suffix: str = ".mp4") -> str:
    """Get a temporary file path."""
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    return path


def ensure_dir(path: str) -> str:
    """Ensure a directory exists, create if needed."""
    os.makedirs(path, exist_ok=True)
    return path
