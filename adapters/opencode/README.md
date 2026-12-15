# OpenCode adapter

OpenCode reads `AGENTS.md` natively. No hook exists here yet.
I am not sure of the OpenCode plugin API, so I did not write one.
OpenCode gets `AGENTS.md` and no prompt improvement.

## Setup

1. Link `AGENTS.md` to `~/.config/opencode/AGENTS.md`.
2. Point OpenCode at the Bifrost gateway in `~/.config/opencode/opencode.json`.
   Define a provider with `npm: "@ai-sdk/openai-compatible"`.
   Set `options.baseURL` to the gateway `/v1` URL, for example `http://gateway.example:4000/v1`.
   Set `options.apiKey` to the virtual key of this client. Name models `<provider>/<model>`.
3. Add MCP servers under the `mcp` key of the same file. Check the OpenCode docs for the current schema.

Check the schema in the OpenCode docs before you rely on these keys.
