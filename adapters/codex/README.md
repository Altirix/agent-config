# Codex CLI adapter

Codex CLI reads `AGENTS.md`. Link it to `~/.codex/AGENTS.md`.

## Unknown

I do not know if Codex CLI has a prompt-submit hook. Check the Codex docs.
Until you confirm one, Codex gets no prompt improvement from this repo.

## Options

| Case | Result |
|---|---|
| Codex uses the Bifrost gateway (`/v1`) with a virtual key | Only `AGENTS.md` applies. The gateway does not change prompts |
| Codex uses a subscription login | No hook. Only `AGENTS.md` applies |
