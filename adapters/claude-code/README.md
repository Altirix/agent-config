# Claude Code adapter

Claude Code hooks cannot replace your prompt. They can only add context.
So the rewrite appears as added context that starts with "Possible clarification of the user's request (generated, may be wrong):".

## Files

| File | Use |
|---|---|
| `settings.json` | Hook snippet to merge into `~/.claude/settings.json` |

## Setup

1. Make `enhance-prompt` available on `PATH`.
   - With Nix: `nix profile install github:Altirix/agent-config#enhance-prompt`
   - Without Nix: link `bin/enhance-prompt` into a `PATH` directory and set `AGENT_CONFIG_DIR` to this repo.
2. Merge the `hooks` block of `settings.json` into `~/.claude/settings.json`.
3. Link or copy `AGENTS.md` to `~/.claude/CLAUDE.md`. Claude Code does not read `AGENTS.md` by itself.
4. Link each skill into `~/.claude/skills/`. With Nix, `lib.skills` of the flake lists them, upstream skills too.
5. Optional rewrite: set the env vars below before you start Claude Code.
6. Optional gateway: set these before you start Claude Code.

```sh
export ANTHROPIC_BASE_URL=http://gateway.example:4000/anthropic
export ANTHROPIC_AUTH_TOKEN=<virtual key of this client>
```

## Environment variables

| Variable | Meaning | Default |
|---|---|---|
| `AGENT_CONFIG_DIR` | Repo root (holds `prompt/` and `lib/`) | Next to the script |
| `AGENT_CONFIG_REWRITE_URL` | OpenAI-compatible base URL, for example `http://gateway.example:4000/v1` | Rewrite off |
| `AGENT_CONFIG_REWRITE_MODEL` | Model name for the rewrite | Rewrite off |
| `AGENT_CONFIG_REWRITE_KEY` | API key for the rewrite | None |
| `AGENT_CONFIG_REWRITE_MIN_CHARS` | Shortest prompt that gets a rewrite | 40 |
| `AGENT_CONFIG_REWRITE_MAX_CHARS` | Longest prompt that gets a rewrite | 4000 |
| `AGENT_CONFIG_REWRITE_TIMEOUT` | Total seconds for the whole rewrite call, not per socket read | 8 |

Start a prompt with `!raw` to skip the rewrite. Static additions still apply.

The script always exits 0, also on a bad flag. Exit code 2 would block the prompt.

## Check it

```sh
echo '{"prompt":"fix the login bug"}' | enhance-prompt --format claude-hook
```

The command prints nothing when there are no additions and no rewrite.
