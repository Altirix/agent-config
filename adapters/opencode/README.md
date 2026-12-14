# OpenCode adapter

OpenCode reads `AGENTS.md` natively. No hook exists here yet.
I am not sure of the OpenCode plugin API, so I did not write one.

## Setup

1. Link `AGENTS.md` to `~/.config/opencode/AGENTS.md`.
2. Point OpenCode at the LiteLLM gateway in `~/.config/opencode/opencode.json`. Define a provider with `npm: "@ai-sdk/openai-compatible"`, `options.baseURL` set to the gateway `/v1` URL, and the key in `options.apiKey`.
3. Add MCP servers under the `mcp` key of the same file. Check the OpenCode docs for the current schema.
4. Gateway traffic gets prompt improvement from the LiteLLM adapter.

Check the schema in the OpenCode docs before you rely on these keys.
