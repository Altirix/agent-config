# agent-config

The owned layer of an agent-agnostic setup.
Coding agents are swappable. Your instructions, skills, and prompt rules stay here.

## Layout

| Path | Purpose |
|---|---|
| `AGENTS.md` | Shared instructions for all agents |
| `skills/<name>/SKILL.md` | Agent Skills (front matter plus markdown) |
| `upstream-skills.nix` | Skills taken from other repositories |
| `prompt/` | `rewrite.md` (rewrite system prompt), `additions.md` (static context) |
| `lib/enhance.py` | Prompt improvement logic (stdlib only) |
| `bin/enhance-prompt` | CLI wrapper for agent hooks |
| `adapters/` | Thin wiring per agent |
| `flake.nix` | Builds `enhance-prompt`. Gives `lib.skills` |

## How prompt improvement works

1. An agent hook sends the prompt.
2. The script appends `prompt/additions.md` if it has content.
3. If rewrite is configured, the script asks a model for a clearer prompt and adds it as "Possible clarification of the user's request (generated, may be wrong):".
   The rewrite is cut to 2000 characters. The agent may ignore it.
4. On any error or timeout, the script skips the rewrite. It never blocks your prompt. It always exits 0.
5. The rewrite is skipped for prompts shorter than MIN_CHARS or longer than MAX_CHARS.

| Caller | Adapter |
|---|---|
| Claude Code hook | `adapters/claude-code/` |
| OpenCode | `adapters/opencode/` (no hook yet) |
| Codex CLI | `adapters/codex/` (hook unknown) |

## Gateway

The agents reach models through a [Bifrost](https://github.com/maximhq/bifrost) gateway.
The gateway does not change prompts. Only an agent hook adds the prompt improvement.

| API of the gateway | Path | Used by |
|---|---|---|
| OpenAI | `/v1` | OpenCode, Codex CLI, the rewrite, delegate-mcp |
| Anthropic | `/anthropic` | Claude Code |

Each client sends its own virtual key (`sk-bf-...`) in `Authorization: Bearer` or `x-api-key`.
Models are named `<provider>/<model>`, for example `openrouter/qwen/qwen3-coder`.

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
| `AGENT_CONFIG_REWRITE_URL` | OpenAI-compatible base URL, for example the gateway's `/v1` | Rewrite off |
| `AGENT_CONFIG_REWRITE_MODEL` | Model name for the rewrite | Rewrite off |
| `AGENT_CONFIG_REWRITE_KEY` | API key for the rewrite, for example a virtual key of the gateway | None |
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

## Use a skill from another repository

1. Add the repository as a flake input with `flake = false`.
2. Add the input and the skill names to `upstream-skills.nix`. Give `dir` if its skills are not in `skills/`.
3. Run `nix flake lock`, then `nix flake check`.

Evaluation fails if a name is used twice or a skill is missing.
The check fails if a skill's front matter `name` is not its folder name.

| Source | Licence | Skills taken |
|---|---|---|
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | MIT | See `upstream-skills.nix` |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT | `ui-ux-pro-max`. Needs `python3` on `PATH` |

"How to write code" in `AGENTS.md` takes its rules from [ponytail](https://github.com/DietrichGebert/ponytail) (MIT).
The plugin itself is not used.

## Checks

`nix flake check` runs the Python tests, builds `enhance-prompt` and checks the skills.
CI runs the same command on each pull request and on `main`.

## Skill list for Nix

`lib.skills` maps each skill name to its folder in the Nix store.
It holds the skills in `skills/` and the upstream skills.
The paths are plain, so a consumer reads the list without a build.

```nix
lib.mapAttrs' (name: path: lib.nameValuePair "claude-code/skills/${name}" { source = path; })
  inputs.agent-config.lib.skills
```
