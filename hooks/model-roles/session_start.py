"""SessionStart (startup|resume|compact): injects a short reminder of the model-roles rule."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import disabled, emit, is_plugin_copy, last_model, read_input  # noqa: E402


def main() -> None:
    if disabled():
        return
    data = read_input()
    model = data.get("model")
    if isinstance(model, dict):
        model = model.get("id") or model.get("display_name")
    model = model or last_model(data.get("transcript_path"))
    where = ("the model-roles:delegation skill" if is_plugin_copy()
             else "~/.claude/CLAUDE.md, section Model roles & delegation")
    # Since 2026-12-02 the coordinator is whichever model the session starts on, not Fable.
    on = f" ({model})" if model else ""
    text = (
        f"Model roles: this session's model{on} is the COORDINATOR, whichever model it is. It "
        "does CODE DESIGN: architecture, interfaces, data models, task breakdown, key decisions, "
        "judging results; routine work goes to helpers. WRITING CODE goes by TIER, and its "
        "prompt opens 'Tier: A|B|C, <why>': A (mechanical, fully specified, about 100 lines or "
        "fewer, no concurrency/security/saves/data formats) is the implementer subagent on sonnet "
        "at medium; B (clear spec, small calls across 2-5 files) the implementer subagent on opus "
        "at medium; both with isolation worktree, in the background. C (concurrency, data loss, "
        "migrations, security, performance, unknown cause, a retry after a miss) is its own "
        "session: start_session with initiation user_asked (a standing request: no card, no "
        "question), context fresh, model = the current Opus id, effort high; where start_session "
        "doesn't exist, the implementer subagent on opus at high. A hook refuses a code job off "
        "its tier. Research and checking go to background SUBAGENTS, never sessions: "
        "researcher-light (Sonnet: searches, lookups, digests) and run-reader (Haiku: one log or "
        "report) first; researcher and verifier are Opus and need a 'Why Opus:' first line. HANDOFF "
        "SPEC: Goal / Files+locations / Interfaces+signatures / Constraints / Acceptance criteria "
        "/ Test+verify commands / Out of scope. Handing code off is a soft rule, held by your "
        "judgment: edit source yourself where a change is tiny (about 10 lines or fewer, no "
        "design), where you judge it better made in this session (say why in a line), or where "
        "the user asked this session to make the changes; nothing asks the user first. Never "
        "fork routine work (forks run on the coordinator's model). If your brief is a HANDOFF "
        "SPEC, you are a helper, not the coordinator: build exactly that, delegate nothing, and "
        "reply in the RETURN format. Full rule: "
        f"{where}."
    )
    emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
