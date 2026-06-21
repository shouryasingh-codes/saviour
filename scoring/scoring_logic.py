from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable

from saviour.models import ScoreResult

from .assessment_engine import extract_nlp_features, words


SENTENCE_PATTERN = re.compile(r"[.!?]+")
FILLERS = {"actually", "basically", "just", "like", "maybe", "perhaps", "somehow", "stuff", "things"}
HEDGES = {"maybe", "perhaps", "try", "hopefully", "probably", "guess", "might"}
ACTION_WORDS = {
    "will",
    "delivered",
    "deliver",
    "completed",
    "complete",
    "resolved",
    "resolve",
    "tested",
    "test",
    "reviewed",
    "review",
    "created",
    "create",
    "owned",
    "own",
    "lead",
    "communicate",
    "update",
    "prioritize",
    "implement",
    "verify",
}
STRUCTURE_WORDS = {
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
    "timeline",
    "dependency",
    "trade",
}
EXPLANATION_WORDS = {
    "because",
    "means",
    "example",
    "for",
    "like",
    "so",
    "works",
    "allows",
    "helps",
    "data",
    "user",
    "step",
    "result",
}
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "by",
    "for",
    "how",
    "i",
    "in",
    "is",
    "it",
    "of",
    "one",
    "or",
    "the",
    "to",
    "using",
    "what",
    "will",
    "with",
    "you",
    "your",
}

LLMEvaluator = Callable[[str, str, str], dict[str, float]]


def _clamp(value: float) -> int:
    return max(0, min(100, round(value)))


def _label(score: int) -> str:
    if score >= 75:
        return "Strong"
    if score >= 55:
        return "Moderate"
    if score >= 30:
        return "Weak"
    return "Off-topic"


def _to_ten(score: int) -> float:
    return round(score / 10, 1)


def score_answer(
    prompt: str,
    answer: str,
    focus: str,
    expected_signals: tuple[str, ...],
    level: str | None = None,
    llm_evaluator: LLMEvaluator | None = None,
) -> ScoreResult:
    text = answer.strip()
    tokens = words(text)
    word_count = len(tokens)
    if word_count < 4:
        return ScoreResult(
            overall=8,
            label="Off-topic",
            criteria={
                "confidence": 10,
                "grammar": 10,
                "clarity": 10,
                "structure": 5,
                "technical_explanation": 5,
                "relevance": 5,
            },
            strengths=[],
            improvements=["Write a complete answer that directly addresses the question."],
            word_count=word_count,
            dimensions={"confidence": 1.0, "clarity": 1.0, "structure": 0.5},
        )

    feature_set = extract_nlp_features(text, expected_signals)
    token_set = set(tokens)
    prompt_terms = set(words(prompt)) - STOPWORDS
    signal_hits = feature_set.expected_signal_hits
    prompt_overlap = len(token_set & prompt_terms)
    sentence_count = max(1, len(SENTENCE_PATTERN.findall(text)))
    filler_count = sum(1 for token in tokens if token in FILLERS)
    hedge_count = sum(1 for token in tokens if token in HEDGES)
    action_count = sum(1 for token in tokens if token in ACTION_WORDS)
    structure_count = sum(1 for token in tokens if token in STRUCTURE_WORDS)
    explanation_count = sum(1 for token in tokens if token in EXPLANATION_WORDS)
    repetitions = sum(count - 1 for count in Counter(tokens).values() if count > 2)

    expected_length = 42 if level == "Advanced" else 32 if level == "Intermediate" else 24
    length_quality = min(100, word_count / expected_length * 100)
    relevance = _clamp(20 + signal_hits * 11 + prompt_overlap * 7 + min(18, length_quality / 5))
    confidence = _clamp(36 + action_count * 9 - hedge_count * 8 + min(24, word_count / 2.1))
    grammar = _clamp(
        39
        + (18 if text[:1].isupper() else 0)
        + (15 if text[-1:] in ".!?" else 0)
        + min(20, sentence_count * 7)
        - filler_count * 5
        + feature_set.grammar * 8
    )
    clarity = _clamp(
        28
        + min(38, length_quality * 0.36)
        + sentence_count * 7
        - filler_count * 8
        - repetitions * 4
        + feature_set.clarity * 10
    )
    structure = _clamp(24 + structure_count * 12 + sentence_count * 8 + (12 if word_count >= expected_length else 0))
    technical = _clamp(24 + explanation_count * 9 + signal_hits * 7 + (10 if "example" in token_set else 0))

    criteria = {
        "confidence": confidence,
        "grammar": grammar,
        "clarity": clarity,
        "structure": structure,
        "technical_explanation": technical,
        "relevance": relevance,
    }

    dimensions = {
        "confidence": _to_ten(criteria["confidence"]),
        "clarity": _to_ten(criteria["clarity"]),
        "structure": _to_ten(criteria["structure"]),
    }
    if llm_evaluator is not None:
        llm_scores = llm_evaluator(prompt, text, focus)
        for key in ("confidence", "clarity", "structure"):
            if key in llm_scores:
                llm_value = max(0.0, min(10.0, float(llm_scores[key])))
                dimensions[key] = round(dimensions[key] * 0.72 + llm_value * 0.28, 1)
                criteria[key] = _clamp(dimensions[key] * 10)

    weights = {
        "confidence": 0.16,
        "grammar": 0.10,
        "clarity": 0.17,
        "structure": 0.17,
        "technical_explanation": 0.17,
        "relevance": 0.23,
    }
    overall = _clamp(sum(criteria[name] * weight for name, weight in weights.items()))

    friendly_names = {
        "confidence": "Confident ownership",
        "grammar": "Readable language",
        "clarity": "Clear delivery",
        "structure": "Structured response",
        "technical_explanation": "Useful explanation",
        "relevance": "Directly relevant answer",
    }
    improvement_text = {
        "confidence": "Use ownership language such as 'I will' and commit to a next action.",
        "grammar": "Use complete sentences and light punctuation so your point is easier to follow.",
        "clarity": "State the main point first, then add only the necessary detail.",
        "structure": "Organize the response as reason, impact, action, and timeline.",
        "technical_explanation": "Add a simple example or a concrete outcome to support your explanation.",
        "relevance": "Answer the exact ask and mention the specific situation or deliverable.",
    }
    ranked = sorted(criteria, key=criteria.get, reverse=True)
    weakest = sorted(criteria, key=criteria.get)
    strengths = [friendly_names[name] for name in ranked[:2] if criteria[name] >= 60]
    improvements = [improvement_text[name] for name in weakest[:2] if criteria[name] < 72]

    if focus in criteria and criteria[focus] < 72:
        focus_tip = improvement_text[focus]
        if focus_tip not in improvements:
            improvements.insert(0, focus_tip)

    return ScoreResult(
        overall=overall,
        label=_label(overall),
        criteria=criteria,
        strengths=strengths[:2],
        improvements=improvements[:2],
        word_count=word_count,
        dimensions=dimensions,
    )


def assign_level(score: int) -> str:
    if score < 40:
        return "Beginner"
    if score <= 70:
        return "Intermediate"
    return "Advanced"
