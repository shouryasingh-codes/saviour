from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class MemoryTurn:
    role: str
    text: str


class RollingMemoryWindow:
    def __init__(self, max_turns: int = 8, max_chars: int = 3200) -> None:
        self.max_turns = max_turns
        self.max_chars = max_chars
        self._turns: deque[MemoryTurn] = deque(maxlen=max_turns)

    def add(self, role: str, text: str) -> None:
        cleaned = " ".join(text.split())
        if cleaned:
            self._turns.append(MemoryTurn(role=role, text=cleaned))
            self._trim_chars()

    def extend(self, messages: Iterable[dict[str, object]]) -> None:
        for message in messages:
            self.add(str(message.get("role", "")), str(message.get("text", "")))

    def as_prompt_context(self) -> str:
        return "\n".join(f"{turn.role}: {turn.text}" for turn in self._turns)

    def as_list(self) -> list[dict[str, str]]:
        return [{"role": turn.role, "text": turn.text} for turn in self._turns]

    def _trim_chars(self) -> None:
        while self._turns and len(self.as_prompt_context()) > self.max_chars:
            self._turns.popleft()
