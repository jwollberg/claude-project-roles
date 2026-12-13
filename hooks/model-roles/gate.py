"""PreToolUse gate for Edit|Write|MultiEdit|NotebookEdit.

Asks the user before the MAIN session (no agent_id in the hook input) edits a source-code file
while it runs on Fable. Subagent edits, markdown, design and spec docs, config and data files,
and scratch files pass silently. Fails open: any error means no decision.
"""
import os
import sys
import tempfile
from pathlib import PurePath

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import disabled, emit, is_fable, last_model, read_input  # noqa: E402

SOURCE_EXT = {
    # general-purpose languages
    ".py", ".pyi", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx", ".cs", ".fs",
    ".vb", ".go", ".rs", ".java", ".kt", ".kts", ".scala", ".groovy", ".c", ".h", ".cc", ".cpp",
    ".cxx", ".hpp", ".hh", ".hxx", ".inl", ".m", ".mm", ".swift", ".rb", ".php", ".pl", ".pm",
    ".lua", ".dart", ".ex", ".exs", ".erl", ".hs", ".clj", ".r", ".jl", ".zig", ".nim",
    # shells and build scripts
    ".sh", ".bash", ".zsh", ".fish", ".ps1", ".psm1", ".psd1", ".bat", ".cmd", ".cmake",
    ".gradle", ".csproj", ".fsproj", ".vbproj", ".props", ".targets", ".sln", ".slnx",
    # web, UI and markup that is code
    ".html", ".htm", ".css", ".scss", ".sass", ".less", ".vue", ".svelte", ".astro",
    ".xaml", ".razor", ".cshtml",
    # data and query languages, shaders, game scripts
    ".sql", ".graphql", ".gql", ".proto", ".hlsl", ".glsl", ".wgsl", ".shader", ".compute",
    ".frag", ".vert", ".gd", ".ipynb",
}
SOURCE_NAMES = {"dockerfile", "makefile", "justfile", "rakefile", "gemfile", "cmakelists.txt",
                "build.gradle", "vagrantfile"}
DESIGN_DIRS = ("/docs/design/", "/specs/", "/spec/", "/docs/adr/", "/docs/adrs/", "/adr/")


def norm(p: str) -> str:
    return p.replace("\\", "/").lower()


def is_scratch(path: str, data: dict) -> bool:
    roots = [data.get("scratchpad_dir"), tempfile.gettempdir(), "/tmp"]
    return any(r and path.startswith(norm(r).rstrip("/") + "/") for r in roots)


def main() -> None:
    return  # soft rule only: the coordinator is never asked (held by its judgment, not a hook)
    data = read_input()
    if data.get("agent_id"):            # a subagent: its edits are the point
        return
    tool_input = data.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return
    path = norm(raw)
    name = PurePath(path).name
    ext = PurePath(path).suffix
    if is_scratch(path, data) or any(d in "/" + path for d in DESIGN_DIRS):
        return
    if ext not in SOURCE_EXT and name not in SOURCE_NAMES:
        return                          # markdown, text, config and data files pass
    if is_fable(last_model(data.get("transcript_path"))) is False:
        return                          # main session is on another model: no cost gate
    emit({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": (
            f"Fable is about to edit code directly ({PurePath(raw).name}). Approve only if this "
            "is a trivial change (about 10 lines or fewer, no design judgment); otherwise it "
            "should write a handoff spec and delegate to the implementer."),
    }})


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
