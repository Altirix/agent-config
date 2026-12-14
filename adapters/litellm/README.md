# LiteLLM adapter

`agent_config_hook.py` runs the shared enhancement on the gateway.
It covers API-key clients. Subscription CLIs bypass the gateway and need their own hook.

## What it does

1. Finds the last message of the request.
2. Acts only if that message is a user turn with text. Tool results are skipped.
3. Appends the additions and the optional rewrite to that message.
4. Sends only text the user typed to the rewrite model. Blocks that start with `<system-reminder>`, or that are wrapped in one `<tag>...</tag>` pair, are left out.
5. Never raises. On any error it returns the request unchanged.
6. Waits at most `AGENT_CONFIG_REWRITE_TIMEOUT` plus 1 second for the rewrite. On a timeout it adds the additions only.

The hook acts on every request whose last message is a user turn.
This includes background calls from a client, such as title or summary requests.
The additions apply to all of them.
The rewrite skips prompts shorter than MIN_CHARS or longer than MAX_CHARS.

It handles call types `completion`, `acompletion`, `anthropic_messages`, and `aanthropic_messages`.
It does not touch Responses API traffic (`responses`, `aresponses`). Codex CLI uses that API, so it gets no change here.

## Enable

1. Make the hook module importable by the proxy. LiteLLM finds the callback through `sys.path`, not through the config file location.
   - Add the folder `adapters/litellm` to `PYTHONPATH` of the proxy process.
   - With Nix: `PYTHONPATH=${pkgs.enhance-prompt}/share/agent-config/adapters/litellm`.
   - The hook finds `lib/enhance.py` two folders up. If you copy the hook file alone, set `AGENT_CONFIG_DIR` to this repo.
2. Add the callback to `config.yaml`:

```yaml
litellm_settings:
  callbacks: agent_config_hook.proxy_handler_instance
```

3. Set env vars for the proxy process.

| Variable | Meaning |
|---|---|
| `AGENT_CONFIG_DIR` | Repo root. Needed if the hook file was copied alone. Needs a `prompt/` folder, else it is ignored. |
| `AGENT_CONFIG_REWRITE_URL` | Base URL of the rewrite endpoint. Use a cheap model. |
| `AGENT_CONFIG_REWRITE_MODEL` | Model for the rewrite |
| `AGENT_CONFIG_REWRITE_KEY` | Key for that endpoint |
| `AGENT_CONFIG_REWRITE_MIN_CHARS` | Shortest prompt to rewrite (default 40) |
| `AGENT_CONFIG_REWRITE_MAX_CHARS` | Longest prompt to rewrite (default 4000) |
| `AGENT_CONFIG_REWRITE_TIMEOUT` | Total seconds for the whole rewrite call (default 8) |

4. Restart the proxy.

## Skip the hook

| Method | How |
|---|---|
| Request metadata | Send `"metadata": {"agent_config_skip": "true"}` |
| Header | Send `X-Agent-Config-Skip: 1` |
| Prompt marker | Start the prompt with `!raw` (skips the rewrite only) |

The rewrite request sets the header itself. This stops a loop when the rewrite URL points at this same gateway.
