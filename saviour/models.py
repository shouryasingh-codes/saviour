from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Question:
    id: str
    prompt: str
    focus: str
    expected_signals: tuple[str, ...]
    guidance: str

    def public_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "prompt": self.prompt,
            "focus": self.focus,
            "guidance": self.guidance,
        }


@dataclass(frozen=True)
class MeetingTurn:
    id: str
    role: str
    prompt: str
    focus: str
    expected_signals: tuple[str, ...]


@dataclass(frozen=True)
class ScoreResult:
    overall: int
    label: str
    criteria: dict[str, int]
    strengths: list[str]
    improvements: list[str]
    word_count: int
    dimensions: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)
