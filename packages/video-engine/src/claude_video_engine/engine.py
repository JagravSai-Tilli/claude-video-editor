"""Main engine: reads JSON commands from stdin, dispatches to handlers, writes JSON to stdout."""

import json
import sys
import traceback
from typing import Any

from .utils import log


# Handler registry — populated by handler modules
_handlers: dict[str, Any] = {}


def register_handler(command: str, handler: Any) -> None:
    """Register a command handler."""
    _handlers[command] = handler


def _send_response(response: dict[str, Any]) -> None:
    """Write a JSON response to stdout."""
    line = json.dumps(response, default=str)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def _handle_request(request: dict[str, Any]) -> dict[str, Any]:
    """Process a single request and return a response."""
    req_id = request.get("id", "unknown")
    command = request.get("command", "")
    params = request.get("params", {})

    if command == "ping":
        return {"id": req_id, "status": "ok", "result": {"pong": True, "version": "1.0.0"}}

    handler = _handlers.get(command)
    if handler is None:
        return {
            "id": req_id,
            "status": "error",
            "error": f"Unknown command: {command}",
        }

    try:
        result = handler(params)
        return {"id": req_id, "status": "ok", "result": result}
    except Exception as e:
        log(f"Error handling {command}: {traceback.format_exc()}")
        return {
            "id": req_id,
            "status": "error",
            "error": str(e),
        }


def _register_all_handlers() -> None:
    """Import and register all handler modules."""
    from . import editor
    from . import preview
    from . import review
    from . import audio
    from . import captions
    from . import ai_transitions
    from . import memory

    editor.register()
    preview.register()
    review.register()
    audio.register()
    captions.register()
    ai_transitions.register()
    memory.register()


def main() -> None:
    """Main loop: read JSON lines from stdin, dispatch, respond on stdout."""
    log("Video engine starting...")
    _register_all_handlers()
    log(f"Registered handlers: {list(_handlers.keys())}")
    log("Ready for commands.")

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            request = json.loads(line)
        except json.JSONDecodeError as e:
            _send_response({
                "id": "unknown",
                "status": "error",
                "error": f"Invalid JSON: {e}",
            })
            continue

        response = _handle_request(request)
        _send_response(response)


if __name__ == "__main__":
    main()
