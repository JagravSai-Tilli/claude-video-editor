"""AI-generated transitions via Replicate, Fal.ai, or FFmpeg fallback."""

import os
import tempfile
from typing import Any

from .engine import register_handler
from .utils import get_media_metadata, get_temp_path, image_to_base64, log, run_ffmpeg


# Provider registry
_providers: dict[str, dict[str, Any]] = {}


def _detect_providers() -> dict[str, dict[str, Any]]:
    """Detect available AI transition providers."""
    providers = {}

    # Replicate
    replicate_token = os.environ.get("REPLICATE_API_TOKEN")
    if replicate_token:
        try:
            import replicate
            providers["replicate"] = {
                "name": "Replicate",
                "available": True,
                "model": "stability-ai/stable-video-diffusion",
                "note": "API key configured",
            }
        except ImportError:
            providers["replicate"] = {
                "name": "Replicate",
                "available": False,
                "note": "replicate package not installed (pip install replicate)",
            }
    else:
        providers["replicate"] = {
            "name": "Replicate",
            "available": False,
            "note": "REPLICATE_API_TOKEN not set",
        }

    # Fal.ai
    fal_key = os.environ.get("FAL_KEY")
    if fal_key:
        providers["fal"] = {
            "name": "Fal.ai",
            "available": True,
            "note": "API key configured",
        }
    else:
        providers["fal"] = {
            "name": "Fal.ai",
            "available": False,
            "note": "FAL_KEY not set",
        }

    # FFmpeg fallback (always available)
    providers["ffmpeg"] = {
        "name": "FFmpeg Crossfade",
        "available": True,
        "note": "Built-in fallback, no AI generation",
    }

    return providers


def handle_list_transition_providers(params: dict[str, Any]) -> dict[str, Any]:
    """List available AI transition providers and their status."""
    providers = _detect_providers()
    return {"providers": providers}


def handle_generate_ai_transition(params: dict[str, Any]) -> dict[str, Any]:
    """Generate an AI-powered transition between two clips."""
    clip_a_path = params["clipAPath"]
    clip_b_path = params["clipBPath"]
    duration = params.get("duration", 1.0)
    provider = params.get("provider", "auto")
    prompt = params.get("prompt", "Smooth cinematic transition morphing between two scenes")
    output_path = params.get("outputPath", get_temp_path())

    # Step 1: Extract last frame of clip A
    frame_a_path = get_temp_path(suffix=".jpg")
    run_ffmpeg([
        "-sseof", "-0.04",
        "-i", clip_a_path,
        "-frames:v", "1",
        "-q:v", "2",
        frame_a_path,
    ])

    # Step 2: Extract first frame of clip B
    frame_b_path = get_temp_path(suffix=".jpg")
    run_ffmpeg([
        "-ss", "0",
        "-i", clip_b_path,
        "-frames:v", "1",
        "-q:v", "2",
        frame_b_path,
    ])

    if not os.path.exists(frame_a_path) or not os.path.exists(frame_b_path):
        raise RuntimeError("Failed to extract frames from clips")

    # Step 3: Select provider
    providers = _detect_providers()

    if provider == "auto":
        # Pick first available AI provider, fallback to FFmpeg
        for p in ["replicate", "fal"]:
            if providers.get(p, {}).get("available"):
                provider = p
                break
        else:
            provider = "ffmpeg"

    log(f"Using transition provider: {provider}")

    # Step 4: Generate transition
    try:
        if provider == "replicate" and providers.get("replicate", {}).get("available"):
            transition_path = _generate_replicate_transition(
                frame_a_path, frame_b_path, duration, prompt
            )
        elif provider == "fal" and providers.get("fal", {}).get("available"):
            transition_path = _generate_fal_transition(
                frame_a_path, frame_b_path, duration, prompt
            )
        else:
            transition_path = _generate_ffmpeg_crossfade(
                clip_a_path, clip_b_path, duration, output_path
            )
            # FFmpeg crossfade produces the final merged clip directly
            return {
                "path": transition_path,
                "provider": "ffmpeg",
                "duration": duration,
                "type": "crossfade",
            }

        # Step 5: Trim generated clip to exact duration
        trimmed_path = get_temp_path()
        run_ffmpeg([
            "-i", transition_path,
            "-t", str(duration),
            "-c", "copy",
            trimmed_path,
        ])

        # Copy to output
        os.rename(trimmed_path, output_path)

        return {
            "path": output_path,
            "provider": provider,
            "duration": duration,
            "type": "ai-morph",
            "frameA": frame_a_path,
            "frameB": frame_b_path,
        }

    finally:
        # Cleanup temp frames
        for fp in [frame_a_path, frame_b_path]:
            if os.path.exists(fp):
                os.unlink(fp)


def _generate_replicate_transition(
    frame_a: str, frame_b: str, duration: float, prompt: str
) -> str:
    """Generate transition using Replicate's Stable Video Diffusion."""
    import replicate

    log("Generating AI transition via Replicate...")

    # Use image-to-video model with frame A as starting frame
    with open(frame_a, "rb") as f:
        output = replicate.run(
            "stability-ai/stable-video-diffusion:3f0457e4619daac51203dedb472816fd4af51f3149fa7a9e0b5ffcf1b8172438",
            input={
                "input_image": f,
                "motion_bucket_id": 127,
                "fps": 24,
                "cond_aug": 0.02,
            },
        )

    # Download the result
    output_path = get_temp_path()
    if hasattr(output, "url"):
        import urllib.request
        urllib.request.urlretrieve(output.url, output_path)
    elif isinstance(output, str):
        import urllib.request
        urllib.request.urlretrieve(output, output_path)
    else:
        # Handle iterator output
        with open(output_path, "wb") as f:
            for chunk in output:
                f.write(chunk)

    return output_path


def _generate_fal_transition(
    frame_a: str, frame_b: str, duration: float, prompt: str
) -> str:
    """Generate transition using Fal.ai."""
    import json
    import urllib.request

    fal_key = os.environ["FAL_KEY"]

    frame_a_b64 = image_to_base64(frame_a)

    payload = json.dumps({
        "image_url": f"data:image/jpeg;base64,{frame_a_b64}",
        "prompt": prompt,
        "num_frames": int(duration * 24),
    }).encode()

    req = urllib.request.Request(
        "https://fal.run/fal-ai/stable-video",
        data=payload,
        headers={
            "Authorization": f"Key {fal_key}",
            "Content-Type": "application/json",
        },
    )

    log("Generating AI transition via Fal.ai...")
    with urllib.request.urlopen(req, timeout=120) as resp:
        result = json.loads(resp.read())

    video_url = result.get("video", {}).get("url", "")
    if not video_url:
        raise RuntimeError("Fal.ai returned no video URL")

    output_path = get_temp_path()
    urllib.request.urlretrieve(video_url, output_path)
    return output_path


def _generate_ffmpeg_crossfade(
    clip_a: str, clip_b: str, duration: float, output_path: str
) -> str:
    """Fallback: generate a crossfade transition using FFmpeg."""
    dur_a = get_media_metadata(clip_a).get("duration", 0)
    offset = max(0, dur_a - duration)

    run_ffmpeg([
        "-i", clip_a,
        "-i", clip_b,
        "-filter_complex",
        f"[0:v]settb=AVTB[v0];"
        f"[1:v]settb=AVTB[v1];"
        f"[v0][v1]xfade=transition=fade:duration={duration}:offset={offset}[outv];"
        f"[0:a][1:a]acrossfade=d={duration}[outa]",
        "-map", "[outv]",
        "-map", "[outa]",
        output_path,
    ])

    return output_path


def register() -> None:
    """Register AI transition handlers."""
    register_handler("generate_ai_transition", handle_generate_ai_transition)
    register_handler("list_transition_providers", handle_list_transition_providers)
