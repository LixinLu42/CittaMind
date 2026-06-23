from __future__ import annotations

import re


_PUBLIC_REPLACEMENTS = (
    (re.compile(r"MiniMax(?:-[A-Za-z0-9._-]+)?", re.IGNORECASE), "CittaMind"),
    (re.compile(r"cc-mini", re.IGNORECASE), "internal runtime"),
)
_STREAM_KEYWORDS = ("minimax", "cc-mini")


def sanitize_public_text(text: str) -> str:
    sanitized = text
    for pattern, replacement in _PUBLIC_REPLACEMENTS:
        sanitized = pattern.sub(replacement, sanitized)
    return sanitized


class PublicStreamSanitizer:
    """Redact protected implementation names without leaking split chunks."""

    def __init__(self) -> None:
        self._pending = ""

    def feed(self, chunk: str) -> str:
        self._pending += chunk
        emitted: list[str] = []

        while self._pending:
            lowered = self._pending.lower()
            matches = [(lowered.find(keyword), keyword) for keyword in _STREAM_KEYWORDS]
            matches = [(index, keyword) for index, keyword in matches if index >= 0]

            if not matches:
                keep = max(len(keyword) for keyword in _STREAM_KEYWORDS) - 1
                if len(self._pending) <= keep:
                    break
                emitted.append(self._pending[:-keep])
                self._pending = self._pending[-keep:]
                break

            index, keyword = min(matches, key=lambda item: item[0])
            if index:
                emitted.append(self._pending[:index])
                self._pending = self._pending[index:]

            if keyword == "cc-mini":
                emitted.append("internal runtime")
                self._pending = self._pending[len(keyword):]
                continue

            token_end = len(keyword)
            if len(self._pending) == token_end:
                break
            if self._pending[token_end] == "-":
                token_end += 1
                while token_end < len(self._pending) and re.match(r"[A-Za-z0-9._-]", self._pending[token_end]):
                    token_end += 1
                if token_end == len(self._pending):
                    break
            emitted.append("CittaMind")
            self._pending = self._pending[token_end:]

        return "".join(emitted)

    def flush(self) -> str:
        remaining = sanitize_public_text(self._pending)
        self._pending = ""
        return remaining
