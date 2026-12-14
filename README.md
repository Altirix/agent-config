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
3. If rewrite is configured, the script asks a model for a clearer prompt and adds it as "Possible clarification of the user's request (generated, may be wrong):".
   The rewrite is cut to 2000 characters. The agent may ignore it.
4. On any error or timeout, the script skips the rewrite. It never blocks your prompt. It always exits 0.
5. The rewrite is skipped for prompts shorter than MIN_CHARS or longer than MAX_CHARS.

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

| Variable | Meaning | Default |
|---|---|---|
| `AGENT_CONFIG_DIR` | Repo root (holds `prompt/` and `lib/`). Without a `prompt/` folder, the built-in root is used | Next to the script |
| `AGENT_CONFIG_REWRITE_URL` | OpenAI-compatible base URL | Rewrite off |
| `AGENT_CONFIG_REWRITE_MODEL` | Model name for the rewrite | Rewrite off |
| `AGENT_CONFIG_REWRITE_KEY` | API key for the rewrite | None |
| `AGENT_CONFIG_REWRITE_MIN_CHARS` | Shortest prompt that gets a rewrite | 40 |
| `AGENT_CONFIG_REWRITE_MAX_CHARS` | Longest prompt that gets a rewrite | 4000 |
| `AGENT_CONFIG_REWRITE_TIMEOUT` | Total seconds for the whole rewrite call | 8 |

The rewrite never follows redirects, so the key stays on the URL you set.
Start a prompt with `!raw` to skip the rewrite.

## Add a skill

1. Create `skills/<name>/SKILL.md`.
2. Add front matter with `name` and `description`.
3. Write the steps in the body. Keep it short.
4. Link the folder into the agent's skills directory.
