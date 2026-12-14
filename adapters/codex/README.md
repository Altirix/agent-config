# Codex CLI adapter

Codex CLI reads `AGENTS.md`. Link it to `~/.codex/AGENTS.md`.

## Unknown

I do not know if Codex CLI has a prompt-submit hook. Check the Codex docs.
Until you confirm one, Codex gets no prompt improvement from this repo.

## Options

| Case | Result |
|---|---|
| Codex uses the LiteLLM gateway with an API key | The LiteLLM adapter does not apply. Codex uses the Responses API (`responses`, `aresponses`), which the hook does not touch. Only `AGENTS.md` applies |
| Codex uses a subscription login | No hook. Only `AGENTS.md` applies |
