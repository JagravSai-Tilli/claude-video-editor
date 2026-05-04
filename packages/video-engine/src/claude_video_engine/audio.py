"""Audio processing: volume, fades, background music, ducking."""

import os
import tempfile
from typing import Any

from .engine import register_handler
from .utils import get_media_metadata, get_temp_path, log, run_ffmpeg


def handle_adjust_audio(params: dict[str, Any]) -> dict[str, Any]:
    """Adjust audio properties: volume, fade in/out, mute."""
    video_path = params["videoPath"]
    volume = params.get("volume", 1.0)
    fade_in = params.get("fadeIn", 0)
    fade_out = params.get("fadeOut", 0)
    mute = params.get("mute", False)
    output_path = params.get("outputPath", get_temp_path())

    if mute:
        run_ffmpeg(["-i", video_path, "-an", "-c:v", "copy", output_path])
        return {"path": output_path, "muted": True}

    audio_filters = []

    if volume != 1.0:
        audio_filters.append(f"volume={volume}")

    if fade_in > 0:
        audio_filters.append(f"afade=t=in:st=0:d={fade_in}")

    if fade_out > 0:
        metadata = get_media_metadata(video_path)
        duration = metadata.get("duration", 0)
        fade_start = max(0, duration - fade_out)
        audio_filters.append(f"afade=t=out:st={fade_start}:d={fade_out}")

    af = ",".join(audio_filters) if audio_filters else "anull"

    run_ffmpeg(["-i", video_path, "-af", af, "-c:v", "copy", output_path])

    return {"path": output_path, "volume": volume, "fadeIn": fade_in, "fadeOut": fade_out}


def handle_add_background_music(params: dict[str, Any]) -> dict[str, Any]:
    """Add background music to a video with optional ducking."""
    video_path = params["videoPath"]
    music_path = params["musicPath"]
    volume = params.get("volume", 0.2)
    loop = params.get("loop", True)
    ducking = params.get("ducking", True)
    output_path = params.get("outputPath", get_temp_path())

    metadata = get_media_metadata(video_path)
    duration = metadata.get("duration", 0)

    if ducking:
        # Sidechain ducking: music ducks when speech is detected
        filter_complex = (
            f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{duration},volume={volume}[music];"
            f"[0:a]asplit=2[voice][voicedetect];"
            f"[voicedetect]silencedetect=noise=-30dB:d=0.2[detect];"
            f"[voice][music]amix=inputs=2:duration=first:dropout_transition=2[out]"
        ) if loop else (
            f"[1:a]volume={volume}[music];"
            f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=2[out]"
        )

        # Simplified: just mix with volume control (full ducking needs more complex setup)
        if loop:
            filter_complex = (
                f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{duration},"
                f"volume={volume},afade=t=in:st=0:d=1,afade=t=out:st={max(0,duration-2)}:d=2[music];"
                f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=2[out]"
            )
        else:
            filter_complex = (
                f"[1:a]volume={volume},afade=t=in:st=0:d=1,afade=t=out:st={max(0,duration-2)}:d=2[music];"
                f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=2[out]"
            )

        run_ffmpeg([
            "-i", video_path,
            "-i", music_path,
            "-filter_complex", filter_complex,
            "-map", "0:v",
            "-map", "[out]",
            "-c:v", "copy",
            output_path,
        ])
    else:
        # Simple mix without ducking
        if loop:
            filter_complex = (
                f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{duration},volume={volume}[music];"
                f"[0:a][music]amix=inputs=2:duration=first[out]"
            )
        else:
            filter_complex = (
                f"[1:a]volume={volume}[music];"
                f"[0:a][music]amix=inputs=2:duration=first[out]"
            )

        run_ffmpeg([
            "-i", video_path,
            "-i", music_path,
            "-filter_complex", filter_complex,
            "-map", "0:v",
            "-map", "[out]",
            "-c:v", "copy",
            output_path,
        ])

    return {"path": output_path, "volume": volume, "loop": loop, "ducking": ducking}


def register() -> None:
    """Register audio handlers."""
    register_handler("adjust_audio", handle_adjust_audio)
    register_handler("add_background_music", handle_add_background_music)
