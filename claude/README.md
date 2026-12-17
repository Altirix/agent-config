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

`flake.lock` exists. Update it with `nix flake update` where GitHub is reachable.
Flakes only see tracked files. Run `git add -A` (no commit) before `nix build .#enhance-prompt`.

## Verified

- Nix build: `nix build .#enhance-prompt --override-input nixpkgs flake:nixpkgs --no-write-lock-file`
  (the sandbox could not reach the GitHub API for the unlocked input). `nix flake check` passed on x86_64-linux.

- `lib.skills` and the skills check (2026-12-15): `nix eval .#lib.skills` lists `delegate` and the 6 upstream skills.
  `nix flake check` passed on x86_64-linux. A duplicate name and a missing skill each stop evaluation with a clear error.
- The `agent-skills` input is `git+https`, not `github:`. In a cloud session the GitHub API and tarball URLs
  answer 403 for repositories not attached to the session. Git reads work. Lock with `nix flake lock`.
- The upstream skills chosen have no links to files outside their own folder (checked with grep).

- LiteLLM removed (2026-12-15): the gateway is Bifrost. Its plugins are Go, so the Python gateway hook
  and the `X-Agent-Config-Skip` header went too. `python3 tests/test_enhance.py`: 14 tests pass.

- CI (2026-12-16): `checks.tests` runs `tests/test_enhance.py` in the Nix sandbox (patched shebangs). Its local
  servers on 127.0.0.1 work there. `nix flake check -L` passed on x86_64-linux with all three checks.

- ui-ux-pro-max (2026-12-16): `scripts/search.py` ran from its store path (read only) and found results.
  It reads `data/` next to the script and writes only to a folder given with `--output-dir`.

## Unverified

- Claude Code hook JSON shape was written from docs memory, not tested in a live Claude Code.
- OpenCode provider and MCP config keys: not checked against current docs.
- No client here was run against a live Bifrost gateway.
- Codex CLI prompt hook: unknown.
- `!raw` skips the rewrite only. Additions still apply. This is a design choice.
