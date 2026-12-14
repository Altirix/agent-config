---
name: delegate
description: Hand bulk reading or summarizing of large inputs to a cheaper model through the delegate MCP tool. Use for long files, logs, many files, or big diffs. Do not use for small inputs or for secrets.
---

# Delegate bulk work

The `delegate` MCP tool sends a task to a cheap model.
The server is not built yet. If the tool is missing, do the work yourself.

## When to use it

| Use | Do not use |
|---|---|
| Long files or logs | Short inputs |
| Many files to scan | One or two small files |
| Big diffs to summarize | Work that needs your full context |
| Bulk extraction or triage | Final decisions |

## Steps

1. Pick the narrow question the cheap model must answer.
2. Pass file paths, not file contents.
3. Ask for a short, structured answer.
4. Check anything that matters against the source before you rely on it.
5. Use the answer as a lead, not as a fact.

## Rules

- Never send secrets, keys, or private code to a non-local model.
- If you are not sure a model is local, treat it as non-local.
- Do not delegate a task that you can finish faster yourself.
