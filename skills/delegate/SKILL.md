---
name: delegate
description: Hand bulk reading or summarizing of large inputs to a cheaper model through the delegate MCP server (ask, map_files). Use for long files, logs, many files, or big diffs. Do not use for small inputs or for secrets.
---

# Delegate bulk work

The `delegate` MCP server (Altirix/nix-packages `mcp/delegate-mcp.nix`) sends a task to a cheaper model.
It reads the files itself, so their contents never enter your context.
If its tools are missing, do the work yourself.

## Tools

| Tool | Use it for |
|---|---|
| `list_models` | See which models you can use, and which are private (local) |
| `ask(prompt, paths, model, private)` | One question over one or more files or globs, e.g. `src/**/*.py` |
| `map_files(prompt, paths, model, private)` | The same question for each file, run in parallel |

## When to use it

| Use | Do not use |
|---|---|
| Long files or logs | Short inputs |
| Many files to scan | One or two small files |
| Big diffs to summarize (write the diff to a file first) | Work that needs your full context |
| Bulk extraction or triage | Final decisions |

## Steps

1. Pick the narrow question the cheap model must answer.
2. Pass paths or globs. Do not paste file contents into `prompt`.
3. Ask for a short, structured answer (a list, a table, line numbers).
4. Check anything that matters against the source before you rely on it.
5. Use the answer as a lead, not as a fact.

## Rules

- Set `private=true` for private code. Then only local models get it. If that fails, do the work yourself.
- The server refuses secret files (`.env`, keys, `.git/`, `secrets*.yaml`). Do not work around that.
- Read the footer: it names the model and the files read and skipped. Skipped files were not seen.
- Do not delegate a task that you can finish faster yourself.
