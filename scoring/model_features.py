from __future__ import annotations

import re
from statistics import mean


WORD_PATTERN = re.compile(r"[a-zA-Z][a-zA-Z'-]*")
SENTENCE_PATTERN = re.compile(r"[.!?]+")

CONJUNCTIONS = {
    "and",
    "but",
    "or",
    "so",
    "because",
    "though",
    "while",
    "when",
    "if",
    "until",
    "since",
    "after",
    "before",
    "which",
    "that",
    "who",
}

STRONG_VERBS = {
    "accepted",
    "accelerated",
    "asked",
    "completed",
    "created",
    "decided",
    "designed",
    "developed",
    "discovered",
    "focused",
    "followed",
    "helped",
    "identified",
    "improved",
    "learned",
    "prepared",
    "reduced",
    "resolved",
    "reviewed",
    "shaped",
    "started",
    "trusted",
    "used",
    "verified",
    "worked",
}

EXPLANATION_WORDS = {
    "allow",
    "allowed",
    "allows",
    "because",
    "clarified",
    "clarify",
    "demonstrate",
    "demonstrated",
    "due",
    "explain",
    "explained",
    "explains",
    "explanation",
    "help",
    "helped",
    "helping",
    "helps",
    "mean",
    "means",
    "reason",
    "result",
    "show",
    "showed",
    "shows",
    "since",
    "so",
    "why",
}

EXAMPLE_WORDS = {
    "case",
    "cases",
    "example",
    "examples",
    "like",
    "once",
    "one",
    "said",
    "say",
    "saying",
    "specifically",
    "when",
}

TECHNICAL_WORDS = {
    "algorithm",
    "analysis",
    "api",
    "business",
    "code",
    "communication",
    "concept",
    "data",
    "database",
    "dataset",
    "feature",
    "feedback",
    "implementation",
    "interview",
    "model",
    "office",
    "pipeline",
    "prediction",
    "process",
    "project",
    "skill",
    "stakeholder",
    "system",
    "technical",
    "training",
    "workflow",
    "xgboost",
}

NEGATIONS = {"no", "not", "never", "without"}


def _words(text: str) -> list[str]:
    return [word.lower() for word in WORD_PATTERN.findall(text)]


def extract_model_features(answer: str) -> dict[str, float]:
    words = _words(answer)
    word_count = len(words)
    if word_count == 0:
        return {
            "avg_word_length": 0.0,
            "unique_word_ratio": 0.0,
            "sentence_complexity_score": 0.0,
            "strong_verbs_count": 0.0,
            "grammar_error_count": 0.0,
            "explanation_score": 0.0,
            "example_present": 0.0,
            "technical_keyword_score": 0.0,
        }

    avg_word_length = mean(len(word.strip(".,!?;:\"'-")) for word in words)
    unique_word_ratio = len(set(words)) / word_count
    sentence_complexity_score = sum(1 for word in words if word in CONJUNCTIONS)

    strong_verbs_count = 0
    for index, word in enumerate(words):
        if word not in STRONG_VERBS:
            continue
        previous_one = words[index - 1] if index >= 1 else ""
        previous_two = words[index - 2] if index >= 2 else ""
        if previous_one not in NEGATIONS and previous_two not in NEGATIONS:
            strong_verbs_count += 1

    stripped = answer.strip()
    sentence_count = max(1, len(SENTENCE_PATTERN.findall(stripped)))
    grammar_error_count = 0
    if stripped and not stripped[:1].isupper():
        grammar_error_count += 1
    if stripped and stripped[-1:] not in ".!?":
        grammar_error_count += 1
    if word_count / sentence_count > 32:
        grammar_error_count += 1

    lower_text = answer.lower()
    explanation_score = sum(1 for word in EXPLANATION_WORDS if word in lower_text)
    example_present = 1.0 if any(word in lower_text for word in EXAMPLE_WORDS) else 0.0
    technical_keyword_score = sum(1 for word in TECHNICAL_WORDS if word in lower_text)

    return {
        "avg_word_length": round(avg_word_length, 6),
        "unique_word_ratio": round(unique_word_ratio, 6),
        "sentence_complexity_score": float(sentence_complexity_score),
        "strong_verbs_count": float(strong_verbs_count),
        "grammar_error_count": float(grammar_error_count),
        "explanation_score": float(explanation_score),
        "example_present": example_present,
        "technical_keyword_score": float(technical_keyword_score),
    }


def aggregate_model_features(answers: list[str], feature_order: list[str]) -> list[float]:
    rows = [extract_model_features(answer) for answer in answers]
    if not rows:
        return [0.0 for _ in feature_order]
    return [float(mean(row[feature] for row in rows)) for feature in feature_order]
