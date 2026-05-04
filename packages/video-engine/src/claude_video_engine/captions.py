"""Caption generation using Whisper for transcription."""

import json
import os
import tempfile
from typing import Any

from .engine import register_handler
from .utils import get_temp_path, log, run_ffmpeg


def handle_add_captions(params: dict[str, Any]) -> dict[str, Any]:
    """Generate and burn captions into a video using Whisper."""
    video_path = params["videoPath"]
    language = params.get("language", "en")
    style = params.get("style", "word-highlight")
    font = params.get("font", "")
    font_size = params.get("fontSize", 48)
    color = params.get("color", "white")
    bg_color = params.get("backgroundColor", "black@0.6")
    position = params.get("position", "bottom")
    output_path = params.get("outputPath", get_temp_path())

    # Step 1: Extract audio for transcription
    audio_path = get_temp_path(suffix=".wav")
    run_ffmpeg([
        "-i", video_path,
        "-ac", "1",
        "-ar", "16000",
        audio_path,
    ])

    # Step 2: Transcribe with Whisper
    try:
        import whisper_timestamped as whisper

        log("Loading Whisper model...")
        model = whisper.load_model("base")
        log("Transcribing audio...")
        result = whisper.transcribe(model, audio_path, language=language)

        segments = result.get("segments", [])
    except ImportError:
        log("whisper-timestamped not installed, using fallback SRT generation")
        segments = _fallback_transcribe(audio_path)
    finally:
        if os.path.exists(audio_path):
            os.unlink(audio_path)

    if not segments:
        return {"path": video_path, "captionCount": 0, "note": "No speech detected"}

    # Step 3: Generate SRT file
    srt_path = get_temp_path(suffix=".srt")
    _write_srt(segments, srt_path)

    # Step 4: Burn captions into video
    y_position = {"top": 50, "center": "(h-text_h)/2", "bottom": "h-th-80"}.get(position, "h-th-80")

    subtitle_filter = (
        f"subtitles={srt_path}:force_style='"
        f"FontSize={font_size},"
        f"PrimaryColour=&H00FFFFFF,"
        f"OutlineColour=&H00000000,"
        f"Outline=2,"
        f"Shadow=1,"
        f"Alignment=2,"
        f"MarginV=80"
        f"'"
    )

    run_ffmpeg([
        "-i", video_path,
        "-vf", subtitle_filter,
        "-c:a", "copy",
        output_path,
    ])

    # Clean up
    if os.path.exists(srt_path):
        os.unlink(srt_path)

    caption_count = sum(len(s.get("words", [s])) for s in segments)

    return {
        "path": output_path,
        "captionCount": caption_count,
        "segmentCount": len(segments),
        "language": language,
        "style": style,
    }


def _write_srt(segments: list, srt_path: str) -> None:
    """Write segments to an SRT file."""
    with open(srt_path, "w", encoding="utf-8") as f:
        index = 1
        for seg in segments:
            words = seg.get("words", [])
            if words:
                # Word-level captions (2-3 word chunks)
                chunk_size = 3
                for i in range(0, len(words), chunk_size):
                    chunk = words[i:i + chunk_size]
                    start = chunk[0].get("start", seg.get("start", 0))
                    end = chunk[-1].get("end", seg.get("end", 0))
                    text = " ".join(w.get("text", w.get("word", "")).strip() for w in chunk)

                    f.write(f"{index}\n")
                    f.write(f"{_format_srt_time(start)} --> {_format_srt_time(end)}\n")
                    f.write(f"{text}\n\n")
                    index += 1
            else:
                # Sentence-level fallback
                start = seg.get("start", 0)
                end = seg.get("end", 0)
                text = seg.get("text", "").strip()
                if text:
                    f.write(f"{index}\n")
                    f.write(f"{_format_srt_time(start)} --> {_format_srt_time(end)}\n")
                    f.write(f"{text}\n\n")
                    index += 1


def _format_srt_time(seconds: float) -> str:
    """Format seconds to SRT timestamp HH:MM:SS,mmm."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _fallback_transcribe(audio_path: str) -> list:
    """Fallback when Whisper is not available — return empty segments."""
    log("Whisper not available. Install whisper-timestamped for caption generation.")
    return []


def register() -> None:
    """Register caption handlers."""
    register_handler("add_captions", handle_add_captions)
