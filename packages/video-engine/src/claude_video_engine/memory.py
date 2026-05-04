"""Editor memory: persistent learning across editing sessions."""

import os
from datetime import datetime, timezone
from typing import Any

from .engine import register_handler
from .utils import log

# Default memory file location
MEMORY_DIR = os.path.expanduser("~/.claude-video-editor")
MEMORY_FILE = os.path.join(MEMORY_DIR, "EDITOR_MEMORY.md")


def handle_get_memory(params: dict[str, Any]) -> dict[str, Any]:
    """Read the editor memory file and return its contents."""
    memory_path = params.get("memoryPath", MEMORY_FILE)

    if not os.path.exists(memory_path):
        return {
            "exists": False,
            "content": "",
            "note": "No editor memory found. This is the first session.",
        }

    with open(memory_path, "r", encoding="utf-8") as f:
        content = f.read()

    return {
        "exists": True,
        "content": content,
        "path": memory_path,
        "size": len(content),
    }


def handle_save_memory(params: dict[str, Any]) -> dict[str, Any]:
    """Save or update the editor memory file."""
    memory_path = params.get("memoryPath", MEMORY_FILE)
    section = params.get("section", "")     # Which section to update
    content = params.get("content", "")     # Content to add
    replace = params.get("replace", False)  # Replace entire section vs append

    os.makedirs(os.path.dirname(memory_path), exist_ok=True)

    if not os.path.exists(memory_path) or replace:
        if not content and not section:
            # Create default template
            content = _default_memory_template()
            with open(memory_path, "w", encoding="utf-8") as f:
                f.write(content)
            return {"path": memory_path, "action": "created", "size": len(content)}

    if section and content:
        # Update specific section
        existing = ""
        if os.path.exists(memory_path):
            with open(memory_path, "r", encoding="utf-8") as f:
                existing = f.read()

        updated = _update_section(existing, section, content, replace)
        with open(memory_path, "w", encoding="utf-8") as f:
            f.write(updated)
        return {"path": memory_path, "action": "updated", "section": section, "size": len(updated)}

    elif content:
        # Append to end
        with open(memory_path, "a", encoding="utf-8") as f:
            f.write(f"\n{content}\n")
        return {"path": memory_path, "action": "appended", "size": os.path.getsize(memory_path)}

    return {"path": memory_path, "action": "none"}


def _update_section(text: str, section_name: str, new_content: str, replace: bool) -> str:
    """Update a specific section in the memory file."""
    # Find section header (## Section Name)
    header = f"## {section_name}"
    lines = text.split("\n")
    result = []
    in_section = False
    section_found = False

    for line in lines:
        if line.strip().startswith("## "):
            if in_section:
                # End of target section
                if not replace:
                    # Append new content before next section
                    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                    result.append(f"- [{timestamp}] {new_content}")
                in_section = False

            if line.strip() == header or line.strip().startswith(header + " "):
                in_section = True
                section_found = True
                result.append(line)
                if replace:
                    result.append(new_content)
                continue

        if in_section and replace:
            continue  # Skip existing content in section when replacing

        result.append(line)

    # If we were still in the section at the end of file
    if in_section and not replace:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        result.append(f"- [{timestamp}] {new_content}")

    # If section not found, append it
    if not section_found:
        result.append("")
        result.append(header)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        result.append(f"- [{timestamp}] {new_content}")

    return "\n".join(result)


def _default_memory_template() -> str:
    """Return the default editor memory template."""
    return """# Editor Memory

## User Preferences

## Learned Patterns

## What Worked

## What Didn't Work
"""


def register() -> None:
    """Register memory handlers."""
    register_handler("get_memory", handle_get_memory)
    register_handler("save_memory", handle_save_memory)
