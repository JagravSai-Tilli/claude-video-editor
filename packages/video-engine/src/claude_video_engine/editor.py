"""Video editing operations using FFmpeg and MoviePy."""

import json
import os
import shutil
from pathlib import Path
from typing import Any

from .engine import register_handler
from .utils import (
    detect_media_type,
    ensure_dir,
    get_media_metadata,
    get_temp_path,
    log,
    run_ffmpeg,
)

# In-memory project store
_projects: dict[str, dict[str, Any]] = {}


def _get_project(project_id: str) -> dict[str, Any]:
    """Get project by ID or raise."""
    project = _projects.get(project_id)
    if not project:
        raise ValueError(f"Project not found: {project_id}")
    return project


def handle_create_project(params: dict[str, Any]) -> dict[str, Any]:
    """Create a new project workspace."""
    import uuid

    project_id = str(uuid.uuid4())[:8]
    name = params.get("name", "Untitled")
    target_platform = params.get("targetPlatform", "custom")
    aspect_ratio = params.get("aspectRatio", "16:9")
    max_duration = params.get("maxDuration", 60)

    # Determine workspace path
    base_workspace = params.get("workspace", os.path.expanduser("~/claude-video-editor-projects"))
    workspace = os.path.join(base_workspace, f"{name.replace(' ', '-').lower()}-{project_id}")

    # Create directory structure
    dirs = [
        "assets/video", "assets/audio", "assets/images", "assets/fonts",
        "renders/preview", "renders/final",
        "previews/storyboards", "previews/snapshots", "previews/waveforms",
        "previews/ai_transitions",
    ]
    for d in dirs:
        ensure_dir(os.path.join(workspace, d))

    # Determine resolution from platform/aspect ratio
    resolution = _get_resolution(target_platform, aspect_ratio)
    fps = 30

    project = {
        "id": project_id,
        "name": name,
        "config": {
            "targetPlatform": target_platform,
            "aspectRatio": aspect_ratio,
            "maxDuration": max_duration,
            "resolution": resolution,
            "fps": fps,
        },
        "assets": [],
        "timeline": {
            "duration": 0,
            "tracks": [
                {"id": "video-main", "type": "video", "items": []},
                {"id": "audio-main", "type": "audio", "items": []},
                {"id": "text-main", "type": "text", "items": []},
                {"id": "caption-main", "type": "caption", "items": []},
            ],
            "transitions": [],
        },
        "workspacePath": workspace,
        "createdAt": _now(),
        "updatedAt": _now(),
    }

    # Write PROJECT.md
    project_md = f"""# {name}

## Configuration
- Platform: {target_platform}
- Aspect Ratio: {aspect_ratio}
- Max Duration: {max_duration}s
- Resolution: {resolution['width']}x{resolution['height']}
- FPS: {fps}

## Assets
(none yet)

## Notes
Created by Claude Video Editor
"""
    with open(os.path.join(workspace, "PROJECT.md"), "w") as f:
        f.write(project_md)

    # Save timeline state
    _save_timeline(project)

    _projects[project_id] = project
    log(f"Created project: {name} ({project_id}) at {workspace}")

    return {
        "projectId": project_id,
        "name": name,
        "workspacePath": workspace,
        "config": project["config"],
    }


def handle_import_media(params: dict[str, Any]) -> dict[str, Any]:
    """Import a media file into the project."""
    import uuid

    project_id = params["projectId"]
    file_path = params["filePath"]
    project = _get_project(project_id)

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    # Detect type and get metadata
    media_type = detect_media_type(file_path)
    metadata = get_media_metadata(file_path)

    # Determine destination subdirectory
    type_dir = {
        "video": "assets/video",
        "audio": "assets/audio",
        "image": "assets/images",
        "font": "assets/fonts",
    }.get(media_type, "assets/video")

    asset_id = str(uuid.uuid4())[:8]
    filename = Path(file_path).name
    dest_path = os.path.join(project["workspacePath"], type_dir, f"{asset_id}_{filename}")

    shutil.copy2(file_path, dest_path)

    asset = {
        "id": asset_id,
        "originalPath": file_path,
        "projectPath": dest_path,
        "type": media_type,
        "metadata": metadata,
        "importedAt": _now(),
    }
    project["assets"].append(asset)
    project["updatedAt"] = _now()

    log(f"Imported {media_type}: {filename} as {asset_id}")
    return {"assetId": asset_id, "type": media_type, "metadata": metadata}


def handle_get_project_status(params: dict[str, Any]) -> dict[str, Any]:
    """Get current project status."""
    project_id = params["projectId"]
    project = _get_project(project_id)

    return {
        "projectId": project["id"],
        "name": project["name"],
        "config": project["config"],
        "assetCount": len(project["assets"]),
        "assets": [
            {"id": a["id"], "type": a["type"], "path": a["projectPath"]}
            for a in project["assets"]
        ],
        "timeline": {
            "duration": project["timeline"]["duration"],
            "trackCount": len(project["timeline"]["tracks"]),
            "transitionCount": len(project["timeline"]["transitions"]),
        },
        "lastRender": project.get("lastRender"),
        "workspacePath": project["workspacePath"],
    }


def handle_trim_clip(params: dict[str, Any]) -> dict[str, Any]:
    """Trim a clip to start/end times using FFmpeg stream copy."""
    project_id = params["projectId"]
    asset_id = params["clipId"]
    start_time = params["startTime"]
    end_time = params["endTime"]

    project = _get_project(project_id)
    asset = _find_asset(project, asset_id)

    output_path = _get_output_path(project, asset_id, "trimmed")

    run_ffmpeg([
        "-ss", str(start_time),
        "-to", str(end_time),
        "-i", asset["projectPath"],
        "-c", "copy",
        "-avoid_negative_ts", "make_zero",
        output_path,
    ])

    new_asset = _register_output(project, output_path, f"trimmed_{asset_id}")
    log(f"Trimmed clip {asset_id}: {start_time}s - {end_time}s")
    return {"clipId": new_asset["id"], "path": output_path, "duration": end_time - start_time}


def handle_cut_clip(params: dict[str, Any]) -> dict[str, Any]:
    """Cut a clip at a timestamp, producing two clips."""
    project_id = params["projectId"]
    asset_id = params["clipId"]
    timestamp = params["timestamp"]

    project = _get_project(project_id)
    asset = _find_asset(project, asset_id)
    duration = asset["metadata"].get("duration", 0)

    # Part 1: start to timestamp
    path_a = _get_output_path(project, asset_id, "cut_a")
    run_ffmpeg([
        "-i", asset["projectPath"],
        "-to", str(timestamp),
        "-c", "copy",
        "-avoid_negative_ts", "make_zero",
        path_a,
    ])

    # Part 2: timestamp to end
    path_b = _get_output_path(project, asset_id, "cut_b")
    run_ffmpeg([
        "-ss", str(timestamp),
        "-i", asset["projectPath"],
        "-c", "copy",
        "-avoid_negative_ts", "make_zero",
        path_b,
    ])

    asset_a = _register_output(project, path_a, f"cut_a_{asset_id}")
    asset_b = _register_output(project, path_b, f"cut_b_{asset_id}")

    log(f"Cut clip {asset_id} at {timestamp}s")
    return {
        "clipA": {"clipId": asset_a["id"], "path": path_a, "duration": timestamp},
        "clipB": {"clipId": asset_b["id"], "path": path_b, "duration": duration - timestamp},
    }


def handle_merge_clips(params: dict[str, Any]) -> dict[str, Any]:
    """Merge multiple clips using FFmpeg concat demuxer."""
    import tempfile

    project_id = params["projectId"]
    clip_ids = params["clipIds"]

    project = _get_project(project_id)
    assets = [_find_asset(project, cid) for cid in clip_ids]

    # Create concat list file
    fd, list_path = tempfile.mkstemp(suffix=".txt")
    try:
        with os.fdopen(fd, "w") as f:
            for asset in assets:
                # Escape single quotes in path for concat demuxer
                safe_path = asset["projectPath"].replace("'", "'\\''")
                f.write(f"file '{safe_path}'\n")

        output_path = _get_output_path(project, clip_ids[0], "merged")
        run_ffmpeg([
            "-f", "concat",
            "-safe", "0",
            "-i", list_path,
            "-c", "copy",
            output_path,
        ])
    finally:
        os.unlink(list_path)

    new_asset = _register_output(project, output_path, "merged")
    metadata = get_media_metadata(output_path)
    log(f"Merged {len(clip_ids)} clips")
    return {"clipId": new_asset["id"], "path": output_path, "duration": metadata.get("duration", 0)}


def handle_crop_resize(params: dict[str, Any]) -> dict[str, Any]:
    """Crop and/or resize a clip."""
    project_id = params["projectId"]
    asset_id = params["clipId"]
    width = params.get("width")
    height = params.get("height")
    aspect_ratio = params.get("aspectRatio")

    project = _get_project(project_id)
    asset = _find_asset(project, asset_id)
    output_path = _get_output_path(project, asset_id, "resized")

    filter_parts = []

    if aspect_ratio:
        # Crop to aspect ratio first, then scale
        ar_map = {
            "9:16": (9, 16),
            "16:9": (16, 9),
            "1:1": (1, 1),
            "4:5": (4, 5),
        }
        if aspect_ratio in ar_map:
            aw, ah = ar_map[aspect_ratio]
            filter_parts.append(
                f"crop=min(iw\\,ih*{aw}/{ah}):min(ih\\,iw*{ah}/{aw})"
            )

    if width and height:
        filter_parts.append(f"scale={width}:{height}")
    elif width:
        filter_parts.append(f"scale={width}:-2")
    elif height:
        filter_parts.append(f"scale=-2:{height}")

    vf = ",".join(filter_parts) if filter_parts else "copy"

    args = ["-i", asset["projectPath"]]
    if vf != "copy":
        args += ["-vf", vf]
    args += ["-c:a", "copy", output_path]

    run_ffmpeg(args)

    new_asset = _register_output(project, output_path, f"resized_{asset_id}")
    metadata = get_media_metadata(output_path)
    return {"clipId": new_asset["id"], "path": output_path, "metadata": metadata}


def handle_color_grade(params: dict[str, Any]) -> dict[str, Any]:
    """Apply color grading to a clip using FFmpeg eq filter."""
    project_id = params["projectId"]
    asset_id = params["clipId"]
    brightness = params.get("brightness", 0)  # -100 to 100
    contrast = params.get("contrast", 0)       # -100 to 100
    saturation = params.get("saturation", 0)   # -100 to 100
    temperature = params.get("temperature", 0) # -100 to 100

    project = _get_project(project_id)
    asset = _find_asset(project, asset_id)
    output_path = _get_output_path(project, asset_id, "graded")

    # Convert to FFmpeg eq filter values
    eq_brightness = brightness / 100.0  # -1 to 1
    eq_contrast = 1.0 + (contrast / 100.0)  # 0 to 2
    eq_saturation = 1.0 + (saturation / 100.0)  # 0 to 2

    filters = [f"eq=brightness={eq_brightness}:contrast={eq_contrast}:saturation={eq_saturation}"]

    # Temperature adjustment via color balance
    if temperature != 0:
        if temperature > 0:
            # Warm: boost reds, reduce blues
            r_gain = 1.0 + (temperature / 200.0)
            b_gain = 1.0 - (temperature / 200.0)
            filters.append(f"colorbalance=rs={temperature/200}:bs={-temperature/200}")
        else:
            # Cool: boost blues, reduce reds
            filters.append(f"colorbalance=rs={temperature/200}:bs={-temperature/200}")

    vf = ",".join(filters)
    run_ffmpeg([
        "-i", asset["projectPath"],
        "-vf", vf,
        "-c:a", "copy",
        output_path,
    ])

    new_asset = _register_output(project, output_path, f"graded_{asset_id}")
    return {
        "clipId": new_asset["id"],
        "path": output_path,
        "grade": {"brightness": brightness, "contrast": contrast, "saturation": saturation, "temperature": temperature},
    }


def handle_set_speed(params: dict[str, Any]) -> dict[str, Any]:
    """Change clip playback speed."""
    project_id = params["projectId"]
    asset_id = params["clipId"]
    factor = params["factor"]  # 0.25 to 4.0

    project = _get_project(project_id)
    asset = _find_asset(project, asset_id)
    output_path = _get_output_path(project, asset_id, "speed")

    # setpts for video, atempo for audio
    video_filter = f"setpts={1/factor}*PTS"

    # atempo only accepts 0.5-2.0, chain for wider range
    audio_filters = []
    remaining = factor
    while remaining > 2.0:
        audio_filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        audio_filters.append("atempo=0.5")
        remaining /= 0.5
    audio_filters.append(f"atempo={remaining}")
    audio_filter = ",".join(audio_filters)

    run_ffmpeg([
        "-i", asset["projectPath"],
        "-vf", video_filter,
        "-af", audio_filter,
        output_path,
    ])

    new_asset = _register_output(project, output_path, f"speed_{asset_id}")
    metadata = get_media_metadata(output_path)
    return {"clipId": new_asset["id"], "path": output_path, "factor": factor, "duration": metadata.get("duration", 0)}


def handle_apply_filter(params: dict[str, Any]) -> dict[str, Any]:
    """Apply a visual filter to a clip."""
    project_id = params["projectId"]
    asset_id = params["clipId"]
    filter_name = params["filter"]

    project = _get_project(project_id)
    asset = _find_asset(project, asset_id)
    output_path = _get_output_path(project, asset_id, "filtered")

    filter_map = {
        "blur": "boxblur=5:1",
        "sharpen": "unsharp=5:5:1.0",
        "vignette": "vignette=PI/4",
        "grayscale": "colorchannelmixer=.3:.4:.3:0:.3:.4:.3:0:.3:.4:.3",
    }

    vf = filter_map.get(filter_name)
    if not vf:
        raise ValueError(f"Unknown filter: {filter_name}. Available: {list(filter_map.keys())}")

    run_ffmpeg([
        "-i", asset["projectPath"],
        "-vf", vf,
        "-c:a", "copy",
        output_path,
    ])

    new_asset = _register_output(project, output_path, f"filtered_{asset_id}")
    return {"clipId": new_asset["id"], "path": output_path, "filter": filter_name}


def handle_add_transition(params: dict[str, Any]) -> dict[str, Any]:
    """Add a basic transition between two clips (crossfade)."""
    project_id = params["projectId"]
    clip_before_id = params["clipBeforeId"]
    clip_after_id = params["clipAfterId"]
    transition_type = params.get("type", "crossfade")
    duration = params.get("duration", 0.5)

    project = _get_project(project_id)
    clip_before = _find_asset(project, clip_before_id)
    clip_after = _find_asset(project, clip_after_id)
    output_path = _get_output_path(project, clip_before_id, "transition")

    if transition_type == "crossfade":
        dur_a = get_media_metadata(clip_before["projectPath"]).get("duration", 0)
        dur_b = get_media_metadata(clip_after["projectPath"]).get("duration", 0)

        offset = dur_a - duration

        run_ffmpeg([
            "-i", clip_before["projectPath"],
            "-i", clip_after["projectPath"],
            "-filter_complex",
            f"[0:v]settb=AVTB[v0];"
            f"[1:v]settb=AVTB[v1];"
            f"[v0][v1]xfade=transition=fade:duration={duration}:offset={offset}[outv];"
            f"[0:a][1:a]acrossfade=d={duration}[outa]",
            "-map", "[outv]",
            "-map", "[outa]",
            output_path,
        ])
    elif transition_type == "fade-to-black":
        # Fade out clip A, fade in clip B, concat
        temp_a = get_temp_path()
        temp_b = get_temp_path()
        try:
            run_ffmpeg([
                "-i", clip_before["projectPath"],
                "-vf", f"fade=t=out:st={get_media_metadata(clip_before['projectPath'])['duration'] - duration}:d={duration}",
                "-af", f"afade=t=out:st={get_media_metadata(clip_before['projectPath'])['duration'] - duration}:d={duration}",
                temp_a,
            ])
            run_ffmpeg([
                "-i", clip_after["projectPath"],
                "-vf", f"fade=t=in:st=0:d={duration}",
                "-af", f"afade=t=in:st=0:d={duration}",
                temp_b,
            ])
            # Concat
            handle_merge_clips({
                "projectId": project_id,
                "clipIds": [_register_output(project, temp_a, "fade_a")["id"],
                            _register_output(project, temp_b, "fade_b")["id"]],
            })
        finally:
            for p in [temp_a, temp_b]:
                if os.path.exists(p):
                    os.unlink(p)
    else:
        raise ValueError(f"Unsupported transition type: {transition_type}")

    new_asset = _register_output(project, output_path, f"transition_{clip_before_id}_{clip_after_id}")
    metadata = get_media_metadata(output_path)
    return {
        "clipId": new_asset["id"],
        "path": output_path,
        "type": transition_type,
        "duration": metadata.get("duration", 0),
    }


def handle_add_text_overlay(params: dict[str, Any]) -> dict[str, Any]:
    """Add text overlay to a clip using FFmpeg drawtext."""
    project_id = params["projectId"]
    asset_id = params["clipId"]
    text = params["text"]
    font_size = params.get("size", 48)
    color = params.get("color", "white")
    bg_color = params.get("backgroundColor")
    position = params.get("position", {"x": 0.5, "y": 0.9})
    time_range = params.get("timeRange", {})
    font = params.get("font", "")

    project = _get_project(project_id)
    asset = _find_asset(project, asset_id)
    output_path = _get_output_path(project, asset_id, "text")

    # Build drawtext filter
    # Escape special characters for FFmpeg
    escaped_text = text.replace("'", "\\'").replace(":", "\\:").replace("\\", "\\\\")

    x_pos = f"(w-text_w)*{position.get('x', 0.5)}"
    y_pos = f"(h-text_h)*{position.get('y', 0.9)}"

    filter_str = f"drawtext=text='{escaped_text}':fontsize={font_size}:fontcolor={color}:x={x_pos}:y={y_pos}"

    if font:
        filter_str += f":fontfile={font}"

    if bg_color:
        filter_str += f":box=1:boxcolor={bg_color}:boxborderw=8"

    # Time-based enable
    start = time_range.get("start", 0)
    end = time_range.get("end")
    if end:
        filter_str += f":enable='between(t,{start},{end})'"

    run_ffmpeg([
        "-i", asset["projectPath"],
        "-vf", filter_str,
        "-c:a", "copy",
        output_path,
    ])

    new_asset = _register_output(project, output_path, f"text_{asset_id}")
    return {"clipId": new_asset["id"], "path": output_path, "text": text}


def handle_remove_element(params: dict[str, Any]) -> dict[str, Any]:
    """Remove an element from the timeline (in-memory state update)."""
    project_id = params["projectId"]
    element_id = params["elementId"]
    element_type = params["elementType"]  # 'clip', 'transition', 'text', 'caption', 'audio'

    project = _get_project(project_id)
    timeline = project["timeline"]

    removed = False
    if element_type == "transition":
        timeline["transitions"] = [t for t in timeline["transitions"] if t.get("id") != element_id]
        removed = True
    else:
        for track in timeline["tracks"]:
            original_len = len(track["items"])
            track["items"] = [item for item in track["items"] if item.get("id") != element_id]
            if len(track["items"]) < original_len:
                removed = True
                break

    if not removed:
        raise ValueError(f"Element not found: {element_id} (type: {element_type})")

    project["updatedAt"] = _now()
    _save_timeline(project)

    return {"removed": element_id, "type": element_type}


# --- Helper functions ---

def _find_asset(project: dict[str, Any], asset_id: str) -> dict[str, Any]:
    """Find asset by ID in project."""
    for asset in project["assets"]:
        if asset["id"] == asset_id:
            return asset
    raise ValueError(f"Asset not found: {asset_id}")


def _get_output_path(project: dict[str, Any], asset_id: str, operation: str) -> str:
    """Generate output path for an operation."""
    renders_dir = os.path.join(project["workspacePath"], "renders", "preview")
    ensure_dir(renders_dir)
    return os.path.join(renders_dir, f"{operation}_{asset_id}.mp4")


def _register_output(project: dict[str, Any], path: str, label: str) -> dict[str, Any]:
    """Register an output file as a new asset."""
    import uuid

    metadata = get_media_metadata(path)
    asset_id = str(uuid.uuid4())[:8]

    asset = {
        "id": asset_id,
        "originalPath": path,
        "projectPath": path,
        "type": "video",
        "metadata": metadata,
        "importedAt": _now(),
    }
    project["assets"].append(asset)
    project["updatedAt"] = _now()
    return asset


def _get_resolution(target_platform: str, aspect_ratio: str) -> dict[str, int]:
    """Get resolution for a platform/aspect ratio."""
    platform_res = {
        "instagram-reels": {"width": 1080, "height": 1920},
        "tiktok": {"width": 1080, "height": 1920},
        "youtube-shorts": {"width": 1080, "height": 1920},
        "twitter": {"width": 1920, "height": 1080},
        "youtube": {"width": 1920, "height": 1080},
    }
    if target_platform in platform_res:
        return platform_res[target_platform]

    ar_res = {
        "9:16": {"width": 1080, "height": 1920},
        "16:9": {"width": 1920, "height": 1080},
        "1:1": {"width": 1080, "height": 1080},
        "4:5": {"width": 1080, "height": 1350},
    }
    return ar_res.get(aspect_ratio, {"width": 1920, "height": 1080})


def _now() -> str:
    """Get current ISO timestamp."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


def _save_timeline(project: dict[str, Any]) -> None:
    """Save timeline state to disk."""
    timeline_path = os.path.join(project["workspacePath"], "timeline.json")
    with open(timeline_path, "w") as f:
        json.dump(project["timeline"], f, indent=2)


def handle_export_video(params: dict[str, Any]) -> dict[str, Any]:
    """Export video at full quality."""
    video_path = params["videoPath"]
    output_path = params.get("outputPath")
    quality = params.get("quality", "high")
    fmt = params.get("format", "mp4")

    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video not found: {video_path}")

    # Determine output path
    if not output_path:
        base = os.path.splitext(video_path)[0]
        output_path = f"{base}_export.{fmt}"

    # Quality presets
    quality_map = {
        "low": {"crf": "28", "preset": "fast", "bitrate": "2M"},
        "medium": {"crf": "23", "preset": "medium", "bitrate": "5M"},
        "high": {"crf": "18", "preset": "slow", "bitrate": "8M"},
        "maximum": {"crf": "15", "preset": "slower", "bitrate": "16M"},
    }
    q = quality_map.get(quality, quality_map["high"])

    if fmt == "mp4":
        run_ffmpeg([
            "-i", video_path,
            "-c:v", "libx264",
            "-crf", q["crf"],
            "-preset", q["preset"],
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            output_path,
        ])
    elif fmt == "webm":
        run_ffmpeg([
            "-i", video_path,
            "-c:v", "libvpx-vp9",
            "-b:v", q["bitrate"],
            "-c:a", "libopus",
            "-b:a", "128k",
            output_path,
        ])
    elif fmt == "mov":
        run_ffmpeg([
            "-i", video_path,
            "-c:v", "libx264",
            "-crf", q["crf"],
            "-preset", q["preset"],
            "-c:a", "aac",
            "-b:a", "192k",
            output_path,
        ])
    else:
        raise ValueError(f"Unsupported format: {fmt}")

    metadata = get_media_metadata(output_path)
    log(f"Exported video: {output_path} ({quality} quality, {fmt})")

    return {
        "path": output_path,
        "format": fmt,
        "quality": quality,
        "fileSize": metadata.get("fileSize", 0),
        "duration": metadata.get("duration", 0),
        "resolution": {
            "width": metadata.get("width", 0),
            "height": metadata.get("height", 0),
        },
    }


def register() -> None:
    """Register all editor handlers."""
    register_handler("create_project", handle_create_project)
    register_handler("import_media", handle_import_media)
    register_handler("get_project_status", handle_get_project_status)
    register_handler("trim_clip", handle_trim_clip)
    register_handler("cut_clip", handle_cut_clip)
    register_handler("merge_clips", handle_merge_clips)
    register_handler("crop_resize", handle_crop_resize)
    register_handler("color_grade", handle_color_grade)
    register_handler("set_speed", handle_set_speed)
    register_handler("apply_filter", handle_apply_filter)
    register_handler("add_transition", handle_add_transition)
    register_handler("add_text_overlay", handle_add_text_overlay)
    register_handler("remove_element", handle_remove_element)
    register_handler("export_video", handle_export_video)
