# LiteLLM adapter

`agent_config_hook.py` runs the shared enhancement on the gateway.
It covers API-key clients. Subscription CLIs bypass the gateway and need their own hook.

## What it does

1. Finds the last message of the request.
2. Acts only if that message is a user turn with text. Tool results are skipped.
3. Appends the additions and the optional rewrite to that message.
4. Never raises. On any error it returns the request unchanged.

It handles call types `completion`, `acompletion`, `anthropic_messages`, and `aanthropic_messages`.

## Enable

1. Make the hook file and `lib/enhance.py` available to the proxy.
   - With Nix: use `${pkgs.enhance-prompt}/share/agent-config/adapters/litellm/agent_config_hook.py`.
   - Else: copy `adapters/litellm/agent_config_hook.py` next to `config.yaml` and set `AGENT_CONFIG_DIR` to this repo.
2. Add the callback to `config.yaml`:

```yaml
litellm_settings:
  callbacks: agent_config_hook.proxy_handler_instance
```

3. Set env vars for the proxy process.

| Variable | Meaning |
|---|---|
| `AGENT_CONFIG_DIR` | Repo root. Needed if the hook file was copied alone. |
| `AGENT_CONFIG_REWRITE_URL` | Base URL of the rewrite endpoint. Use a cheap model. |
| `AGENT_CONFIG_REWRITE_MODEL` | Model for the rewrite |
| `AGENT_CONFIG_REWRITE_KEY` | Key for that endpoint |
| `AGENT_CONFIG_REWRITE_MIN_CHARS` | Shortest prompt to rewrite (default 40) |

4. Restart the proxy.

## Skip the hook

| Method | How |
|---|---|
| Request metadata | Send `"metadata": {"agent_config_skip": "true"}` |
| Header | Send `X-Agent-Config-Skip: 1` |
| Prompt marker | Start the prompt with `!raw` (skips the rewrite only) |

The rewrite request sets the header itself. This stops a loop when the rewrite URL points at this same gateway.
