---
name: delegate
description: Hand bulk reading, code search and draft edits to cheaper models through the delegate MCP server (ask, map_files, agent, agents). Use for long files, logs, many files, big diffs, or "find where X happens" in a large codebase. Do not use for small inputs or for secrets.
---

# Delegate bulk work

The `delegate` MCP server (Altirix/nix-packages `mcp/delegate-mcp.nix`) sends a task to a cheaper model.
It reads the files itself, so their contents never enter your context.
If its tools are missing, do the work yourself.

## Tools

| Tool | Use it for |
|---|---|
| `list_models` | See which models you can use, and which are private (local) |
| `ask(prompt, paths, model, private)` | One question over files or globs you can name, e.g. `src/**/*.py` |
| `map_files(prompt, paths, model, private)` | The same question for each file, run in parallel |
| `agent(task, model, private, max_steps, edits)` | A task where you cannot name the files. The model lists, greps, reads and (if set up) uses a code index itself |
| `agents(tasks, ...)` | Up to 8 independent `agent` tasks in parallel |

## Which tool

| Situation | Tool |
|---|---|
| You know the files | `ask` |
| Same question over many files | `map_files` |
| "Where is X done", "what calls Y", "how does Z work" | `agent` |
| Several unrelated searches | `agents` |
| A routine edit you would otherwise write yourself | `agent` with `edits=true`, then review and apply the patch |

## When to use it

| Use | Do not use |
|---|---|
| Long files or logs | Short inputs |
| Many files to scan | One or two small files |
| Big diffs to summarize (write the diff to a file first) | Work that needs your full context |
| Bulk extraction or triage | Final decisions |
| Searching a large codebase | A search one `grep` answers |

## Steps

1. Pick the narrow question the cheap model must answer.
2. Pass paths or globs to `ask` and `map_files`. Do not paste file contents into `prompt`.
3. Ask for a short, structured answer with `path:line` references.
4. Read the footer, then check anything that matters against the source.
5. Use the answer as a lead, not as a fact.

## Read the footer

| Line | Meaning |
|---|---|
| `[model-a -> model-b; ...]` | The first model failed (rate limit or down) and the next one answered |
| `N cached` | Answers from the cache. A changed file is asked again |
| `Citations: ... not found` | The model cited a file or line that does not exist. Do not trust that part |
| `Skipped:` | Files refused or skipped. The model did not see them |
| `Proposed patch, not applied` | A diff from `edits=true`. Nothing was written. Review it like any other change |

## Rules

- Set `private=true` for private code. Then only local models get it. If that fails, do the work yourself.
- With `agent` the model chooses what to read, so `private=true` matters more there than with `ask`.
- The server refuses secret files (`.env`, keys, `.git/`, `secrets*.yaml`). Do not work around that.
- Never apply a proposed patch without reading it.
- Do not delegate a task that you can finish faster yourself.
