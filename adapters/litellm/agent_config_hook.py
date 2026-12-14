"""LiteLLM pre-call hook: apply the shared prompt enhancement at the gateway.

API-key clients go through the gateway, so they never run an agent CLI hook.
This hook gives them the same additions and optional rewrite.

It acts on every request whose last message is a user turn, including
background calls from a client (title or summary requests). The additions
apply to all of them. The rewrite skips tiny prompts (MIN_CHARS), long
prompts (MAX_CHARS) and text that the harness injected.
"""

from __future__ import annotations

import asyncio
import os
import re
import sys
from pathlib import Path

# Find lib/enhance.py: AGENT_CONFIG_DIR first, then the repo or Nix layout
# (adapters/litellm/<this file> -> ../../lib).
_here = Path(__file__).resolve().parent
for _base in (os.environ.get("AGENT_CONFIG_DIR"), str(_here.parent.parent)):
    if _base and (Path(_base) / "lib" / "enhance.py").is_file():
        sys.path.insert(0, str(Path(_base) / "lib"))
        break

try:
    from litellm.integrations.custom_logger import CustomLogger
except Exception:  # pragma: no cover - lets the module import in tests
    class CustomLogger:  # type: ignore[no-redef]
        pass

try:
    import enhance
except Exception as _exc:  # noqa: BLE001
    enhance = None  # type: ignore[assignment]
    print(f"agent-config: cannot import enhance: {_exc}", file=sys.stderr)

# Call types whose payload has a "messages" list.
_MESSAGE_CALL_TYPES = {
    "completion",
    "acompletion",
    "anthropic_messages",
    "aanthropic_messages",
}
SKIP_META_KEY = "agent_config_skip"


# Text blocks that a client harness injects, such as <system-reminder>...</system-reminder>.
# A user did not type them, so they must not go to the rewrite model.
_WRAPPED = re.compile(r"^<([A-Za-z][\w:.-]*)(\s[^>]*)?>.*</\1>$", re.DOTALL)


def _is_injected(text: str) -> bool:
    t = text.strip()
    return t.startswith("<system-reminder>") or bool(_WRAPPED.match(t))


def _truthy(value) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _should_skip(data: dict) -> bool:
    """Skip when the caller asks, or when this is our own rewrite request."""
    for key in ("metadata", "litellm_metadata"):
        meta = data.get(key)
        if isinstance(meta, dict) and _truthy(meta.get(SKIP_META_KEY)):
            return True
    request = data.get("proxy_server_request")
    headers = request.get("headers") if isinstance(request, dict) else None
    if isinstance(headers, dict):
        for name, value in headers.items():
            if str(name).lower() == enhance.SKIP_HEADER.lower() and _truthy(value):
                return True
    return False


def _last_user_text(messages: list):
    """Return (index, typed_text) of the last message if it is a plain user turn.

    A final message with tool results is mid-loop, not a new user prompt, so
    it returns None. typed_text joins only text the user typed. It can be
    empty when every block is injected, so the additions still apply.
    """
    if not messages or not isinstance(messages[-1], dict):
        return None
    msg = messages[-1]
    if msg.get("role") != "user":
        return None
    content = msg.get("content")
    index = len(messages) - 1
    if isinstance(content, str):
        return index, ("" if _is_injected(content) else content)
    if isinstance(content, list):
        texts, saw_text = [], False
        for block in content:
            if not isinstance(block, dict):
                return None
            kind = block.get("type")
            if kind in ("tool_result", "tool_use"):
                return None
            if kind == "text" and isinstance(block.get("text"), str):
                saw_text = True
                if not _is_injected(block["text"]):
                    texts.append(block["text"])
        if saw_text:
            return index, "\n".join(texts)
    return None


def _append(msg: dict, extra: str) -> None:
    content = msg["content"]
    if isinstance(content, str):
        msg["content"] = f"{content}\n\n{extra}"
    else:
        # A new text block keeps images and other blocks untouched.
        content.append({"type": "text", "text": extra})


class AgentConfigHook(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        try:
            if enhance is None or call_type not in _MESSAGE_CALL_TYPES:
                return data
            if not isinstance(data, dict) or _should_skip(data):
                return data
            messages = data.get("messages")
            found = _last_user_text(messages) if isinstance(messages, list) else None
            if not found:
                return data
            index, text = found
            # The rewrite does blocking network I/O, so keep it off the loop.
            # wait_for is a second guard: rewrite() has its own total deadline,
            # but the gateway must never wait on it past the timeout.
            limit = enhance.rewrite_timeout() + 1.0
            try:
                extra = await asyncio.wait_for(
                    asyncio.to_thread(enhance.build_extra, text), timeout=limit
                )
            except asyncio.TimeoutError:
                print("agent-config: rewrite timed out, using additions only", file=sys.stderr)
                extra = enhance.load_additions()
            if extra:
                _append(messages[index], extra)
        except Exception as exc:  # noqa: BLE001 - never break the request
            print(f"agent-config: hook error: {exc}", file=sys.stderr)
        return data


proxy_handler_instance = AgentConfigHook()
