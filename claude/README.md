# Notes for AI sessions

Human docs do not link here.

## Test the script

```sh
cd <repo>
echo '{"prompt":"fix the login bug in auth"}' | bin/enhance-prompt --format claude-hook
echo 'plain text' | bin/enhance-prompt --text
python3 tests/test_enhance.py
```

Rewrite fallback test: set `AGENT_CONFIG_REWRITE_URL=http://127.0.0.1:1/v1`,
`AGENT_CONFIG_REWRITE_MODEL=x`, and use a prompt over 40 chars.
Expect a stderr line and normal output.

## Nix

There is no flake.lock yet. Run `nix flake lock` where GitHub is reachable.
Flakes only see tracked files. Run `git add -A` (no commit) before `nix build .#enhance-prompt`.

## Verified

- LiteLLM source checked: nixpkgs `python3Packages.litellm` 1.113.0.
  `CustomLogger.async_pre_call_hook(user_api_key_dict, cache, data, call_type)` exists.
  Call types `completion`, `acompletion`, `anthropic_messages`, `aanthropic_messages` exist.
  Callbacks in `litellm_settings.callbacks` are invoked via this hook.

- Hook module imported with `python3.withPackages (p: [p.litellm])` (1.113.0).
  It subclasses `CustomLogger`. Offline calls of `async_pre_call_hook` appended text for
  string and block content. They skipped tool results, the metadata flag, the skip header,
  junk input, and the `responses` call type.
- Nix build: `nix build .#enhance-prompt --override-input nixpkgs flake:nixpkgs --no-write-lock-file`
  (the sandbox could not reach the GitHub API for the unlocked input). `nix flake check` passed on x86_64-linux.

## Unverified

- Claude Code hook JSON shape was written from docs memory, not tested in a live Claude Code.
- `proxy_server_request.headers` in the LiteLLM `data` dict: the code reads it defensively. Not tested on a live proxy.
- The `callbacks: file.instance` form in LiteLLM `config.yaml` was not run end to end.
- OpenCode provider and MCP config keys: not checked against current docs.
- Codex CLI prompt hook: unknown.
- `!raw` skips the rewrite only. Additions still apply. This is a design choice.
