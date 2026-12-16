# Agent instructions

These rules apply to every coding agent in every repository.
A repository's own AGENTS.md adds to them and wins on conflict.

## How to work

1. Read the relevant files before you edit them.
2. Make small, focused changes. Do one thing per change.
3. Run the project's checks (tests, lint, build) before you say the work is done.
4. Say what you could not verify. Do not claim success without evidence.
5. Never commit secrets. Do not print them in output or logs.
6. Ask before destructive actions (delete, force push, reset, drop).
7. Ask before outward actions (push, publish, deploy, send a message).
8. Keep config in its own files. Do not inline it in code or scripts.
9. Write docs in simplified English: short, active sentences.

## How to write code

1. Do not build what nobody asked for. Name what you skipped in one line.
2. Reuse first: this codebase, then the standard library, then a dependency it already has. Write new code last.
3. Add no abstraction, wrapper or option for later use. Keep config in its own files.
4. To fix a bug, find every caller first. Fix the root cause once, in the shared code.
5. Code that you move keeps its error handling and validation.
6. New logic with a branch, loop, parser or security effect gets one small test.
7. Mark a known limit in a comment: `shortcut: <limit>, <when to upgrade>`.
8. Never cut validation at trust boundaries, data-loss handling, security or accessibility.

## Owner preferences

<!-- The owner fills this section. Leave it empty until then. -->
