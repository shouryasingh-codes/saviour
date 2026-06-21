from __future__ import annotations

import re
from dataclasses import asdict, dataclass


WORD_PATTERN = re.compile(r"[a-zA-Z][a-zA-Z'-]*")
SENTENCE_PATTERN = re.compile(r"[.!?]+")

POSITIVE_TERMS = {
    "clear",
    "confident",
    "deliver",
    "help",
    "improve",
    "own",
    "plan",
    "resolve",
    "support",
    "tested",
    "value",
}
NEGATIVE_TERMS = {
    "bad",
    "blocked",
    "confused",
    "delay",
    "failed",
    "issue",
    "missed",
    "problem",
    "risk",
    "stuck",
}
FILLER_TERMS = {"actually", "basically", "just", "like", "maybe", "somehow", "stuff", "things"}
STRUCTURE_TERMS = {
    "first",
    "second",
    "then",
    "next",
    "because",
    "therefore",
    "however",
    "finally",
    "impact",
    "plan",
    "risk",
    "result",
}


@dataclass(frozen=True)
class AssessmentQuestion:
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
class NLPFeatures:
    sentiment: float
    clarity: float
    word_count: int
    sentence_count: int
    grammar: float
    structure: float
    filler_ratio: float
    expected_signal_hits: int

    def as_dict(self) -> dict[str, float | int]:
        return asdict(self)


ASSESSMENT_QUESTIONS: tuple[AssessmentQuestion, ...] = (
    AssessmentQuestion(
        id="introduction",
        prompt=(
            "You are joining a new software project team. Introduce yourself, "
            "mention one strength, and explain how you will contribute."
        ),
        focus="confidence",
        expected_signals=("role", "experience", "strength", "team", "contribute", "help", "deliver"),
        guidance="Aim for 3-5 sentences with a role, strength, and contribution.",
    ),
    AssessmentQuestion(
        id="delay_update",
        prompt=(
            "Your task is delayed by two days. How will you communicate the "
            "situation and recovery plan to your manager?"
        ),
        focus="structure",
        expected_signals=("delay", "reason", "impact", "plan", "update", "complete", "deadline", "risk"),
        guidance="Include the reason, impact, new plan, and a clear next update.",
    ),
    AssessmentQuestion(
        id="stakeholder_conflict",
        prompt=(
            "A senior stakeholder disagrees with your proposed approach in a meeting. "
            "How will you respond while keeping the conversation professional?"
        ),
        focus="clarity",
        expected_signals=("listen", "understand", "concern", "data", "option", "align", "next", "professional"),
        guidance="Show calm acknowledgement, evidence, and a collaborative next step.",
    ),
    AssessmentQuestion(
        id="client_email_rewrite",
        prompt=(
            "Rewrite this rough update professionally: 'The feature is not ready. "
            "Testing found problems. We need more time.'"
        ),
        focus="grammar",
        expected_signals=("feature", "testing", "issue", "impact", "timeline", "update", "ready", "complete"),
        guidance="Use client-safe language with ownership, impact, and a revised timeline.",
    ),
    AssessmentQuestion(
        id="technical_explanation",
        prompt=(
            "Explain an API or a database to a non-technical client in simple "
            "language, using one example."
        ),
        focus="technical_explanation",
        expected_signals=("api", "database", "data", "request", "store", "example", "like", "information"),
        guidance="Avoid jargon, define the idea, and give an everyday example.",
    ),
)


def words(text: str) -> list[str]:
    return [word.lower() for word in WORD_PATTERN.findall(text)]


def extract_nlp_features(answer: str, expected_signals: tuple[str, ...] = ()) -> NLPFeatures:
    tokens = words(answer)
    word_count = len(tokens)
    if word_count == 0:
        return NLPFeatures(
            sentiment=0.0,
            clarity=0.0,
            word_count=0,
            sentence_count=0,
            grammar=0.0,
            structure=0.0,
            filler_ratio=0.0,
            expected_signal_hits=0,
        )

    token_set = set(tokens)
    sentence_count = max(1, len(SENTENCE_PATTERN.findall(answer)))
    positive = sum(1 for token in tokens if token in POSITIVE_TERMS)
    negative = sum(1 for token in tokens if token in NEGATIVE_TERMS)
    sentiment = max(-1.0, min(1.0, (positive - negative) / max(4, word_count / 4)))
    filler_count = sum(1 for token in tokens if token in FILLER_TERMS)
    filler_ratio = filler_count / word_count
    average_sentence_length = word_count / sentence_count
    sentence_length_penalty = max(0.0, average_sentence_length - 24) * 2.0
    clarity = max(0.0, min(1.0, 0.72 + min(0.22, word_count / 180) - filler_ratio * 1.8 - sentence_length_penalty / 100))
    grammar = max(
        0.0,
        min(
            1.0,
            0.46
            + (0.18 if answer[:1].isupper() else 0.0)
            + (0.18 if answer.rstrip()[-1:] in ".!?" else 0.0)
            + min(0.18, sentence_count * 0.04)
            - filler_ratio,
        ),
    )
    structure_hits = sum(1 for token in tokens if token in STRUCTURE_TERMS)
    structure = max(0.0, min(1.0, 0.28 + structure_hits * 0.11 + min(0.20, sentence_count * 0.04)))
    signal_hits = sum(1 for signal in expected_signals if any(token.startswith(signal) for token in token_set))

    return NLPFeatures(
        sentiment=round(sentiment, 3),
        clarity=round(clarity, 3),
        word_count=word_count,
        sentence_count=sentence_count,
        grammar=round(grammar, 3),
        structure=round(structure, 3),
        filler_ratio=round(filler_ratio, 3),
        expected_signal_hits=signal_hits,
    )
