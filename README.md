# agent-config

The owned layer of an agent-agnostic setup.
Coding agents are swappable. Your instructions, skills, and prompt rules stay here.

## Layout

| Path | Purpose |
|---|---|
| `AGENTS.md` | Shared instructions for all agents |
| `skills/<name>/SKILL.md` | Agent Skills (front matter plus markdown) |
| `prompt/` | `rewrite.md` (rewrite system prompt), `additions.md` (static context) |
| `lib/enhance.py` | Prompt improvement logic (stdlib only) |
| `bin/enhance-prompt` | CLI wrapper for agent hooks |
| `adapters/` | Thin wiring per agent |
| `flake.nix` | Builds the `enhance-prompt` package |

## How prompt improvement works

1. A caller sends the prompt. The caller is an agent hook or the LiteLLM gateway.
2. The script appends `prompt/additions.md` if it has content.
3. If rewrite is configured, the script asks a model for a clearer prompt and adds it as "Clarified request:".
4. On any error, the script skips the rewrite. It never blocks your prompt.

| Caller | Adapter |
|---|---|
| Claude Code hook | `adapters/claude-code/` |
| LiteLLM gateway | `adapters/litellm/` |
| OpenCode | `adapters/opencode/` (no hook yet) |
| Codex CLI | `adapters/codex/` (hook unknown) |

## Use the script

```sh
enhance-prompt --prompt "fix the login bug"
echo "fix the login bug" | enhance-prompt --text
echo '{"prompt":"fix it"}' | enhance-prompt --format claude-hook
```

## Build with Nix

```sh
nix build .#enhance-prompt
./result/bin/enhance-prompt --prompt "hello"
```

The package bundles `prompt/`, `lib/`, `skills/`, and `adapters/` under `share/agent-config`.

## Configure the rewrite

See the env var table in `adapters/claude-code/README.md`.
Start a prompt with `!raw` to skip the rewrite.

## Add a skill

1. Create `skills/<name>/SKILL.md`.
2. Add front matter with `name` and `description`.
3. Write the steps in the body. Keep it short.
4. Link the folder into the agent's skills directory.
