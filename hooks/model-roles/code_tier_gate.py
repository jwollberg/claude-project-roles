"""PreToolUse gate for code jobs: the implementer subagent (Agent or Task) and an implementer session
(start_session whose prompt sends it to implementer.md).

Every code job opens its prompt with a tier line, like "Tier: A, renames a config key in 3 files",
and runs on that tier's model and effort (since 2026-12-13):
  A  Sonnet, medium   mechanical, fully specified, about 100 lines or fewer, no concurrency,
                      security, saves or data formats       -> implementer subagent
  B  Opus, medium     clear spec, but the helper reads code and makes small calls
                                                             -> implementer subagent
  C  Opus, high       concurrency, data loss, migrations, security, performance, an unknown
                      cause, anything installs or saves depend on, or a retry after a miss
                                                             -> its own session (the subagent
                                                                only where there are no sessions)
A and B never get a sidebar session, so the session tree stays clean, and their subagent works in
its own worktree. Each job that passes is logged to ~/.claude/logs/code-tiers.jsonl so the tiers can
be tuned later. Any error lets the call through.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import disabled, emit, read_input  # noqa: E402

TIERS = {"A": ("sonnet", "medium"), "B": ("opus", "medium"), "C": ("opus", "high")}
TIER_LINE = re.compile(r"^\s*tier\s*:?\s*([abc])\b[\s,:.;)-]*(.*)$", re.IGNORECASE)
IMPLEMENTER = re.compile(r"you are the implementer|agents[/\\]implementer\.md", re.IGNORECASE)
TABLE = (
    "Tier A: Sonnet at medium, mechanical and fully specified, about 100 lines or fewer, no "
    "concurrency, security, saves or data formats. Tier B: Opus at medium, a clear spec where the "
    "helper reads code and makes small calls. Tier C: Opus at high, concurrency, data loss, "
    "migrations, security, performance, an unknown cause, or a retry after a miss. A and B go to "
    'the implementer subagent with isolation: "worktree"; C goes to its own session.'
)
LOG = Path.home() / ".claude" / "logs" / "code-tiers.jsonl"


def deny(why: str) -> None:
    emit({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": f"{why} {TABLE}",
    }})


def log(entry: dict) -> None:
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError:
        pass


def main() -> None:
    if disabled():
        return
    data = read_input()
    tool = data.get("tool_name") or ""
    ti = data.get("tool_input") or {}
    prompt = str(ti.get("prompt") or "")
    if tool in ("Agent", "Task"):
        if (ti.get("subagent_type") or "").split(":")[-1] != "implementer":
            return
        kind = "subagent"
    elif tool.endswith("start_session"):
        if not IMPLEMENTER.search(prompt):
            return                      # not a code session: art, research, a card's start
        kind = "session"
    else:
        return

    first = next((ln for ln in prompt.splitlines() if ln.strip()), "")
    m = TIER_LINE.match(first)
    if not m or len(m.group(2).strip()) < 8:
        deny("A code job's prompt opens with its tier and why, like 'Tier: A, renames a config key "
             "in 3 files', on the first line.")
        return
    tier, reason = m.group(1).upper(), m.group(2).strip()
    want_model, want_effort = TIERS[tier]
    model = str(ti.get("model") or "").lower()
    effort = str(ti.get("effort") or "").lower()

    if kind == "session" and tier != "C":
        deny(f"Tier {tier} goes to the implementer subagent, not its own session, so the session "
             "tree stays clean.")
        return
    if kind == "subagent" and tier in ("A", "B") and ti.get("isolation") != "worktree":
        deny(f'A tier {tier} implementer subagent writes in its own worktree: pass isolation: "worktree".')
        return
    if want_model not in model or effort != want_effort:
        deny(f"Tier {tier} runs on {want_model} at {want_effort} effort; this call asks for "
             f"model {model or 'none'} at effort {effort or 'none'}. Pass both explicitly.")
        return
    log({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "cwd": data.get("cwd"), "kind": kind,
         "tier": tier, "model": model, "effort": effort, "reason": reason[:300]})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
