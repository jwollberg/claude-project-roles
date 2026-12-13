# Claude Project Roles (model-roles plugin)

A Claude Code plugin that splits work by model so the expensive one only does what needs it. The model you start a session on is the coordinator. It designs: architecture, interfaces, breaking work into jobs, and judging what comes back. Writing code, research and checking go to helpers, and each helper runs on the cheapest model that does that job well.

## How work is split

Code jobs go by tier. The coordinator picks the tier from the job and opens the helper's prompt with it, like `Tier: A, renames a config key in 3 files`.

| Tier | Runs on | When | Where |
|---|---|---|---|
| A | Sonnet, medium effort | The spec names every file and signature, and the change is mechanical, about 100 lines or fewer, with no concurrency, security, saves or data formats. | `implementer` subagent, own worktree |
| B | Opus, medium effort | The spec is clear, but the helper reads code and makes small calls, such as a fix across 2 to 5 files. | `implementer` subagent, own worktree |
| C | Opus, high effort | Concurrency, possible data loss, migrations, security, performance, an unknown cause, or a retry after a miss. | its own session in the desktop app; the `implementer` subagent elsewhere |

A tier A or B job that fails or comes back blocked goes straight to C. The `verifier` checks every tier's result.

Research and reading go to background subagents, cheapest first: `researcher-light` (Sonnet) for lookups and digests, `run-reader` (Haiku) for one log or report, and `researcher` and `verifier` (Opus) only when those can't do the job.

## What's in it

- `agents/`: `implementer`, `researcher` and `verifier` on Opus, `researcher-light` on Sonnet, `run-reader` on Haiku.
- `skills/delegation/`: the full rule, with the handoff spec a helper gets and the report it sends back.
- `hooks/`, which run on every session once the plugin is on:
  - A SessionStart reminder of the rule.
  - An Agent gate. It refuses a helper that would run on Opus or Fable unless the prompt's first line says why, like `Why Opus: traces the save path through three systems`.
  - A code-tier gate. It refuses a code job with no tier line, on the wrong model or effort for its tier, tier A or B started as a session, or tier A or B outside a worktree. Each job it lets through is appended to `~/.claude/logs/code-tiers.jsonl`, so you can see later whether the cheap tier ever misses.
  - An edit gate that stands down. Handing code off is a judgment call, so nothing asks before the coordinator edits a file.

The hooks need Python 3 and bash (Git Bash on Windows). They read the tool call and, for the Agent gate, the tail of the session's transcript to learn its model. They write only the log above, send nothing anywhere, and let the call through on any error of their own.

## Installing

On any machine with the Claude Code CLI:

```bash
claude plugin marketplace add jwollberg/claude-project-roles
```

```bash
claude plugin install model-roles@jw-model-roles
```

For a repository's cloud and web sessions, merge `templates/repo-settings.json` into the repo's committed `.claude/settings.json`. A plugin can't set the main model or environment variables, so that template also sets `model: opus` at `effortLevel: high` and `CLAUDE_CODE_SUBAGENT_MODEL=opus` for the repo. Change those if you want a different default.

## Turning it off

Launch with `MODEL_ROLES_OFF=1` in the environment and every hook does nothing. To remove it, uninstall the plugin with `claude plugin uninstall model-roles@jw-model-roles`.

## Maintaining it

The maintainer keeps the rule in `~/.claude` (`CLAUDE.md` between the model-roles markers, `agents/`, `hooks/model-roles/`) and generates this repo from there with `python sync.py`. `python sync.py --check` reports drift. The sync drops the dated attributions the maintainer's own notes carry. When `~/.claude/hooks/model-roles/gate.py` exists on a machine, the plugin's hooks stand down there, so the plugin and a local copy never both fire.

## License

MIT. See `LICENSE`.
