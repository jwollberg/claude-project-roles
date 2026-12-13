"""PreToolUse gate for Agent (and its old name, Task).

A helper that would run on Opus or Fable is refused unless its prompt opens with a line saying why,
like "Why Opus: traces the save path through three systems". The model-roles rule puts research
and reading on researcher-light (Sonnet) and run-reader (Haiku), and shell work with no named agent
on general-purpose with model "sonnet". This hard stop went in on 2026-12-13, after a digest from
named sources went to the Opus researcher.

How the helper's model is worked out, first match wins:
  1. a fork runs on the session's own model;
  2. the call's own `model`;
  3. the agent's `model:` line (the project's .claude/agents, then ~/.claude/agents, then this plugin's);
  4. CLAUDE_CODE_SUBAGENT_MODEL;
  5. the session's own model (a built-in agent inherits it).
A model that can't be worked out counts as costly, since the reason line is cheap to add.
The implementer is let through: code on Opus is the rule. Any error lets the call through.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import disabled, emit, last_model, read_input  # noqa: E402

CHEAP = ("sonnet", "haiku")
EXEMPT = {"implementer"}
REASON = re.compile(r"^\s*why\s+(opus|fable)\b[^:\n]*:\s*\S.{8,}", re.IGNORECASE)
MODEL_LINE = re.compile(r"^model:\s*(\S+)", re.MULTILINE)


def agent_file_model(name: str, cwd: str | None) -> str | None:
    dirs = []
    if cwd:
        dirs.append(Path(cwd) / ".claude" / "agents")
    dirs.append(Path.home() / ".claude" / "agents")
    plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if plugin_root:
        dirs.append(Path(plugin_root) / "agents")
    for d in dirs:
        f = d / f"{name}.md"
        try:
            head = f.read_text(encoding="utf-8", errors="replace")[:2000]
        except OSError:
            continue
        m = MODEL_LINE.search(head)
        return m.group(1).strip().strip("'\"") if m else None
    return None


def helper_model(data: dict) -> tuple[str | None, str]:
    """The model the helper would run on, and how that was decided."""
    ti = data.get("tool_input") or {}
    kind = (ti.get("subagent_type") or "general-purpose").strip()
    name = kind.split(":")[-1]
    session = last_model(data.get("transcript_path"))
    if name == "fork":
        return session, "a fork runs on the session's own model"
    if ti.get("model"):
        return str(ti["model"]), "the call's model"
    m = agent_file_model(name, data.get("cwd"))
    if m and m != "inherit":
        return m, f"{name}'s agent file"
    env = os.environ.get("CLAUDE_CODE_SUBAGENT_MODEL", "").strip()
    if env:
        return env, "CLAUDE_CODE_SUBAGENT_MODEL"
    return session, "a built-in agent inherits the session's model"


def main() -> None:
    if disabled():
        return
    data = read_input()
    if data.get("tool_name") not in ("Agent", "Task"):
        return
    ti = data.get("tool_input") or {}
    name = (ti.get("subagent_type") or "general-purpose").split(":")[-1]
    if name in EXEMPT:
        return
    model, how = helper_model(data)
    if model and any(c in model.lower() for c in CHEAP):
        return
    first = next((ln for ln in str(ti.get("prompt") or "").splitlines() if ln.strip()), "")
    if REASON.match(first):
        return
    shown = model or "a model this hook couldn't work out"
    emit({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": (
            f"This helper would run on {shown} ({how}). Research, lookups and digests go to "
            "researcher-light (Sonnet), a log or report to run-reader (Haiku), and shell work with "
            'no named agent to general-purpose with model: "sonnet", even when the decision they '
            "feed is a big one. If it really needs Opus, open the prompt with a line like "
            "'Why Opus: <the reason, at least a few words>' and send it again."),
    }})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
