<!--
How to fill this in:
- Write short, active sentences. Use tables for facts and code blocks for commands.
- Keep every section. Write "None." when a section does not apply.
- Never write a key or token here.
- Delete these comments before you open the pull request.
-->

## Summary

<!-- What changes and why, in two to four sentences. Link the issue or the PR this follows. -->

## Changelog

<!-- One line for each change a reader of `git log` must know. Remove a heading that has no lines. -->

### Added

-

### Changed

-

### Removed

-

### Fixed

-

## Agents affected

<!-- Each agent or caller whose behaviour changes: Claude Code, OpenCode, Codex CLI, enhance-prompt, delegate. -->

| Agent | What changes |
|---|---|
| | |

## Skills

<!-- Skills added, removed or changed, in skills/ or upstream-skills.nix. For an upstream skill, give its repo and licence. -->

| Skill | Source | Action |
|---|---|---|
| | | add / change / remove |

## Consumers

<!--
Repos that pin this one and what they must do after merge. Example: Altirix/nix-config pins agent-config in
flake.lock. A squash merge makes a new commit, so repin to main after merge:
  nix flake update agent-config
-->

| Repo | Step |
|---|---|
| | |

## Testing

<!-- What ran and what you checked. Tick only what ran. -->

- [ ] `python3 tests/test_enhance.py`
- [ ] `nix flake check`
- [ ] `nix eval --json .#lib.skills` lists the expected skills
- [ ] Tried in an agent: <!-- agent, and what you checked -->

## Risk and rollback

<!-- What can break, and how to go back. A consumer goes back by pinning the previous commit. -->

## Checklist

- [ ] Docs changed with the code (README, the adapter's README)
- [ ] No lab value added: no host names, addresses or keys of one network. Examples use example.com.
- [ ] Upstream skills: the licence allows reuse, and nothing here already covers the skill
- [ ] Notes for AI sessions are in `claude/`, and no human doc links to them
- [ ] Follow-up work is in an issue: <!-- link, or "None." -->
