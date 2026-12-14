"""Shared prompt-enhancement logic.

Two callers use this module: bin/enhance-prompt (agent CLI hooks) and
adapters/litellm/agent_config_hook.py (LiteLLM gateway). Keep it stdlib-only
so it runs anywhere without a build step.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.request
from pathlib import Path
from typing import Optional

RAW_MARKER = "!raw"
# Sent on the rewrite request so a LiteLLM hook can skip it. Without this,
# the rewrite call would pass through the same gateway and loop.
SKIP_HEADER = "X-Agent-Config-Skip"
CLARIFIED_LABEL = "Clarified request:"


def log(msg: str) -> None:
    # stderr only: stdout belongs to the hook protocol.
    print(f"agent-config: {msg}", file=sys.stderr)


def find_root(start: Optional[Path] = None) -> Path:
    """Return the directory that holds prompt/.

    Order: AGENT_CONFIG_DIR, then the parent of this file's lib/ directory.
    """
    env = os.environ.get("AGENT_CONFIG_DIR")
    if env:
        return Path(env)
    here = (start or Path(__file__)).resolve()
    return here.parent.parent


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def strip_comments(text: str) -> str:
    """Drop HTML comment blocks so starter files can explain themselves."""
    out, i = [], 0
    while True:
        start = text.find("<!--", i)
        if start < 0:
            out.append(text[i:])
            break
        out.append(text[i:start])
        end = text.find("-->", start)
        if end < 0:
            break
        i = end + 3
    return "".join(out).strip()


def load_additions(root: Optional[Path] = None) -> str:
    root = root or find_root()
    return strip_comments(_read(root / "prompt" / "additions.md"))


def load_rewrite_prompt(root: Optional[Path] = None) -> str:
    root = root or find_root()
    return strip_comments(_read(root / "prompt" / "rewrite.md"))


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def rewrite_configured() -> bool:
    return bool(
        os.environ.get("AGENT_CONFIG_REWRITE_URL")
        and os.environ.get("AGENT_CONFIG_REWRITE_MODEL")
    )


def should_rewrite(prompt: str) -> bool:
    if not rewrite_configured():
        return False
    stripped = prompt.lstrip()
    if stripped.startswith(RAW_MARKER):
        return False
    return len(stripped) >= _env_int("AGENT_CONFIG_REWRITE_MIN_CHARS", 40)


def rewrite(prompt: str, root: Optional[Path] = None) -> Optional[str]:
    """Ask an OpenAI-compatible endpoint to clarify the prompt.

    Returns None on any problem. It must never block or break the user.
    """
    try:
        system = load_rewrite_prompt(root)
        base = os.environ["AGENT_CONFIG_REWRITE_URL"].rstrip("/")
        body = {
            "model": os.environ["AGENT_CONFIG_REWRITE_MODEL"],
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        headers = {"Content-Type": "application/json", SKIP_HEADER: "1"}
        key = os.environ.get("AGENT_CONFIG_REWRITE_KEY")
        if key:
            headers["Authorization"] = f"Bearer {key}"
        req = urllib.request.Request(
            base + "/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        timeout = _env_float("AGENT_CONFIG_REWRITE_TIMEOUT", 8.0)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        text = payload["choices"][0]["message"]["content"]
        if not isinstance(text, str) or not text.strip():
            return None
        return text.strip()
    except Exception as exc:  # noqa: BLE001 - any failure means "no rewrite"
        log(f"rewrite skipped: {type(exc).__name__}: {exc}")
        return None


def build_extra(prompt: str, root: Optional[Path] = None) -> str:
    """Return the text to add after the user's prompt (may be empty)."""
    parts = []
    if should_rewrite(prompt):
        clarified = rewrite(prompt, root)
        if clarified:
            parts.append(f"{CLARIFIED_LABEL} {clarified}")
    additions = load_additions(root)
    if additions:
        parts.append(additions)
    return "\n\n".join(parts)


def enhance_text(prompt: str, root: Optional[Path] = None) -> str:
    extra = build_extra(prompt, root)
    return f"{prompt}\n\n{extra}" if extra else prompt


def claude_hook_output(extra: str) -> str:
    """Claude Code hook JSON. Empty string means "print nothing"."""
    if not extra:
        return ""
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": extra,
            }
        }
    )
