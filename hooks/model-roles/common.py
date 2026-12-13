"""Shared helpers for the model-roles hooks (user-level copy in ~/.claude/hooks/model-roles,
plugin copy in the claude-project-roles plugin). Both copies are the same files; see sync.py."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

USER_HOOK_DIR = Path.home() / ".claude" / "hooks" / "model-roles"
HERE = Path(__file__).resolve().parent


def disabled() -> bool:
    """True when the hooks should do nothing at all."""
    if os.environ.get("MODEL_ROLES_OFF", "").strip() not in ("", "0", "false"):
        return True
    # Running from the plugin while the user-level copy is installed: let the user-level copy
    # act, so nothing fires twice.
    try:
        is_user_copy = HERE == USER_HOOK_DIR.resolve()
    except OSError:
        is_user_copy = False
    if not is_user_copy and (USER_HOOK_DIR / "gate.py").exists():
        return True
    return False


def is_plugin_copy() -> bool:
    return bool(os.environ.get("CLAUDE_PLUGIN_ROOT")) or HERE != USER_HOOK_DIR.resolve()


def read_input() -> dict:
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def last_model(transcript_path: str | None, tail_bytes: int = 262_144) -> str | None:
    """Model id of the newest real assistant message in the transcript, or None."""
    if not transcript_path:
        return None
    try:
        with open(transcript_path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - tail_bytes))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        if '"assistant"' not in line or '"model"' not in line:
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        msg = entry.get("message") if isinstance(entry, dict) else None
        model = msg.get("model") if isinstance(msg, dict) else None
        if entry.get("type") == "assistant" and model and not model.startswith("<"):
            return model
    return None


def is_fable(model: str | None) -> bool | None:
    """True or False when the model is known, None when it isn't."""
    if not model:
        return None
    return "fable" in model.lower()


def emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj))
    sys.stdout.flush()
